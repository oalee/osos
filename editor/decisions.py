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
import marks
import proposals
import stewards
from say import journeys, meter, notes, support
from say import join_requests, reader_reports, status_page
from say import server as say
from tools import open_queue

LANES = ("Safety", "Past promise", "Quick", "Needs reading", "Questions",
         "New items", "Changes", "Reviews", "Code", "Platform", "Private")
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


def human_session(user):
    if features.identity(user).ai or os.getenv("OSOS_MADE_BY", "person") != "person":
        return False
    return isinstance(user, auth.PersonSession) if accounts.DB else os.getenv("OSOS_MADE_BY") == "person"


def author(store, user):
    return (enabled(store) and inbox.available(store, user) and not auth.expired(user)
            and not user.get("disabled") and (bool(stewards.grant(store, user)) or
            user.get("role") == "author" and any(role in ("author", "maintainer")
                for role in (user.get("roles") or {"*": user["role"]}).values())))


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
                "zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
                "hundred", "thousand", "million", "billion", "minus", "except", "denied", "false",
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
    if kind == "fault":
        return "Platform"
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


def queue_rows(extended=False):
    with queue() as (rows, _):
        for item in rows:
            note = item.get("project") == "note" and item.get("private") is True and not item.get("member_error")
            if (not (note and (item["kind"] in NOTES or extended and item["kind"] in {"question","check","typo","translation","answer"}) or item.get("project") == "open")
                    or item.get("returned") or item.get("status", "sent") not in ("sent", "seen", "review")
                    or proposals.forbidden(item.get("part"), item.get("target"), item.get("slug"))):
                continue
            yield item


def pick(item, *fields):
    return {k: item[k] for k in fields if item.get(k)}


def _claims():
    """Read existing claims for the private index without creating a ledger."""
    path = notes.checked(Path(join_requests.DEFAULT_PENDING).with_name("journeys.sqlite"))
    if not path.exists():
        return {}
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        return {r["key"]: r for r in db.execute("SELECT * FROM claims")}


def _with_credit(rows, owners):
    for item in rows:
        if owner := owners.get(item.get("receipt_hash")):
            item = dict(item, owner=owner["uid"], credit=owner["name"])
        yield item


def review_rows(store, *, pending_only=False):
    if not stewards.active(store):
        yield from queue_rows()
        return
    if pending_only:
        yield from _with_credit(queue_rows(True), _claims())
        return
    with journeys.ledger(join_requests.DEFAULT_PENDING) as db:
        owners = {r["key"]: r for r in db.execute("SELECT * FROM claims")}
        rows = [*queue_rows(True), *journeys.followups(db)]
        for r in db.execute("SELECT original FROM decisions WHERE reopened=1"):
            rows.append(dict(json.loads(r[0]), reopened=True))
        yield from _with_credit(rows, owners)


