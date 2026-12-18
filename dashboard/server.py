#!/usr/bin/env python3
"""Dev dashboard: one local page where a human sees the plan, tickets,
architecture, open questions and activity, answers questions and writes
standing instructions that an AI agent reads each cycle.

All project-specific settings live in config.json (see config.example.json).
Run:  python3 server.py [path/to/config.json]
Binds to 127.0.0.1 only. Python standard library + PyYAML.
"""
import csv
import fcntl
import fnmatch
import html
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import urllib.parse
import zlib
from contextlib import contextmanager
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


# ---- identity: who is "me" comes from config; agents are identities too ----
_U = CFG.get("user") or {}
USER = {"id": str(_U.get("id") or "user"), "name": str(_U.get("name") or "You"), "role": str(_U.get("role") or "lead"),
        "aliases": [str(a) for a in _U.get("aliases") or []]}
PEOPLE = {k: {"name": v.get("name", k), "kind": v.get("kind", "agent")} for k, v in (CFG.get("people") or {}).items()}


def is_me(by):
    return by == USER["id"] or by in USER["aliases"]


def me():
    return USER["id"]


def now_iso():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def data_dir():
    return P("questions").parent


def opt_path(key, default):
    """optional data file: config key, else a default name next to questions"""
    return (ROOT / CFG[key]).resolve() if CFG.get(key) else (data_dir() / default)


@contextmanager
def flock(path):
    """exclusive lock on <file>.lock: the same lock dev/log.py takes for activity.json"""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(str(path) + ".lock", "a") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(lk, fcntl.LOCK_UN)


# ---- the event log: one append-only line per write (id, at, by, kind, target, prev, next) ----
def events_path():
    return opt_path("events", "events.jsonl")


def event(kind, target, prev=None, next=None, by=None):
    f = events_path()
    with flock(f):
        n = sum(1 for _ in f.open(encoding="utf-8")) if f.exists() else 0
        ev = {"id": "E-%06d" % (n + 1), "at": now_iso(), "by": by or me(), "kind": kind, "target": target, "prev": prev, "next": next}
        with f.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(ev, ensure_ascii=False, default=str) + "\n")
    return ev


def read_events(limit=300):
    f = events_path()
    if not f.exists():
        return []
    out = []
    for line in f.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            pass
    return out[-limit:]


# ---- "seen" lives on the server per user id, not in one browser ----
def seen_path():
    return opt_path("seen", "seen.json")


