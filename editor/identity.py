"""Platform identities. Call mutations inside accounts.connect(write=True)."""
from contextlib import nullcontext
from typing import NamedTuple

import account_names
import hashlib
import hmac
import ipaddress
import json
import os
from pathlib import Path
import re
import secrets
import time

try:
    from argon2 import PasswordHasher
    from argon2.exceptions import VerificationError
    from argon2.low_level import Type
except ImportError:
    PasswordHasher = None

ROOT = Path(__file__).resolve().parents[1]
TTL = int(os.getenv("OSOS_SESSION_HOURS", "168")) * 3600
REMEMBER_TTL = int(os.getenv("OSOS_REMEMBER_DAYS", "30")) * 86400
ATTEMPT_KEY = secrets.token_bytes(32)
FORMER = "a former contributor"
RENAME_INTERVAL = 90 * 86400
PUBLIC_PROJECTS = json.loads(os.getenv("OSOS_PUBLIC_PROJECTS", '{"Open science paper":"open-science-civic-tech","Site":"osos"}'))
SIGNUP = os.getenv("OSOS_SIGNUP", "invite")
SIGNUP_CLIENT = 8
SIGNUP_GLOBAL = 60
CLIENT_TRIES = 60
SUBJECT_TRIES = 30
LOGIN_TRIES = 240
SESSION_LIMIT = 12
MAX_TRIES = int(os.getenv("OSOS_ACCOUNT_TRIES", "5"))
WINDOW = int(os.getenv("OSOS_ACCOUNT_WINDOW", "900"))
MIN_PASSWORD = int(os.getenv("OSOS_PASSWORD_MIN", "15"))
EMAIL = os.getenv("OSOS_NOTIFICATION_EMAIL") == "1"
if os.getenv("OSOS_PASSKEYS") == "1":
    raise RuntimeError("TODO verify WebAuthn registration, origin, RP ID, challenge and user verification")
HANDLE = re.compile("[a-z][a-z0-9-]{2,31}")
ROLES_SQL = """CREATE TABLE roles(uid TEXT REFERENCES accounts, project TEXT, role TEXT CHECK(role IN
 ('reader','reviewer','co_writer','author','maintainer')), PRIMARY KEY(uid,project))"""
SCHEMA = f"""
CREATE TABLE accounts(id TEXT PRIMARY KEY REFERENCES grants(uid), handle TEXT UNIQUE,
 display_name TEXT, created REAL NOT NULL, test INTEGER DEFAULT 0, ai INTEGER DEFAULT 0,
 disabled INTEGER DEFAULT 0, email TEXT, about TEXT DEFAULT '', about_fa TEXT DEFAULT '',
 pending INTEGER DEFAULT 0, login_name TEXT UNIQUE, dirty INTEGER DEFAULT 0, deleted INTEGER DEFAULT 0,
 listed INTEGER DEFAULT 1);
CREATE TABLE credentials(uid TEXT PRIMARY KEY REFERENCES accounts, password TEXT NOT NULL);
CREATE TABLE recovery(digest TEXT PRIMARY KEY, uid TEXT REFERENCES accounts);
{ROLES_SQL};
CREATE TABLE invites(digest TEXT PRIMARY KEY, uid TEXT REFERENCES accounts, expires REAL);
CREATE TABLE reservations(skeleton TEXT PRIMARY KEY, uid TEXT REFERENCES accounts);
ALTER TABLE sessions ADD COLUMN persistent INTEGER DEFAULT 0;
CREATE TABLE attempts(key TEXT PRIMARY KEY, count INTEGER, until REAL, blocked REAL)
"""


class Refused(ValueError):
    pass


def signup_mode(cfg):
    mode = os.getenv("OSOS_SIGNUP", cfg.get("signup", SIGNUP))
    if mode not in ("open", "invite"):
        raise ValueError("Invalid signup configuration")
    return mode


def challenge(nonce):
    """Local, single-use arithmetic question. No state allocated by GET."""
    a, b = 2 + secrets.randbelow(8), 2 + secrets.randbelow(8)
    ticket = f"{int(time.time())}.{secrets.token_hex(12)}"
    proof = hmac.digest(ATTEMPT_KEY, f"{nonce}:{ticket}:{a+b}".encode(), "sha256").hex()
    return a, b, ticket + "." + proof


