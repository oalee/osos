"""Author actions on For you. Only a reviewed, pinned group can enter a batch."""
from collections import defaultdict
from contextlib import closing, contextmanager
from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher
import fcntl
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import tempfile

import accounts
import auth
import features
import inbox
import proposals
from say import join_requests, reader_reports, status_page
from say import server as say
from tools import open_queue

LANES = ("Safety", "Past promise", "Quick", "Needs reading", "Questions",
         "New items", "Changes", "Reviews", "Code", "Private")
NOTES = {"error", "wording", "source", "unclear", "fault", "code"}
PRIVATE = {"join", "support", "remove-name", "offer"}
INDIVIDUAL = PRIVATE | {"code", "proposal", "change", "suggestion", "review", "reproduction"}
SLOTS = ("06:00", "18:00")


def now():
    return datetime.now(timezone.utc)


def next_batch(at):
    day = at.date() + timedelta(days=at.hour >= 18)
    return day.isoformat(), int(6 <= at.hour < 18)


def enabled(store):
    return store is not None and all(features.enabled(store.cfg, key) for key in ("inbox", "inbox_decisions"))


def author(store, user):
    return (enabled(store) and inbox.available(store, user) and user.get("role") == "author"
            and not auth.expired(user) and not user.get("disabled")
            and "author" in (user.get("roles") or {"*": user["role"]}).values())


def global_author(user):
    return (inbox.can_join(user) and "*" in user.get("roots", [])
            and user.get("roles", {"*": "author"}).get("*") == "author")


def invitation_scope(store, user):
    if features.enabled(store.cfg, "inbox_invites") and global_author(user):
        for fid, role in inbox.allowed(store, user):
            label = fid.partition("/")[0]
            if role == "author" and store.review_papers[label]["slug"] == reader_reports.PAPER:
                return label


def sign(store, purpose, value):
    return hmac.digest(store.secret.encode(), (purpose + ":" + value).encode(), "sha256").hex()


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def small_change(item):
    # Unknown wording, case-sensitive names, scripts without case and references
    # go to a person for a closer read. Never trust a self-declared typo alone.
    if not item.get("old") or not item.get("new"):
        return False
    old, new = item["old"].split(), item["new"].split()
    n = 0
    for op, i, j, a, b in SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        n += max(j-i, b-a)
        if any(not re.fullmatch("[a-z]+", word) or word in {
                "not", "no", "never", "neither", "nor", "without", "none", "cannot", "nothing",
                "january", "february", "march", "april", "may", "june", "july", "august",
                "september", "october", "november", "december"} for word in old[i:j] + new[a:b]):
            return False
    return 0 < n <= 5


def lane(kind, item):
    if (item.get("flagged") or item.get("privacy_hit") or kind == "report"
            or item.get("code") in ("names-a-person", "could-identify-you")):
        return "Safety"
    if kind in PRIVATE:
        return "Private"
    if kind in ("change", "suggestion"):
        return "Changes"
    if kind in ("idea", "feature", "topic", "proposal", "problem", "solution"):
        return "New items"
    if kind in ("question", "discussion"):
        return "Questions"
    if kind == "review":
        return "Reviews"
    if kind in ("code", "patch"):
        return "Code"
    if kind in ("unclear", "metoo", "check") or (
            kind in ("wording", "edit", "typo", "translation") and small_change(item)):
        return "Quick"
    return "Needs reading"


