"""Offline notification adapter. No transport, address book or background job."""

import re

import auth
import features
import inbox


def enqueue(store, uid, event, *, opted_in, outbox):
    """Offer one unread inbox event to an injected, idempotent outbox.

    Call at delivery time with a server-side event key. Re-read both access
    and consent on retries. The pair is private routing metadata for a generic
    inbox alert. Never pass the inbox row to the outbox.
    """
    if not _eligible(store, uid, event, opted_in):
        return False
    return outbox.put_once(uid, event)


def deliver(store, uid, event, *, origin_language, opted_in, adapter):
    """Consume a C23 pair, including on retries. No transport is installed.

    origin_language must resolve the original door from trusted server records
    for this recipient and event. Return None for unknown or mixed origins.
    Never infer it from current UI preferences. Only English is approved here.
    The adapter must deduplicate successful handoffs by the private pair and
    issue only a generic inbox alert. Neither key belongs in its message.
    """
    if not _eligible(store, uid, event, opted_in):
        return False
    if origin_language(uid, event) != "en":
        return False
    return adapter.notify_once(uid, event)


def _eligible(store, uid, event, opted_in):
    if not features.enabled(store.cfg, "outside_delivery"):
        return False
    if not isinstance(event, str) or not re.fullmatch(r"[0-9a-f]{64}", event):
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
                return True
    return False
