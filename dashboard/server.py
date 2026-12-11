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
import urllib.parse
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
    prev = q.get("answer") or q.get("decision")
    if prev:
        hist = q.setdefault("history", [])
        hist.append({"choice": prev.get("choice", []), "by": prev.get("by", "author" if q.get("answer") else "ai"),
                     "note": prev.get("note") or prev.get("reason") or "", "date": str(prev.get("date", "")), "replaced": now_str()})
    q["status"] = "answered"
    q["answer"] = {"choice": choice, "note": note, "by": "author", "date": now_str()}
    write_questions(header, data)
    return {"ok": True}


def undo_answer(d):
    """Take back the author's latest answer: the earlier answer comes back, or the question is open again."""
    qid = clean_text(d.get("id"), "id", True)
    header, data = read_questions()
    q = next((x for x in data if x.get("id") == qid), None)
    if q is None or not q.get("answer"):
        raise BadRequest("nothing to undo")
    hist = q.get("history") or []
    last = hist[-1] if hist and hist[-1].get("replaced") else None
    if last and last.get("by") == "author":
        hist.pop()
        q["answer"] = {"choice": last.get("choice", []), "note": last.get("note", ""), "by": "author", "date": last.get("date", "")}
        q["status"] = "answered"
    else:
        if last:
            hist.pop()
        q.pop("answer", None)
        q["status"] = "decided" if q.get("decision") else "open"
    write_questions(header, data)
    return {"ok": True}


# ---- options (try & compare) ----
ACTIONS = ("use", "more", "drop", "other", "undo")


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
    if action == "undo":
        return undo_option(item_id, clean_text(d.get("option"), "option", False), header, data, item)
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
        entry["prev"] = {"current": item.get("current"), "status": item.get("status")}
        item["current"] = {"option": opt["id"], "by": "author"}
        item["status"] = "picked"
        acts = read_activity()
        acts.append({"time": now_str(), "who": "author", "what": f"chose {opt.get('name', opt['id'])} for {item.get('title', item_id)}", "status": "done"})
        atomic_write(P("activity"), json.dumps(acts, indent=2, ensure_ascii=False) + "\n")
    write_questions(header, data, "options")
    return {"ok": True}


def undo_option(item_id, oid, header, data, item):
    """Take back the author's latest click on this item (or on one option of it).
    Nothing is deleted: the click is marked undone and an undo entry is added."""
    fb = item.get("feedback") or []
    target = None
    for e in reversed(fb):
        if e.get("action") in ("undo", "other") or e.get("undone"):
            continue
        if oid and e.get("option") != oid:
            continue
        target = e
        break
    if target is None:
        raise BadRequest("nothing to undo")
    target["undone"] = True
    if target.get("action") == "use":
        prev = target.get("prev")
        if prev is None:  # clicks saved before undo existed: fall back to the earlier pick
            earlier = [e for e in fb if e is not target and e.get("action") == "use" and not e.get("undone")]
            prev = {"current": {"option": earlier[-1]["option"], "by": "author"}, "status": "picked"} if earlier else {}
        if prev.get("current"):
            item["current"] = prev["current"]
        else:
            item.pop("current", None)
        item["status"] = prev.get("status") or "open"
    fb.append({"date": now_str(), "action": "undo", "option": target.get("option"), "of": target.get("action")})
    acts = read_activity()
    acts.append({"time": now_str(), "who": "author", "what": f"took back '{target.get('action')}' on {target.get('option')} for {item.get('title', item_id)}", "status": "done"})
    atomic_write(P("activity"), json.dumps(acts, indent=2, ensure_ascii=False) + "\n")
    write_questions(header, data, "options")
    return {"ok": True}


def read_options():
    if "options" not in CFG or not P("options").exists():
        return []
    return read_questions("options")[1]


# ---- reviews (accept / send back) ----
REVIEW_HEADER = ("# Author reviews of finished work. Written by the dev dashboard; the coordinator reads them each cycle.\n"
                 "# Fields: ticket, verdict (accept | sendback), comment, date. Send back also sets the ticket to To do with the comment in its note.\n\n")


