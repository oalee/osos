"""Offline notification adapter. No transport, address book or background job."""

import auth
import features
import inbox


def enqueue(store, uid, event, *, opted_in, outbox):
    """Offer one unread inbox event to an injected, idempotent outbox.

    Call at delivery time with a server-side event key. Re-read both access
    and consent on retries. The pair is private routing metadata for a generic
    inbox alert. Never pass the inbox row to the outbox.
    """
    if not features.enabled(store.cfg, "outside_delivery"):
        return False
    user = auth.load()["users"].get(uid)
    if (not user or user.get("id") != uid or user.get("pending") or user.get("disabled")
            or (user.get("flags") or {}).get("disabled") or auth.expired(user)
            or not inbox.available(store, user)):
        return False

    view = inbox.project(store, user)
    if view["errors"]:
        return False
    for group in ("yours", "waiting"):
        for row in view[group]:
            if (row.get("event") == event and row.get("read") is False
                    and opted_in(uid) is True):
                return outbox.put_once(uid, row["event"])
    return False