def collect(store, user, db=None, *, pending_only=False):
    """Reuse the authorized P0A projection. Keep raw records on this side of the API."""
    sources = {}
    extended = stewards.active(store)
    admin = global_author(user)
    delegated = stewards.grant(store, user) and not admin
    if delegated:
        view = dict(waiting=[], yours=[], errors=[])
    elif pending_only:
        # Skip notifications and their read/write bookkeeping. Keep the same grants.
        snapshot = inbox.project(store, user, sources=sources, count_only=True)
        view = dict(waiting=snapshot["waiting"].values(), errors=sorted(snapshot["errors"]))
    else:
        view = inbox.project(store, user, sources=sources)
    entries = {}
    paper_authors = {paper["slug"] for label, paper in getattr(store, "review_papers", {}).items()
                     if user.get("roles", {}).get(label) == "author"
                     and label not in user.get("blocked_papers", ())
                     and not proposals.forbidden(label, paper["slug"])}

    def add(source, key, kind, day, target, item, detail, actions, raw, link=None):
        key = digest([source, key, raw])
        track = lane(kind, item)
        scope = None
        claim = False
        if extended and source in ("note", "open", "request"):
            if proposals.forbidden(item.get("part"), item.get("target"), item.get("slug")):
                return
            if kind == "appeal" and user["id"] == item["first"]:
                return
            papers = {tag[6:] for tag in stewards.scopes(store, item) if tag.startswith("paper:")}
            if track in ("Private","Safety") and not admin:
                return
            if delegated or not admin and not papers.intersection(paper_authors):
                scope = stewards.scope(store, user, item, track)
                if not scope or item.get("reopened") or stewards.own(user, item):
                    return
            if kind == "answer" and track != "Safety":
                track = "Changes"
            if kind in ("question", "source", "answer", "appeal", "reason", "check"):
                target = [target, item.get("text")] if kind == "question" else None
            if kind in ("wording", "edit", "typo", "translation"):
                target = [target, item.get("old"), item.get("new")]
            claim = (item.get("claims") or item.get("claim_change") or kind == "answer" or
                     papers and kind not in ("question", "unclear", "appeal") and not small_change(item))
            if claim and papers and not scope and not papers.intersection(paper_authors):
                # If named authors are configured for this paper, only they can decide.
                assigned = store.cfg.get("journey_authors", {})
                if any(slug in assigned and user["id"] not in assigned[slug] for slug in papers):
                    return
            if kind == "appeal":
                detail["original"] = item.get("original_text", "")
            if stewards.own(user, item) and kind != "remove-name":
                actions = []
        if extended and source in ("note", "open") and not actions:
            target = None
        if (not target or track == "Safety" or kind in INDIVIDUAL or source == "editor"
                or extended and source in ("note", "open") and kind in ("solution", "patch", "answer")):
            target = key
        group = digest([source, kind, target, bool(detail.get("test_account"))])
        entries[key] = dict(group=group, lane=track, kind=kind, day=day, detail=detail,
                            source=source, actions=actions, raw=raw, link=link, scope=scope, claim=bool(claim),
                            split=extended and source in ("note", "open"))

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
        detail["paper"] = fid.partition("/")[0]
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
                    if (thread.get("number") and thread["status"] == "open"
                            and all(p["status"] == "open" for p in parts)
                            and all(features.enabled(store.cfg, k) for k in ("proposal_pages", "proposal_rounds"))):
                        actions.append("return")
            elif kind in ("comment", "paragraph"):
                actions = ["resolve"]
            elif kind == "suggestion":
                detail.update(pick(raw, "old", "new", "old_plain", "new_plain"))
            for msg in raw.get("messages", raw.get("replies", [])):
                detail.setdefault("conversation", []).append(pick(msg, "who", "author", "text"))
        link = pick(row, "fid", "tid", "kind", "change", "number", "slug")
        add("editor", [fid, tid], typ, day, None, raw, detail, actions, (thread, parts), link)
    if extended and admin and not pending_only and human_session(user):
        with journeys.ledger(join_requests.DEFAULT_PENDING) as book:
            for offer in book.execute("SELECT * FROM support WHERE action IS NULL"):
                raw = dict(offer)
                detail = pick(raw, "resource", "text", "contact", "credit", "name")
                if raw["resource"] in support.RESEARCH:
                    detail.update(json.loads(raw["text"]))
                add("support", raw["key"], "support", raw["sent"], None, raw, detail,
                    list(support.actions(raw["resource"])), raw)
    if admin or delegated or (extended and paper_authors):
        try:
            for item in review_rows(store, pending_only=pending_only):
                kind = item["kind"]
                # The review group exposes the same private diff as the patch
                # page. A language or paper grant must not open it.
                if kind == "code" and (not features.enabled(store.cfg, "platform_proposals")
                                       or not admin or not human_session(user)
                                       or item.get("submitted_by") == user["id"]):
                    continue
                target = [item.get(k) for k in ("project", "part", "target", "sub", "anchor", "lang",
                                                "version", "base", "field")]
                if not item.get("part") or item["part"] == "new":
                    target = None
                detail = pick(item, "target", "part", "sub", "field", "title", "pseudonym", "old", "new",
                              "quote", "text", "source", "side", "code", "ai_model", "metoo", "fields",
                              "deliverables", "reason", "state", "area", "persona", "at_risk")
                actions = ["return", "decline"]
                if kind == "fault" and item["project"] == "note":
                    if item.get("screenshot_png") and not (admin and human_session(user)):
                        continue
                    detail.update(pick(item, "finding", "role", "device", "tried", "affected",
                                       "unchanged", "screenshot_png"))
                    if item.get("finding"):
                        target = None  # Test sheets and proposals need individual decisions.
                if item["project"] == "note":
                    actions.insert(0, "accept")
                if extended:
                    detail.update(pick(item, "credit", "question", "location", "relation", "verdict", "sentence",
                                       "source_url", "reopened"))
                    if kind == "check" and item.get("verdict") != "yes":
                        actions = ["return", "decline"]
                    if kind == "question":
                        actions = ["answer", "already", "return", "decline"]
                    elif kind == "report":
                        actions = ["removed", "kept"]
                    elif kind in ("problem", "idea"):
                        actions = ["publish", "merge", "return", "decline"]
                    elif kind in ("reason", "metoo"):
                        actions = ["publish", "decline"]
                    elif kind == "edit":
                        actions.insert(0, "accept")
                    elif kind in ("remove-name", "appeal"):
                        actions = ["remove" if kind == "remove-name" else "opinion"]
                link = None
                if kind == "code" and item.get("number"):
                    link = dict(kind="code", number=item["number"])
                add(item["project"], item["id"], kind, item["time"][:10], target, item, detail, actions, item, link)
        except (OSError, ValueError, KeyError):
            view["errors"].append("queue")
    if extended and db is not None:
        stewards.decorate(store, user, entries, db, admin)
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
            if stewards.active(store):
                stewards.schema(db)
            db.execute("BEGIN IMMEDIATE")
        yield db