def solved(db, nonce, form):
    value = form.get("challenge", "")
    if not nonce or not re.fullmatch(r"[0-9]{1,12}\.[a-f0-9]{24}\.[a-f0-9]{64}", value):
        return False
    ticket, proof = value.rsplit(".", 1)
    if not 0 <= time.time() - int(ticket.split(".")[0]) < min(600, WINDOW):
        return False
    answer = form.get("answer", "").strip()
    if not re.fullmatch(r"\d{1,2}", answer):
        return False
    expected = hmac.digest(ATTEMPT_KEY, f"{nonce}:{ticket}:{int(answer)}".encode(), "sha256").hex()
    return (hmac.compare_digest(proof, expected)
            and throttle(db, "used:" + digest(value), 1))


def client_key(ip):
    try:
        addr = ipaddress.ip_address(ip)
        if addr.version == 6:
            addr = addr.ipv4_mapped or ipaddress.ip_network((addr, 64), strict=False).network_address
        ip = str(addr)
    except ValueError:
        pass
    return hmac.digest(ATTEMPT_KEY, ip.encode(), "sha256").hex()


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def secret():
    return secrets.token_urlsafe(32)


def encode(password, salt=None):
    if salt is None and PasswordHasher:
        return PasswordHasher(type=Type.ID).hash(password)
    salt = salt or secrets.token_hex(16)
    key = hashlib.scrypt(password.encode(), salt=salt.encode(), n=2**17, r=8, p=1, maxmem=256 << 20)
    return salt + "$" + key.hex()


def matches(password, stored):
    if stored.startswith("$argon2"):
        if not PasswordHasher:
            return False
        try:
            return PasswordHasher().verify(stored, password)
        except VerificationError:
            return False
    return hmac.compare_digest(encode(password, stored.split("$")[0]), stored)


def upgrade(db):
    import contributions
    contributions.upgrade(db)
    import record_maintain
    record_maintain.upgrade(db)
    import record_links
    record_links.upgrade(db)
    import record_merge
    import reviewers
    reviewers.upgrade(db)
    import project_start
    project_start.upgrade(db)
    db.execute("""CREATE TABLE IF NOT EXISTS record_submissions(
        number INTEGER PRIMARY KEY, ticket TEXT UNIQUE NOT NULL REFERENCES intake,
        checked_by TEXT REFERENCES accounts)""")
    db.execute("""CREATE TABLE IF NOT EXISTS record_versions(
        record TEXT, number INTEGER, snapshot TEXT NOT NULL, PRIMARY KEY(record, number))""")
    db.execute("""CREATE TABLE IF NOT EXISTS record_proposals(
        record TEXT, number INTEGER, uid TEXT NOT NULL REFERENCES accounts,
        ticket TEXT NOT NULL REFERENCES intake, state TEXT NOT NULL,
        revision INTEGER NOT NULL, content TEXT NOT NULL, PRIMARY KEY(record, number))""")
    db.execute("CREATE INDEX IF NOT EXISTS record_sender ON record_proposals(uid,state)")
    from say import join_requests
    db.execute("""CREATE TABLE IF NOT EXISTS account_settings(
        uid TEXT PRIMARY KEY REFERENCES accounts, renamed REAL, left_month TEXT, cleanup_pending INTEGER DEFAULT 0,
        preferences TEXT NOT NULL DEFAULT '{}')""")
    db.execute("""CREATE TABLE IF NOT EXISTS patch_codes(
        digest TEXT PRIMARY KEY, session TEXT UNIQUE REFERENCES sessions(digest) ON DELETE CASCADE,
        expires REAL NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS patch_pages(
        number INTEGER PRIMARY KEY AUTOINCREMENT, uid TEXT NOT NULL REFERENCES accounts,
        receipt_hash TEXT NOT NULL, round INTEGER NOT NULL)""")
    db.execute("CREATE INDEX IF NOT EXISTS patch_owner ON patch_pages(uid,number)")
    db.execute("""CREATE TABLE IF NOT EXISTS code_task_claims(
        task TEXT PRIMARY KEY, uid TEXT NOT NULL REFERENCES accounts ON DELETE CASCADE,
        expires REAL NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS paper_invitations(
        request TEXT PRIMARY KEY, issuer TEXT REFERENCES accounts, uid TEXT UNIQUE REFERENCES accounts,
        project TEXT NOT NULL, role TEXT NOT NULL, created REAL NOT NULL, revoked REAL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS writing_rooms(
        room TEXT PRIMARY KEY, project TEXT NOT NULL, title TEXT NOT NULL,
        body TEXT NOT NULL DEFAULT '', revision INTEGER NOT NULL DEFAULT 0)""")
    db.execute("""CREATE TABLE IF NOT EXISTS writing_grants(
        request TEXT PRIMARY KEY REFERENCES paper_invitations(request),
        room TEXT NOT NULL REFERENCES writing_rooms(room))""")
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='accounts'").fetchone():
        # Widen the original CHECK only on an explicit stopped-store upgrade.
        sql = db.execute("SELECT sql FROM sqlite_master WHERE name='roles'").fetchone()[0]
        if "'co_writer'" not in sql:
            db.execute("ALTER TABLE roles RENAME TO previous_roles")
            db.execute(ROLES_SQL)
            db.execute("INSERT INTO roles SELECT uid,project,role FROM previous_roles")
            db.execute("DROP TABLE previous_roles")
        record_merge.upgrade(db)
        join_requests.upgrade(db)
        return
    for sql in SCHEMA.split(";"):
        db.execute(sql)
    record_merge.upgrade(db)
    join_requests.upgrade(db)
    db.execute("DELETE FROM sessions")
    for uid, profile in db.execute("SELECT uid,profile FROM grants"):
        u = json.loads(profile)
        if uid != u["id"]:
            raise ValueError("Invalid grant identity")
        if not u.get("sandbox"):
            enroll(db, u)


