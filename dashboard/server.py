#!/usr/bin/env python3
"""Dev dashboard: one local page where a human sees the plan, tickets,
architecture, open questions and activity, answers questions and writes
standing instructions that an AI agent reads each cycle.

All project-specific settings live in config.json (see config.example.json).
Run:  python3 server.py [path/to/config.json]
Binds to 127.0.0.1 only. Python standard library + PyYAML.
"""
import csv
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import yaml


class Loader(yaml.SafeLoader):
    pass


Loader.yaml_implicit_resolvers = {k: [(tag, rx) for tag, rx in v if tag != 'tag:yaml.org,2002:timestamp']
                                  for k, v in yaml.SafeLoader.yaml_implicit_resolvers.items()}

HERE = Path(__file__).resolve().parent
CFG_PATH = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE / "config.json"
CFG = json.loads(CFG_PATH.read_text())
ROOT = (CFG_PATH.parent / CFG.get("repo_root", ".")).resolve()


def P(key):
    return (ROOT / CFG[key]).resolve()


class Dumper(yaml.SafeDumper):
    def increase_indent(self, flow=False, indentless=False):
        return super().increase_indent(flow, False)


MAX_TEXT = 5000
STATUSES = ["To do", "In progress", "Paused", "Blocked", "Done"]
LOCK = threading.Lock()


class BadRequest(Exception):
    pass


def atomic_write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".tmp-")
    try:
        with os.fdopen(fd, "w", newline="", encoding="utf-8") as f:
            f.write(text)
        if path.exists():
            os.chmod(tmp, path.stat().st_mode & 0o777)
        os.replace(tmp, path)
    except Exception:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def clean_text(v, field="text", required=False):
    if v is None:
        v = ""
    if not isinstance(v, str):
        raise BadRequest(f"{field} must be text")
    v = v.strip()
    if len(v) > MAX_TEXT:
        raise BadRequest(f"{field} is longer than {MAX_TEXT} characters")
    if required and not v:
        raise BadRequest(f"{field} is empty")
    return v