def scheduled(db):
    if db is None or not db.execute("SELECT 1 FROM sqlite_master WHERE name='scheduled'").fetchone():
        return []
    return list(db.execute("SELECT * FROM scheduled ORDER BY rowid DESC"))


def reserved_keys(pending):
    return {k for job in pending for k in json.loads(job["members"])}


def proposal_scheduled(store, fid, change, parts):
    """Match the exact editor entry used by collect, including the reviewed wording."""
    if not enabled(store):
        return False
    key = digest(["editor", [fid, change["id"]], (change, parts)])
    with journal(store) as db:
        return key in reserved_keys(scheduled(db))


def groups(entries, pending):
    reserved = reserved_keys(pending)
    result = defaultdict(list)
    for key, entry in entries.items():
        if key not in reserved:
            result[entry["group"]].append(key)
    return {digest(sorted(chunk)): chunk for keys in result.values()
            for chunk in ([keys[i:i+50] for i in range(0,len(keys),50)]
                          if entries[keys[0]].get("split") else [keys])}


def meter_controls(user):
    if (global_author(user) and isinstance(user, auth.PersonSession)
            and os.environ.get("OSOS_CONTRIBUTION_METER")
            and os.environ.get("OSOS_MADE_BY") == "person"):
        config = notes.settings(say.CHIPIN)
        if config.get("contribution_meter") is True:
            active = meter.pauses(config)
            return {kind: active.get(kind, "") for kind in meter.KINDS}