def review(d):
    if "reviews" not in CFG:
        raise BadRequest("reviews not configured")
    tid = clean_text(d.get("ticket"), "ticket", True)
    verdict = d.get("verdict")
    if verdict not in ("accept", "sendback"):
        raise BadRequest("verdict must be accept or sendback")
    comment = clean_text(d.get("comment"), "comment", verdict == "sendback")
    rows, fields = read_plan()
    tk = next((r for r in rows if r["id"] == tid), None)
    items = read_options()
    if tk is None and not any(i.get("id") == tid for i in items):
        raise BadRequest("unknown ticket id")
    if tk is not None:
        if verdict == "accept":
            tk["status"] = "Done"
        else:
            tk["status"] = "To do"
            tk["note"] = ("Author: " + comment + (" | " + tk["note"] if tk.get("note") else ""))[:5000]
        write_plan(rows, fields)
    header, data = (REVIEW_HEADER, []) if not P("reviews").exists() else read_questions("reviews")
    if not data:
        header = REVIEW_HEADER
    entry = {"ticket": tid, "verdict": verdict, "comment": comment, "date": now_str()}
    data.append(entry)
    write_questions(header, data, "reviews")
    acts = read_activity()
    what = (f"accepted {tid}" if verdict == "accept" else f"sent back {tid}: {comment}")[:300]
    acts.append({"time": datetime.now().astimezone().isoformat(timespec="seconds"), "who": "author", "status": "done", "ticket": tid, "what": what})
    atomic_write(P("activity"), json.dumps(acts, indent=1, ensure_ascii=False) + "\n")
    return {"ok": True}


def read_reviews():
    if "reviews" not in CFG or not P("reviews").exists():
        return []
    return read_questions("reviews")[1]


def trace(tid):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,20}", tid or ""):
        raise BadRequest("bad id")
    try:
        r = subprocess.run(["git", "log", "-E", "-i", "--grep=(^|[^A-Za-z0-9_-])" + re.escape(tid) + "([^A-Za-z0-9_-]|$)", "--format=%h %ad %s", "--date=short", "-30"],
                           cwd=ROOT, capture_output=True, text=True, timeout=10)
        return {"commits": r.stdout.splitlines()}
    except Exception:  # noqa: BLE001
        return {"commits": []}


# ---- instructions ----
META = re.compile(r"(Status|Target|Read):[ \t]*(.*?)[ \t]*")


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
            entries.append({"time": l[3:].strip(), "status": "active", "target": "", "read": "", "body": []})
        else:
            e = entries[-1]
            m = META.fullmatch(l)
            if m and not any(b.strip() for b in e["body"]):
                k, v = m.group(1).lower(), m.group(2)
                e[k] = v if k != "status" or v in ("active", "done") else "active"
            else:
                e["body"].append(l)
    for e in entries:
        body = "\n".join(e.pop("body")).strip()
        e["text"] = re.sub(r"(?m)^\\(\\*## )", r"\1", body)
    return pre, entries


def write_instructions(pre, entries):
    out = pre.rstrip() + "\n\n" if pre.strip() else ""
    for e in entries:
        body = re.sub(r"(?m)^(\\*## )", r"\\\1", e["text"])
        meta = f"Status: {e['status']}\n" + (f"Target: {e['target']}\n" if e.get("target") else "") + (f"Read: {e['read']}\n" if e.get("read") else "")
        out += f"## {e['time']}\n{meta}\n{body}\n\n"
    atomic_write(P("instructions"), out.rstrip() + "\n")


def add_instruction(d):
    text = clean_text(d.get("text"), "text", True)
    target = clean_text(d.get("target"), "target")
    if len(target) > 120 or "\n" in target:
        raise BadRequest("target is invalid")
    pre, entries = parse_instructions()
    entries.append({"time": now_str(), "status": "active", "target": target, "read": "", "text": text})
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


# ---- documents (read-only, allowlisted) ----
DEFAULT_DOCS = ["docs/**", "dev/**/*.md", "dev/*.md", "trial/*/REPORT.md", "bakeoff/README.md", "site/*.md", "dashboard/README.md"]
DENY = re.compile(r"(\.env|secret|passw[o]rd|token|\.privacy|\.bake-secrets|(^|/)share/)", re.I)
SKIP_DIRS = {"node_modules", "__pycache__", "dist", "build", ".git"}


