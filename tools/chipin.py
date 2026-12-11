#!/usr/bin/env python3
"""Personal invites for the "chip in" replies (docs/PLAN-2026-12-11-CHIP-IN.md section 1, 4b of docs/DESIGN.md).

  tools/chipin.py create --field TOPIC_ID --question "Where would this fail?" [--record SCOPE/ID] [--note "who, for me only"]
  tools/chipin.py list
  tools/chipin.py revoke INVITE_ID

An invite carries a random pseudonym, one field (a topic id from site/map/graph.yml) and one question from the author, optionally
pointing at one record. The token is shown once, in the link only; the file keeps its hash. No real name is stored: --note is
for the author's own memory and stays in the private file, which lives outside Git with the message queue (default: the preview's
scratch folder; set OSOS_CHIPIN_INVITES or --file for the live queue's folder). say/server.py reads the same file.
The link opens <base>/en/field/<field>/?i=<token>; <base> is --base or OSOS_CHIPIN_BASE.
"""
import argparse, fcntl, hashlib, json, os, secrets, sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "editor"))
import pseudonym  # noqa: E402  (only its word lists)

DEFAULT = os.path.join(ROOT, "site", "_build", "say-scratch", "invites.json")


def path(a):
    return a.file or os.environ.get("OSOS_CHIPIN_INVITES") or DEFAULT


def load(p):
    try:
        return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError):
        return []


def save(p, rows):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=1, ensure_ascii=False)
    os.replace(tmp, p)


def topics():
    import yaml
    return {t["id"]: t for t in yaml.safe_load(open(os.path.join(ROOT, "site/map/graph.yml"), encoding="utf-8")).get("topics") or []}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("create"); c.add_argument("--field", required=True); c.add_argument("--question", required=True)
    c.add_argument("--record"); c.add_argument("--note", default=""); c.add_argument("--base", default=os.environ.get("OSOS_CHIPIN_BASE", ""))
    sub.add_parser("list")
    r = sub.add_parser("revoke"); r.add_argument("id")
    a = ap.parse_args()
    p = path(a)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".lock", "a") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        rows = load(p)
        if a.cmd == "create":
            if a.field not in topics():
                sys.exit("no such field (topic id): " + a.field)
            if len(a.question) > 200:
                sys.exit("keep the question under 200 characters")
            used = {x["pseudonym"] for x in rows}
            while True:
                ps = "%s %s" % (secrets.choice(pseudonym.ADJ), secrets.choice(pseudonym.ANIMAL))
                if ps not in used:
                    break
            tok = secrets.token_urlsafe(24)
            q = {"text": a.question}
            if a.record:
                q["record"] = a.record
            rows.append({"id": "i-" + secrets.token_hex(4), "hash": hashlib.sha256(tok.encode()).hexdigest(), "pseudonym": ps, "field": a.field,
                         "question": q, "note": a.note, "created": datetime.now().strftime("%Y-%m-%d %H:%M"), "first_opened": None, "last_seen": None, "revoked": False})
            save(p, rows)
            print("invite %s, shown as %s" % (rows[-1]["id"], ps))
            print("%s/en/field/%s/?i=%s" % (a.base.rstrip("/") or "<base>", a.field, tok))
            print("(the token is not stored; this link cannot be shown again)", file=sys.stderr)
        elif a.cmd == "list":
            for x in rows:
                print("%s  %-14s %-24s %-8s opened %s  %s" % (x["id"], x["pseudonym"], x["field"], "REVOKED" if x.get("revoked") else "active", x.get("first_opened") or "never", x.get("note", "")))
        else:
            hit = [x for x in rows if x["id"] == a.id]
            for x in hit:
                x["revoked"] = True
            save(p, rows)
            print("revoked" if hit else "no such invite")


if __name__ == "__main__":
    main()