def update_meter(user, data):
    if not meter_controls(user):
        raise PermissionError
    with notes.locked(join_requests.DEFAULT_PENDING, write=True) as rows:
        controls = meter_controls(user)
        if not controls:
            raise PermissionError
        if data != {"meter": "refresh"}:
            if set(data) != {"pause", "until"} or data["pause"] not in controls:
                raise ValueError
            kind, until = data["pause"], data["until"]
            if until != "":
                if not isinstance(until, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", until):
                    raise ValueError
                if datetime.fromisoformat(until).date() <= meter.today():
                    raise ValueError
            controls[kind] = until
        dates = {kind: day for kind, day in controls.items() if day}
        ledger = notes.checked(say.outcomes_path(join_requests.DEFAULT_PENDING))
        lines = ledger.read_text().splitlines() if ledger.exists() else []
        counts = meter.measure(rows, (json.loads(line) for line in lines if line.strip()), now().date())
        target = notes.checked(os.environ["OSOS_CONTRIBUTION_METER"])
        if target.name != "contribution-meter.json":
            raise ValueError
        marks.atomic(target, json.dumps(dict(counts=counts, pauses=dates)).encode())


def present(store, user, group=None):
    if not author(store, user):
        raise PermissionError
    extended = stewards.active(store)
    with journal(store, write=extended) as db:
        view, entries = collect(store, user, db)
        if extended:
            view.update(journeys=True, admin=global_author(user), reasons=sorted(say.REPORT_CODES))
            if global_author(user):
                with journeys.ledger(join_requests.DEFAULT_PENDING) as book:
                    view["digest"] = stewards.digest_rows(book, now().date().isoformat())
        pending = scheduled(db)
        last = None
        if db and db.execute("SELECT 1 FROM sqlite_master WHERE name='delivered'").fetchone():
            last = db.execute("SELECT max(day) FROM delivered WHERE actor=?", (user["id"],)).fetchone()[0]
    current = groups(entries, pending)
    if pending and view.get("review_order"):
        booked = {(link["fid"], link["tid"]) for key in reserved_keys(pending)
                  if key in entries and entries[key]["source"] == "editor"
                  and (link := entries[key]["link"])}
        view["review_order"] = [row for row in view["review_order"] if (row["fid"], row["tid"]) not in booked]
    if group:
        keys = current.get(group)
        if not keys:
            raise LookupError
        entry = entries[keys[0]]
        return dict(opened=sign(store, "review:" + user["id"], group), source=entry["source"],
                    items=[entries[k]["detail"] for k in keys], link=entry["link"],
                    actions=entry["actions"] if human_session(user) else [],
                    reasons=sorted(say.REPORT_CODES), recommend=any(entries[k].get("recommend") for k in keys))
    at = now()
    controls = meter_controls(user)
    if controls:
        view["pauses"] = controls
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
        batch = set.intersection(*(set(stewards.batch_actions(x)) for x in items)) if extended else set()
        rows.append(dict(group=key, batch=sorted(batch), kind=first["kind"], title=title[:110], target=target,
                         lane=track, day=first["day"], size=len(items),
                         late=sum(x["day"] < cutoff for x in items),
                         test=any(x["detail"].get("test_account") for x in items),
                         ai=sum(bool(x["detail"].get("ai_model") or x["detail"].get("ai")) for x in items)))
    rows.sort(key=lambda r: (r["kind"] != "remove-name", r["day"], r["group"]))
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
    if extended and features.enabled(store.cfg, "paper_reports"):
        import report_panel
        view["paper_reports"] = report_panel.waiting(store, user)
    return dict(view, waiting=rows, last=last, lanes=LANES, days=days, next=SLOTS[batch[1]], next_day=batch[0], undo=undo,
                total=sum(r["size"] for r in rows), late=sum(r["late"] for r in rows))


def submit(store, user, data, session):
    if not author(store, user) or not human_session(user):
        raise PermissionError
    if "pause" in data or "meter" in data:
        return update_meter(user, data)
    with journal(store, write=True) as db:
        if set(data) == {"undo"} and isinstance(data["undo"], str):
            if not db.execute("""DELETE FROM scheduled WHERE operation=? AND actor=?
                                 AND (day,slot) >= (?,?)""",
                              (data["undo"], user["id"], *next_batch(now()))).rowcount:
                raise LookupError
            return
        extended = stewards.active(store)
        if extended and global_author(user) and ("reopen" in data or "ask" in data):
            with journeys.ledger(join_requests.DEFAULT_PENDING) as book:
                return stewards.command(book, user, data, now().date().isoformat())
        if "batch" in data and extended:
            if set(data) != {"batch", "action", "reason", "note"} or not isinstance(data["batch"], list):
                raise ValueError
            reviews = data["batch"]
        else:
            if set(data) != {"group", "opened", "action", "reason", "note"}:
                raise ValueError
            reviews = [data]
        _, entries = collect(store, user, db)
        current = groups(entries, scheduled(db))
        keys = []
        for review in reviews:
            if not isinstance(review, dict) or not all(isinstance(review.get(k), str) for k in ("group", "opened")):
                raise ValueError
            group = review["group"]
            if not hmac.compare_digest(sign(store, "review:" + user["id"], group), review["opened"]):
                raise PermissionError
            if group not in current:
                raise LookupError
            keys.extend(current[group])
        if not keys or len(set(keys)) != len(keys):
            raise ValueError
        items = [entries[k] for k in keys]
        entry = items[0]
        action, reason = data["action"], data["reason"]
        note = join_requests.field(data["note"], 300, True)
        if action == "assign" and extended and global_author(user):
            if any(not stewards.may_batch(x) for x in items) or not re.fullmatch(r"[a-z0-9:-]{2,80}", note):
                raise ValueError
            db.executemany("INSERT OR REPLACE INTO assignments VALUES(?,?)", [(k, note) for k in keys])
            return
        if any(action not in x["actions"] for x in items):
            raise ValueError
        if extended and ("batch" in data or len(keys) > 1 and entry["source"] in ("note","open")):
            grouped_fault = ("batch" not in data and entry["kind"] == "fault" and action == "accept"
                             and entry["lane"] == "Platform" and global_author(user))
            if (not grouped_fault and any(action not in stewards.batch_actions(x) for x in items)) or (
                    action in ("return", "decline") and len(keys) > 50):
                raise ValueError
        if action == "answer" and len({x["raw"].get("lang") for x in items}) != 1:
            raise ValueError
        if action == "answer" or entry["source"] == "support":
            if not note:
                raise ValueError
            notes.scan(dict(text=note, source="", credit="", ai_model="", target=""))
        if action in ("remove", "already") or (reason == "already-said" and extended):
            journeys.pages(note)
        elif action == "merge":
            if not re.fullmatch(r"(?:open|problem)/[a-z0-9-]+", note) or proposals.forbidden(note):
                raise ValueError
        elif note and not status_page.public_text(note):
            raise ValueError
        if action == "decline" and entry["source"] in ("note", "open"):
            if reason not in say.REPORT_CODES:
                raise ValueError
        elif reason or (not note and (action in ("return", "decline", "answer", "opinion") or entry["source"] == "report"
                                     or entry["kind"] in ("code", "fault"))):
            raise ValueError
        if entry["source"] == "report" and action == "accept":
            if not store.privacy_ready():
                raise PermissionError
            store.reports.validate({"problem": note})
        if any(x.get("recommend") for x in items):
            db.executemany("INSERT OR REPLACE INTO recommendations VALUES(?,?,?,?,?,?)",
                [(user["id"], k, user["name"], action, reason, note) for k in keys])
            return
        operation = secrets.token_hex(16)
        if extended:
            db.execute("INSERT INTO extended VALUES(?)", (operation,))
        db.execute("INSERT INTO scheduled VALUES(?,?,?,?,?,?,?,?,?)",
                   (operation, user["id"], auth.h(session) if accounts.DB else "",
                    *next_batch(now()), json.dumps(keys), action, reason, note))


def apply(store, user, items, job, error):
    """Call only the originating writer. No publication or arbitrary payload forwarding."""
    entry = items[0]
    source, raw = entry["source"], entry["raw"]
    action, note, day = job["action"], job["note"], job["day"]
    if source == "support":
        if len(items) != 1 or not global_author(user) or not human_session(user):
            raise PermissionError
        with journeys.ledger(join_requests.DEFAULT_PENDING) as book:
            support.answer(book, raw["key"], action, note, day)
    elif source == "report":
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
            if action == "return":
                import proposal_page
                fid, threads, change, role = proposal_page.access(
                    store, user, store.review_papers[fid.partition("/")[0]]["slug"], thread["number"], error)
                if change["id"] != tid or role != "author":
                    raise PermissionError
                revision = proposal_page.stamp(store, user, fid, change, parts)
                return proposal_page.act(store, user, fid, threads, change, role,
                                         dict(action=action, reason=note, revision=revision), error, store.require_decider)
            shown = {p["id"]: p.get("new_plain", "") for p in parts if p["status"] == "open"}
            store.change_decide(fid, user, dict(tids=list(shown), shown=shown, reason=note,
                                                status="accepted" if action == "accept" else "rejected"))
        elif thread["kind"] == "paragraph":
            import comments
            comments.request(store, user, dict(id=fid, action="resolve", thread=tid), True, error)
        else:
            store.thread_action(fid, user, dict(tid=tid, action="resolve"))
    elif stewards.active(store):
        import journey_review
        journey_review.apply(store, user, items, job, queue)
    else:
        selected = [x["raw"] for x in items]
        ids = {x["id"] for x in selected}
        with queue(write=True) as (rows, save):
            if [r for r in rows if r.get("id") in ids] != selected:
                raise LookupError
            open_queue.decide(join_requests.DEFAULT_PENDING, rows, selected, action, job["reason"], note, day, save)


def deliver(store, error):
    """Editor ticker and startup catch-up. Re-read grants and exact source rows under lock."""
    if not enabled(store) or os.getenv("OSOS_MADE_BY", "person" if accounts.DB else None) != "person":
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
                if not user or not human_session(user) or not author(store, user) or user["id"] != job["actor"]:
                    raise PermissionError
                if db.execute("SELECT 1 FROM sqlite_master WHERE name='extended'").fetchone():
                    marked = db.execute("SELECT 1 FROM extended WHERE operation=?", (operation,)).fetchone()
                    if bool(marked) != stewards.active(store):
                        raise PermissionError
                _, entries = collect(store, user, db)
                items = [entries[k] for k in json.loads(job["members"])]
                if any(job["action"] not in x["actions"] or x.get("recommend") for x in items):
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