def bind_profile(db, uid, handle):
    """Only trusted grants or the offline operator supply this association."""
    if not valid_handle(handle):
        raise Refused
    db.execute("""CREATE TABLE IF NOT EXISTS profile_owners(
               handle TEXT PRIMARY KEY, uid TEXT UNIQUE NOT NULL REFERENCES accounts(id))""")
    db.execute("INSERT OR IGNORE INTO profile_owners VALUES(?,?)", (handle, uid))
    if not account_names.owns(db, uid, handle):
        raise Refused


def enroll(db, u):
    uid = u["id"]
    flags = u.get("flags") or {}
    fixture = (u.get("role") == "reviewer" and u.get("roots") == ["Open science paper"]
               and u.get("name") in {"Linden Dunmore", "Mira Halloway"})
    disabled = bool(u["revoked"] or flags.get("disabled"))
    test = bool(fixture or flags.get("test") or u.get("test") or u.get("test_account"))
    ai = bool(flags.get("ai") or u.get("ai"))
    db.execute("INSERT INTO accounts(id,created,disabled,test,ai) VALUES(?,?,?,?,?)",
               (uid, time.time(), disabled, test, ai))
    if u.get("profile_id"):
        bind_profile(db, uid, u["profile_id"])
    db.executemany("INSERT INTO roles VALUES(?,?,?)",
                   [(uid, p, u["role"]) for p in set(u["roots"])])
    if not u.get("spent") and not disabled and not ai:
        db.execute("INSERT INTO invites VALUES(?,?,?)", (u["token_hash"], uid, u.get("expires")))


def grant(db, role="reader", roots=()):
    uid = "u" + secrets.token_hex(16)
    u = dict(id=uid, name="Pending", guest=False, role=role, roots=list(roots),
             token_hash=digest(secret()), color="#1c7ed6", revoked=False, spent=True, start=None)
    db.execute("INSERT INTO grants VALUES(?,?,?)", (uid, u["token_hash"], json.dumps(u)))
    enroll(db, u)
    return uid


def active(u):
    return not u["revoked"] and (not u.get("expires") or u["expires"] > time.time())


def settings(db, uid):
    row = db.execute("SELECT renamed,left_month,preferences FROM account_settings WHERE uid=?", (uid,)).fetchone()
    return (row[0], row[1], json.loads(row[2])) if row else (None, None, {})


