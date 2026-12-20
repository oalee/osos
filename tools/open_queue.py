#!/usr/bin/env python3
"""The review step of open writing (docs/PLAN-2026-12-11-PROFILES-IDEAS.md section 8): what readers sent through /say with project "open".

  open_queue.py discussion list --pending FILE   private item threads, replies and review tickets
  open_queue.py discussion approve|decline TICKET --pending FILE
  open_queue.py discussion close TICKET --state adopted|partly-adopted|set-aside|rejected --reason TEXT --pending FILE
  Discussion decisions require OSOS_MADE_BY=person and the matching OSOS_NOTE_PUBLIC preview tree.
  open_queue.py approve ID           problem, reason or metoo in the private review branch
  open_queue.py merge ID TARGET      merge a problem with permanent credit
  open_queue.py removed|kept ID      close a report without exporting it
  open_queue.py list                 what waits: id, kind, the record it is on, the public name, the words
  open_queue.py approve ID           move it to site/map/contributions.yml (public, under the reader's generated name); a comment is attached
                                     to its record, an idea or feature becomes a record linked to it (carrying its area and kind of user). Rebuild with tools/ideas.py to show it.
  open_queue.py decline ID --reason CODE   remove it from the queue (the words are deleted); nothing is published; the sender sees "not published"
                                     and CODE. Codes: names-a-person could-identify-you advertisement insult-or-threat off-record already-said
  open_queue.py return ID "sentence" send it back: the sender sees the sentence and the draft opens again in the form (kept 90 days)
  open_queue.py answer CONTRIBUTION-ID --state STATE [--reason "..."]   the keeper's answer to a published contribution (a challenge, an idea built on this one): sets answer: {state, date, reason}
                                     on its row in site/map/contributions.yml; states: changed answered not-changed linked not-linked merged not-merged. A no needs a reason. Nothing is deleted.
  open_queue.py seen ID              mark it Seen (list does this for everything it shows)
  open_queue.py approve ID  on a proposal: writes site/proposals/<slug>.yml, a record drafted by the sender's pen name (tools/proposals.py checks it); the idea keeps its credit
  --pending FILE                     the queue (default: the preview queue; or env OSOS_SAY_PENDING)

What the sender can see about these steps is in outcomes.jsonl beside the queue (private, chmod 600, no words; docs/DESIGN-2026-12-12-CONTRIBUTE.md 5.1).
Only a person runs approve. The queue is private and outside Git; contributions.yml is public.
Nothing but the generated name, the date and the words is published: no address is ever stored, and the pen hash stays in the queue.
"""
import fcntl, json, os, sys
from contextlib import nullcontext
from urllib.parse import unquote
from datetime import datetime
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import journey_drafts
from say import journeys, server as say     # outcomes file and reason codes: one definition, shared with the service
EXTENDED = {"problem", "reason", "metoo", "report"}
APPROVABLE = {"comment", "offer", "idea", "feature", "topic", "proposal", "challenge", "answer"}   # the other kinds (challenge, edit, ...) get their approval in ticket W3 and later
OUT = os.path.join(ROOT, "site", "map", "contributions.yml")
HEAD = ("# Approved writing from readers (tools/open_queue.py approve). Public. `by` is the name generated for the reader; no real name, no address.\n"
        "# Read by tools/ideas.py: a record becomes an idea or feature linked to its parent, a comment is shown under its parent.\n")


PROPOSALS = os.environ.get("OSOS_PROPOSALS") or os.path.join(ROOT, "site", "proposals")