def read_seen():
    try:
        return json.loads(seen_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def mark_seen(d):
    f = seen_path()
    with flock(f):
        data = read_seen()
        data.setdefault(me(), {})["last_visit"] = now_iso()
        atomic_write(f, json.dumps(data, indent=1))
    return {"ok": True, "last_visit": data[me()]["last_visit"]}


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
    with flock(P("plan")):
        rows, fields = read_plan()
        for r in rows:
            if r["id"] == tid:
                prev = r["status"]
                if prev != status:
                    r["status"] = status
                    write_plan(rows, fields)
                    event("ticket.status", tid, {"status": prev}, {"status": status})
                return {"ok": True, "prev": prev}
    raise BadRequest("unknown ticket id")


def new_ticket(d):
    phase = clean_text(d.get("phase"), "phase", True)[:100]
    step = clean_text(d.get("step"), "step", True)[:300]
    note = clean_text(d.get("note"), "note")
    with flock(P("plan")):
        rows, fields = read_plan()
        nums = [int(m.group(1)) for r in rows if (m := re.fullmatch(r"t(\d+)", r["id"]))]
        tid = f"t{max(nums, default=0) + 1}"
        rows.append({"id": tid, "phase": phase, "step": step, "status": "To do", "note": note})
        write_plan(rows, fields)
        event("ticket.new", tid, None, {"phase": phase, "step": step})
    return {"ok": True, "id": tid}


# ---- activity (shared file with dev/log.py: same lock) ----
def append_activity(row):
    with flock(P("activity")):
        acts = read_activity()
        row = {"time": now_iso(), "who": me(), "status": "done", **{k: v for k, v in row.items() if v is not None}}
        acts.append(row)
        atomic_write(P("activity"), json.dumps(acts, indent=1, ensure_ascii=False) + "\n")


def clear_activity(d):
    """Clear a 'probably stopped' row (or take the clear back): sets/removes cleared and cleared_by; nothing is deleted."""
    who, tm = clean_text(d.get("who"), "who", True), clean_text(d.get("time"), "time", True)
    undo = bool(d.get("undo"))
    with flock(P("activity")):
        acts = read_activity()
        row = next((a for a in acts if a.get("who") == who and a.get("time") == tm), None)
        if row is None:
            raise BadRequest("unknown activity row")
        prev = {"cleared": row.get("cleared")}
        if undo:
            row.pop("cleared", None)
            row.pop("cleared_by", None)
        else:
            row["cleared"] = now_iso()
            row["cleared_by"] = me()
        atomic_write(P("activity"), json.dumps(acts, indent=1, ensure_ascii=False) + "\n")
    event("activity.unclear" if undo else "activity.clear", f"{who}@{tm}", prev, {"cleared": row.get("cleared")})
    return {"ok": True}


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


def _snap(q):
    """what an event stores as prev/next of a question: status plus the answer"""
    return {"status": q.get("status"), "answer": q.get("answer")}


def answer_question(d):
    qid = clean_text(d.get("id"), "id", True)
    choice = d.get("choice")
    if not isinstance(choice, list) or not all(isinstance(c, str) for c in choice):
        raise BadRequest("choice must be a list of labels")
    note = clean_text(d.get("note"), "note")
    if not choice and not note:
        raise BadRequest("pick an option or write a note")
    with flock(P("questions")):
        header, data = read_questions()   # read-modify-write under the lock: every other answer stays as it is
        q = next((x for x in data if x.get("id") == qid), None)
        if q is None:
            raise BadRequest("unknown question id")
        labels = [o["label"] for o in q.get("options", [])]
        if any(c not in labels for c in choice):
            raise BadRequest("choice is not among the options")
        if len(set(choice)) != len(choice):
            raise BadRequest("duplicate choice")
        if len(choice) > 1 and not q.get("multi"):
            raise BadRequest("only one choice allowed")
        before = _snap(q)
        prev = q.get("answer") or q.get("decision")
        if prev:
            hist = q.setdefault("history", [])
            hist.append({"choice": prev.get("choice", []), "by": prev.get("by") or ("ai" if not q.get("answer") else me()),
                         "note": prev.get("note") or prev.get("reason") or "", "date": str(prev.get("date", "")), "at": prev.get("at", ""),
                         "replaced": now_str(), "replaced_at": now_iso(), "replaced_by": me()})
        q["status"] = "answered"
        q["answer"] = {"choice": choice, "note": note, "by": me(), "date": now_str(), "at": now_iso()}
        write_questions(header, data)
        after = _snap(q)
    event("answer", qid, before, after)
    return {"ok": True, "question": q}


def undo_answer(d):
    """Undo (one step) or, with all=true, Take back my answer: the card returns to what it was before a person
    answered (the AI decision, or open). One call for both; the event log keeps what was taken back."""
    qid = clean_text(d.get("id"), "id", True)
    every = bool(d.get("all"))
    with flock(P("questions")):
        header, data = read_questions()
        q = next((x for x in data if x.get("id") == qid), None)
        if q is None or not q.get("answer") or not is_me(q["answer"].get("by")):
            raise BadRequest("nothing to take back")
        before = _snap(q)
        while q.get("answer") and is_me(q["answer"].get("by")):
            hist = q.get("history") or []
            last = hist[-1] if hist and hist[-1].get("replaced") else None
            if last and is_me(last.get("by")):
                hist.pop()
                q["answer"] = {"choice": last.get("choice", []), "note": last.get("note", ""), "by": last.get("by"), "date": last.get("date", ""), "at": last.get("at", "")}
                q["status"] = "answered"
                if not every:
                    break
            else:
                if last:
                    hist.pop()
                q.pop("answer", None)
                q["status"] = "decided" if q.get("decision") else "open"
        if not q.get("history"):
            q.pop("history", None)
        write_questions(header, data)
        after = _snap(q)
    event("answer.takeback" if every else "answer.undo", qid, before, after)
    return {"ok": True, "question": q}


# ---- options (try & compare; shown in Decisions) ----
ACTIONS = ("use", "more", "drop", "other", "undo")


def _opt_state(item, oid):
    fb = [e for e in item.get("feedback") or [] if e.get("option") == oid and not e.get("undone") and e.get("action") not in ("undo", "other")]
    return fb[-1]["action"] if fb else None


def _item_snap(item):
    return {"current": item.get("current"), "status": item.get("status"),
            "marks": {o["id"]: _opt_state(item, o["id"]) for o in item.get("options") or [] if _opt_state(item, o["id"])}}


def _apply_action(item, opt, action, note, save=None):
    entry = {"date": now_str(), "at": now_iso(), "by": me(), "action": action}
    if save:
        entry["save"] = save
    if opt:
        entry["option"] = opt["id"]
    if note:
        entry["note"] = note
    item.setdefault("feedback", []).append(entry)
    if action == "use":
        entry["prev"] = {"current": item.get("current"), "status": item.get("status")}
        item["current"] = {"option": opt["id"], "by": me(), "at": entry["at"]}
        item["status"] = "picked"
        return f"chose {opt.get('name', opt['id'])} for {item.get('title', item['id'])}"
    return None


def option_action(d):
    if "options" not in CFG:
        raise BadRequest("options not configured")
    item_id = clean_text(d.get("item"), "item", True)
    action = d.get("action")
    if action not in ACTIONS:
        raise BadRequest("unknown action")
    note = clean_text(d.get("note"), "note", action == "other")
    said = None
    with flock(P("options")):
        header, data = read_questions("options")
        item = next((x for x in data if x.get("id") == item_id), None)
        if item is None:
            raise BadRequest("unknown item id")
        before = _item_snap(item)
        if action == "undo" and d.get("save"):   # undo one whole Save of a card
            _undo_entries(item, [e for e in item.get("feedback") or [] if e.get("save") == d["save"] and e.get("action") != "undo" and not e.get("undone")])
        elif action == "undo":
            _undo_entries(item, [e for e in reversed(item.get("feedback") or []) if e.get("action") not in ("undo", "other") and not e.get("undone")
                                 and (not d.get("option") or e.get("option") == d.get("option"))][:1])
        else:
            opt = None
            if action != "other":
                oid = clean_text(d.get("option"), "option", True)
                opt = next((o for o in item.get("options") or [] if o.get("id") == oid), None)
                if opt is None:
                    raise BadRequest("unknown option id")
            said = _apply_action(item, opt, action, note)
        write_questions(header, data, "options")
        after = _item_snap(item)
    if said:
        append_activity({"what": said})
    event("option." + action, item_id, before, after)
    return {"ok": True, "item": item}


def _undo_entries(item, targets):
    """mark the given feedback entries undone, newest first, and restore the pick they replaced"""
    if not targets:
        raise BadRequest("nothing to undo")
    fb = item.setdefault("feedback", [])
    for target in sorted(targets, key=lambda e: fb.index(e), reverse=True):
        target["undone"] = True
        if target.get("action") == "use":
            prev = target.get("prev")
            if prev is None:  # clicks saved before undo existed: fall back to the earlier pick
                earlier = [e for e in fb if e is not target and e.get("action") == "use" and not e.get("undone")]
                prev = {"current": {"option": earlier[-1]["option"], "by": me()}, "status": "picked"} if earlier else {}
            if prev.get("current"):
                item["current"] = prev["current"]
            else:
                item.pop("current", None)
            item["status"] = prev.get("status") or "open"
        fb.append({"date": now_str(), "at": now_iso(), "by": me(), "action": "undo", "option": target.get("option"), "of": target.get("action")})


def option_save(d):
    """The one write of a compare card: the option in use, marks (more | drop | '' to clear) per option and a note,
    saved together. Returns the stored item; the card redraws from it."""
    if "options" not in CFG:
        raise BadRequest("options not configured")
    item_id = clean_text(d.get("item"), "item", True)
    note = clean_text(d.get("note"), "note")
    use = d.get("use")
    marks = d.get("marks") or {}
    if not isinstance(marks, dict) or not all(v in ("more", "drop", "", None) for v in marks.values()):
        raise BadRequest("marks must be more, drop or empty")
    said = []
    with flock(P("options")):
        header, data = read_questions("options")
        item = next((x for x in data if x.get("id") == item_id), None)
        if item is None:
            raise BadRequest("unknown item id")
        by_id = {o["id"]: o for o in item.get("options") or []}
        if (use is not None and use not in by_id) or any(k not in by_id for k in marks):
            raise BadRequest("unknown option id")
        before = _item_snap(item)
        save = "S%08x" % zlib.crc32((now_iso() + item_id).encode())
        changed = False
        for oid, m in marks.items():
            cur = _opt_state(item, oid)
            if (m or None) == cur:
                continue
            if cur:
                _undo_entries(item, [e for e in reversed(item.get("feedback") or []) if e.get("option") == oid and e.get("action") == cur and not e.get("undone")][:1])
            if m:
                _apply_action(item, by_id[oid], m, "", save)
            changed = True
        if use and (item.get("current") or {}).get("option") != use:
            said.append(_apply_action(item, by_id[use], "use", "", save))
            changed = True
        if note:
            _apply_action(item, None, "other", note, save)
            changed = True
        if not changed:
            raise BadRequest("nothing changed")
        write_questions(header, data, "options")
        after = _item_snap(item)
    for s in said:
        append_activity({"what": s})
    event("option.save", item_id, before, after)
    return {"ok": True, "item": item, "save": save}


def option_takeback(d):
    """Take back every click of mine on this item: the item returns to the AI default."""
    item_id = clean_text(d.get("item"), "item", True)
    with flock(P("options")):
        header, data = read_questions("options")
        item = next((x for x in data if x.get("id") == item_id), None)
        if item is None:
            raise BadRequest("unknown item id")
        before = _item_snap(item)
        mine = [e for e in item.get("feedback") or [] if is_me(e.get("by") or me()) and e.get("action") not in ("undo", "other") and not e.get("undone")]
        _undo_entries(item, mine)
        write_questions(header, data, "options")
        after = _item_snap(item)
    event("option.takeback", item_id, before, after)
    return {"ok": True, "item": item}


def read_options():
    if "options" not in CFG or not P("options").exists():
        return []
    return read_questions("options")[1]


# ---- reviews: a verdict on one result; the list of verdicts per result is kept ----
REVIEW_HEADER = ("# Reviews of finished work (verdicts on results). Written by the workbench; the coordinator reads them each cycle.\n"
                 "# Fields: id, result, ticket, verdict (accept | sendback), comment, by, at, undone. Send back also sets the ticket to To do with the comment in its note.\n\n")


def _verdict(data, rid):
    mine = [v for v in data if v.get("result") == rid and not v.get("undone")]
    return mine[-1] if mine else None


def review(d):
    if "reviews" not in CFG:
        raise BadRequest("reviews not configured")
    rid = clean_text(d.get("result"), "result", True)
    verdict = d.get("verdict")
    if verdict not in ("accept", "sendback"):
        raise BadRequest("verdict must be accept or sendback")
    comment = clean_text(d.get("comment"), "comment", verdict == "sendback")
    res = next((r for r in build_results() if r["id"] == rid), None)
    if res is None:
        raise BadRequest("unknown result id")
    if res["kind"] != "build":
        raise BadRequest("only finished work (a build) is accepted or sent back")
    tid = res.get("ticket")
    with flock(P("reviews")), flock(P("plan")):
        prev_ticket = None
        rows, fields = read_plan()
        tk = next((r for r in rows if r["id"] == tid), None) if tid else None
        if tk is not None and verdict == "sendback":
            prev_ticket = {"status": tk["status"], "note": tk["note"]}
            tk["status"] = "To do"
            tk["note"] = ("Sent back by " + USER["name"] + ": " + comment + (" | " + tk["note"] if tk.get("note") else ""))[:5000]
            write_plan(rows, fields)
        header, data = (REVIEW_HEADER, []) if not P("reviews").exists() else read_questions("reviews")
        if not data:
            header = REVIEW_HEADER
        last = _verdict(data, rid)
        entry = {"id": "V-%03d" % (len(data) + 1), "result": rid, "ticket": tid or "", "verdict": verdict, "comment": comment, "by": me(), "at": now_iso(), "date": now_str()}
        if prev_ticket:
            entry["prev_ticket"] = prev_ticket
        data.append(entry)
        write_questions(header, data, "reviews")
    event("review", rid, {"verdict": last and last["verdict"]}, {"verdict": verdict, "comment": comment})
    append_activity({"what": (f"accepted {res['title']}" if verdict == "accept" else f"sent back {res['title']}: {comment}")[:300], "ticket": tid or None})
    return {"ok": True, "verdict": entry}


def review_undo(d):
    rid = clean_text(d.get("result"), "result", True)
    with flock(P("reviews")), flock(P("plan")):
        header, data = read_questions("reviews") if "reviews" in CFG and P("reviews").exists() else ("", [])
        v = _verdict(data, rid)
        if v is None:
            raise BadRequest("no verdict to take back")
        v["undone"] = True
        v["undone_at"] = now_iso()
        v["undone_by"] = me()
        pt = v.get("prev_ticket")
        if pt and v.get("ticket"):
            rows, fields = read_plan()
            tk = next((r for r in rows if r["id"] == v["ticket"]), None)
            if tk is not None:
                tk["status"], tk["note"] = pt["status"], pt["note"]
                write_plan(rows, fields)
        write_questions(header, data, "reviews")
    event("review.undo", rid, {"verdict": v["verdict"]}, {"verdict": None})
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


# ---- instructions: Id, By, At, Target (area: ticket: agent: node:), Read (written by the agent that read it) ----
META = re.compile(r"(Status|Target|Read|Id|By|At):[ \t]*(.*?)[ \t]*")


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
            entries.append({"time": l[3:].strip(), "status": "active", "target": "", "read": "", "id": "", "by": "", "at": "", "body": []})
        else:
            e = entries[-1]
            m = META.fullmatch(l)
            if m and not any(b.strip() for b in e["body"]):
                k, v = m.group(1).lower(), m.group(2)
                e[k] = v if k != "status" or v in ("active", "done") else "active"
            else:
                e["body"].append(l)
    for i, e in enumerate(entries):
        body = "\n".join(e.pop("body")).strip()
        e["text"] = re.sub(r"(?m)^\\(\\*## )", r"\1", body)
        e["id"] = e["id"] or "I-%03d" % (i + 1)
        e["to"] = e["target"][6:] if e["target"].startswith("agent:") else ""
    return pre, entries


def write_instructions(pre, entries):
    out = pre.rstrip() + "\n\n" if pre.strip() else ""
    for e in entries:
        body = re.sub(r"(?m)^(\\*## )", r"\\\1", e["text"])
        meta = (f"Id: {e['id']}\nStatus: {e['status']}\n" + (f"By: {e['by']}\n" if e.get("by") else "") + (f"At: {e['at']}\n" if e.get("at") else "")
                + (f"Target: {e['target']}\n" if e.get("target") else "") + (f"Read: {e['read']}\n" if e.get("read") else ""))
        out += f"## {e['time']}\n{meta}\n{body}\n\n"
    atomic_write(P("instructions"), out.rstrip() + "\n")


def add_instruction(d):
    text = clean_text(d.get("text"), "text", True)
    target = clean_text(d.get("target"), "target")
    if len(target) > 120 or "\n" in target:
        raise BadRequest("target is invalid")
    with flock(P("instructions")):
        pre, entries = parse_instructions()
        e = {"id": "I-%03d" % (len(entries) + 1), "time": now_str(), "at": now_iso(), "by": me(), "status": "active", "target": target, "read": "", "text": text}
        entries.append(e)
        write_instructions(pre, entries)
    event("instruction.add", e["id"], None, {"target": target, "text": text[:200]})
    return {"ok": True, "id": e["id"]}


def set_instruction(d):
    idx, status = d.get("index"), d.get("status")
    if status not in ("active", "done"):
        raise BadRequest("status must be active or done")
    with flock(P("instructions")):
        pre, entries = parse_instructions()
        if not isinstance(idx, int) or not 0 <= idx < len(entries) or entries[idx]["time"] != d.get("time"):
            raise BadRequest("unknown instruction")
        prev = entries[idx]["status"]
        entries[idx]["status"] = status
        write_instructions(pre, entries)
    event("instruction.status", entries[idx]["id"], {"status": prev}, {"status": status})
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


SHOT_OK = {".png", ".jpg", ".jpeg", ".webp", ".svg"}
SEG = re.compile(r"[A-Za-z0-9._-]+")


def shot_file(name):
    """a screenshot path relative to shots_dir (sub folders allowed); None when it is not a plain image inside it"""
    if "shots_dir" not in CFG or not isinstance(name, str) or not name:
        return None
    parts = name.split("/")
    if len(parts) > 6 or any(not SEG.fullmatch(x) or x in (".", "..") for x in parts) or Path(name).suffix.lower() not in SHOT_OK:
        return None
    base = P("shots_dir")
    f = (base / name).resolve()
    return f if base in f.parents and f.is_file() else None


_SHOTS = {"t": 0.0, "v": []}


def top_shots():
    """names of the images directly in shots_dir (cached 20 s); used to find the shots a log entry mentions"""
    import time
    if "shots_dir" not in CFG:
        return []
    if time.time() - _SHOTS["t"] > 20:
        d = P("shots_dir")
        _SHOTS.update(t=time.time(), v=sorted(f.name for f in d.iterdir() if f.is_file() and f.suffix.lower() in SHOT_OK and SEG.fullmatch(f.name)) if d.is_dir() else [])
    return _SHOTS["v"]


def mtime(key):
    try:
        return datetime.fromtimestamp(P(key).stat().st_mtime).isoformat(timespec="seconds")
    except (OSError, KeyError):
        return ""


def read_results():
    """ticket id -> links (results.yml): extra links shown on a ticket"""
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
    [{ticket, author_minutes, author_eur, tokens_total, requests, ai_api_eur, ai_covered_eur, ai_covered_usd, agents, paid_by...}]). Generic: any file of that shape."""
    if not CFG.get("costs"):
        return None
    try:
        d = yaml.safe_load(P("costs").read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return None
    keep = ("title", "project", "author_minutes", "author_eur", "tokens_total", "requests", "ai_api_usd", "ai_api_eur", "ai_covered_usd", "ai_covered_eur", "agents", "first", "last", "paid_by", "estimate")
    return {"generated": d.get("generated"), "rate_eur_per_hour": d.get("rate_eur_per_hour"), "method": d.get("method"),
            "total": d.get("total"), "projects": d.get("projects"),
            "tasks": {t["ticket"]: {k: t.get(k) for k in keep} for t in d.get("tasks") or [] if t.get("ticket")}}


# ---- results: one deliverable an agent declares (screenshots are attachments, never results) ----
def _rid(key, used):
    n = zlib.crc32(key.encode()) % 10000
    while n in used:
        n = (n + 1) % 10000
    used.add(n)
    return "R-%04d" % n


def _find_shots(text, names):
    out = []
    for m in re.finditer(r"([A-Za-z0-9_*?./-]+\.(?:png|jpe?g|webp))", text or ""):
        pat = m.group(1).split("/")[-1]
        for n in names:
            if fnmatch.fnmatchcase(n, pat) and n not in out:
                out.append(n)
    return out[:8]


def _expand_shots(pats):
    """declared shots: a path relative to shots_dir, or a glob (a folder may be '**') that is matched when the page loads, so a result declared
    before its screenshots exist shows them as soon as they are written"""
    out = []
    for p in pats:
        if not isinstance(p, str):
            continue
        if any(c in p for c in "*?["):
            base = P("shots_dir") if "shots_dir" in CFG else None
            found = sorted(str(f.relative_to(base)) for f in base.glob(p) if f.is_file()) if base and base.is_dir() and not p.startswith(("/", "..")) else []
            out += [x for x in found if shot_file(x)]
        elif shot_file(p):
            out.append(p)
    return list(dict.fromkeys(out))[:8]


def _clean_title(text):
    """a log line names its screenshots; the title keeps the words, not the file names"""
    t = re.sub(r"\(?\s*(?:shots?:?\s+)?(?:[A-Za-z0-9_*?./-]+\.(?:png|jpe?g|webp)[\s,]*)+\)?", " ", text or "")
    t = re.sub(r"\s+", " ", t).strip()
    t = re.sub(r"[\s:;,(-]+$", "", t)
    return t or (text or "")


def build_results():
    """results derived from the data the agents already write, in a stable order so ids never move:
    - declared: deliverables.yml [{id?, ticket, stream, title, kind, shots, links, by, at}]
    - builds: activity rows (done or review) by an agent that carry a link, name a screenshot, or ask for review
    - comparisons: an option item with at least two options (its card is in Decisions)
    - research: the allowlisted documents (kind research)"""
    names, acts, rows, used = top_shots(), read_activity(), [], set()
    verdicts = [v for v in read_reviews() if not v.get("undone")]
    links = read_results()
    declared = []
    dp = opt_path("deliverables", "deliverables.yml")
    if dp.exists():
        declared = yaml.load(dp.read_text(encoding="utf-8"), Loader=Loader) or []
    for r in declared:
        rows.append({"ticket": r.get("ticket") or "", "stream": r.get("stream") or r.get("by") or "", "title": r.get("title") or r.get("id", ""),
                     "kind": r.get("kind") if r.get("kind") in ("build", "research", "comparison") else "build",
                     "shots": _expand_shots(r.get("shots") or []), "links": r.get("links") or [], "by": r.get("by") or r.get("stream") or "",
                     "at": str(r.get("at") or ""), "source": "declared", "key": "d:" + str(r.get("id") or r.get("title")), "id": r.get("id")})
    for a in acts:
        who = a.get("who") or ""
        if is_me(who) or a.get("status") not in ("done", "review") or a.get("cleared"):
            continue
        shots = _find_shots((a.get("what") or "") + " " + (a.get("link") or ""), names)
        if not (a.get("link") or shots or a.get("status") == "review"):
            continue
        link = a.get("link")
        isdoc = bool(link) and (link.startswith("doc:") or link.endswith(".md")) and not shots
        t = a.get("ticket") or ""
        lk = ([{"label": "Open", "url": link}] if link else []) + [x for x in (links.get(t) or []) if x.get("url") != link][:4]
        rows.append({"ticket": t, "stream": who, "title": _clean_title(a.get("what")), "kind": "research" if isdoc else "build", "shots": shots, "links": lk,
                     "by": who, "at": a.get("time") or "", "source": "activity", "key": "a:%s|%s" % (who, a.get("time"))})
    for it in read_options():
        if len(it.get("options") or []) >= 2:
            sh = [o.get("shot") or o.get("screenshot") for o in it["options"]]
            rows.append({"ticket": "", "item": it.get("id"), "stream": "", "title": it.get("title") or it.get("id"), "kind": "comparison",
                         "shots": [x for x in sh if x and shot_file(x)][:4], "links": [], "by": (it.get("current") or {}).get("by") or "",
                         "at": str((it.get("current") or {}).get("at") or (it.get("feedback") or [{}])[-1].get("date") or ""), "source": "options", "key": "o:" + str(it.get("id"))})
    for dct in list_docs():
        rows.append({"ticket": "", "stream": "", "title": dct["title"], "kind": "research", "shots": [], "links": [{"label": "Read", "url": "doc:" + dct["path"]}],
                     "by": "", "at": dct["modified"], "source": "docs", "key": "p:" + dct["path"]})
    rows.sort(key=lambda r: (r["at"], r["key"]))
    for r in rows:
        if r.get("id"):
            used.add(int(re.sub(r"\D", "", r["id"]) or -1)) if re.fullmatch(r"R-\d{4}", r["id"]) else None
    for r in rows:
        r["id"] = r.get("id") or _rid(r["key"], used)
        vs = [v for v in verdicts if v.get("result") == r["id"]]
        r["verdicts"] = [{k: v.get(k) for k in ("id", "verdict", "comment", "by", "at")} for v in vs]
        r["verdict"] = r["verdicts"][-1] if vs else None
        r.pop("key", None)
    rows.sort(key=lambda r: r["at"], reverse=True)
    return rows


def git_log():
    try:
        n = str(int(CFG.get("git_log_count", 15)))
        out = subprocess.run(["git", "log", "--oneline", "-" + n], cwd=ROOT, capture_output=True,
                             text=True, timeout=10)
        return out.stdout.splitlines()
    except Exception:  # noqa: BLE001
        return []


def _has_token(text, tid):
    return bool(re.search(r"(^|[^A-Za-z0-9_-])" + re.escape(tid) + r"([^A-Za-z0-9_-]|$)", text or "", re.I))


def commit_info(plan, acts, results):
    """each recent commit with the tickets it belongs to. A commit names a ticket when its message does (subject or body, by id), or when
    a ticket's note, activity or result links name the commit's hash. A commit that names none shows 'no ticket named', never a guess."""
    try:
        n = str(int(CFG.get("git_log_count", 15)))
        out = subprocess.run(["git", "log", "-" + n, "--format=%h%x1f%ad%x1f%s%x1f%b%x1e", "--date=short"], cwd=ROOT, capture_output=True, text=True, timeout=10).stdout
    except Exception:  # noqa: BLE001
        return []
    ids = [r["id"] for r in plan]
    rows = []
    for rec in out.split("\x1e"):
        if not rec.strip():
            continue
        h, date, subj, body = (rec.strip("\n").split("\x1f") + ["", "", "", ""])[:4]
        text = subj + "\n" + body
        tk = [t for t in ids if _has_token(text, t)]
        for r in plan:
            if r["id"] not in tk and h and h in (r.get("note") or ""):
                tk.append(r["id"])
        for a in acts:
            t = a.get("ticket")
            if t and t in ids and t not in tk and h and h in ((a.get("what") or "") + " " + (a.get("link") or "")):
                tk.append(t)
        rows.append({"hash": h, "date": date, "subject": subj, "body": body.strip()[:300], "tickets": tk})
    return rows


def _ts(s):
    """epoch seconds of an ISO time or of 'YYYY-MM-DD HH:MM' (local time), or None"""
    try:
        return datetime.fromisoformat(str(s).strip().replace("Z", "+00:00")).timestamp()
    except (ValueError, TypeError):
        return None


def instruction_work(ins, acts, results, commits):
    """for each instruction, the work it caused: reports, results and commits that name its id (I-nnn), or that come after it from the
    agent or ticket it was aimed at. An instruction aimed at everyone or at an area links only what names its id."""
    for e in ins:
        t0 = _ts(e.get("at")) or _ts(e.get("time")) or 0
        tgt = e.get("target") or ""
        tick = tgt[7:] if tgt.startswith("ticket:") else ""
        agent = tgt[6:] if tgt.startswith("agent:") else ""

        def caused(who, ticket, when, text):
            if _has_token(text, e["id"]):
                return True
            ts = _ts(when)
            if ts is None or ts < t0 or is_me(who or ""):
                return False
            return bool((tick and ticket == tick) or (agent and who == agent))
        acts_ = [a for a in acts if a.get("status") != "closed" and caused(a.get("who"), a.get("ticket"), a.get("time"), a.get("what"))]
        res_ = [r for r in results if caused(r.get("by") or r.get("stream"), r.get("ticket"), r.get("at"), r.get("title"))]
        com_ = [c for c in commits if _has_token(c["subject"] + " " + c["body"], e["id"]) or (tick and tick in c["tickets"] and (_ts(c["date"]) or 0) >= t0 - 86399)]
        e["work"] = {"activity": [{k: a.get(k) for k in ("time", "who", "status", "ticket", "what", "link")} for a in acts_[:5]], "n_activity": len(acts_),
                     "results": [{"id": r["id"], "title": r["title"], "verdict": (r.get("verdict") or {}).get("verdict")} for r in res_[:5]], "n_results": len(res_),
                     "commits": [{"hash": c["hash"], "subject": c["subject"]} for c in com_[:5]], "n_commits": len(com_)}
    return ins


def read_stories():
    p = opt_path("stories", "stories.yml")
    return (yaml.load(p.read_text(encoding="utf-8"), Loader=Loader) or []) if p.exists() else []


def plugins():
    return {"messages": say_path() is not None, "new_project": bool(CFG.get("new_project"))}


def status():
    _, qs = read_questions()
    _, ins = parse_instructions()
    plan, _ = read_plan()
    acts, results = read_activity(), build_results()
    cinfo = commit_info(plan, acts, results)
    ins = instruction_work(ins, acts, results, cinfo)
    return {
        "now": now_iso(),
        "config": {"title": CFG.get("title", "Workbench"), "site_link": CFG.get("site_link"),
                   "site_label": CFG.get("site_label", "Live site"),
                   "new_project": bool(CFG.get("new_project")),
                   "new_project_statuses": (CFG.get("new_project") or {}).get("statuses", ["idea", "proposal", "active"])},
        "me": USER, "people": PEOPLE, "plugins": plugins(),
        "seen": read_seen().get(me(), {}),
        "statuses": STATUSES,
        "questions": qs,
        "options": read_options(),
        "results": results,
        "ticket_links": read_results(),
        "reviews": read_reviews(),
        "stories": read_stories(),
        "events": read_events(400),
        "mtimes": {"plan": mtime("plan"), "options": mtime("options") if "options" in CFG else ""},
        "docs": list_docs(),
        "instructions": ins,
        "plan": plan,
        "architecture": read_yaml("architecture"),
        "activity": acts,
        "commits": git_log(),
        "commit_info": cinfo,
        "costs": read_costs(),
        "messages": read_messages_view(),
        "reply_due": reply_due(),
        "project_deliverables": deliverables_summary(),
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
    append_activity({"what": f"opened project {slug}"})
    event("project.new", slug, None, {"title": title, "status": status})
    return {"ok": True, "slug": slug, "note": cfg.get("note", "")}


# ---- reader messages (T4): the private queue is written by say/server.py outside Git; Approve copies one message to site/messages/ ----
def say_path():
    """the private message queue; None (feature off) unless config has say_pending (resolved against the repo root)"""
    return (ROOT / CFG["say_pending"]).resolve() if CFG.get("say_pending") and CFG.get("messages_dir") else None


def msg_dir():
    return (ROOT / CFG["messages_dir"]).resolve()


def problems_dir():
    return (ROOT / CFG.get("problems_dir", "site/problems")).resolve()


def projects_dir():
    return (ROOT / CFG.get("projects_dir", "site/projects")).resolve()


def need_messages():
    if say_path() is None:
        raise BadRequest("messages not configured")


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
    if say_path() is None:
        return []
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
        hit = [m for m in rows if m.get("id") == mid and not m.get("private")]
        if not hit:
            raise BadRequest("that message is no longer in the queue")
        atomic_write(say_path(), "".join(json.dumps(m, ensure_ascii=False) + "\n" for m in rows if m.get("id") != mid))
        os.chmod(say_path(), 0o600)
        return hit[0]


def _msg_brief(m):
    return {"id": m.get("id"), "kind": m.get("kind"), "part": m.get("part"), "text": (m.get("text") or "")[:200]}


# ---- replies on records from invited guests (docs/PLAN-2026-12-11-CHIP-IN.md item 5; message project "reply") ----
REPLY_OUTCOMES = ("Adopt", "Partly adopt", "Set aside", "Reject")
REPLY_HEAD = "# Approved replies of invited guests on a record (dashboard, Messages). One row per reply; the guest is shown by pseudonym only. Changes are new commits.\n"


def _record_titles():
    """'<scope>/<id>' -> plain title, from the idea map"""
    g = yaml.safe_load((ROOT / "site/map/graph.yml").read_text(encoding="utf-8")) or {}
    return {"%s/%s" % (r["scope"], r["id"]): r["title"] for r in (g.get("records") or []) + (g.get("explorations") or [])}


def read_messages_view():
    """the queue as the Messages view shows it: a reply carries its record's title (the invite id stays private to the server)"""
    ms = [m for m in read_messages() if not m.get("private")]
    if any(m.get("project") == "reply" for m in ms):
        titles = _record_titles()
        for m in ms:
            if m.get("project") == "reply":
                m["record_title"] = titles.get(m.get("part"), "")
    return ms


