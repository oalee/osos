"""Private account projection and cleanup. Public credit is rebuilt by tools/accounts.py."""
from contextlib import closing
import json

import accounts
import assistant_drafts
import following
import for_you
import identity
import inbox
import proposals
import record_watch


def issuer(db, uid):
    row = db.execute("""SELECT display_name,test,ai FROM paper_invitations p
                        JOIN accounts a ON p.issuer=a.id WHERE p.uid=?""", (uid,)).fetchone()
    return row if row and row[0] else None


def download(store, user, lang):
    uid = user["id"]
    with accounts.connect() as db:
        data = dict(zip(("address", "pen_name", "about", "about_fa", "email", "listed", "created"),
                        db.execute("""SELECT handle,display_name,about,about_fa,email,listed,created
                                      FROM accounts WHERE id=? AND NOT disabled""", (uid,)).fetchone()))
        renamed, _, prefs = identity.settings(db, uid)
        data.update(preferences=prefs, renamed=renamed)
        data["followed_pages"] = sorted(for_you.subscriptions(db, uid))
        positions = record_watch.positions(db, uid)
        if positions:
            data["record_watch"] = {url: dict(version=n, opened=stamp) for url, (n, stamp) in positions.items()}
        if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='project_starts'").fetchone():
            data["project_proposals"] = [dict(state=state, **json.loads(content)) for state, content in db.execute(
                "SELECT state,content FROM project_starts WHERE uid=?", (uid,))]
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='reviewer_applications'").fetchone():
            data["reviewer_applications"] = [dict(paper=paper, state=state, **json.loads(content))
                for paper, state, content in db.execute(
                    "SELECT project,state,content FROM reviewer_applications WHERE uid=?", (uid,))]
        source = issuer(db, uid)
        if source:
            data["invited_by"] = dict(zip(("name", "test_account", "ai_agent"), source))
    base = f'/{lang}/people/{user["account"]}/'
    data["public_lists_after_release"] = [base + "browse/tab/" + tab + "/" for tab in
                                          ("accepted", "comments", "papers", "projects")]
    data["following"] = sorted(following.subscriptions(store, uid))
    return json.dumps(data, ensure_ascii=False, indent=2).encode()


def cleanup(store, uid):
    """After revocation, discard only this account's private work. Safe to retry."""
    with accounts.connect() as db:
        if not db.execute("SELECT 1 FROM accounts WHERE id=? AND deleted AND disabled", (uid,)).fetchone():
            raise PermissionError
        submitted = {json.loads(raw).get("copy") for raw, in db.execute(
            "SELECT payload FROM intake WHERE uid=? AND kind='proposal' AND state IN ('held','accepted')", (uid,))}
    if (store.review_dir / "outcomes.sqlite").exists():
        with closing(inbox.database(store)) as db, db:
            for table in ("follows", "outcomes"):
                if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone():
                    db.execute(f"DELETE FROM {table} WHERE recipient=?", (uid,))
    if assistant_drafts.enabled(store):
        with assistant_drafts.ledger() as db:
            db.execute("DELETE FROM assistant_keys WHERE uid=?", (uid,))
            db.execute("DELETE FROM assistant_drafts WHERE uid=? AND sent IS NULL", (uid,))
    # Use the same lock order and discard routine as the editor. A proposal
    # already sent for review has its own record and must survive deletion.
    with store.lock:
        for label, cached in list(store.copies.items()):
            if cached.get("uid") != uid or label in submitted:
                continue
            with proposals.locked(store.review_dir):
                copy = proposals.load(store.review_dir).get(label)
                if (not copy or copy.get("uid") != uid or copy.get("edition") or copy.get("change")
                    or copy.get("kind") not in ("paper", "plain")
                    or proposals.forbidden(copy["root"], copy.get("slug"), copy.get("root_path"),
                                           copy.get("dir"), copy.get("doc"))):
                    continue
                store.flush(label=label)
                if not proposals.discard(store.review_dir, label):
                    raise OSError("Private copy cleanup incomplete")
            for mapping in (store.copies, store.roots, store.top_cache):
                mapping.pop(label, None)
    with accounts.connect(write=True) as db:
        if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='project_starts'").fetchone():
            db.execute("DELETE FROM project_starts WHERE uid=? AND state IN ('draft','returned')", (uid,))
        db.execute("UPDATE account_settings SET cleanup_pending=0 WHERE uid=?", (uid,))