def approve_proposal(m, rows, write):
    """a proposal drafted through the door becomes site/proposals/<slug>.yml (docs/DESIGN-2026-12-12-CONTRIBUTE.md 7.3, 7.4): a draft, by the pen name, not reviewed by a person"""
    import re as _re
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import proposals as prop
    f = m.get("fields") or {}
    slug = _re.sub(r"[^a-z0-9]+", "-", m.get("title", "").lower()).strip("-")[:50] or "proposal"
    slug = (slug + "-" + m["id"][-4:]) if os.path.exists(os.path.join(PROPOSALS, slug + ".yml")) else slug
    rowsd = []
    for i, d in enumerate(m.get("deliverables") or [], 1):
        crit = d.get("criterion") or f.get("show", "")
        if not crit:
            sys.exit("deliverable %d has no way to check it: return the draft with a sentence (open_queue.py return)" % i)
        rowsd.append({"id": i, "title": d["title"], "criterion": crit, "due": d.get("due") or "not said", "status": "not started"})
    cost_words = f.get("cost", "").strip()
    rec = {"slug": slug, "title": m.get("title", ""), "status": "draft", "offered_to": "osos", "answers": {"idea": m["part"], "problem": None}, "related": [], "made_by": "a reader, through the site",
           "drafted_by": m.get("pseudonym", ""), "reviewed_by_person": False, "opened": None, "last_call_until": None, "becomes": None, "date": m.get("time", "")[:10],
           "goal": {"plain": f.get("want") or f.get("problem", ""), "expert": " ".join(x for x in (f.get("problem"), f.get("why")) if x)},
           "method": {"plain": f.get("want", ""), "expert": f.get("show", "")},
           "deliverables": rowsd, "timeline": {"months": None, "start": None},
           "cost": {"note": "the sender's words, not an estimate", "money": [], "time": [], "not_estimated": [{"item": ("The sender's cost: " + cost_words) if cost_words else "All of it", "source": "the sender's words"}]},
           "funding": {"state": "unfunded", "asked": {}, "funded": 0, "spent": 0, "funders": [], "note": "Fund this: not open yet."},
           "safety": {"needed": bool(m.get("at_risk")), "reviewed": False, "reviewed_by": [], "intro": "The sender says people could be put at risk. No data are collected until a safety case is written and reviewed." if m.get("at_risk") else "The sender did not say that anyone could be put at risk."},
           "risks": [], "open_questions": [x.strip() for x in f.get("questions", "").split("\n") if x.strip()], "claims": [],
           "sender_words": {k: f.get(k, "") for k in ("risks", "sources", "connects")}}
    errs = prop.check(slug, rec)
    if errs:
        sys.exit("the proposal does not pass the check: " + "; ".join(errs))
    os.makedirs(PROPOSALS, exist_ok=True)
    with open(os.path.join(PROPOSALS, slug + ".yml"), "w", encoding="utf-8") as fh:
        fh.write("# A proposal drafted by a reader through the door and approved by a person (tools/open_queue.py). Public. AI-free: the words are the sender's.\n" + yaml.safe_dump(rec, sort_keys=False, allow_unicode=True, width=160))
    write([r for r in rows if r is not m])
    print("approved: %s -> site/proposals/%s.yml" % (m["id"], slug))


ANSWERS = {"changed", "answered", "not-changed", "linked", "not-linked", "merged", "not-merged"}


def answer_row(args, state, reason, argv):
    """the keeper's answer: written on the public row (comments or records) of site/map/contributions.yml; the row stays, with the answer and its reason"""
    if len(args) < 2 or state not in ANSWERS:
        sys.exit("usage: open_queue.py answer CONTRIBUTION-ID --state " + "|".join(sorted(ANSWERS)) + ' [--reason "..."]')
    if state.startswith("not-") and len(reason.strip()) < 2:
        sys.exit("a no needs a reason (--reason)")
    try:
        data = yaml.safe_load(open(OUT, encoding="utf-8")) or {}
    except OSError:
        sys.exit("no contributions yet")
    for lst in ("comments", "records"):
        for r in data.get(lst) or []:
            if str(r.get("id")) == args[1]:
                r["answer"] = {"state": state, "date": datetime.now().strftime("%Y-%m-%d"), "reason": reason.strip()}
                with open(OUT, "w", encoding="utf-8") as f:
                    f.write(HEAD + yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=160))
                print("answered: %s %s" % (args[1], state)); return
    sys.exit("no such published contribution: " + args[1])