def _record_file(rec):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,59}/[A-Za-z0-9][A-Za-z0-9._-]{0,59}", rec or ""):
        raise BadRequest("bad record")
    if rec not in _record_titles():
        raise BadRequest("unknown record")
    return msg_dir() / "records" / (rec.replace("/", "-").lower() + ".yml")


def _undo_path():
    return Path(str(say_path()) + ".undo.jsonl")


def reply_due():
    """approved replies still waiting for the author's answer (not 'I agree')"""
    if say_path() is None or not (msg_dir() / "records").is_dir():
        return []
    titles, out = _record_titles(), []
    for f in sorted((msg_dir() / "records").glob("*.yml")):
        for r in yaml.safe_load(f.read_text(encoding="utf-8")) or []:
            if r.get("kind") in ("wrong", "missing") and not r.get("answer"):
                out.append({"id": r.get("id"), "record": r.get("record"), "record_title": titles.get(r.get("record"), ""), "kind": r.get("kind"),
                            "text": r.get("text", ""), "proposed": r.get("proposed", ""), "pseudonym": r.get("pseudonym", "")})
    return out


def _answer_of(d):
    outcome = str(d.get("outcome") or "")
    if not outcome:
        return None
    if outcome not in REPLY_OUTCOMES:
        raise BadRequest("the answer is one of: " + ", ".join(REPLY_OUTCOMES))
    return {"outcome": outcome, "reason": clean_text(d.get("reason"), "reason", True), "date": datetime.now().strftime("%Y-%m-%d")}


