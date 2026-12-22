"""Private, in-memory index of pending contributions for the editor.

Call rows(store, user) from the editor with its authenticated session. There
is deliberately no command-line dump, public route, file or build hook.
"""
from datetime import date, datetime, timezone

from say import notes, status_page


def _address(value):
    if not isinstance(value, str) or not value.startswith(("/en/", "/fa/")):
        return None
    try:
        return notes.target(value, value[1:3], "")
    except ValueError:
        return None


def _record(store, entry):
    import decisions

    source, raw = entry["source"], entry["raw"]
    sent = date.fromisoformat(entry["day"])
    state = "sent"
    if source in ("note", "open"):
        key = raw["id"]
        target = raw.get("target") or raw.get("part")
        if raw.get("anchor") and isinstance(target, str) and "#" not in target:
            target += "#" + raw["anchor"]
        # The open queue's "pen" is a credential digest, never a name.
        name = raw.get("credit") or raw.get("pseudonym")
        credit = name
        state = raw.get("status", "sent")
    elif source == "join":
        item, _ = raw
        key, name = item["receipt"], item.get("pen")
        target = credit = None
    elif source == "report":
        key, item = raw
        if decisions.proposals.forbidden(item["slug"], item["anchor"]):
            return None
        target = f'/{item["lang"]}/papers/{item["slug"]}/#{item["anchor"]}'
        name = credit = item.get("pen")
    elif source == "editor" and entry["kind"] in ("change", "suggestion"):
        thread, _ = raw
        if not thread or thread.get("status") != "open":
            return None
        link = entry["link"]
        key = [link["fid"], link["tid"]]
        # An inbox row can be bumped by a later reply.
        stamp = decisions.inbox.stamp(thread.get("sent_at") or thread["created"])
        sent = datetime.fromtimestamp(stamp, timezone.utc).date()
        paper = store.review_papers[link["fid"].partition("/")[0]]
        target = f'/en/papers/{paper["slug"]}/'
        name = thread.get("author")
        credit = thread.get("credit", name)
    else:
        return None

    if state not in status_page.WAITING:
        return None
    return dict(id=decisions.digest([source, key]), kind=entry["kind"],
                target=_address(target), by=name or "a reader",
                sent=sent.isoformat(), state=state,
                outcome=None, credit=credit or None)


def rows(store, user):
    """Use the same scopes, denials and scheduled decisions as the private inbox."""
    import decisions

    if not user or not decisions.author(store, user) or decisions.features.identity(user).ai:
        raise PermissionError
    with decisions.journal(store) as db:
        view, entries = decisions.collect(store, user, db, pending_only=True)
        if view["errors"]:
            raise RuntimeError("Contribution sources unavailable")
        reserved = decisions.reserved_keys(decisions.scheduled(db))
    records = [_record(store, entry) for key, entry in entries.items() if key not in reserved]
    return sorted((r for r in records if r is not None), key=lambda r: (r["sent"], r["id"]))