def decide(pending, rows, selected, action, reason, note, day, write):
    """Private outcomes under the caller's exclusive pending lock. Never export a note."""
    if os.environ.get("OSOS_MADE_BY", "person") != "person":
        raise PermissionError("Human decision required")
    if action == "decline" and reason not in say.REPORT_CODES:
        raise ValueError("A moderation reason is required")
    if action == "return" and not note.strip():
        raise ValueError("Say what to change")
    if action == "accept" and any(m["project"] != "note" for m in selected):
        raise ValueError("Public writing needs separate approval")
    state = {"decline": "not-published", "return": "returned", "accept": "accepted"}[action]
    for m in selected:
        if action == "return":
            m.update(returned=note, returned_on=day)
        say.add_outcome(pending, m.get("pen", ""), m["id"], m["kind"], m["part"], state,
                        code=reason, note=note, receipt_hash=m.get("receipt_hash"),
                        day=day, sent=m["time"][:10],
                        credit=m.get("credit", "") if action == "accept" and m["kind"] in ("code", "fault") else "")
    ids = {m["id"] for m in selected}
    write(rows if action == "return" else [r for r in rows if r.get("id") not in ids])


def review_discussion(argv):
    import argparse
    from say import discussion
    parser = argparse.ArgumentParser(description="Review item discussion on a private preview")
    parser.add_argument("action", choices=("list", "approve", "decline", "close"))
    parser.add_argument("ticket", type=int, nargs="?")
    parser.add_argument("--pending", required=True)
    parser.add_argument("--state", choices=discussion.OUTCOMES)
    parser.add_argument("--reason", default="")
    args = parser.parse_args(argv)
    if not discussion.enabled():
        parser.error("Discussion is closed")
    with discussion.queue(args.pending, write=args.action != "list") as db:
        if args.action == "list":
            for row in db.execute("""SELECT ticket,item,number,parent,state,subject,body FROM messages
                                     WHERE state='waiting' OR (number IS NOT NULL AND outcome IS NULL)
                                     ORDER BY ticket"""):
                print(json.dumps(dict(zip(("ticket","item","thread","reply_to","state","about","text"), row)),
                                 ensure_ascii=False))
            return
        try:
            discussion.decide(db, args.ticket, args.action, args.state, args.reason)
        except (ValueError, KeyError, PermissionError):
            parser.error("Check the human reviewer, item, ticket, outcome, privacy and reason")


def main(argv):
    if argv[:1] == ["discussion"]:
        return review_discussion(argv[1:])

    args = [a for a in argv if not a.startswith("--")]
    reason = ""
    if "--reason" in argv:
        reason = argv[argv.index("--reason") + 1]; args.remove(reason)
    pending = os.environ.get("OSOS_SAY_PENDING") or os.path.join(ROOT, "site", "_build", "say-scratch", "pending.jsonl")
    if "--pending" in argv:
        pending = argv[argv.index("--pending") + 1]; args.remove(pending)
    state = ""
    if "--state" in argv:
        state = argv[argv.index("--state") + 1]; args.remove(state)
    if args and args[0] != "list" and os.environ.get("OSOS_MADE_BY", "person") != "person":
        sys.exit("Human decision required")
    if args and args[0] == "answer":
        return answer_row(args, state, reason, argv)
    if not args or args[0] not in ("list", "approve", "merge", "removed", "kept", "decline", "return", "seen") or (args[0] != "list" and len(args) < 2) or (args[0] == "return" and len(args) < 3):
        sys.exit(__doc__)
    extended = say.chipin_value("journeys") == "true" and args[0] not in ("list", "seen")
    with journeys.ledger(pending) if extended else nullcontext() as ledger:
        return review_pending(pending, args, reason, ledger)