def _approve_reply(m, d):
    ans = _answer_of(d)
    f = _record_file(m.get("part"))
    row = {"id": m["id"], "record": m["part"], "version": m.get("version", ""), "kind": m["kind"], "text": m.get("text", "")}
    if m.get("proposed"):
        row["proposed"] = m["proposed"]
    row["pseudonym"] = m.get("pseudonym", "")
    row["date"] = datetime.now().strftime("%Y-%m-%d")
    if ans:
        row["answer"] = ans
    f.parent.mkdir(parents=True, exist_ok=True)
    with flock(f):
        _append_rows(f, [row], REPLY_HEAD)
    with _SayLock():                                         # keep the message privately so Undo can put it back
        fd = os.open(str(_undo_path()), os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
        with os.fdopen(fd, "a", encoding="utf-8") as u:
            u.write(json.dumps(m, ensure_ascii=False) + "\n")
    _take_message(m["id"])
    event("message.approve-reply", m["id"], {"record": m["part"], "kind": m["kind"]}, {"file": f.name, "answered": bool(ans)})
    return {"ok": True, "reply": m["id"]}


def message_undo_reply(d):
    """take an approved reply back out of Git's working copy and into the queue"""
    need_messages()
    rid = str(d.get("id", ""))
    with _SayLock():
        saved = [json.loads(l) for l in _undo_path().read_text(encoding="utf-8").splitlines() if l.strip()] if _undo_path().exists() else []
    hit = [m for m in saved if m.get("id") == rid]
    if not hit:
        raise BadRequest("that reply can no longer be taken back")
    f = _record_file(hit[0].get("part"))
    with flock(f):
        rows = [r for r in (yaml.safe_load(f.read_text(encoding="utf-8")) or []) if r.get("id") != rid]
        if rows:
            atomic_write(f, REPLY_HEAD + yaml.dump(rows, Dumper=Dumper, allow_unicode=True, sort_keys=False, width=110))
        else:
            f.unlink()
    with _SayLock():
        fd = os.open(str(say_path()), os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
        with os.fdopen(fd, "a", encoding="utf-8") as q:
            q.write(json.dumps(hit[0], ensure_ascii=False) + "\n")
        atomic_write(_undo_path(), "".join(json.dumps(m, ensure_ascii=False) + "\n" for m in saved if m.get("id") != rid))
    event("message.undo-reply", rid, None, None)
    return {"ok": True}


def message_answer_reply(d):
    """the author's answer to an approved reply: one of the four outcome words and a reason, saved on its row"""
    need_messages()
    f, rid = _record_file(str(d.get("record", ""))), str(d.get("id", ""))
    ans = _answer_of({"outcome": d.get("outcome") or "x", "reason": d.get("reason")})
    with flock(f):
        rows = yaml.safe_load(f.read_text(encoding="utf-8")) or []
        hit = [r for r in rows if r.get("id") == rid]
        if not hit:
            raise BadRequest("no such reply")
        hit[0]["answer"] = ans
        atomic_write(f, REPLY_HEAD + yaml.dump(rows, Dumper=Dumper, allow_unicode=True, sort_keys=False, width=110))
    event("message.answer-reply", rid, None, {"outcome": ans["outcome"]})
    return {"ok": True}


def message_discard(d):
    need_messages()
    m = _take_message(str(d.get("id", "")))
    if m.get("project") == "reply" and d.get("reason"):      # the reason stays private, next to the queue (never in Git)
        with _SayLock():
            fd = os.open(str(say_path()) + ".discarded.jsonl", os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
            with os.fdopen(fd, "a", encoding="utf-8") as u:
                u.write(json.dumps({"discarded": datetime.now().strftime("%Y-%m-%d"), "reason": clean_text(d.get("reason"), "reason"), "message": m}, ensure_ascii=False) + "\n")
    event("message.discard", m.get("id"), _msg_brief(m), None)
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
    return msg_dir() / "problems" / (name + (".sim.yml" if m.get("simulated") else ".yml"))


PROBLEM_HEAD = "# Approved messages from readers about a problem (dashboard, Messages). Counts and views show on the problem page at the next build.\n"


def _approve_problem_message(m, text=None):
    if m.get("kind") == "newproblem":
        f = _problem_file("_raised", m)
    else:
        pid = m.get("part", "")
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,59}", pid) or not (problems_dir() / (pid + ".yml")).is_file():
            raise BadRequest("unknown problem")
        f = _problem_file(pid, m)
    with flock(f):
        _append_rows(f, [_problem_row(m, text)], PROBLEM_HEAD)
    _take_message(m["id"])
    event("message.approve", m["id"], _msg_brief(m), {"file": f.name})
    return {"ok": True}


def message_approve_metoo(d):
    """approve every waiting me-too of one problem at once"""
    need_messages()
    pid = str(d.get("part", ""))
    with _SayLock():
        hit = [m for m in read_messages() if m.get("project") == "problems" and m.get("kind") == "metoo" and m.get("part") == pid]
    if not hit:
        raise BadRequest("no me-too is waiting")
    if not (problems_dir() / (pid + ".yml")).is_file():
        raise BadRequest("unknown problem")
    for sim in (False, True):
        grp = [m for m in hit if bool(m.get("simulated")) == sim]
        if grp:
            pf = _problem_file(pid, {"simulated": sim})
            with flock(pf):
                _append_rows(pf, [_problem_row(m) for m in grp], PROBLEM_HEAD)
    ids = {m["id"] for m in hit}
    with _SayLock():
        rows = read_messages()
        atomic_write(say_path(), "".join(json.dumps(m, ensure_ascii=False) + "\n" for m in rows if m.get("id") not in ids))
        os.chmod(say_path(), 0o600)
    event("message.approve-metoo", pid, {"waiting": len(hit)}, None)
    return {"ok": True, "n": len(hit)}


def message_approve(d):
    need_messages()
    mid = str(d.get("id", ""))
    text = clean_text(d.get("text", None), "text") if d.get("text") else None
    with _SayLock():
        hit = [m for m in read_messages() if m.get("id") == mid and not m.get("private")]
    if not hit:
        raise BadRequest("that message is no longer in the queue")
    m = hit[0]
    if m.get("project") == "reply":
        return _approve_reply(m, d)
    if m.get("project") == "problems":
        return _approve_problem_message(m, text)
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,59}", m.get("project", "")) or not (projects_dir() / m["project"]).is_dir():
        raise BadRequest("unknown project")
    f = msg_dir() / (m["project"] + ".yml")
    row = {"date": datetime.now().strftime("%Y-%m-%d"), "part": m["part"], "kind": m["kind"], "text": text or m["text"]}
    if m.get("name"):
        row["name"] = m["name"]
    with flock(f):
        rows = (yaml.safe_load(f.read_text(encoding="utf-8")) or []) if f.exists() else []
        rows.append(row)
        atomic_write(f, "# Approved messages from readers (dashboard, Messages). Shown under their part of the case at the next build.\n"
                     + yaml.dump(rows, Dumper=Dumper, allow_unicode=True, sort_keys=False, width=110))
    _take_message(mid)
    event("message.approve", mid, _msg_brief(m), {"file": f.name})
    return {"ok": True}


# ---- project deliverables (site/projects/<slug>/deliverables.yml): approve or request changes, from the project page on the preview ----
def _deliv():
    cfg = CFG.get("project_deliverables")
    if not cfg:
        raise BadRequest("project deliverables are not configured")
    sys.path[:0] = [str(ROOT / "tools"), str(HERE.parent / "tools")]
    import deliverables as D
    D.ROOT, D.PROJECTS = str(ROOT), str(ROOT / "site" / "projects")
    os.environ["OSOS_DELIV_CONFIG"] = str(CFG_PATH)
    os.environ["OSOS_DELIV_EVENTS"] = str(events_path())
    return D, cfg


def deliverable_verifier(loopback=True):
    """The role check: who may approve. Today the configured user of this single-user workbench, from this machine only.
    Real accounts plug in here: return the account id that holds the verifier role, or None."""
    cfg = CFG.get("project_deliverables") or {}
    allowed = cfg.get("verifiers") or [USER["id"]]
    return USER["id"] if loopback and USER["id"] in allowed else None


def _project_arg(v):
    s = clean_text(v, "project", True)
    if not SEG.fullmatch(s) or s.startswith("."):
        raise BadRequest("bad project")
    return s


def _can_undo(it, who):
    h = it["history"][-1] if it["history"] else None
    return bool(h and h.get("prev") and not h.get("undone") and h.get("to") == it["status"] and it["status"] in ("approved", "sent_back") and h.get("by") == who)


def project_deliverables(slug, loopback=True):
    D, _ = _deliv()
    who = deliverable_verifier(loopback)
    items = D.load(_project_arg(slug))
    return {"can_verify": bool(who), "user": {"id": USER["id"], "name": USER["name"]} if who else None,
            "items": [{"id": i["id"], "title": i["title"], "status": i["status"], "can_undo": bool(who) and _can_undo(i, who),
                       "open": ((i["test"] or {}).get("open") if who else None)} for i in items]}


def deliverables_summary():
    if not CFG.get("project_deliverables"):
        return None
    D, _ = _deliv()
    s = D.summary()
    titled = {f"{sl}/{i['id']}": (i["title"], (i["test"] or {}).get("minutes")) for sl in D.slugs() for i in D.load(sl)}
    return {"ready": s["ready"], "sent_back": s["sent_back"],
            "ready_titled": [{"ref": r, "title": titled.get(r, ("", None))[0], "minutes": titled.get(r, ("", None))[1]} for r in s["ready"]]}


def deliverable(d):
    D, _ = _deliv()
    who = deliverable_verifier()
    if not who:
        raise BadRequest("only the verifier can do this")
    slug, iid = _project_arg(d.get("project")), clean_text(d.get("id"), "id", True)
    verdict = d.get("verdict")
    if verdict not in ("approve", "sendback"):
        raise BadRequest("verdict must be approve or sendback")
    note = clean_text(d.get("note"), "note", verdict == "sendback")
    target = f"{slug}/{iid}"
    with flock(D.path(slug)), flock(P("plan")):
        try:
            items, it = D.find(slug, iid)
        except D.Fail as e:
            raise BadRequest(str(e))
        if it["status"] != "ready":
            raise BadRequest("only a deliverable that is ready to test can be approved or sent back")
        prev = {"status": it["status"], "approved": it["approved"], "tickets": list(it["tickets"]), "plan": [], "created": None}
        at = now_iso()
        if verdict == "approve":
            ev = event("deliverable.approve", target, {"status": "ready"}, {"status": "approved"}, by=who)
            at = ev["at"]
            it["status"], it["approved"] = "approved", {"by": who, "at": at}
        else:
            rows, fields = read_plan()
            linked = [r for r in rows if r["id"] in it["tickets"]]
            for r in linked:
                prev["plan"].append({"id": r["id"], "status": r["status"], "note": r["note"]})
                r["status"] = "To do"
                r["note"] = ("Sent back by " + USER["name"] + ": " + note + (" | " + r["note"] if r.get("note") else ""))[:5000]
            if not linked:
                nums = [int(m.group(1)) for r in rows if (m := re.fullmatch(r"t(\d+)", r["id"]))]
                tid = f"t{max(nums, default=0) + 1}"
                rows.append({"id": tid, "phase": "Rework", "step": f"Rework {target}: {it['title']}"[:300], "status": "To do",
                             "note": ("Sent back by " + USER["name"] + ": " + note)[:5000]})
                it["tickets"].append(tid)
                prev["created"] = tid
            write_plan(rows, fields)
            ev = event("deliverable.sendback", target, {"status": "ready"}, {"status": "sent_back", "note": note}, by=who)
            at = ev["at"]
            it["status"] = "sent_back"
        it["history"].append({"at": at, "by": who, "from": "ready", "to": it["status"], "note": note, "prev": prev})
        D.save(slug, items)
    D.render(slug)
    append_activity({"what": (f"approved {target}" if verdict == "approve" else f"sent back {target}: {note}")[:300]})
    return {"ok": True, "status": it["status"]}


def deliverable_undo(d):
    D, _ = _deliv()
    who = deliverable_verifier()
    if not who:
        raise BadRequest("only the verifier can do this")
    slug, iid = _project_arg(d.get("project")), clean_text(d.get("id"), "id", True)
    target = f"{slug}/{iid}"
    with flock(D.path(slug)), flock(P("plan")):
        try:
            items, it = D.find(slug, iid)
        except D.Fail as e:
            raise BadRequest(str(e))
        if not _can_undo(it, who):
            raise BadRequest("nothing to take back")
        h = it["history"][-1]
        pv = h["prev"]
        rows, fields = read_plan()
        for p in pv["plan"]:
            for r in rows:
                if r["id"] == p["id"]:
                    r["status"], r["note"] = p["status"], p["note"]
        if pv.get("created"):
            rows = [r for r in rows if r["id"] != pv["created"]]
        write_plan(rows, fields)
        event("deliverable.undo", target, {"status": it["status"]}, {"status": pv["status"]}, by=who)
        h["undone"] = True
        it["status"], it["approved"], it["tickets"] = pv["status"], pv["approved"], pv["tickets"]
        it["history"].append({"at": now_iso(), "by": who, "from": h["to"], "to": pv["status"], "note": "undo", "prev": None})
        D.save(slug, items)
    D.render(slug)
    return {"ok": True, "status": it["status"]}



ROUTES = {
    "/api/deliverable": deliverable,
    "/api/deliverable/undo": deliverable_undo,
    "/api/message/approve": message_approve,
    "/api/message/approve-metoo": message_approve_metoo,
    "/api/message/discard": message_discard,
    "/api/message/undo-reply": message_undo_reply,
    "/api/message/answer-reply": message_answer_reply,
    "/api/project/new": new_project,
    "/api/option": option_action,
    "/api/review": review,
    "/api/answer": answer_question,
    "/api/answer/undo": undo_answer,
    "/api/option/save": option_save,
    "/api/option/takeback": option_takeback,
    "/api/review/undo": review_undo,
    "/api/activity/clear": clear_activity,
    "/api/seen": lambda d: mark_seen(d),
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
            self._cors()
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass  # the browser went away; nothing to do

    def _cors(self):
        """the project pages on the local preview (default http://127.0.0.1:8094) may call the deliverable endpoints; no other site"""
        o = self.headers.get("Origin")
        allowed = (CFG.get("project_deliverables") or {}).get("origins") or []
        if o and o in allowed:
            self.send_header("Access-Control-Allow-Origin", o)
            self.send_header("Vary", "Origin")

    def do_OPTIONS(self):
        o = self.headers.get("Origin")
        if not o or o not in ((CFG.get("project_deliverables") or {}).get("origins") or []):
            return self.send_error(403)
        self.send_response(204)
        self._cors()
        self.send_header("Access-Control-Allow-Methods", "GET, POST")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", "0")
        self.end_headers()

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
        if path == "/api/project_deliverables":
            try:
                host = (self.headers.get("Host") or "").split(":")[0]
                self._json(200, project_deliverables(urllib.parse.parse_qs(u.query).get("project", [""])[0], host in ("127.0.0.1", "localhost")))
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
            f = shot_file(urllib.parse.unquote(path[len("/shots/"):]))
            types = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".svg": "image/svg+xml"}
            if f is None:
                return self.send_error(404)
            self._send(200, f.read_bytes(), types[f.suffix.lower()])
        elif path == "/watch":   # a page that plays the Farsi videos (deliverable F4): linked from the project page, never file://
            vids = sorted((ROOT / "video" / "out").glob("osos-*-fa.mp4"))
            body = ("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Watch the Farsi videos</title>"
                    "<style>body{font:16px system-ui;margin:0;padding:16px;max-width:720px;margin:auto}video{width:100%;background:#000;border-radius:8px}h1{font-size:1.25rem}h2{font-size:1rem;margin:20px 0 6px}"
                    "p{color:#555}</style><h1>Farsi videos, made by AI, not yet checked by a person</h1><p>Captions are burned in, right to left.</p>"
                    + "".join(f"<h2>{html.escape(v.stem.replace('-fa', '').replace('-', ' '))}</h2><video controls preload=metadata src='/video/{v.name}'></video>" for v in vids)).encode()
            self._send(200, body, "text/html; charset=utf-8")
        elif path.startswith("/video/"):   # the Farsi videos (video/out/osos-*-fa.mp4) with Range so a player can seek
            name = urllib.parse.unquote(path[len("/video/"):])
            f = (ROOT / "video" / "out" / name).resolve()
            if not re.fullmatch(r"osos-[a-z0-9-]+-fa\.mp4", name) or not f.is_file():
                return self.send_error(404)
            size, code, hdr = f.stat().st_size, 200, {}
            m = re.match(r"bytes=(\d*)-(\d*)$", self.headers.get("Range") or "")
            a0, b0 = 0, size - 1
            if m and (m[1] or m[2]):
                a0, b0 = (int(m[1]), min(int(m[2] or size - 1), size - 1)) if m[1] else (max(0, size - int(m[2])), size - 1)
                if a0 > b0 or a0 >= size:
                    return self.send_error(416)
                code, hdr = 206, {"Content-Range": f"bytes {a0}-{b0}/{size}"}
            try:
                with open(f, "rb") as fh:
                    fh.seek(a0); data = fh.read(b0 - a0 + 1)
                self.send_response(code)
                for k, v in {"Content-Type": "video/mp4", "Cache-Control": "no-cache", "Content-Length": str(len(data)), "Accept-Ranges": "bytes", **hdr}.items():
                    self.send_header(k, v)
                self.end_headers()
                self.wfile.write(data)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass
        elif path.startswith("/audio/"):   # listening clips and their font (dashboard/audio/**), with Range so a player can seek
            rel = urllib.parse.unquote(path[len("/audio/"):])
            parts = rel.split("/")
            f = (HERE / "audio" / rel).resolve()
            types = {".mp3": "audio/mpeg", ".woff2": "font/woff2"}
            if len(parts) > 3 or any(not SEG.fullmatch(x) or x in (".", "..") for x in parts) or f.suffix not in types or (HERE / "audio") not in f.parents or not f.is_file():
                return self.send_error(404)
            data, code, hdr = f.read_bytes(), 200, {}
            m = re.match(r"bytes=(\d*)-(\d*)$", self.headers.get("Range") or "")
            if m and (m[1] or m[2]):
                n = len(data)
                a0, b0 = (int(m[1]), min(int(m[2] or n - 1), n - 1)) if m[1] else (max(0, n - int(m[2])), n - 1)
                if a0 > b0 or a0 >= n:
                    return self.send_error(416)
                data, code, hdr = data[a0:b0 + 1], 206, {"Content-Range": f"bytes {a0}-{b0}/{n}"}
            hdr["Accept-Ranges"] = "bytes"
            try:
                self.send_response(code)
                for k, v in {"Content-Type": types[f.suffix], "Cache-Control": "no-cache", "Content-Length": str(len(data)), **hdr}.items():
                    self.send_header(k, v)
                self.end_headers()
                self.wfile.write(data)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass
        elif path == "/sw.js":
            self.send_response(200)
            body = (HERE / "sw.js").read_bytes()
            for k, v in (("Content-Type", "text/javascript"), ("Cache-Control", "no-store"), ("Service-Worker-Allowed", "/"), ("Content-Length", str(len(body)))):
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)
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


