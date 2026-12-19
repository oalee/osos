"""One local queue pass, or one guarded claim. No model makes scheduling decisions."""
import argparse
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import threading

import yaml

import builder

ROOT = Path(__file__).resolve().parents[2]
COORD = ROOT.parent / "osos-coordination"
TASKS = COORD / "tasks"
LOGS = COORD / "logs"
HALT = COORD / "CODEX-LIMIT"
ID = re.compile(r"[A-Z0-9][A-Z0-9_+-]{0,79}")
REVIEW = "done-by-codex-needs-review"
STATES = {"open", "running", "ready", REVIEW, "reviewed", "blocked"}
ROLES = {"claude", "codex"}


def validate(name):
    if not isinstance(name, str) or not ID.fullmatch(name) or name == "COMMON":
        raise ValueError("invalid task ID")
    return name


def load(name):
    path = TASKS / (validate(name) + ".md")
    if path.is_symlink():
        raise ValueError("task symlink")
    raw = path.read_text()
    start, sep, _ = raw.partition("\n---\n")
    if not start.startswith("---\n") or not sep:
        raise ValueError("missing front matter")
    data = yaml.safe_load(start[4:])
    if not isinstance(data, dict) or data.get("id") != name:
        raise ValueError("task ID mismatch")
    if data.get("owner") not in ROLES or data.get("status") not in STATES:
        raise ValueError("invalid owner or status")
    if data.get("effort") not in {"medium", "high", "xhigh"}:
        raise ValueError("invalid effort")
    for key in ("goal", "files", "done-when", "depends"):
        value = data.get(key)
        if key in {"goal", "done-when"} and isinstance(value, str):
            value = [value]
        if (not isinstance(value, list) or (key != "depends" and not value)
                or not all(isinstance(item, str) and item.strip() for item in value)):
            raise ValueError(f"invalid {key}")
    for item in data["files"]:
        path = Path(item)
        if path.is_absolute() or ".." in path.parts or not path.parts:
            raise ValueError("invalid file scope")
    for dep in data["depends"]:
        validate(dep)
    return data, raw


def transition(name, original, status):
    path = TASKS / (name + ".md")
    if path.read_text() != original:
        raise ValueError("task changed during run, check manually")
    header, _, body = original.partition("\n---\n")
    header, count = re.subn(r"^status:.*$", "status: " + status, header, flags=re.M)
    if count != 1:
        raise ValueError("expected one top-level status")
    updated = header + "\n---\n" + body
    temp = path.with_suffix(".new")
    with temp.open("x") as f:
        f.write(updated)
    temp.replace(path)
    return updated


@contextmanager
def lock(name):
    with (LOGS / (name + ".lock")).open("a") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            yield False
        else:
            yield True


def eligible(data):
    return data["status"] == "open" and all(
        load(dep)[0]["status"] in {"ready", "reviewed"} for dep in data["depends"])


def guard(text):
    # The copied rule contains the prohibited verbs. Exempt only the prohibition.
    text = text.replace("Do not publish, push, install or restart services, timers or Caddy,", "")
    if re.search(r"\b(push|publish|deploy|restart|reload|systemctl|reboot|caddy|"
                 r"promote_staging|go-live|run-site|run-forge|run-mcp|run-preview-say|mirror_projects)\b"
                 r"|\b(?:checkout|switch|update-ref)\s+(?:refs/heads/)?main\b",
                 text, re.I):
        raise ValueError("forbidden release, main or service operation")


def invoke(who, data, prompt, work, log):
    command = work.command(who, data["effort"])
    print(f"Starting {who}", file=log, flush=True)
    # Keep stderr out of Claude's typed event stream. Never parse an old log.
    with os.fdopen(os.memfd_create("builder-prompt"), "w+b") as source:
        source.write(prompt.encode())
        source.seek(0)
        with subprocess.Popen(command, cwd=work.path, stdin=source, stdout=subprocess.PIPE,
                              stderr=log if who == "claude" else subprocess.STDOUT,
                              text=True, errors="replace") as proc:
            return classify(who, proc, log)


def classify(who, proc, log):
    rejected = limited = passed = False
    result_error = None
    for line in proc.stdout:
        print(line, end="", file=log, flush=True)
        if who == "codex":
            if line.strip() == "ACCEPTANCE_PASSED":
                passed = True
            if re.search(r"usage[_ -]limit|rate[_ -]?limit|quota|too many requests|"
                         r"\b429\b|out of credits", line, re.I):
                limited = True
            continue
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event, dict):
            continue
        if event.get("type") == "rate_limit_event":
            info = event.get("rate_limit_info")
            rejected = isinstance(info, dict) and info.get("status") == "rejected"
        if event.get("type") == "result":
            result_error = event.get("is_error")
            passed = str(event.get("result", "")).rstrip().endswith("ACCEPTANCE_PASSED")
    code = proc.wait()
    print(f"{who} exit {code}", file=log, flush=True)
    if who == "claude":
        if code > 0 and rejected and result_error is not False:
            return "limit"
        return "ok" if code == 0 and passed and result_error is False else "error"
    if code and limited:
        return "limit"
    return "ok" if code == 0 and passed else "error"