def person(db, uid):
    row = db.execute("""SELECT profile,handle,display_name,test,ai FROM accounts JOIN grants ON uid=id
                        WHERE id=? AND NOT disabled AND NOT deleted AND handle IS NOT NULL""", (uid,)).fetchone()
    if not row:
        return
    profile, handle, name, test, ai = row
    u = json.loads(profile)
    # Check the stored profile before replacing its role with the scoped grant.
    import features
    if u.get('id') != uid or not active(u) or ai or features.identity(u).ai:
        return
    roles = dict(db.execute("SELECT project,role FROM roles WHERE uid=?", (uid,)))
    import wlf
    if roles.get(wlf.LABEL) == "author":
        roles.update(dict.fromkeys(wlf.SECTIONS, "author"))
    blocked = [r[0] for r in db.execute("SELECT project FROM paper_blocks WHERE uid=?", (uid,))]
    if wlf.LABEL in blocked:
        blocked.extend(wlf.SECTIONS)
    # For unscoped calls never infer site authority from a paper role.
    # Maintaining a standalone project grants no platform or manuscript authority.
    editor_roles = {k: v for k, v in roles.items() if not k.startswith("project:")}
    role = "author" if editor_roles and set(editor_roles.values()) <= {"maintainer", "author"} else (
        "reviewer" if "reviewer" in roles.values() else "co_writer" if "co_writer" in roles.values() else "reader")
    u.update(account=handle, name=name, test=bool(test), blocked_papers=blocked,
             test_account=bool(test), role=role, roots=list(roles), roles=roles)
    prefs = settings(db, uid)[2]
    u["quiet"] = [k for k in ("mention", "reply") if prefs.get("quiet_" + k)]
    return u


def scope(user, project):
    """Project authority is request-local. Never trust a client-supplied role."""
    if user.get("account"):
        roles = user["roles"]
        role = roles.get(project, roles.get("*", "reader"))
        user["role"] = "author" if role == "maintainer" else role
    return user


def public(value, size):
    if len(value) > size or re.search(r'[<>@/\\\x00-\x1f\x7f-\x9f\u2028-\u202e\u2066-\u2069]|\b[A-Z]+-\d+\b|\b[ucsx][0-9a-f]{6,}\b|\b[0-9a-f]{7,40}\b', value, re.I):
        raise Refused
    return value.strip()


def biography(value):
    return public(" ".join(value.splitlines()), 600)


def valid_handle(handle):
    return (HANDLE.fullmatch(handle) and not handle.endswith("-")
            and not re.fullmatch(r"[ucsx][0-9a-f]{6,}|[a-z]+-[0-9]+|[0-9a-f]{7,}", handle))


def public_projects(db, uid):
    return sorted(public_roles(db, uid))


def public_roles(db, uid):
    """Only mapped grants can supply profile roles, never request fields."""
    projects = {}
    for label, role in db.execute("SELECT project,role FROM roles WHERE uid=?", (uid,)):
        slug = PUBLIC_PROJECTS.get(label)
        if (role != "reader" and slug and "wlf" not in (label+slug).lower()
                and re.fullmatch(r"[a-z][a-z0-9-]*", slug) and (ROOT/"site/projects"/slug).is_dir()):
            projects[slug] = role
    return projects


def normalize_code(value):
    return "".join(value.upper().split()).replace("-", "")


def recovery_code():
    # 28 symbols, each selected independently from 32, grouped for transcription.
    alphabet = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
    return "-".join("".join(secrets.choice(alphabet) for _ in range(4)) for _ in range(7))


def reset(db, uid, password):
    if not MIN_PASSWORD <= len(password) <= 256:
        raise Refused
    return _rotate(db, uid, encode(password))


def _rotate(db, uid, encoded):
    db.execute("INSERT OR REPLACE INTO credentials VALUES(?,?)", (uid, encoded))
    for table in ("sessions", "recovery", "invites"):
        db.execute(f"DELETE FROM {table} WHERE uid=?", (uid,))
    codes = [recovery_code() for _ in range(8)]
    db.executemany("INSERT INTO recovery VALUES(?,?)", [(digest(normalize_code(c)), uid) for c in codes])
    return codes


def claim_page(db, uid, handle):
    import yaml
    if not valid_handle(handle):
        raise Refused
    path = account_names.ROOT / "site/people" / (handle + ".yml")
    if not account_names.owns(db, uid, handle) or path.is_symlink() or not path.is_file():
        raise Refused
    page = yaml.safe_load(path.read_text())
    if page.get("id") != handle or page.get("platform_account"):
        raise Refused
    db.execute("""UPDATE accounts SET about=coalesce(nullif(about,''),?),
                  about_fa=coalesce(nullif(about_fa,''),?) WHERE id=?""",
               (biography(page.get("about", "")), biography(page.get("about_fa", "")), uid))
    return page