REQUIRED = ("plan", "questions", "instructions", "activity", "architecture")
OPTIONAL = ("options", "results", "reviews", "stories", "deliverables")


def check_data():
    """Start with a clear error when a data file is missing or malformed: file:line: what is wrong."""
    errs = []
    for key in REQUIRED + OPTIONAL:
        if key not in CFG and key not in ("stories", "deliverables") :
            if key in REQUIRED:
                errs.append(f"{CFG_PATH}: config key '{key}' is missing")
            continue
        if key in ("stories", "deliverables") and key not in CFG:
            continue
        p = P(key)
        if not p.exists():
            if key in REQUIRED + ("options", "results"):
                errs.append(f"{p}: file not found (config key '{key}')")
            continue
        try:
            text = p.read_text(encoding="utf-8")
            if key == "plan":
                list(csv.DictReader(io.StringIO(text)))
            elif key == "activity":
                if text.strip() and not isinstance(json.loads(text), list):
                    errs.append(f"{p}:1: expected a JSON list")
            elif key != "instructions":
                yaml.load(text, Loader=Loader)
        except yaml.YAMLError as e:
            m = getattr(e, "problem_mark", None)
            errs.append(f"{p}:{m.line + 1 if m else 1}: {getattr(e, 'problem', None) or e}")
        except json.JSONDecodeError as e:
            errs.append(f"{p}:{e.lineno}: {e.msg}")
        except (OSError, csv.Error, UnicodeDecodeError) as e:
            errs.append(f"{p}:1: {e}")
    if errs:
        sys.exit("The workbench cannot start:\n  " + "\n  ".join(errs))


if __name__ == "__main__":
    check_data()
    port = int(CFG.get("port", 8090))
    print(f"{CFG.get('title', 'Dev dashboard')} on http://127.0.0.1:{port}")
    Server(("127.0.0.1", port), Handler).serve_forever()