def build(data, raw, log, stop):
    name = data["id"]
    task = f"Task {name}.\n{(TASKS / 'COMMON.md').read_text()}\n{raw}"
    guard(task)
    prompt = task + """
Builder only. Work in the current checkout. No release, service, network or live work.
The runner handles Git, the bundle and both coordination logs. Do not run Git.
Run offline acceptance tests. Report the results and any remaining decisions.
Only if all checks pass, end your final answer with the standalone line ACCEPTANCE_PASSED.
Leave changes only under files listed in the task. If taking over, inspect partial edits first.
"""
    work = builder.Work(ROOT, COORD, name)
    work.prepare()
    who = data["owner"]
    for role in ([who, "codex"] if who == "claude" else [who]):
        if stop.is_set() or HALT.exists():
            return "blocked", "dispatch stopped"
        with work.scratch():
            outcome = invoke(role, data, prompt, work, log)
        if outcome == "ok":
            revision = work.finish(data["files"])
            return (REVIEW if who != role else "ready"), f"{role} {revision}"
        if outcome != "limit":
            return "blocked", f"{role} failed"
        if role == "codex":
            stop.set()
            HALT.write_text(name + "\n")
            return "blocked", "Codex limit, dispatch stopped"
        print("Claude rejected usage. Handing off to Codex.", file=log, flush=True)


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def note(file, name, state, detail):
    with (COORD / file).open("a") as f:
        f.write(f"\n{now()} | {name} | {state}\n{detail}\n")


def run(name, stop):
    with lock(validate(name)) as claimed:
        if not claimed or stop.is_set() or HALT.exists():
            return "skipped", "busy or paused"
        data, raw = load(name)
        if not eligible(data):
            return "skipped", "not open or waiting"
        with (LOGS / (name + ".log")).open("a") as log:
            raw = transition(name, raw, "running")
            state, reason = "blocked", "interrupted"
            try:
                note("CODEX.md", name, "ACTIVE", f"Queue builder codex/{name.lower()} from main. See logs/{name}.log.")
                state, reason = build(data, raw, log, stop)
            except Exception as exc:
                print(exc, file=log)
                reason = f"{type(exc).__name__}, see logs/{name}.log"
            finally:
                transition(name, raw, state)
            note("CODEX.md", name, "BLOCKED" if state == "blocked" else "READY",
                 f"{state} {reason}. Review logs/{name}.log before integration.")
            return state, reason


def drain(names, jobs):
    stop = threading.Event()
    results = {}
    pending = set(names)
    active = {}
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        while pending or active:
            for name in sorted(pending):
                if len(active) >= jobs or stop.is_set() or HALT.exists():
                    break
                try:
                    if not eligible(load(name)[0]):
                        continue
                    active[pool.submit(run, name, stop)] = name
                except (ValueError, TypeError, OSError, yaml.YAMLError) as exc:
                    results[name] = "invalid", type(exc).__name__
                pending.remove(name)
            if not active:
                break
            for future in wait(active, return_when=FIRST_COMPLETED).done:
                name = active.pop(future)
                try:
                    results[name] = future.result()
                except Exception as exc:
                    results[name] = "blocked", type(exc).__name__
    return results


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("run").add_argument("id", type=validate)
    batch = commands.add_parser("drain")
    batch.add_argument("-j", "--jobs", type=int, default=4)
    args = parser.parse_args()
    if getattr(args, "jobs", 1) < 1:
        parser.error("jobs must be positive")
    if os.getenv("OSOS_COORD_RUN") != "1":
        parser.error("dispatch is off. See tools/coord/README.md")
    os.umask(0o077)
    LOGS.mkdir(exist_ok=True)
    if not (COORD / "builder-home").is_dir():
        parser.error("missing dedicated builder-home. See tools/coord/README.md")
    if HALT.exists():
        print("Paused. Review CODEX-LIMIT.", file=sys.stderr)
        return 2
    if args.action == "run":
        results = {args.id: run(args.id, threading.Event())}
    else:
        with lock(".coordinator") as acquired:
            if not acquired:
                return 1
            names = [p.stem for p in TASKS.glob("*.md") if p.stem != "COMMON" and ID.fullmatch(p.stem)]
            results = drain(names, args.jobs)
    summary = "\n".join(f"{key} {state} {reason}" for key, (state, reason) in sorted(results.items()))
    if summary:
        note("CLAUDE.md", "COORD", "CHECKPOINT", summary)
        print(summary)
    return int(any(state not in {"ready", REVIEW} for state, _ in results.values()))


if __name__ == "__main__":
    sys.exit(main())
