"""Invite links, sessions and roles for the OSOS editor (stdlib only). Used by server.py and tools/invite.py.

Without OSOS_EDITOR_DB only explicit JSON test fixtures are supported. Users have a hashed invitation and sessions with
HASHED cookie values. A token or cookie value is never stored in clear and never logged.
Roles: author (everything), reviewer (comments, replies, resolve, suggestions only; limited to the roots listed for her).
"""
import fcntl, hashlib, json, os, secrets, time
from contextlib import contextmanager
from pathlib import Path
import pseudonym
import accounts

HERE = Path(__file__).resolve().parent
USERS = Path(os.environ.get("OSOS_EDITOR_USERS", HERE / "users.local.json"))
ROLES = ("author", "reviewer")
COLORS = ["#d9480f", "#1c7ed6", "#2f9e44", "#ae3ec9", "#e8590c", "#0c8599", "#c2255c", "#5f3dc4"]
SESSION_DAYS = 90


def h(s):
    return hashlib.sha256(s.encode()).hexdigest()


@contextmanager
def locked():
    fixture_only()
    lock = USERS.with_suffix(".lock")
    lock.touch(mode=0o600, exist_ok=True)
    with open(lock) as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def fixture_only():
    # Accounts are off until the author approves the private migration (docs/system/accounts.md).
    # Until then the existing invite store keeps working exactly as before; OSOS_EDITOR_STRICT=1 restores the refusal.
    if os.getenv("OSOS_EDITOR_STRICT") == "1" and USERS.resolve() == (HERE / "users.local.json").resolve():
        raise RuntimeError("Set OSOS_EDITOR_DB or point OSOS_EDITOR_USERS at a JSON test fixture")


def load():
    if accounts.DB:
        with accounts.connect() as db:
            return accounts.snapshot(db)
    fixture_only()
    try:
        return json.loads(USERS.read_text())
    except FileNotFoundError:
        return {"users": {}, "sessions": {}}