def review_pending(pending, args, reason, ledger):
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
        if m["kind"] in EXTENDED and ledger is not None:
            part = unquote(m["part"]).lower()
            if "wlf" in part or "propaganda" in part or "%" in part:
                sys.exit("Unavailable")
            actor = os.getenv("OSOS_REVIEWER")
            action = "publish" if args[0] == "approve" else args[0]
            if not actor or os.getenv("OSOS_MADE_BY") != "person" or m.get("returned"):
                sys.exit("A human reviewer and waiting row are required")
            if (action in ("removed", "kept")) != (m["kind"] == "report"):
                sys.exit("Only reports can be removed or kept")
            if action == "merge" and (len(args) != 3 or m["kind"] != "problem"):
                sys.exit("Choose an existing problem")
            day = datetime.now().date().isoformat()
            destination = args[2] if action == "merge" else ""
            if key := m.get("receipt_hash"):
                owner = ledger.execute("SELECT uid,name FROM claims WHERE key=?", (key,)).fetchone()
                if owner and actor in tuple(owner):
                    sys.exit("Someone else must review this")
                if owner:
                    m["credit"] = owner["name"]
                ledger.execute("""INSERT OR REPLACE INTO decisions(key,actor,day,action,scope,original,delegated)
                    VALUES(?,?,?,?,NULL,?,0)""", (key, actor, day, action, json.dumps(m)))
            if action in ("return", "decline"):
                decide(pending, rows, [m], action, reason, args[2] if action == "return" else "", day, write)
            else:
                journey_drafts.stage([m], action, destination, day, {}, actor)
                say.add_outcome(pending, m.get("pen",""), m["id"], m["kind"], m["part"],
                    "answered" if m["kind"] == "report" else "published", note=action, day=day, sent=m["time"][:10],
                    receipt_hash=m.get("receipt_hash"), credit=journey_drafts.credit(m))
                write([r for r in rows if r is not m])
            return
        if args[0] in ("merge","removed","kept"):
            sys.exit("Unavailable")
        if args[0] in ("return", "decline"):
            try:
                decide(pending, rows, [m], args[0], reason, args[2][:300] if args[0] == "return" else "",
                       datetime.now().date().isoformat(), write)
            except ValueError as exc:
                sys.exit(str(exc))
            print("%s: %s" % (args[0], m["id"]))
            return
        if args[0] == "approve":
            if m["kind"] not in APPROVABLE:
                sys.exit("approving a %s is not built yet (ticket W3)" % m["kind"])
            say.add_outcome(pending, m.get("pen", ""), m["id"], m["kind"], m["part"], "published", ref=m["id"], sent=m["time"][:10], receipt_hash=m.get("receipt_hash"), credit=m.get("pseudonym"))
            if m["kind"] == "proposal":
                return approve_proposal(m, rows, write)
            if m["kind"] == "answer":
                # the keeper's answer from a pen name that owns the record (the door already refused any other pen): written on the published row it answers
                state_, reason_ = m.get("state", ""), m.get("reason", "")
                target = (m.get("target") or "").split("/")[-1]
                data = yaml.safe_load(open(OUT, encoding="utf-8")) or {}
                for lst in ("comments", "records"):
                    for r in data.get(lst) or []:
                        if str(r.get("id")) == target:
                            r["answer"] = {"state": state_, "by": m.get("pseudonym", ""), "date": m.get("time", "")[:10], "reason": reason_}
                            with open(OUT, "w", encoding="utf-8") as f:
                                f.write(HEAD + yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=160))
                            write([x for x in rows if x is not m]); print("answered: %s %s (from the pen %s)" % (target, state_, m.get("pseudonym", ""))); return
                if m.get("target") and not m["target"].startswith("open/"):
                    # a link that lives in the graph (the author built on a reader's idea through Git): the answer is its own row
                    data.setdefault("link_answers", []).append({"parent": m["part"], "child": m["target"], "state": state_, "by": m.get("pseudonym", ""), "date": m.get("time", "")[:10], "reason": reason_})
                    with open(OUT, "w", encoding="utf-8") as f:
                        f.write(HEAD + yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=160))
                    write([x for x in rows if x is not m]); print("answered the link %s -> %s: %s" % (m["part"], m["target"], state_)); return
                sys.exit("no such published contribution to answer: " + (m.get("target") or "(no target)"))
            try:
                data = yaml.safe_load(open(OUT, encoding="utf-8")) or {}
            except OSError:
                data = {}
            if m["kind"] in ("comment", "offer", "challenge"):
                text = ("I can write this. " if m["kind"] == "offer" else "") + m.get("text", "")
                row = {"id": m["id"], "parent": m["part"], "by": m.get("pseudonym", ""), "date": m.get("time", "")[:10], "text": text.strip()}
                if m["kind"] == "challenge":
                    row["challenge"] = True
                    if m.get("source"):
                        row["source"] = m["source"]
                if m.get("sub"):
                    row["sub"] = m["sub"]          # the part of the record it is about, e.g. deliverable-4
                data.setdefault("comments", []).append(row)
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