class NameTaken(Refused):
    pass


def provision(db, uid, handle, display_name, password, test=False):
    name = public(display_name, 40)
    if not name:
        raise Refused("name")
    if not account_names.reserve(db, uid, name):
        if db.execute("SELECT 1 FROM reservations WHERE skeleton=?", (account_names.skeleton(name),)).fetchone():
            raise NameTaken("name")
        raise Refused("name")
    if not valid_handle(handle) or not account_names.reserve(db, uid, handle, handle=True):
        raise Refused("handle")
    if account_names.owns(db, uid, handle):
        claim_page(db, uid, handle)
    if not db.execute("""UPDATE accounts SET handle=?, display_name=?, login_name=?, test=max(test,?),dirty=1
                       WHERE id=? AND handle IS NULL""",
                      (handle, name, account_names.login_key(name), int(test), uid)).rowcount:
        raise Refused
    u = person(db, uid)
    if not u or u["account"] != handle:
        raise Refused
    old = json.loads(db.execute("SELECT profile FROM grants WHERE uid=?", (uid,)).fetchone()[0])
    old.update(roles=u["roles"], name=u["name"], account=handle, test=u["test"], test_account=u["test"], spent=True, token_hash=digest(secret()))
    db.execute("UPDATE grants SET invite=?,profile=? WHERE uid=?", (old["token_hash"], json.dumps(old), uid))
    return reset(db, uid, password)


def throttle(db, key, limit, backoff=False, *, cost=1, period=None):
    """Fixed client ceiling, escalating retry delay only within a client/name pair."""
    now = time.time()
    db.execute("DELETE FROM attempts WHERE until<=?", (now,))
    count, blocked = db.execute("""INSERT INTO attempts VALUES(?,?,?,0) ON CONFLICT(key)
                                  DO UPDATE SET count=count+excluded.count RETURNING count,blocked""",
                                (key, cost, now+(period or WINDOW))).fetchone()
    if not backoff:
        return count <= limit
    if blocked > now:
        return False
    if count >= limit:
        delay = min(WINDOW, 30 * 2**min(6, count-limit))
        db.execute("UPDATE attempts SET blocked=? WHERE key=?", (now+delay, key))
    return True


def _reserve(db, action, handle, form, client):
    if (len(handle) > 160 or len(form.get("password", "")) > 256
            or len(form.get("code", "")) > 128
            or not throttle(db, action + ":all", LOGIN_TRIES)):
        return None
    # The profile address and pen name spend one account budget even
    # across clients. Keep recovery independent from password failures.
    row = db.execute("SELECT id FROM accounts WHERE handle=? OR login_name=?", (handle, handle)).fetchone()
    target = "id:" + row[0] if row else "unknown:" + handle
    subject = hmac.digest(ATTEMPT_KEY, (action + ":" + target).encode(), "sha256").hex()
    if not throttle(db, subject, SUBJECT_TRIES):
        return None
    key = digest(client + ":" + subject)
    if throttle(db, key, MAX_TRIES, backoff=True):
        return subject, key


def _credential(db, handle):
    return db.execute("""SELECT uid,password,pending FROM credentials JOIN accounts ON uid=id
                         WHERE handle=? OR login_name=?""", (handle, handle)).fetchone()


class _Attempt(NamedTuple):
    count: int
    until: float
    blocked: float


def _attempts(db, keys):
    return {key: _Attempt(count, until, blocked) for key, count, until, blocked in db.execute(
        "SELECT key,count,until,blocked FROM attempts WHERE key IN (?,?,?,?)", keys)}


