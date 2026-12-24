"""Small, uncached credit projection. No manuscript, account or queue text leaves here."""
import json
import os
from pathlib import Path
import sqlite3

import accounts
import auth
import contributions
import error_pilot
import features
import identity
import paper_release
import proposal_page
import proposals
import report_panel
from say import join_requests, journeys, notes, paper_reports, request_guard


def released_profile(handle, name, test):
    """Only add public links to a matching profile in the pinned release."""
    root = os.getenv("OSOS_NOTE_PUBLIC")
    if test or not root:
        return False
    root = Path(root).resolve(strict=True)
    path = root / "api/people.json"
    if path.resolve() != path or path.stat().st_size > 16_000_000:
        return False
    rows = json.loads(path.read_text())["people"]
    return any(p["id"] == handle and p["display_name"] == name and p.get("profile_work") is True
               and not p.get("former") and not p.get("ai") and request_guard.public_record(p) for p in rows)


def decisions(store, uid, name, papers, own, public, t):
    can_publish = public and all(features.enabled(store.cfg, key) for key in ("proposal_pages", "public_copies"))
    for label, sp in papers:
        slug = sp["slug"]
        if not paper_reports.public_paper(slug) or not (own or can_publish):
            continue
        # Do not observe a decision between the thread write and rollback.
        with store.lock:
            threads = store.threads.load(label + "/" + sp["doc"])
            editions = paper_release.credit_map(store, sp)
        for change in threads.values():
            if (change.get("kind") != "change" or change.get("uid") != uid
                    or change.get("status") not in ("open", "decided")):
                continue
            accepted = [part for part in proposals.parts(threads, change)
                        if part.get("account_credit") is True and part.get("uid") == uid
                        and part.get("change") == change["id"] and part.get("kind") == "suggestion"
                        and part["status"] in ("accepted", "partial")]
            if not accepted:
                continue
            version = paper_release.since(editions, change, accepted)
            if version:
                accepted = [p for p in accepted if (uid, change["id"], p["id"]) in editions]
            elif not features.enabled(store.cfg, "profile_credits"):
                continue
            number = change.get("number")
            visible = (can_publish and change.get("author") == name and type(number) is int and 0 < number < 10**10
                       and proposal_page.published(store, sp, change, threads))
            if not visible and not own:
                continue
            # The landed field contains only accepted sentences on partial
            # decisions. Never count the whole proposal or quote private text.
            count = sum(len(part.get("landed", "").split()) for part in accepted)
            label_text = (t("Accepted passage · {n} words").format(n=count) if count > 1 else
                          t("Accepted passage · 1 word") if count else t("Accepted change"))
            if any(part.get("ai") for part in accepted):
                label_text += " · " + t("AI-assisted")
            if version:
                label_text += f" · in the paper since version {version}"
            if visible:
                url = f"/edit/en/papers/{slug}/changes/{number}/"
            else:
                url = f"/en/papers/{slug}/"
                label_text += " · " + t("Only you can see this credit here")
            title = t("Open science as civic technology") if slug == error_pilot.SLUG else slug.replace("-", " ").capitalize()
            yield dict(url=url, text=title + " · " + label_text, private=not visible)


def review_receipts(store, user, t):
    """Only show the reviewer their own approved, explicitly linked sheets."""
    grants = report_panel.grants(store, user)
    if "reviewer" not in grants.values():
        return []
    catalog = paper_reports.catalog()
    result = []
    with journeys.ledger(join_requests.DEFAULT_PENDING) as db:
        paper_reports.schema(db)
        for slug, version, body in db.execute("""SELECT slug,version,body FROM sheets
                WHERE owner=? AND state='approved' AND credit='named'""", (user["id"],)):
            if (grants.get(slug) != "reviewer" or type(version) is not int or version < 1
                    or str(version) not in catalog.get(slug, {}).get("versions", {})
                    or json.loads(body)[0].get("profile") != user["account"]):
                continue
            result.append(dict(text=t("Your review of version {n} was approved · Private receipt").format(n=version),
                               url="/account/#reviews", private=True))
    return result


def current(store, user, handle, t, error):
    if not features.credits(store.cfg) or not identity.valid_handle(handle):
        return []
    own = (isinstance(user, auth.PersonSession) and contributions.member(user)
           and user.get("account") == handle)
    with accounts.connect() as db:
        row = db.execute("""SELECT id,display_name,test,listed FROM accounts LEFT JOIN self_registered ON uid=id
            WHERE handle=? AND NOT disabled AND NOT deleted AND NOT pending AND NOT ai
            AND (uid IS NULL OR (admitted AND NOT removed))""", (handle,)).fetchone()
        if not row:
            return []
        uid, name, test, listed = row
        own = own and user["id"] == uid
    try:
        public = listed == 1 and released_profile(handle, name, bool(test))
    except (OSError, KeyError, TypeError, ValueError):
        if not own:
            raise
        public = False
    if not public and not own:
        return []
    papers = list(contributions.papers(store, user) if own else contributions.spaces(store))
    rows = list(decisions(store, uid, name, papers, own, public, t))
    general = features.enabled(store.cfg, "profile_credits")
    if (general and features.enabled(store.cfg, "error_pilot") and not test
            and any(sp["slug"] == error_pilot.SLUG for _, sp in papers)):
        for fix in error_pilot.public(store, error, contributor=(uid, name))["fixes"]:
            label = t("Reported an error · fixed in version {n}").format(n=fix["version"])
            if fix["ai"]:
                label += " · " + t("AI-assisted")
            if not public:
                label += " · " + t("Only you can see this credit here")
            rows.append(dict(text=label, url=notes.PAPER + "#" + fix["anchor"], private=not public))
    if general and features.enabled(store.cfg, "moderation") and public:
        with accounts.connect() as db:
            if db.execute("""SELECT 1 FROM safety_history WHERE actor=?
                    AND action IN ('hide','keep','restore','refer','publish','return','decline')""", (uid,)).fetchone():
                rows.append(dict(text=t("Moderation"), url="/account/moderation/", private=False))
    if general and own:
        rows.extend(review_receipts(store, user, t))
    if test:
        for row in rows:
            row["text"] = t("Test account") + " · " + row["text"]
    return rows


def load(store, user, handle, t, error):
    try:
        return current(store, user, handle, t, error)
    except (OSError, sqlite3.Error, KeyError, TypeError, ValueError, error):
        return None  # The released HTML and account controls must remain usable.