def _glob_re(pat):
    out = ""
    i = 0
    while i < len(pat):
        if pat.startswith("**/", i):
            out += "(?:.*/)?"
            i += 3
        elif pat.startswith("**", i):
            out += ".*"
            i += 2
        elif pat[i] == "*":
            out += "[^/]*"
            i += 1
        else:
            out += re.escape(pat[i])
            i += 1
    return re.compile(out + r"\Z")


DOC_RES = [_glob_re(p) for p in CFG.get("docs_allow", DEFAULT_DOCS)]


def doc_ok(rel):
    return rel.endswith(".md") and not DENY.search(rel) and any(r.match(rel) for r in DOC_RES)


def resolve_doc(rel):
    if not isinstance(rel, str) or not rel or "\0" in rel or rel.startswith("/") or not doc_ok(rel):
        raise BadRequest("document not allowed")
    f = (ROOT / rel).resolve()
    try:
        real = f.relative_to(ROOT).as_posix()
    except ValueError:
        raise BadRequest("document not allowed")
    if not f.is_file() or not doc_ok(real):
        raise BadRequest("document not found")
    return f, real


def doc_title(f):
    try:
        with f.open(encoding="utf-8", errors="replace") as fh:
            for line in fh.read(6000).splitlines():
                m = re.match(r"#{1,6}\s+(.*)", line)
                if m:
                    return m.group(1).strip()
    except OSError:
        pass
    return f.stem


_DOCS_CACHE = {"t": 0.0, "v": []}


def list_docs():
    import time
    if time.time() - _DOCS_CACHE["t"] < 20:
        return _DOCS_CACHE["v"]
    pats = CFG.get("docs_allow", DEFAULT_DOCS)
    depth = {}
    for p in pats:
        top, n = p.split("/")[0], (None if "**" in p else p.count("/"))
        depth[top] = None if depth.get(top, 0) is None or n is None else max(depth.get(top, 0), n)
    out = []
    for top, maxd in sorted(depth.items()):
        base = ROOT / top
        if base.suffix == ".md":
            walk = [(str(ROOT), [], [top])]
        else:
            walk = os.walk(base)
        for dp, dns, fns in walk:
            lvl = len(Path(dp).relative_to(ROOT).parts) if dp != str(ROOT) else 0
            dns[:] = [d for d in dns if d not in SKIP_DIRS and not d.startswith(".") and (maxd is None or lvl <= maxd - 1)]
            for fn in fns:
                f = Path(dp) / fn
                if not fn.endswith(".md"):
                    continue
                try:
                    real = f.resolve().relative_to(ROOT).as_posix()
                except ValueError:
                    continue
                if doc_ok(real) and f.is_file():
                    out.append({"path": real, "title": doc_title(f), "modified": datetime.fromtimestamp(f.stat().st_mtime).strftime("%Y-%m-%d %H:%M")})
    out.sort(key=lambda d: d["modified"], reverse=True)
    _DOCS_CACHE.update(t=time.time(), v=out)
    return out


def read_doc(rel):
    f, real = resolve_doc(rel)
    if f.stat().st_size > 1_000_000:
        raise BadRequest("document too large")
    return {"path": real, "title": doc_title(f), "text": f.read_text(encoding="utf-8", errors="replace"),
            "modified": datetime.fromtimestamp(f.stat().st_mtime).strftime("%Y-%m-%d %H:%M")}


def list_shots():
    if "shots_dir" not in CFG:
        return []
    d = P("shots_dir")
    if not d.is_dir():
        return []
    ok = {".png", ".jpg", ".jpeg", ".webp", ".svg"}
    return sorted(({"name": f.name, "modified": datetime.fromtimestamp(f.stat().st_mtime).isoformat(timespec="seconds")}
                   for f in d.iterdir() if f.is_file() and f.suffix.lower() in ok and re.fullmatch(r"[A-Za-z0-9._-]+", f.name)),
                  key=lambda x: x["modified"], reverse=True)


def mtime(key):
    try:
        return datetime.fromtimestamp(P(key).stat().st_mtime).isoformat(timespec="seconds")
    except (OSError, KeyError):
        return ""


def read_results():
    if "results" not in CFG or not P("results").exists():
        return {}
    return read_yaml("results")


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


