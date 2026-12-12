#!/usr/bin/env python3
"""The review step of open writing (docs/PLAN-2026-12-11-PROFILES-IDEAS.md section 8): what readers sent through /say with project "open".

  open_queue.py list                 what waits: id, kind, the record it is on, the public name, the words
  open_queue.py approve ID           move it to site/map/contributions.yml (public, under the reader's generated name); a comment is attached
                                     to its record, an idea or feature becomes a record linked to it (carrying its area and kind of user). Rebuild with tools/ideas.py to show it.
  open_queue.py decline ID --reason CODE   remove it from the queue (the words are deleted); nothing is published; the sender sees "not published"
                                     and CODE. Codes: names-a-person could-identify-you advertisement insult-or-threat off-record already-said
  open_queue.py return ID "sentence" send it back: the sender sees the sentence and the draft opens again in the form (kept 90 days)
  open_queue.py seen ID              mark it Seen (list does this for everything it shows)
  --pending FILE                     the queue (default: the preview queue; or env OSOS_SAY_PENDING)

What the sender can see about these steps is in outcomes.jsonl beside the queue (private, chmod 600, no words; docs/DESIGN-2026-12-12-CONTRIBUTE.md 5.1).
Only a person, or an AI the author told to, runs approve. The queue is private and outside Git; contributions.yml is public.
Nothing but the generated name, the date and the words is published: no address is ever stored, and the pen hash stays in the queue.
"""
import fcntl, json, os, sys
from datetime import datetime
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from say import server as say     # outcomes file and reason codes: one definition, shared with the service
APPROVABLE = {"comment", "offer", "idea", "feature", "topic"}   # the other kinds (challenge, edit, ...) get their approval in ticket W3 and later
OUT = os.path.join(ROOT, "site", "map", "contributions.yml")
HEAD = ("# Approved writing from readers (tools/open_queue.py approve). Public. `by` is the name generated for the reader; no real name, no address.\n"
        "# Read by tools/ideas.py: a record becomes an idea or feature linked to its parent, a comment is shown under its parent.\n")


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    reason = ""
    if "--reason" in argv:
        reason = argv[argv.index("--reason") + 1]; args.remove(reason)
    pending = os.environ.get("OSOS_SAY_PENDING") or os.path.join(ROOT, "site", "_build", "say-scratch", "pending.jsonl")
    if "--pending" in argv:
        pending = argv[argv.index("--pending") + 1]; args.remove(pending)
    if not args or args[0] not in ("list", "approve", "decline", "return", "seen") or (args[0] != "list" and len(args) < 2) or (args[0] == "return" and len(args) < 3):
        sys.exit(__doc__)
    lock = open(pending + ".lock", "a")
    fcntl.flock(lock, fcntl.LOCK_EX)
    try:
        rows = []
        try:
            for l in open(pending, encoding="utf-8"):
                if l.strip():
                    rows.append(json.loads(l))
        except OSError:
            pass
        mine = [m for m in rows if m.get("project") == "open"]

        def write(keep):
            tmp = pending + ".tmp"
            fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                for r in keep:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
            os.replace(tmp, pending)
        if args[0] == "list":
            today = datetime.now().strftime("%Y-%m-%d")
            mine = [m for m in mine if not m.get("returned")]          # a returned draft waits for its sender, not for review
            for m in mine:
                if not m.get("seen"):
                    m["seen"] = today
            if rows:
                write(rows)
            for m in mine:
                print("%s  %-7s on %-28s by %-22s %s%s" % (m["id"], m["kind"], m["part"], m.get("pseudonym", ""), (m.get("title", "") + " | ") if m.get("title") else "", m.get("text", "")[:120]))
            print("%d waiting" % len(mine))
            return
        hit = [m for m in mine if m["id"] == args[1]]
        if not hit:
            sys.exit("no such waiting message: " + args[1])
        m = hit[0]
        if m.get("returned") and args[0] in ("approve", "return"):
            sys.exit("%s was returned to its sender; it waits for them to send it again" % m["id"])
        if args[0] == "seen":
            m["seen"] = m.get("seen") or datetime.now().strftime("%Y-%m-%d")
            write(rows); print("seen: %s" % m["id"]); return
        if args[0] == "return":
            m["returned"] = args[2][:300]
            m["returned_on"] = datetime.now().strftime("%Y-%m-%d")
            say.add_outcome(pending, m.get("pen", ""), m["id"], m["kind"], m["part"], "returned", note=m["returned"])
            write(rows); print("returned: %s" % m["id"]); return
        if args[0] == "decline":
            if reason not in say.REPORT_CODES:
                sys.exit("decline needs --reason CODE, one of: " + " ".join(sorted(say.REPORT_CODES)))
            say.add_outcome(pending, m.get("pen", ""), m["id"], m["kind"], m["part"], "not-published", code=reason)
        if args[0] == "approve":
            if m["kind"] not in APPROVABLE:
                sys.exit("approving a %s is not built yet (ticket W3)" % m["kind"])
            say.add_outcome(pending, m.get("pen", ""), m["id"], m["kind"], m["part"], "published", ref=m["id"])
            try:
                data = yaml.safe_load(open(OUT, encoding="utf-8")) or {}
            except OSError:
                data = {}
            if m["kind"] in ("comment", "offer"):
                text = ("I can write this. " if m["kind"] == "offer" else "") + m.get("text", "")
                data.setdefault("comments", []).append({"id": m["id"], "parent": m["part"], "by": m.get("pseudonym", ""), "date": m.get("time", "")[:10], "text": text.strip()})
            else:
                rec = {"id": m["id"], "kind": m["kind"], "title": m.get("title", ""), "text": m.get("text", ""), "by": m.get("pseudonym", ""),
                       "date": m.get("time", "")[:10], "parent": m["part"], "link": m.get("link", "relates-to")}
                for f in ("area", "persona"):          # where the idea belongs and, for a feature, the kind of user it is for
                    if m.get(f):
                        rec[f] = m[f]
                data.setdefault("records", []).append(rec)
            with open(OUT, "w", encoding="utf-8") as f:
                f.write(HEAD + yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=160))
        write([r for r in rows if r is not m])
        print("%s: %s" % (args[0] + "d", m["id"]))
    finally:
        fcntl.flock(lock, fcntl.LOCK_UN); lock.close()


if __name__ == "__main__":
    main(sys.argv[1:])
