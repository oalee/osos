"""Private paper assignments and proposal links. No entries in the public index."""
import hashlib
import json

import accounts
import auth
import comments
import features
import identity
import paper_work
import review

KINDS = ("error", "question", "claim", "idea")
ROUTES = {"/api/assignment": "assignments", "/api/proposal-link": "proposal_links",
          "/api/paragraph-restore": "paragraph_restore"}


def require(store, user, fid, switch, error):
    if not features.enabled(store.cfg, switch):
        raise error(404, "Not found")
    if features.identity(user).ai or auth.expired(user):
        raise error(403, "Invitation required")
    if not isinstance(fid, str) or fid not in paper_work.available(store, user):
        raise error(404, "Paper unavailable")
    return store.resolve(fid, user)


def members(store, fid):
    """Use current account roles, never the invitation's pre-migration snapshot."""
    if accounts.enabled():
        with accounts.connect() as db:
            users = [identity.person(db, row[0]) for row in db.execute(
                "SELECT id FROM accounts WHERE NOT pending AND NOT disabled AND NOT deleted AND NOT ai")]
    else:
        users = auth.load()["users"].values()
    return {u["id"]: store.nm(u, fid) for u in users
            if u and not auth.expired(u) and not (u.get("flags") or {}).get("disabled")
            and fid in paper_work.available(store, u)}


def assignments(store, user, fid, items, error, data=None):
    """Serialize claims and prune expired/revoked grants on every read and write."""
    path = store.threads.base / fid / "assignments.json"
    owner = features.identity(user).role(fid.partition("/")[0]) == "author"
    with review._LOCK:
        people = members(store, fid)
        uid = user["id"]
        previous = json.loads(path.read_text()) if path.exists() else {}
        active = {key: who for key, who in previous.items() if who in people}
        if data is not None:
            key = data.get("item")
            if not isinstance(key, str) or key not in items:
                raise error(404, "Item unavailable")
            if items[key]["state"] != "open":
                raise error(409, "This item is closed.")
            target = data.get("person")
            if target == "me":
                target = uid
            elif target is not None:
                if not owner:
                    raise error(403, "You can only volunteer yourself.")
                matches = [p for p in people if store.handle(p) == target]
                if len(matches) != 1:
                    raise error(404, "Person unavailable")
                target = matches[0]
            if not owner and active.get(key) not in (None, uid):
                raise error(403, "Only the owner can reassign this item.")
            if target is None and "person" in data:
                active.pop(key, None)
            elif target in people:
                active[key] = target
            else:
                raise error(404, "Person unavailable")
        if active != previous:
            comments.save(store.threads.base, path, active, store.nm(user, fid))
        for key, item in items.items():
            person = active.get(key)
            item["assignee"] = people.get(person)
            item["assigned_to_me"] = person == uid
            if owner:
                item["assigned_handle"] = store.handle(person)
        if owner:
            return [dict(handle=store.handle(p), name=name) for p, name in people.items()]


def item_key(fid, tid):
    # Inline thread IDs may be reused on another paper.
    return hashlib.sha256((fid + "\0" + tid).encode()).hexdigest()


def items_for(store, user, fid, rows, error):
    if store.paragraph_comments:
        rows.extend(comments.request(store, user, {"id": fid}, False, error)["threads"])
    items = {}
    for row in rows:
        if row["kind"] in KINDS:
            row["item"] = item_key(fid, row["id"])
            items[row["item"]] = row
    return items


def linked_item(store, user, fid, key, error):
    _, _, path = require(store, user, fid, "proposal_links", error)
    rows = paper_work.inline(store, user, fid, store.document(fid, path), [])
    items = items_for(store, user, fid, rows, error)
    if not isinstance(key, str) or key not in items:
        raise error(404, "Item unavailable on this paper.")
    return items[key]


def lookup(store, user, fid, key, error):
    item = linked_item(store, user, fid, key, error)
    if item["state"] != "open":
        raise error(409, "This item is closed.")
    return item


def accepted(threads, change):
    ids = change.get("suggestions")
    return bool(ids and change["status"] == "decided" and
                all(threads.get(i, {}).get("status") == "accepted" for i in ids))


def listing(store, user, fid, rows, error):
    result = {"combined": True}
    items = items_for(store, user, fid, rows, error)
    if features.enabled(store.cfg, "assignments"):
        result["people"] = assignments(store, user, fid, items, error)
    if features.enabled(store.cfg, "proposal_links"):
        # One authoritative edge. Derive both directions from the same snapshot.
        threads = store.threads.load(fid)
        role = features.identity(user).role(fid.partition("/")[0])
        pages = features.enabled(store.cfg, "proposal_pages") and role in ("author", "reviewer")
        for c in threads.values():
            item = items.get(c.get("fixes"))
            if c["kind"] != "change" or not item or c["status"] == "withdrawn":
                continue
            can_close = role == "author" and item["state"] == "open" and accepted(threads, c)
            link = dict(id=c["id"], text=c["summary"], can_close=can_close)
            if pages and c.get("number") and (c["status"] != "held" or c["uid"] == user["id"]):
                link["number"] = c["number"]
            item.setdefault("changes", []).append(link)
    return result


def update(store, user, path, data, error, decider):
    fid = data.get("id")
    _, _, source = require(store, user, fid, ROUTES[path], error)
    with store.lock:
        if path == "/api/assignment":
            rows = paper_work.inline(store, user, fid, store.document(fid, source), [])
            assignments(store, user, fid, items_for(store, user, fid, rows, error), error, data)
            return {"ok": True}
        key = data.get("item")
        item = lookup(store, user, fid, key, error)
        cid = data.get("proposal")
        threads = store.threads.load(fid)
        change = threads.get(cid) if isinstance(cid, str) else None
        if not change or change["kind"] != "change":
            raise error(404, "Proposal unavailable")
        if data.get("action") == "close":
            decider(user, fid)
            if change.get("fixes") != key or not accepted(threads, change):
                raise error(409, "Only a fully accepted proposal can close its linked item.")
            if item.get("inline"):
                store.thread_action(fid, user, dict(action="resolve", tid=item["id"]))
            else:
                comments.request(store, user, dict(id=fid, action="resolve", thread=item["id"]), True, error)
        elif data.get("action") == "link":
            if change["uid"] != user["id"]:
                decider(user, fid)

            def link(th):
                if th[cid]["status"] != "open" or th[cid].get("fixes"):
                    raise error(409, "This proposal is closed or already linked.")
                th[cid]["fixes"] = key
            store.threads.update(fid, link, store.nm(user, fid), "Linked a proposal to an item")
        else:
            raise error(400, "Unknown action")
        return {"ok": True}