@contextmanager
def queue(write=False):
    pending = Path(join_requests.DEFAULT_PENDING).absolute()
    if pending.resolve() != pending or Path(str(pending) + ".lock").is_symlink():
        raise PermissionError
    if not write and not pending.exists():
        yield [], None
        return
    with open(str(pending) + ".lock", "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX if write else fcntl.LOCK_SH)
        rows = [json.loads(line) for line in pending.read_text().splitlines() if line.strip()]

        def save(keep):
            with tempfile.NamedTemporaryFile("w", dir=pending.parent, delete=False) as out:
                for row in keep:
                    out.write(json.dumps(row) + "\n")
            os.replace(out.name, pending)
        yield rows, save


def queue_rows():
    with queue() as (rows, _):
        for item in rows:
            note = item.get("project") == "note" and item.get("private") is True
            if (not (note and item["kind"] in NOTES or item.get("project") == "open")
                    or item.get("returned") or item.get("status", "sent") not in ("sent", "seen", "review")
                    or proposals.forbidden(item.get("part"), item.get("target"), item.get("slug"))):
                continue
            yield item


def pick(item, *fields):
    return {k: item[k] for k in fields if item.get(k)}


def collect(store, user):
    """Reuse the authorized P0A projection. Keep raw records on this side of the API."""
    sources = {}
    view = inbox.project(store, user, sources=sources)
    entries = {}

    def add(source, key, kind, day, target, item, detail, actions, raw, link=None):
        key = digest([source, key, raw])
        track = lane(kind, item)
        if not target or track == "Safety" or kind in INDIVIDUAL or source == "editor":
            target = key
        group = digest([source, kind, target, bool(detail.get("test_account"))])
        entries[key] = dict(group=group, lane=track, kind=kind, day=day, detail=detail,
                            source=source, actions=actions, raw=raw, link=link)

    scope = invitation_scope(store, user)
    platform_invites = features.enabled(store.cfg, "inbox_invites") and global_author(user) and accounts.enabled()
    for row in view.pop("waiting"):
        kind = row["kind"]
        if kind == "note":
            continue  # Authorized private rows are read once below, under the queue lock.
        day = datetime.fromtimestamp(row["at"], timezone.utc).date().isoformat()
        if kind in ("join", "report"):
            receipt = row["receipt"]
            item = sources.get((kind, receipt))
            if not item:
                continue
            if kind == "join":
                if not global_author(user) or proposals.forbidden(item["area"]):
                    continue
                actions = ["decline"]
                detail = pick(item, "pen", "track", "area", "text")
                if scope and item["track"] == "paper":
                    actions.insert(0, "invite")
                    detail["reviewer_access"] = scope
                elif platform_invites and item["track"] == "platform":
                    actions.insert(0, "invite")
                    detail["access"] = "Account only. No project access."
                add(kind, receipt, kind, day, None, item, detail, actions, (item, detail.get("reviewer_access")))
            else:
                target = [item[k] for k in ("slug", "lang", "version", "anchor")]
                add(kind, receipt, "error", day, target, item, item, ["accept", "decline"],
                    (receipt, item))
            continue
        fid, tid = row["fid"], row["tid"]
        thread, parts = sources.get((fid, tid), ({}, []))
        raw = thread.get("raw", thread)
        typ = raw.get("type") or raw.get("kind") or kind
        detail = pick(raw, "author", "summary", "section", "quote", "text", "extra", "ai", "test_account")
        detail["paper"] = row["paper"]
        if row.get("state") == "mention":
            detail["title"] = row["actor"] + " mentioned you"
        if row.get("number"):
            detail["title"] = row["summary"]
        actions = []
        if row.get("test"):
            detail["test_account"] = True
        if thread:
            if kind == "change":
                status = store.request_status({p["id"]: p for p in parts}, thread)
                detail.update(paragraphs=status["paragraphs"], claims=status["claims"])
                if any(p["status"] == "open" for p in parts):
                    actions = ["accept", "decline"]
            elif kind in ("comment", "paragraph"):
                actions = ["resolve"]
            elif kind == "suggestion":
                detail.update(pick(raw, "old", "new", "old_plain", "new_plain"))
            for msg in raw.get("messages", raw.get("replies", [])):
                detail.setdefault("conversation", []).append(pick(msg, "who", "author", "text"))
        link = pick(row, "fid", "tid", "kind", "change", "number", "slug")
        add("editor", [fid, tid], typ, day, None, raw, detail, actions, (thread, parts), link)
    if global_author(user):
        try:
            for item in queue_rows():
                kind = item["kind"]
                if kind == "code" and (not features.enabled(store.cfg, "platform_proposals")
                                       or item.get("submitted_by") == user["id"] or features.identity(user).ai):
                    continue
                target = [item.get(k) for k in ("project", "part", "target", "sub", "anchor", "lang",
                                                "version", "base", "field")]
                if not item.get("part") or item["part"] == "new":
                    target = None
                detail = pick(item, "target", "part", "sub", "field", "title", "pseudonym", "old", "new",
                              "quote", "text", "source", "side", "code", "ai_model", "metoo", "fields",
                              "deliverables", "reason", "state", "area", "persona", "at_risk")
                actions = ["return", "decline"]
                if item["project"] == "note":
                    actions.insert(0, "accept")
                link = None
                if kind == "code" and item.get("number"):
                    link = dict(kind="code", number=item["number"])
                add(item["project"], item["id"], kind, item["time"][:10], target, item, detail, actions, item, link)
        except (OSError, ValueError, KeyError):
            view["errors"].append("queue")
    return view, entries


@contextmanager
def journal(store, *, write=False):
    path = store.review_dir / "decisions.sqlite"
    if path.is_symlink():
        raise PermissionError
    if not write and not path.exists():
        yield None
        return
    if write:
        os.close(os.open(path, os.O_CREAT | os.O_WRONLY | os.O_NOFOLLOW, 0o600))
    with closing(sqlite3.connect(path)) as db, db:
        db.row_factory = sqlite3.Row
        if write:
            db.execute("""CREATE TABLE IF NOT EXISTS scheduled(
                operation TEXT PRIMARY KEY, actor TEXT, session TEXT, day TEXT, slot INTEGER,
                members TEXT, action TEXT, reason TEXT, note TEXT)""")
            db.execute("""CREATE TABLE IF NOT EXISTS delivered(
                operation TEXT PRIMARY KEY, actor TEXT, day TEXT, action TEXT, members TEXT)""")
            db.execute("BEGIN IMMEDIATE")
        yield db


def scheduled(db):
    if db is None or not db.execute("SELECT 1 FROM sqlite_master WHERE name='scheduled'").fetchone():
        return []
    return list(db.execute("SELECT * FROM scheduled ORDER BY rowid DESC"))


def groups(entries, pending):
    reserved = {k for job in pending for k in json.loads(job["members"])}
    result = defaultdict(list)
    for key, entry in entries.items():
        if key not in reserved:
            result[entry["group"]].append(key)
    return {digest(sorted(keys)): keys for keys in result.values()}


def present(store, user, group=None):
    view, entries = collect(store, user)
    with journal(store) as db:
        pending = scheduled(db)
        last = None
        if db and db.execute("SELECT 1 FROM sqlite_master WHERE name='delivered'").fetchone():
            last = db.execute("SELECT max(day) FROM delivered WHERE actor=?", (user["id"],)).fetchone()[0]
    current = groups(entries, pending)
    if group:
        keys = current.get(group)
        if not keys:
            raise LookupError
        entry = entries[keys[0]]
        return dict(opened=sign(store, "review:" + user["id"], group), source=entry["source"],
                    items=[entries[k]["detail"] for k in keys], link=entry["link"],
                    actions=entry["actions"] if os.getenv("OSOS_MADE_BY") == "person" else [],
                    reasons=sorted(say.REPORT_CODES))
    at = now()
    days = say.answer_days()
    cutoff = (at.date() - timedelta(days=days)).isoformat()
    rows = []
    for key, members in current.items():
        items = [entries[k] for k in members]
        first = min(items, key=lambda x: x["day"])
        summary = first["detail"]
        title = next((str(summary[k]) for k in ("title", "summary", "problem", "text", "quote", "paper")
                      if summary.get(k)), "")
        target = next((summary[k] for k in ("anchor", "target", "part", "paper", "area") if summary.get(k)), "")
        track = "Needs reading" if any(x["lane"] == "Needs reading" for x in items) else first["lane"]
        rows.append(dict(group=key, kind=first["kind"], title=title[:110], target=target,
                         lane=track, day=first["day"], size=len(items),
                         late=sum(x["day"] < cutoff for x in items),
                         test=any(x["detail"].get("test_account") for x in items),
                         ai=sum(bool(x["detail"].get("ai_model") or x["detail"].get("ai")) for x in items)))
    rows.sort(key=lambda r: (r["day"], r["group"]))
    batch = next_batch(at)
    undo = []
    for job in pending:
        if job["actor"] != user["id"] or (job["day"], job["slot"]) < batch:
            continue
        members = json.loads(job["members"])
        entry = entries.get(members[0])
        label = "Unavailable"
        if entry:
            detail = entry["detail"]
            title = next((detail[k] for k in ("title", "summary", "problem", "text", "quote", "paper")
                          if detail.get(k)), "")
            label = f'{entry["kind"]} · {title[:65]}'
        undo.append(dict(operation=job["operation"], action=job["action"], label=label,
                         size=len(members), day=job["day"]))
    return dict(view, waiting=rows, last=last, lanes=LANES, days=days, next=SLOTS[batch[1]], undo=undo,
                total=sum(r["size"] for r in rows), late=sum(r["late"] for r in rows))


def submit(store, user, data, session):
    if not author(store, user) or os.getenv("OSOS_MADE_BY") != "person":
        raise PermissionError
    with journal(store, write=True) as db:
        if set(data) == {"undo"} and isinstance(data["undo"], str):
            if not db.execute("""DELETE FROM scheduled WHERE operation=? AND actor=?
                                 AND (day,slot) >= (?,?)""",
                              (data["undo"], user["id"], *next_batch(now()))).rowcount:
                raise LookupError
            return
        if set(data) != {"group", "opened", "action", "reason", "note"} or not all(
                type(x) is str for x in data.values()):
            raise ValueError
        group = data["group"]
        if not hmac.compare_digest(sign(store, "review:" + user["id"], group), data["opened"]):
            raise PermissionError
        _, entries = collect(store, user)
        keys = groups(entries, scheduled(db)).get(group)
        if not keys:
            raise LookupError
        entry = entries[keys[0]]
        action, reason = data["action"], data["reason"]
        note = join_requests.field(data["note"], 300, True)
        if action not in entry["actions"] or (note and not status_page.public_text(note)):
            raise ValueError
        if action == "decline" and entry["source"] in ("note", "open"):
            if reason not in say.REPORT_CODES:
                raise ValueError
        elif reason or (not note and (action in ("return", "decline") or entry["source"] == "report"
                                     or entry["kind"] == "code")):
            raise ValueError
        if entry["source"] == "report" and action == "accept":
            if not store.privacy_ready():
                raise PermissionError
            store.reports.validate({"problem": note})
        db.execute("INSERT INTO scheduled VALUES(?,?,?,?,?,?,?,?,?)",
                   (secrets.token_hex(16), user["id"], auth.h(session) if accounts.DB else "",
                    *next_batch(now()), json.dumps(keys), action, reason, note))


def apply(store, user, items, job, error):
    """Call only the originating writer. No publication or arbitrary payload forwarding."""
    entry = items[0]
    source, raw = entry["source"], entry["raw"]
    action, note, day = job["action"], job["note"], job["day"]
    if source == "report":
        if action == "accept" and not store.privacy_ready():
            raise PermissionError
        store.reports.moderate([x["raw"][0] for x in items], action, note, day=day)
    elif source == "join":
        request, scope = raw

        def issue(pen):
            code = sign(store, "invite", request["receipt"])
            if accounts.enabled():
                accounts.invite_contributor(code, scope)
            elif scope:
                auth.create(pen, "reviewer", [scope], single_use=True, token=code)
            else:
                raise PermissionError

        invited = action == "invite"
        message = ("You are invited to review the open science paper." if scope
                   else "You are invited to create an account.")
        join_requests.Inbox(join_requests.DEFAULT_PENDING).decide(
            dict(receipt=request["receipt"], state="invited" if invited else "not now",
                 reason=note or message), day=day, invite=issue if invited else None)
    elif source == "editor":
        thread, parts = raw
        fid, tid = entry["link"]["fid"], thread["id"]
        if thread["kind"] == "change":
            shown = {p["id"]: p.get("new_plain", "") for p in parts if p["status"] == "open"}
            store.change_decide(fid, user, dict(tids=list(shown), shown=shown, reason=note,
                                                status="accepted" if action == "accept" else "rejected"))
        elif thread["kind"] == "paragraph":
            import comments
            comments.request(store, user, dict(id=fid, action="resolve", thread=tid), True, error)
        else:
            store.thread_action(fid, user, dict(tid=tid, action="resolve"))
    else:
        selected = [x["raw"] for x in items]
        ids = {x["id"] for x in selected}
        with queue(write=True) as (rows, save):
            if [r for r in rows if r.get("id") in ids] != selected:
                raise LookupError
            open_queue.decide(join_requests.DEFAULT_PENDING, rows, selected, action, job["reason"], note, day, save)


def deliver(store, error):
    """Editor ticker and startup catch-up. Re-read grants and exact source rows under lock."""
    if not enabled(store) or os.getenv("OSOS_MADE_BY") != "person":
        return
    with journal(store) as db:
        due = [j["operation"] for j in scheduled(db) if (j["day"], j["slot"]) < next_batch(now())]
    for operation in due:
        with journal(store, write=True) as db, store.lock:
            job = db.execute("SELECT * FROM scheduled WHERE operation=?", (operation,)).fetchone()
            if not job:
                continue
            if accounts.DB:
                person = accounts.session(job["session"])
                user = auth.PersonSession(person) if person else None
            else:
                user = auth.load()["users"].get(job["actor"])
            try:
                if not author(store, user) or user["id"] != job["actor"]:
                    raise PermissionError
                _, entries = collect(store, user)
                items = [entries[k] for k in json.loads(job["members"])]
                if any(job["action"] not in x["actions"] for x in items):
                    raise PermissionError
                apply(store, user, items, job, error)
            except (LookupError, ValueError, PermissionError, error):
                # Revoked, withdrawn, changed or no longer permitted. Leave the
                # source pending for fresh review, never substitute new rows.
                pass
            else:
                db.execute("INSERT INTO delivered SELECT operation,actor,day,action,members FROM scheduled WHERE operation=?",
                           (operation,))
            db.execute("DELETE FROM scheduled WHERE operation=?", (operation,))