# ---- plan / tickets ----
def read_plan():
    p = P("plan")
    if not p.exists():
        return [], ["id", "phase", "step", "status", "note"]
    with p.open(newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        return list(r), r.fieldnames


def write_plan(rows, fields):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fields, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    atomic_write(P("plan"), buf.getvalue())


def set_ticket(d):
    tid = clean_text(d.get("id"), "id", True)
    status = d.get("status")
    if status not in STATUSES:
        raise BadRequest("unknown status")
    rows, fields = read_plan()
    for r in rows:
        if r["id"] == tid:
            if r["status"] != status:
                r["status"] = status
                write_plan(rows, fields)
            return {"ok": True}
    raise BadRequest("unknown ticket id")


def new_ticket(d):
    phase = clean_text(d.get("phase"), "phase", True)[:100]
    step = clean_text(d.get("step"), "step", True)[:300]
    note = clean_text(d.get("note"), "note")
    rows, fields = read_plan()
    nums = [int(m.group(1)) for r in rows if (m := re.fullmatch(r"t(\d+)", r["id"]))]
    tid = f"t{max(nums, default=0) + 1}"
    rows.append({"id": tid, "phase": phase, "step": step, "status": "To do", "note": note})
    write_plan(rows, fields)
    return {"ok": True, "id": tid}


# ---- questions ----
def read_questions(key="questions"):
    p = P(key)
    text = p.read_text(encoding="utf-8") if p.exists() else ""
    header = []
    for line in text.splitlines():
        if line.startswith("#") or not line.strip():
            header.append(line)
        else:
            break
    data = yaml.load(text, Loader=Loader) or []
    return "\n".join(header).rstrip() + "\n\n", data


def write_questions(header, data, key="questions"):
    body = yaml.dump(data, Dumper=Dumper, sort_keys=False, allow_unicode=True, width=10000, default_flow_style=None)
    body = re.sub(r"\n(- id:)", r"\n\n\1", body)
    atomic_write(P(key), header + body)


def answer_question(d):
    qid = clean_text(d.get("id"), "id", True)
    header, data = read_questions()
    q = next((x for x in data if x.get("id") == qid), None)
    if q is None:
        raise BadRequest("unknown question id")
    choice = d.get("choice")
    if not isinstance(choice, list) or not all(isinstance(c, str) for c in choice):
        raise BadRequest("choice must be a list of labels")
    labels = [o["label"] for o in q.get("options", [])]
    if any(c not in labels for c in choice):
        raise BadRequest("choice is not among the options")
    if len(set(choice)) != len(choice):
        raise BadRequest("duplicate choice")
    if len(choice) > 1 and not q.get("multi"):
        raise BadRequest("only one choice allowed")
    note = clean_text(d.get("note"), "note")
    if not choice and not note:
        raise BadRequest("pick an option or write a note")
    q["status"] = "answered"
    q["answer"] = {"choice": choice, "note": note, "date": now_str()}
    write_questions(header, data)
    return {"ok": True}


# ---- options (try & compare) ----
ACTIONS = ("use", "more", "drop", "other")


def option_action(d):
    if "options" not in CFG:
        raise BadRequest("options not configured")
    item_id = clean_text(d.get("item"), "item", True)
    action = d.get("action")
    if action not in ACTIONS:
        raise BadRequest("unknown action")
    note = clean_text(d.get("note"), "note", action == "other")
    header, data = read_questions("options")
    item = next((x for x in data if x.get("id") == item_id), None)
    if item is None:
        raise BadRequest("unknown item id")
    opt = None
    if action != "other":
        oid = clean_text(d.get("option"), "option", True)
        opt = next((o for o in item.get("options") or [] if o.get("id") == oid), None)
        if opt is None:
            raise BadRequest("unknown option id")
    entry = {"date": now_str(), "action": action}
    if opt:
        entry["option"] = opt["id"]
    if note:
        entry["note"] = note
    item.setdefault("feedback", []).append(entry)
    if action == "use":
        item["current"] = {"option": opt["id"], "by": "author"}
        item["status"] = "picked"
        acts = read_activity()
        acts.append({"time": now_str(), "who": "author", "what": f"chose {opt.get('name', opt['id'])} for {item.get('title', item_id)}", "status": "done"})
        atomic_write(P("activity"), json.dumps(acts, indent=2, ensure_ascii=False) + "\n")
    write_questions(header, data, "options")
    return {"ok": True}


def read_options():
    if "options" not in CFG or not P("options").exists():
        return []
    return read_questions("options")[1]


# ---- instructions ----
def parse_instructions():
    p = P("instructions")
    if not p.exists():
        return "", []
    lines = p.read_text(encoding="utf-8").splitlines()
    first = next((i for i, l in enumerate(lines) if l.startswith("## ")), len(lines))
    pre = "\n".join(lines[:first])
    entries = []
    for l in lines[first:]:
        if l.startswith("## "):
            entries.append({"time": l[3:].strip(), "status": "active", "body": [], "seen": False})
        else:
            e = entries[-1]
            m = re.fullmatch(r"Status:\s*(active|done)\s*", l)
            if m and not e["seen"] and not any(b.strip() for b in e["body"]):
                e["status"], e["seen"] = m.group(1), True
            else:
                e["body"].append(l)
    for e in entries:
        body = "\n".join(e.pop("body")).strip()
        e["text"] = re.sub(r"(?m)^\\(\\*## )", r"\1", body)
        e.pop("seen")
    return pre, entries


def write_instructions(pre, entries):
    out = pre.rstrip() + "\n\n" if pre.strip() else ""
    for e in entries:
        body = re.sub(r"(?m)^(\\*## )", r"\\\1", e["text"])
        out += f"## {e['time']}\nStatus: {e['status']}\n\n{body}\n\n"
    atomic_write(P("instructions"), out.rstrip() + "\n")


def add_instruction(d):
    text = clean_text(d.get("text"), "text", True)
    pre, entries = parse_instructions()
    entries.append({"time": now_str(), "status": "active", "text": text})
    write_instructions(pre, entries)
    return {"ok": True}


def set_instruction(d):
    idx, status = d.get("index"), d.get("status")
    if status not in ("active", "done"):
        raise BadRequest("status must be active or done")
    pre, entries = parse_instructions()
    if not isinstance(idx, int) or not 0 <= idx < len(entries) or entries[idx]["time"] != d.get("time"):
        raise BadRequest("unknown instruction")
    entries[idx]["status"] = status
    write_instructions(pre, entries)
    return {"ok": True}


# ---- read-only data ----
def read_yaml(key):
    p = P(key)
    return (yaml.load(p.read_text(encoding="utf-8"), Loader=Loader) or {}) if p.exists() else {}


def read_activity():
    p = P("activity")
    try:
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []
    except ValueError:
        return []


def git_log():
    try:
        n = str(int(CFG.get("git_log_count", 15)))
        out = subprocess.run(["git", "log", "--oneline", "-" + n], cwd=ROOT, capture_output=True,
                             text=True, timeout=10)
        return out.stdout.splitlines()
    except Exception:  # noqa: BLE001
        return []


def status():
    _, qs = read_questions()
    _, ins = parse_instructions()
    plan, _ = read_plan()
    return {
        "now": datetime.now().isoformat(timespec="seconds"),
        "config": {"title": CFG.get("title", "Dev dashboard"), "site_link": CFG.get("site_link"),
                   "site_label": CFG.get("site_label", "Live site"),
                   "new_project": bool(CFG.get("new_project")),
                   "new_project_statuses": (CFG.get("new_project") or {}).get("statuses", ["idea", "proposal", "active"])},
        "statuses": STATUSES,
        "questions": qs,
        "options": read_options(),
        "instructions": ins,
        "plan": plan,
        "architecture": read_yaml("architecture"),
        "activity": read_activity(),
        "commits": git_log(),
    }


# ---- open a project (optional; configured by "new_project" in config.json) ----
def new_project(d):
    cfg = CFG.get("new_project")
    if not cfg:
        raise BadRequest("new_project is not configured")
    title = clean_text(d.get("title"), "title", True)
    summary = clean_text(d.get("summary"), "summary", True)
    topics = clean_text(d.get("topics"), "topics")
    status = d.get("status")
    if len(title) > 120 or len(summary) > 1200 or len(topics) > 300:
        raise BadRequest("title (120), summary (1200) or topics (300) too long")
    if status not in cfg.get("statuses", ["idea", "proposal", "active"]):
        raise BadRequest("unknown status")
    vals = {"{title}": title, "{summary}": summary, "{topics}": topics, "{status}": status}
    argv = []
    for a in cfg["command"]:
        for k, v in vals.items():
            a = a.replace(k, v)
        argv.append(a)
    try:
        r = subprocess.run(argv, cwd=ROOT, capture_output=True, text=True, timeout=60)
    except Exception as e:  # noqa: BLE001
        raise BadRequest("could not run the command: " + type(e).__name__)
    if r.returncode != 0:
        msg = (r.stderr.strip() or r.stdout.strip() or "command failed").splitlines()[-1]
        raise BadRequest(msg[:300])
    slug = (r.stdout.strip().splitlines() or [""])[-1][:100]
    acts = read_activity()
    acts.append({"time": now_str(), "who": "author", "what": f"opened project {slug}", "status": "done"})
    atomic_write(P("activity"), json.dumps(acts, indent=2, ensure_ascii=False) + "\n")
    return {"ok": True, "slug": slug, "note": cfg.get("note", "")}


ROUTES = {
    "/api/project/new": new_project,
    "/api/option": option_action,
    "/api/answer": answer_question,
    "/api/instruction": add_instruction,
    "/api/instruction/status": set_instruction,
    "/api/ticket": set_ticket,
    "/api/ticket/new": new_ticket,
}


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code, obj):
        self._send(code, json.dumps(obj, default=str).encode(), "application/json")

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/api/status", "/api/questions"):
            with LOCK:
                s = status()
            self._json(200, s["questions"] if path == "/api/questions" else s)
        elif path.startswith("/shots/") and "shots_dir" in CFG:
            name = path[len("/shots/"):]
            f = (P("shots_dir") / name).resolve() if re.fullmatch(r"[A-Za-z0-9._-]+", name) else None
            types = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".svg": "image/svg+xml"}
            if f is None or P("shots_dir") not in f.parents or not f.is_file() or f.suffix.lower() not in types:
                return self.send_error(404)
            self._send(200, f.read_bytes(), types[f.suffix.lower()])
        elif path in ("/", "/index.html"):
            self._send(200, (HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
        else:
            self.send_error(404)

    def do_POST(self):
        fn = ROUTES.get(self.path.split("?")[0])
        if not fn:
            return self.send_error(404)
        host = (self.headers.get("Host") or "").split(":")[0]
        if host not in ("127.0.0.1", "localhost"):
            return self._json(403, {"error": "bad host"})
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if n > 100000:
                raise BadRequest("request too large")
            d = json.loads(self.rfile.read(n) or b"{}")
            if not isinstance(d, dict):
                raise BadRequest("expected an object")
            with LOCK:
                res = fn(d)
            self._json(200, res)
        except BadRequest as e:
            self._json(400, {"error": str(e)})
        except ValueError:
            self._json(400, {"error": "invalid JSON"})
        except Exception as e:  # noqa: BLE001
            self._json(500, {"error": type(e).__name__})

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    port = int(CFG.get("port", 8090))
    print(f"{CFG.get('title', 'Dev dashboard')} on http://127.0.0.1:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
