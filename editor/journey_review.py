"""Delivery inside the existing scheduled decision lock."""
import json

from say import join_requests, journeys, server
from tools import journey_drafts


def apply(store, user, items, job, queue):
    pending = join_requests.DEFAULT_PENDING
    action, note, day = job["action"], job["note"], job["day"]
    with journeys.ledger(pending) as db:
        if items[0]["source"] == "request":
            journeys.finish(db, items[0]["raw"], user["id"], note, day)
            return
        with queue(write=True) as (rows, save):
            selected = []
            by_id = {r["id"]: r for r in rows}
            if len(by_id) != len(rows):
                raise ValueError
            for item in items:
                raw = item["raw"]
                if not raw.get("reopened"):
                    found = by_id[raw["id"]]
                    expected = dict(found)
                    if raw.get("owner"):
                        expected.update(owner=raw["owner"], credit=raw["credit"])
                    if expected != raw:
                        raise LookupError
                owner = db.execute("SELECT uid FROM claims WHERE key=?", (raw.get("receipt_hash"),)).fetchone()
                if (owner and owner[0]) != raw.get("owner"):
                    raise LookupError
                selected.append(raw)
            reference = journey_drafts.stage(selected, action, note, day,
                                              store.cfg.get("journey_targets", {}), user["name"])
            for item, raw in zip(items, selected):
                key = raw.get("receipt_hash")
                if key:
                    db.execute("""INSERT OR REPLACE INTO decisions(key,actor,day,action,scope,original,delegated)
                        VALUES(?,?,?,?,?,?,?)""", (key, user["id"], day, action, item["scope"],
                        json.dumps({k: v for k, v in raw.items() if k != "screenshot_png"}), bool(item["scope"])))
                if action == "return":
                    by_id.setdefault(raw["id"], raw.copy()).update(returned=note, returned_on=day)
                else:
                    by_id.pop(raw["id"], None)
                state = {"decline":"not-published", "return":"returned", "answer":"answered",
                         "already":"answered", "removed":"answered", "kept":"answered"}.get(action, "published")
                message = "" if action == "merge" else note
                if action in ("removed","kept"):
                    message = action.capitalize()
                elif reference:
                    message = "The source was added to the bibliography and cited at the submitted sentence."
                server.add_outcome(pending, raw.get("pen", ""), raw["id"], raw["kind"], raw["part"], state,
                    code=job["reason"], note=message, day=day, sent=raw["time"][:10], receipt_hash=key,
                    credit=journey_drafts.credit(raw) if state in ("published","answered") else "",
                    link=raw["part"] if reference else note if action == "already" or job["reason"] == "already-said" else "")
            save(list(by_id.values()))