def _save_json(d):
    tmp = USERS.with_suffix(".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(d, f, indent=1)
    os.replace(tmp, USERS)
    os.chmod(USERS, 0o600)


@contextmanager
def edit():
    if accounts.DB:
        with accounts.edit() as data:
            yield data
    else:
        with locked():
            data = load()
            yield data
            if data != load():
                _save_json(data)


def test_account(user):
    """Recognize only scoped reviewer grants, including the two original fixtures."""
    if user and user.get("account"):
        return bool(user.get("test"))
    return bool(user and user.get("role") == "reviewer" and not user.get("guest")
                and not user.get("bundle") and user.get("roots") == ["Open science paper"]
                and (user.get("test_account") or user.get("name") in {"Linden Dunmore", "Mira Halloway"}))


def sign_out(cookie):
    if cookie:
        with edit() as data:
            data["sessions"].pop(h(cookie), None)


def renew(uid, *, test_only=False):
    """Operator issues a replacement single-use invitation for the same pen."""
    if not accounts.DB and not test_only:
        raise ValueError("Renewal requires SQLite")
    with edit() as data:
        u = data["users"].get(uid)
        if (test_only and not test_account(u)) or not u or u["revoked"] or expired(u) or u.get("bundle"):
            raise ValueError("Cannot renew this invitation")
        token = secrets.token_urlsafe(32)
        u.update(token_hash=h(token), spent=False)
        data["sessions"] = {k: v for k, v in data["sessions"].items() if v["uid"] != uid}
        return token


def issue_agent(project, model, expires, budget):
    if not accounts.DB or not project or project == "*" or not model or expires <= time.time() or not isinstance(budget, int) or budget < 1:
        raise ValueError("Expected SQLite and a scoped, expiring draft grant")
    aid, key = "a" + secrets.token_hex(16), "agent." + secrets.token_urlsafe(32)
    with accounts.connect(write=True) as db:
        db.execute("INSERT INTO agents VALUES(?,?,?,?,?,?,0)", (aid, h(key), project, model, expires, budget))
    return aid, key


def revoke_agent(aid):
    with accounts.connect(write=True) as db:
        return bool(db.execute("UPDATE agents SET revoked=1 WHERE id=?", (aid,)).rowcount)


def clean_question(question):
    """The author's one question to an invited reviewer; empty and placeholder words ('null', 'none') mean no question."""
    text = " ".join(str(question or "").split())[:200]
    return None if text.lower() in ("", "null", "none", "undefined", "nan") else text


def create_guest(role="reviewer", roots=None, start=None, real=None, token=None, bundle=False, expires=None, sandbox=False, question=None, note=None):
    """A guest: no real name needed. Her pseudonym is made per project by pseudonym.py when she first appears there.
    expires (epoch seconds): the guest and her sessions stop working then (sandbox guests, see sandbox.py)."""
    return create(real or "Guest", role, roots=roots or [], start=start, guest=True, token=token, bundle=bundle, expires=expires, sandbox=sandbox, question=question, note=note)


def is_real_author(u):
    if u.get("account") and u.get("roles", {}).get("*") not in ("maintainer", "author"):
        return False
    return u.get("role") == "author" and not u.get("guest") and not u.get("sandbox")


def pseudonym_of(u, project):
    """Pseudonym of a user in a project (one per person per project; see pseudonym.py). The author (not a guest) has ONE pen name,
    the one of the site's data/profile.yml, in every blind project, so the editor and the site name the same person the same way."""
    if u.get("account"):
        return u["name"]
    if is_real_author(u):
        pen = pseudonym.author_pen()
        if pen:
            return pen
    return pseudonym.get(project, u["id"])


def pseudonym_peek(u, project):
    if u.get("account"):
        return u["name"]
    if is_real_author(u):
        pen = pseudonym.author_pen()
        if pen:
            return pen
    return pseudonym.peek(project, u["id"])


def create(name, role, roots=None, start=None, guest=False, token=None, bundle=False, expires=None, sandbox=False, question=None, note=None, *, single_use=False):
    """New invite. Returns (user id, token). The token is shown once by the caller and is not recoverable."""
    name = " ".join((name or "").replace("<", "").replace(">", "").split())[:60]
    if not name or role not in ROLES:
        raise ValueError("name and a role (author or reviewer) are required")
    token = token or secrets.token_urlsafe(16)  # 128 random bits (a bundle link, R4, brings its own: the same token opens the ideas workspace)
    with edit() as d:
        if single_use:
            for existing in d["users"].values():
                if existing["token_hash"] == h(token):
                    if existing.get("single_use") and existing["roots"] == roots and existing["role"] == role:
                        return existing["id"], token
                    raise ValueError("Invitation conflict")
        uid = "u" + secrets.token_hex(16 if accounts.DB else 3)
        d["users"][uid] = {"id": uid, "name": name, "role": role, "guest": guest, "bundle": bundle, "roots": roots or (["*"] if role == "author" else []),
                           "color": COLORS[len(d["users"]) % len(COLORS)], "start": start, "token_hash": h(token), "revoked": False, "expires": expires, "sandbox": sandbox, "question": clean_question(question),
                           "created": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "last_seen": None}
        if single_use:
            d["users"][uid]["single_use"] = True
        if guest and note is not None:
            d["users"][uid]["note"] = note
    return uid, token


def expired(u):
    return bool(u.get("expires")) and u["expires"] < time.time()


def revoke(uid):
    with edit() as d:
        if uid not in d["users"]:
            return False
        d["users"][uid]["revoked"] = True
        d["sessions"] = {k: v for k, v in d["sessions"].items() if v["uid"] != uid}
    return True


def listing():
    return [{k: u.get(k) for k in ("id", "name", "guest", "role", "roots", "revoked", "created", "last_seen")} for u in load()["users"].values()]


def redeem(token):
    """Invite token -> (user, session cookie value) or (None/revoked user, None)."""
    user, cookie, _ = open_invite(token)
    return user, cookie


def open_invite(token, current_cookie=None):
    """Return user, new cookie (None when resuming), and a public failure reason."""
    th = h(token or "")
    current = user_for_cookie(current_cookie)
    if current and secrets.compare_digest(current["token_hash"], th):
        return current, None, None
    if accounts.DB:
        cookie = secrets.token_urlsafe(32)
        user, error = accounts.redeem(th, h(cookie), SESSION_DAYS * 86400)
        return user, cookie if user else None, error
    with edit() as d:
        for u in d["users"].values():
            if secrets.compare_digest(u["token_hash"], th):
                if u["revoked"]:
                    return u, None, "revoked"
                if expired(u):
                    return u, None, "expired"
                if u.get("spent"):
                    return None, None, "used"
                if u.get("single_use"):
                    u["spent"] = True
                cookie = secrets.token_urlsafe(32)
                d["sessions"][h(cookie)] = {"uid": u["id"], "exp": min(time.time() + SESSION_DAYS * 86400, u.get("expires") or 1e18)}
                u["last_seen"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
                now = time.time()
                d["sessions"] = {k: v for k, v in d["sessions"].items() if v["exp"] > now}
                return u, cookie, None
    return None, None, "invalid"


_cache = {"mtime": 0, "data": None}


class PersonSession(dict):
    """Only constructed after a successful session lookup."""


def user_for_cookie(cookie):
    if not cookie:
        return None
    if accounts.DB:
        u = accounts.session(h(cookie))
        return None if not u or u["revoked"] or expired(u) else PersonSession(u)
    fixture_only()
    try:
        m = USERS.stat().st_mtime_ns
    except FileNotFoundError:
        return None
    if _cache["mtime"] != m:
        _cache["data"], _cache["mtime"] = load(), m
    d = _cache["data"]
    s = d["sessions"].get(h(cookie))
    if not s or s["exp"] < time.time():
        return None
    u = d["users"].get(s["uid"])
    return None if not u or u["revoked"] or expired(u) else u


def local_user():
    """The person at this computer (requests that did not come through the public proxy): the first author invite."""
    for u in load()["users"].values():
        if u["role"] == "author" and not u["revoked"]:
            return u
    return {"id": "local", "name": "Author", "role": "author", "roots": ["*"], "color": COLORS[0]}