def read_costs():
    """Per-ticket cost measurement written by a finances tool: optional, path in config "costs" (a YAML file with `tasks`
    [{ticket, author_minutes, author_eur, tokens_total, requests, cost_usd, cost_eur, agents, paid_by...}]). Generic: any file of that shape."""
    if not CFG.get("costs"):
        return None
    try:
        d = yaml.safe_load(P("costs").read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return None
    keep = ("title", "project", "author_minutes", "author_eur", "tokens_total", "requests", "cost_usd", "cost_eur", "agents", "first", "last", "paid_by", "estimate")
    return {"generated": d.get("generated"), "rate_eur_per_hour": d.get("rate_eur_per_hour"), "method": d.get("method"),
            "tasks": {t["ticket"]: {k: t.get(k) for k in keep} for t in d.get("tasks") or [] if t.get("ticket")}}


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
        "results": read_results(),
        "reviews": read_reviews(),
        "shots": list_shots(),
        "mtimes": {"plan": mtime("plan"), "options": mtime("options") if "options" in CFG else ""},
        "docs": list_docs(),
        "instructions": ins,
        "plan": plan,
        "architecture": read_yaml("architecture"),
        "activity": read_activity(),
        "commits": git_log(),
        "costs": read_costs(),
        "messages": read_messages(),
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


# ---- reader messages (T4): the private queue is written by say/server.py outside Git; Approve copies one message to site/messages/ ----
def say_path():
    return Path(CFG.get("say_pending", "/home/al/claude/osos-say/pending.jsonl"))


class _SayLock:
    def __enter__(self):
        import fcntl
        self.f = open(str(say_path()) + ".lock", "a")
        fcntl.flock(self.f, fcntl.LOCK_EX)

    def __exit__(self, *a):
        import fcntl
        fcntl.flock(self.f, fcntl.LOCK_UN)
        self.f.close()


def read_messages():
    try:
        out = []
        for line in say_path().read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
        return out
    except FileNotFoundError:
        return []


def _take_message(mid):
    """remove message mid from the queue; return it"""
    with _SayLock():
        rows = read_messages()
        hit = [m for m in rows if m.get("id") == mid]
        if not hit:
            raise BadRequest("that message is no longer in the queue")
        atomic_write(say_path(), "".join(json.dumps(m, ensure_ascii=False) + "\n" for m in rows if m.get("id") != mid))
        os.chmod(say_path(), 0o600)
        return hit[0]


def message_discard(d):
    _take_message(str(d.get("id", "")))
    return {"ok": True}


def _append_rows(f, rows_new, head):
    rows = (yaml.safe_load(f.read_text(encoding="utf-8")) or []) if f.exists() else []
    rows += rows_new
    atomic_write(f, head + yaml.dump(rows, Dumper=Dumper, allow_unicode=True, sort_keys=False, width=110))


def _problem_row(m, text=None):
    """one approved problem message as a row of site/messages/problems/<id>.yml (read by tools/problems.py at build time)"""
    row = {"date": datetime.now().strftime("%Y-%m-%d"), "kind": m["kind"]}
    if m["kind"] == "newproblem":
        row["title"] = m.get("title", "")
    if m.get("target"):
        row["target"] = m["target"]
    row["text"] = text if text is not None else m.get("text", "")
    if m.get("name"):
        row["name"] = m["name"]
    return row


def _problem_file(name, m):
    """simulated guests (tools/simulate_guests.py) go to <name>.sim.yml, which is never part of a published build"""
    return ROOT / "site/messages/problems" / (name + (".sim.yml" if m.get("simulated") else ".yml"))


PROBLEM_HEAD = "# Approved messages from readers about a problem (dashboard, Messages). Counts and views show on the problem page at the next build.\n"


def _approve_problem_message(m, text=None):
    if m.get("kind") == "newproblem":
        f = _problem_file("_raised", m)
    else:
        pid = m.get("part", "")
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,59}", pid) or not (ROOT / "site/problems" / (pid + ".yml")).is_file():
            raise BadRequest("unknown problem")
        f = _problem_file(pid, m)
    _append_rows(f, [_problem_row(m, text)], PROBLEM_HEAD)
    _take_message(m["id"])
    return {"ok": True}


