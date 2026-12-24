"""Private For you. Waiting rows are projections, never stored notifications."""
from contextlib import closing
from datetime import datetime
import hashlib
import json
from pathlib import Path
import sqlite3

import advice
import auth
import contributions
import copy_publication
import features
import following
import identity
import mentions
import proposals
import review
import review_session
import stewards
from say import join_requests, notes


def available(store, user):
    if (not features.enabled(store.cfg, "inbox") or not user or user.get("guest")
            or user.get("sandbox") or user.get("local") or user.get("revoked")
            or user.get("disabled") or auth.expired(user)):
        return False
    person = features.identity(user)
    if (user.get("account") and not person.ai and not person.roles
            and identity.signup_mode(store.cfg) == "open" and person.id and person.id != "local"):
        # A new reader can open the private inbox. allowed() still yields no papers.
        return True
    return bool(person.id and person.id != "local" and not person.ai and (stewards.grant(store, user) or any(
        person.role(label) == "author" or
        (person.role(label) == "reviewer" and features.enabled(store.cfg, "inbox_invited"))
        for label in person.roles)))


def allowed(store, user, *, notifications=False):
    """Use only canonical paper documents, never a copy, alias or blind root."""
    person = features.identity(user)
    for label, paper in store.review_papers.items():
        doc = paper["doc"]
        role = person.role(label)
        if role not in ("author", "reviewer") or label in store.private | store.blind:
            continue
        if role != "author" and not notifications and not features.enabled(store.cfg, "inbox_invited"):
            continue
        scoped = dict(user, role=role)
        if not store.can_open(scoped, label) or store.hidden_for(scoped, label, doc):
            continue
        if proposals.forbidden(label, store.projects.get(label), paper["slug"], store.roots[label] / doc):
            continue
        yield label + "/" + doc, role


def stamp(value):
    return int(datetime.fromisoformat(value).timestamp())


def paragraphs(store, fid, *, detail=False):
    folder = store.threads.base / fid / "paragraphs"
    if not folder.resolve().is_relative_to(store.threads.base.resolve()):
        raise PermissionError
    for path in folder.glob("*.json"):
        raw = json.loads(path.read_text())
        yield paragraph(raw) | ({"raw": raw} if detail else {})


def paragraph(t):
    return dict(id=t["id"], kind="paragraph", uid=t.get("uid"), author=t["author"],
                test_account=t.get("test_account"), created=t["time"], status=t["state"],
                messages=[dict(uid=m.get("uid"), who=m["author"], t=m["time"],
                               test_account=m.get("test_account"), delivery=m.get("delivery", {})) for m in t["replies"]],
                closed_by=t.get("decision", {}).get("author"), closed=t.get("decision", {}).get("time"))


def events(fid, t, *, addressing=False, tests=()):
    """Only addressing and decision metadata. Neither marks nor reply/copy text."""
    owner = t.get("uid")
    if t["status"] == "withdrawn":
        return
    base = dict(fid=fid, tid=t["id"], kind=t["kind"], change=t.get("change"), para=t.get("para"))
    if owner and t["status"] in ("accepted", "rejected", "partial", "resolved"):
        yield owner, dict(base, state=t["status"], actor=t.get("closed_by"), at=stamp(t["closed"]),
                          reason=t.get("reason", ""))
    participants = {owner} if owner else set()
    # One outstanding mention per sender and recipient on this thread. Keep
    # the newest address until the recipient replies, then start a new exchange.
    pending = {}
    for i, msg in enumerate(t.get("messages") or []):
        writer = msg.get("uid")
        if writer:
            for event in pending.pop(writer, {}).values():
                yield writer, event
            delivery = msg.get("delivery", {}) if addressing else {}
            mentioned = set(delivery.get("people", ())) - {writer}
            mark = {"test": True} if msg.get("test_account") or writer in tests else {}
            for uid in mentioned:
                pending.setdefault(uid, {})[writer] = dict(
                    base, state="mention", actor=msg["who"], at=stamp(msg["t"]),
                    message=delivery["event"], **mark)
            for uid in participants - {writer} - mentioned:
                yield uid, dict(base, state="reply", actor=msg["who"], at=stamp(msg["t"]), position=i, **mark)
            participants.add(writer)
    for uid, by_writer in pending.items():
        for event in by_writer.values():
            yield uid, event


def event_key(uid, data):
    # The display mark can change without turning an opened event into a new one.
    if "test" in data:
        data = {k: v for k, v in data.items() if k != "test"}
    return hashlib.sha256(json.dumps([uid, data], sort_keys=True).encode()).hexdigest()


def waiting_count(view):
    if view["errors"]:
        return None
    return view.get("total", len(view["waiting"])) + sum(view.get("paper_reports", {}).values())