def login(transaction, form, cookie, ip):
    """Charge before expensive work. Bind the result to the original account and limits."""
    handle = account_names.login_key(form.get("handle", ""))
    password = form.get("password", "")
    client = client_key(ip)
    with transaction() as db:
        if not throttle(db, client, CLIENT_TRIES):
            return None
        reserved = _reserve(db, "login", handle, form, client)
        if not reserved:
            return None
        subject, pair = reserved
        keys = (client, "login:all", subject, pair)
        before = _attempts(db, keys)
        row = _credential(db, handle)

    if not row or not row[1]:
        encode(password)  # pay the same KDF cost even for a missing handle
        return None
    uid, stored, pending = row
    if not matches(password, stored):
        return None
    if pending:
        if not MIN_PASSWORD <= len(password) <= 256:
            return None
        replacement = encode(password)

    with transaction() as db:
        if _credential(db, handle) != row or not person(db, uid):
            return None
        current = _attempts(db, keys)
        now = time.time()
        # A later request may have exhausted a shared budget or triggered
        # backoff. The request that set its own backoff is still admissible.
        if (any(k not in current or k not in before or current[k].until != before[k].until
                or current[k].until <= now for k in keys)
                or current[client].count > CLIENT_TRIES or current["login:all"].count > LOGIN_TRIES
                or current[subject].count > SUBJECT_TRIES
                or current[pair].blocked != before[pair].blocked):
            return None
        # Never clear failures charged while this verification was running.
        for key in reserved:
            if current[key] == before[key]:
                db.execute("DELETE FROM attempts WHERE key=?", (key,))
        codes = _rotate(db, uid, replacement) if pending else []
        return _session(db, uid, cookie, form.get("remember") == "yes", codes)


def submit(db, action, form, cookie, ip, *, mode=None, nonce="", errors=None):
    """Commit counters even on failure. Roll back every other failed mutation."""
    if action == "login":
        # Callers already inside their own transaction keep ownership of it.
        return login(lambda: nullcontext(db), form, cookie, ip)
    handle = account_names.login_key(form.get("handle", ""))
    client = client_key(ip)
    mode = SIGNUP if mode is None else mode
    if action == "signup":
        if (mode not in ("open", "invite")
                or not throttle(db, "signup:" + client, SIGNUP_CLIENT)
                or not throttle(db, "signup:all", SIGNUP_GLOBAL)
                or (mode == "open" and not solved(db, nonce, form))):
            return None
    if action not in ("logout", "everywhere") and not throttle(db, client, CLIENT_TRIES):
        return None
    key = None
    if action == "recover":
        reserved = _reserve(db, action, handle, form, client)
        if not reserved:
            return None
        subject, key = reserved
    elif action in ("password", "delete"):
        key = digest("current:" + cookie)
        if not throttle(db, key, MAX_TRIES, backoff=True):
            return None
    db.execute("SAVEPOINT change")
    try:
        result = change(db, action, form, cookie, handle, mode)
        if key:
            db.execute("DELETE FROM attempts WHERE key=?", (key,))
        if action == "recover":
            db.execute("DELETE FROM attempts WHERE key=?", (subject,))
    except Refused as exc:
        db.execute("ROLLBACK TO change")
        if isinstance(exc, NameTaken) and action == "signup" and mode == "open":
            db.execute("RELEASE change")
            raise
        if errors is not None and action in ("profile", "signup"):
            errors.append(str(exc))
        result = None
    db.execute("RELEASE change")
    return result