def message_approve_metoo(d):
    """approve every waiting me-too of one problem at once"""
    pid = str(d.get("part", ""))
    with _SayLock():
        hit = [m for m in read_messages() if m.get("project") == "problems" and m.get("kind") == "metoo" and m.get("part") == pid]
    if not hit:
        raise BadRequest("no me-too is waiting")
    if not (ROOT / "site/problems" / (pid + ".yml")).is_file():
        raise BadRequest("unknown problem")
    for sim in (False, True):
        grp = [m for m in hit if bool(m.get("simulated")) == sim]
        if grp:
            _append_rows(_problem_file(pid, {"simulated": sim}), [_problem_row(m) for m in grp], PROBLEM_HEAD)
    ids = {m["id"] for m in hit}
    with _SayLock():
        rows = read_messages()
        atomic_write(say_path(), "".join(json.dumps(m, ensure_ascii=False) + "\n" for m in rows if m.get("id") not in ids))
        os.chmod(say_path(), 0o600)
    return {"ok": True, "n": len(hit)}


def message_approve(d):
    mid = str(d.get("id", ""))
    text = clean_text(d.get("text", None), "text") if d.get("text") else None
    with _SayLock():
        hit = [m for m in read_messages() if m.get("id") == mid]
    if not hit:
        raise BadRequest("that message is no longer in the queue")
    m = hit[0]
    if m.get("project") == "problems":
        return _approve_problem_message(m, text)
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,59}", m.get("project", "")) or not (ROOT / "site/projects" / m["project"]).is_dir():
        raise BadRequest("unknown project")
    f = ROOT / "site/messages" / (m["project"] + ".yml")
    rows = (yaml.safe_load(f.read_text(encoding="utf-8")) or []) if f.exists() else []
    row = {"date": datetime.now().strftime("%Y-%m-%d"), "part": m["part"], "kind": m["kind"], "text": text or m["text"]}
    if m.get("name"):
        row["name"] = m["name"]
    rows.append(row)
    atomic_write(f, "# Approved messages from readers (dashboard, Messages). Shown under their part of the case at the next build.\n"
                 + yaml.dump(rows, Dumper=Dumper, allow_unicode=True, sort_keys=False, width=110))
    _take_message(mid)
    return {"ok": True}


ROUTES = {
    "/api/message/approve": message_approve,
    "/api/message/approve-metoo": message_approve_metoo,
    "/api/message/discard": message_discard,
    "/api/project/new": new_project,
    "/api/option": option_action,
    "/api/review": review,
    "/api/answer": answer_question,
    "/api/answer/undo": undo_answer,
    "/api/instruction": add_instruction,
    "/api/instruction/status": set_instruction,
    "/api/ticket": set_ticket,
    "/api/ticket/new": new_ticket,
}


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype):
        try:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass  # the browser went away; nothing to do

    def _json(self, code, obj):
        self._send(code, json.dumps(obj, default=str).encode(), "application/json")

    def do_GET(self):
        u = urllib.parse.urlsplit(self.path)
        path = u.path
        if path == "/api/trace":
            try:
                self._json(200, trace(urllib.parse.parse_qs(u.query).get("ticket", [""])[0]))
            except BadRequest as e:
                self._json(400, {"error": str(e)})
            return
        if path == "/api/doc":
            try:
                self._json(200, read_doc(urllib.parse.parse_qs(u.query).get("path", [""])[0]))
            except BadRequest as e:
                self._json(404, {"error": str(e)})
            return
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
        # Cross-site writes: a page on another site must not be able to post here (it could steer the agents).
        origin = self.headers.get("Origin")
        if origin is not None:
            o = urllib.parse.urlsplit(origin)
            if o.hostname not in ("127.0.0.1", "localhost"):   # any port: you may reach it through an SSH tunnel
                return self._json(403, {"error": "bad origin"})
        if (self.headers.get("Content-Type") or "").split(";")[0].strip().lower() != "application/json":
            return self._json(415, {"error": "expected application/json"})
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


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def handle_error(self, request, client_address):
        if isinstance(sys.exc_info()[1], (BrokenPipeError, ConnectionResetError, ConnectionAbortedError)):
            return
        super().handle_error(request, client_address)


if __name__ == "__main__":
    port = int(CFG.get("port", 8090))
    print(f"{CFG.get('title', 'Dev dashboard')} on http://127.0.0.1:{port}")
    Server(("127.0.0.1", port), Handler).serve_forever()