def database(store):
    path = store.review_dir / "outcomes.sqlite"
    if path.is_symlink():
        raise PermissionError
    return sqlite3.connect(path)


def record(store, fid, threads):
    """Called after successful writes. A later projection can replay missed inserts."""
    if not features.enabled(store.cfg, "inbox"):
        return
    label, _, doc = fid.partition("/")
    paper = store.review_papers.get(label)
    if not paper or doc != paper["doc"] or proposals.forbidden(
            fid, store.projects.get(label), paper["slug"], store.roots[label] / doc):
        return
    try:
        addressing = mentions.enabled(store, fid)
        rows = [e for thread in threads for e in events(fid, thread, addressing=addressing)]
        persist(store, rows)
    except (OSError, sqlite3.Error, KeyError, ValueError, TypeError):
        # The source write already succeeded. Do not retry the user's operation.
        # The next inbox read replays the source or reports Outcomes unavailable.
        pass


def persist(store, rows):
    if not rows:
        return
    with closing(database(store)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS outcomes(
            recipient TEXT, event TEXT, details TEXT NOT NULL, opened INTEGER DEFAULT 0,
            PRIMARY KEY(recipient,event))""")
        db.executemany("INSERT OR IGNORE INTO outcomes(recipient,event,details) VALUES(?,?,?)",
                       [(uid, event_key(uid, data), json.dumps(data)) for uid, data in rows])


def outcomes(store, uid, current, opening):
    # Intersect with eligible, still-current events to exclude undone decisions,
    # deleted replies, disabled sources and papers whose grant was revoked.
    if not current:
        return []
    # A GET never writes. Older decisions and replies can be projected from
    # their durable source and inserted idempotently at first explicit open.
    if opening in current:
        persist(store, [(uid, current[opening])])
    rows = {key: dict(data, event=key, read=False) for key, data in current.items()}
    path = store.review_dir / "outcomes.sqlite"
    if path.exists():
        with closing(database(store)) as db, db:
            if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='outcomes'").fetchone():
                return list(rows.values())
            if opening in current:
                db.execute("UPDATE outcomes SET opened=1 WHERE recipient=? AND event=?", (uid, opening))
            for key, opened in db.execute(
                    "SELECT event, opened FROM outcomes WHERE recipient=?", (uid,)):
                if key in current:
                    rows[key]["read"] = bool(opened)
    return list(rows.values())


def project(store, user, opening=None, *, count_only=False, sources=None):
    """Recheck grants on every list and open. No source-specific unauthorized totals."""
    uid = user["id"]
    waiting, yours, current, errors = {}, [], {}, set()
    documents = dict(allowed(store, user))
    numbered = features.enabled(store.cfg, "proposal_inbox") and features.enabled(store.cfg, "proposal_pages")
    proposal_details = {}
    order = []
    progress = {}
    tests = set()
    if documents:
        try:
            tests = {key for key, u in auth.load()["users"].items() if features.identity(u).test}
        except (OSError, KeyError, ValueError, sqlite3.Error):
            errors.add("people")

    pending_mentions = {}
    addressing = {fid for fid in documents if mentions.enabled(store, fid) and mentions.allowed(store, fid, user)}

    def add(fid, t, threads):
        kind, tid = t["kind"], t["id"]
        owner = t.get("uid")
        if (kind == "change" and t.get("number") and advice.enabled(store, fid)
                and documents[fid] == "reviewer" and mentions.allowed(store, fid, user)
                and (ask := advice.pending(t, uid)) and not ask["ai"]):
            waiting[fid, tid] = dict(kind="change", fid=fid, tid=tid, state="asked",
                                     actor=ask["by"], at=stamp(ask["at"]), summary=t["title"],
                                     number=t["number"], slug=store.review_papers[fid.partition("/")[0]]["slug"])
            return
        if (not count_only and kind == "change" and documents[fid] == "author" and owner != uid
                and review_session.eligible(store, fid) and review_session.outstanding(t)):
            order.append(dict(fid=fid, tid=tid, at=stamp(t.get("sent_at") or t["created"])))
        grouped = numbered and kind == "suggestion" and threads.get(t.get("change"), {}).get("number")
        latest = None
        if not count_only and not (numbered and kind == "change" and t.get("number")):
            for recipient, details in events(fid, t, addressing=fid in addressing, tests=tests):
                if recipient == uid and (not grouped or details["state"] == "mention"):
                    latest = event_key(uid, details)
                    current[latest] = details
        # A question waits until the recipient replies or the thread closes.
        # Keep a single row even when this is also a reply or owner task.
        if fid in addressing and t["status"] == "open":
            for msg in reversed(t.get("messages") or []):
                if msg.get("uid") == uid:
                    break
                delivery = msg.get("delivery", {})
                if uid in delivery.get("people", ()):
                    row = dict(kind=kind, fid=fid, tid=tid, state="mention", at=stamp(msg["t"]),
                               change=t.get("change"), actor=msg["who"], test=msg.get("uid") in tests)
                    waiting[fid, tid] = row
                    pending_mentions[delivery["event"]] = row
                    if sources is not None and documents[fid] == "author":
                        sources[fid, tid] = (t, [])
                    return
        if grouped:
            return
        if numbered and kind == "change" and t.get("number"):
            state, accepted, count = proposals.outcome(threads, t)
            if state == "withdrawn":
                return
            slug = store.review_papers[fid.partition("/")[0]]["slug"]
            row = dict(kind="change", fid=fid, tid=tid, number=t["number"], slug=slug,
                       summary=t["title"], actor=t["author"], at=stamp(t["sent_at"]),
                       test=bool(t.get("test_account") or owner in tests), count=count)
            parts = proposals.parts(threads, t)
            if len(parts) != count:
                row["paragraph_count"] = len(parts)
            if owner == uid and not count_only:
                row["state"] = "sent" if state == "open" else state
                if state == "returned":
                    request = t["submissions"][-1]["returned"]
                    row.update(actor=request["by"], at=stamp(request["at"]), reason=request["reason"])
                if state in ("accepted", "declined", "partial"):
                    last = max(parts, key=lambda p: p["closed"])
                    reasons = dict.fromkeys(p["reason"] for p in parts if p["status"] in ("rejected", "partial") and p.get("reason"))
                    row.update(at=stamp(last["closed"]), actor=last["closed_by"], accepted=accepted,
                               reason=" · ".join(reasons))
                if state in ("sent", "held"):
                    yours.append(row)
                else:
                    # Persist the event address only. Read the title and reason fresh.
                    event = {k: row[k] for k in ("kind", "fid", "tid", "state", "at")}
                    event["round"] = t["sent"]
                    key = event_key(uid, event)
                    current[key] = event
                    proposal_details[key] = row
            elif owner != uid and documents[fid] == "author" and state == "open":
                waiting[fid, tid] = row
                if sources is not None:
                    sources[fid, tid] = (t, parts)
            return
        if kind == "change" and owner == uid:
            states = [threads[key]["status"] for key in t["suggestions"] if key in threads
                      and threads[key]["status"] != "withdrawn"]
            accepted = states.count("accepted")
            if 0 < accepted < len(states):
                progress[fid, tid] = f"{accepted}/{len(states)}"
        if t["status"] != "open" or t.get("change"):
            return
        row = dict(kind=kind, fid=fid, tid=tid, at=stamp(t["created"]), actor=t.get("author"),
                   test=bool(t.get("test_account") or owner in tests))
        if kind == "change":
            row.update(summary=t["summary"], count=sum(
                threads.get(sid, {}).get("status") == "open" for sid in set(t["suggestions"])))
        messages = t.get("messages") or []
        last = messages[-1] if messages else {}
        reply = (last.get("uid") and last["uid"] != uid and
                 (owner == uid or any(m.get("uid") == uid for m in messages[:-1])))
        if reply:
            row.update(actor=last["who"], at=stamp(last["t"]),
                       test=bool(last.get("test_account") or last["uid"] in tests))
        if owner == uid and kind in ("change", "suggestion"):
            yours.append(dict(row, state="sent"))
        if documents[fid] == "author" and owner != uid:
            if kind in ("comment", "paragraph", "discussion") and last.get("uid") == uid:
                return
        elif reply:
            row.update(state="reply", event=latest)
        else:
            return
        if sources is not None and documents[fid] == "author" and owner != uid:
            sources[fid, tid] = (t, [threads[key] for key in t.get("suggestions", []) if key in threads])
        waiting[fid, tid] = row

    for fid in documents:
        try:
            with store.lock, review._LOCK:
                store.resolve(fid, dict(user, role=documents[fid]))
                threads = store.threads.load(fid)
                for t in threads.values():
                    add(fid, t, threads)
        except Exception:
            errors.add("reviews")
            continue
        if store.paragraph_comments:
            try:
                with review._LOCK:
                    for t in paragraphs(store, fid, detail=sources is not None):
                        add(fid, t, {})
            except Exception:
                errors.add("paragraphs")

    if documents and not count_only:
        try:
            # Strict read: proposals.load treats damaged registries as empty.
            registry = proposals._file(store.review_dir)
            copies = json.loads(registry.read_text()) if registry.exists() else {}
            for label, c in copies.items():
                if c["uid"] != uid or c.get("kind") not in ("paper", "plain"):
                    continue
                fid = c["root"] + "/" + c["doc"]
                if fid not in documents or not Path(c["dir"]).is_dir():
                    continue
                if numbered:
                    paper = store.review_papers[c["root"]]
                    base = c.get("base_version")
                    version = paper.get("released_version")
                    if type(base) is int and type(version) is int and 0 < base < version:
                        yours.append(dict(fid=fid, kind="copy", state="behind", at=stamp(c["created"]),
                                          version=version, behind=version-base, copy=label + "/" + c["doc"]))
                        continue
                if not c.get("change"):
                    yours.append(dict(fid=fid, kind="change", state="draft", at=stamp(c["created"]),
                                      copy=label + "/" + c["doc"]))
        except Exception:
            errors.add("copies")

    if store.report_author(user) and any(f.startswith(store.report_label + "/") and role == "author"
                                         for f, role in documents.items()):
        try:
            if sources is not None:
                sources.update({("report", key): body for key, body in store.reports.waiting()})
            for receipt, created, test in store.reports.pending_metadata():
                waiting["report", receipt] = dict(kind="report", receipt=receipt, at=created,
                                                  paper=store.report_label, test=test)
        except Exception:
            errors.add("reports")
    if features.enabled(store.cfg, "reader_reports") and can_join(user):
        try:
            if notes.enabled(notes.settings(None)):
                with notes.locked(join_requests.DEFAULT_PENDING) as messages:
                    for m in messages:
                        if m.get("member_error") or m.get("project") != "note" or not m.get("private"):
                            continue
                        waiting["note", m["id"]] = dict(kind="note", at=stamp(m["time"]),
                            paper=m["kind"], ai_model=m["ai_model"])
        except (ValueError, KeyError, OSError):
            errors.add("note")
    if join_requests.enabled() and can_join(user):
        try:
            if sources is not None:
                sources.update({("join", item["receipt"]): item
                                for item in join_requests.pending_metadata(detail=True)})
            for receipt, created in join_requests.pending_metadata():
                waiting["join", receipt] = dict(kind="join", at=created, receipt=receipt)
        except Exception:
            errors.add("join")

    # Optional notifications still appear under Yours. Never hide an owner task.
    for key, row in list(waiting.items()):
        if (row.get("state") in user.get("quiet", ()) and
                documents.get(row.get("fid")) == "reviewer"):
            waiting.pop(key)
            # Reply events already appear in outcomes. Mentions merge into this row.
            if row.get("event") not in current:
                yours.append(row)
    if count_only:
        return dict(waiting=waiting, errors=errors)
    try:
        for outcome in outcomes(store, uid, current, opening):
            outcome.update(proposal_details.get(outcome["event"], {}))
            pending = pending_mentions.get(outcome.pop("message", None))
            if pending is not None:
                pending.update(outcome)
            else:
                yours.append(outcome)
    except (OSError, sqlite3.Error, ValueError):
        errors.add("outcomes")
    for row in [*yours, *waiting.values()]:
        if "fid" in row:
            row["paper"] = row["fid"].partition("/")[0]
            if (row["fid"], row.get("change")) in progress:
                row["partial"] = progress[row["fid"], row["change"]]
    extra = {}
    if features.enabled(store.cfg, "paper_release") and features.enabled(store.cfg, "proposal_pages"):
        import paper_release
        extra["edition_papers"] = [sp["slug"] for label, sp in store.review_papers.items()
                                   if documents.get(label + "/" + sp["doc"]) == "author"
                                   and paper_release.eligible(store, sp)]
    if features.enabled(store.cfg, "public_copies") and (scopes := contributions.moderators(store, user)):
        extra["first_looks"] = [dict(slug=sp["slug"], count=n) for sp, n in
                                copy_publication.first_looks(store, user, scopes)]
    if following.enabled(store, user):
        try:
            extra["following"] = following.events(store, user)
        except (OSError, ValueError, TypeError, KeyError, sqlite3.Error):
            errors.add("following")
    if any(role == "author" and review_session.eligible(store, fid) for fid, role in documents.items()):
        extra["review_available"] = True
    if order:
        extra["review_order"] = sorted(order, key=lambda x: (x["at"], x["fid"], x["tid"]))
    return dict(**extra, waiting=sorted(waiting.values(), key=lambda r: r["at"]),
                yours=sorted(yours, key=lambda r: -r["at"]), errors=sorted(errors))


def can_join(user):
    return bool(user and auth.is_real_author(user) and not features.identity(user).ai
                and ("roles" not in user or user["roles"].get("*") == "author"))