def change(db, action, f, cookie, handle, mode):
    codes = []
    password = f.get("password", "")
    persistent = False
    if action == "signup":
        code = f.get("invite", "").strip()
        row = db.execute("SELECT uid FROM invites WHERE digest=? AND (expires IS NULL OR expires>?)",
                         (digest(code), time.time())).fetchone()
        if not row and (code or mode != "open"):
            raise Refused
        uid = row[0] if row and row[0] else grant(db)
        codes = provision(db, uid, handle, f.get("name", ""), password)
        db.execute("UPDATE accounts SET created=? WHERE id=?", (time.time(), uid))
        if not row:
            db.execute("INSERT INTO self_registered(uid) VALUES(?)", (uid,))
        db.execute("DELETE FROM invites WHERE digest=?", (digest(code),))
    elif action == "recover":
        row = _credential(db, handle)
        uid = row[0] if row else ""
        hashed = digest(normalize_code(f.get("code", "")))
        found = db.execute("SELECT digest FROM recovery WHERE uid=? AND digest=?", (uid, hashed)).fetchone()
        valid = hmac.compare_digest(hashed, found[0] if found else "0"*64) and bool(found)
        if not valid or not person(db, uid):
            raise Refused
        codes = reset(db, uid, password)
    else:
        row = db.execute("""SELECT uid,password,persistent,pending FROM sessions JOIN credentials USING(uid)
                           JOIN accounts ON id=uid WHERE digest=? AND expires>?""",
                         (digest(cookie), time.time())).fetchone()
        if not row or not (u := person(db, row[0])):
            raise Refused
        uid, stored, persistent, pending = row
        if action in ("logout", "everywhere"):
            db.execute("DELETE FROM sessions WHERE uid=?" if action == "everywhere" else
                       "DELETE FROM sessions WHERE digest=?", (uid if action == "everywhere" else digest(cookie),))
            return "", []
        if pending:
            if action != "confirm" or f.get("saved") != "yes":
                raise Refused
            db.execute("UPDATE accounts SET pending=0 WHERE id=?", (uid,))
        elif action == "profile":
            name = public(f.get("name", ""), 40)
            renamed, _, prefs = settings(db, uid)
            if name != u["name"]:
                now = time.time()
                if renamed is not None and now < renamed + RENAME_INTERVAL:
                    raise Refused("cooldown")
                if not account_names.reserve(db, uid, name):
                    raise Refused("name")
                renamed = now
            if f.get("settings") == "yes":
                prefs = {key: f.get(key) == "yes" for key in (
                    "en", "fa", "hide_comments", "hide_active", "hours", "finances",
                    "quiet_mention", "quiet_reply")}
            db.execute("""INSERT INTO account_settings(uid,renamed,preferences) VALUES(?,?,?)
                          ON CONFLICT(uid) DO UPDATE SET renamed=excluded.renamed,
                          preferences=excluded.preferences""", (uid, renamed, json.dumps(prefs)))
            email = f.get("email") if EMAIL else None
            if email and (len(email) > 254 or not re.fullmatch(r"[^\s@]+@[^\s@]+", email)):
                raise Refused
            db.execute("""UPDATE accounts SET display_name=?,login_name=?,about=?,about_fa=?,
                       email=CASE WHEN ? THEN nullif(?,'') ELSE email END,listed=?,dirty=1 WHERE id=?""",
                       (name, account_names.login_key(name), biography(f.get("about","")),
                        biography(f.get("about_fa","")), EMAIL and "email" in f, email, int(f.get("unlisted") != "yes"), uid))
            profile = json.loads(db.execute("SELECT profile FROM grants WHERE uid=?", (uid,)).fetchone()[0])
            profile["name"] = name
            db.execute("UPDATE grants SET profile=? WHERE uid=?", (json.dumps(profile), uid))
        elif action in ("delete", "password") and matches(f.get("current", ""), stored):
            if action == "delete":
                if f.get("credit") not in ("keep", "former") or f.get("name") != u["name"]:
                    raise Refused
                name = u["name"] if f["credit"] == "keep" else FORMER
                if db.execute("SELECT 1 FROM sqlite_master WHERE name='reviewer_applications'").fetchone():
                    db.execute("DELETE FROM reviewer_applications WHERE uid=?", (uid,))
                for table in ("credentials", "sessions", "roles", "recovery", "invites"):
                    db.execute(f"DELETE FROM {table} WHERE uid=?", (uid,))
                db.execute("""UPDATE accounts SET disabled=1,deleted=1,dirty=1,email=NULL,
                    display_name=?,login_name=NULL,about='',about_fa='',listed=0 WHERE id=?""", (name, uid))
                db.execute("INSERT OR REPLACE INTO account_settings(uid,left_month,cleanup_pending) VALUES(?,?,1)",
                           (uid, time.strftime("%Y-%m", time.gmtime())))
                stub = dict(id=uid, name=name, revoked=True, role="reader", roots=[], token_hash=digest(secret()),
                            test=u["test"], test_account=u["test"])
                db.execute("UPDATE grants SET invite=?,profile=? WHERE uid=?", (stub["token_hash"], json.dumps(stub), uid))
                return "", []
            codes = reset(db, uid, password)
        else:
            raise Refused
    return _session(db, uid, cookie, persistent, codes)


def _session(db, uid, cookie, persistent, codes):
    if codes:
        db.execute("UPDATE accounts SET pending=1 WHERE id=?", (uid,))
    db.execute("DELETE FROM sessions WHERE digest=? OR expires<=?", (digest(cookie), time.time()))
    token = secret()
    ttl = REMEMBER_TTL if persistent else TTL
    db.execute("""DELETE FROM sessions WHERE uid=? AND rowid NOT IN
                  (SELECT rowid FROM sessions WHERE uid=? ORDER BY rowid DESC LIMIT ?)""",
               (uid, uid, SESSION_LIMIT - 1))
    db.execute("INSERT INTO sessions VALUES(?,?,?,?)", (digest(token), uid, time.time()+ttl, persistent))
    return token, codes
