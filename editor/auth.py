"""Invite links, sessions and roles for the OSOS editor (stdlib only). Used by server.py and tools/invite.py.

State lives in editor/users.local.json (git-ignored, mode 600): users with a HASHED invite token, and sessions with
HASHED cookie values. A token or cookie value is never stored in clear and never logged.
Roles: author (everything), reviewer (comments, replies, resolve, suggestions only; limited to the roots listed for her).
"""
import fcntl, hashlib, json, os, secrets, time
from contextlib import contextmanager
from pathlib import Path
import pseudonym

HERE = Path(__file__).resolve().parent
USERS = Path(os.environ.get("OSOS_EDITOR_USERS", HERE / "users.local.json"))
ROLES = ("author", "reviewer")
COLORS = ["#d9480f", "#1c7ed6", "#2f9e44", "#ae3ec9", "#e8590c", "#0c8599", "#c2255c", "#5f3dc4"]
SESSION_DAYS = 90


def h(s):
    return hashlib.sha256(s.encode()).hexdigest()


@contextmanager
def locked():
    lock = USERS.with_suffix(".lock")
    lock.touch(mode=0o600, exist_ok=True)
    with open(lock) as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def load():
    try:
        return json.loads(USERS.read_text())
    except FileNotFoundError:
        return {"users": {}, "sessions": {}}


def save(d):
    tmp = USERS.with_suffix(".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(d, f, indent=1)
    os.replace(tmp, USERS)
    os.chmod(USERS, 0o600)


def create_guest(role="reviewer", roots=None, start=None, real=None, token=None, bundle=False, expires=None, sandbox=False, question=None):
    """A guest: no real name needed. Her pseudonym is made per project by pseudonym.py when she first appears there.
    expires (epoch seconds): the guest and her sessions stop working then (sandbox guests, see sandbox.py)."""
    return create(real or "Guest", role, roots=roots or [], start=start, guest=True, token=token, bundle=bundle, expires=expires, sandbox=sandbox, question=question)


def is_real_author(u):
    return u.get("role") == "author" and not u.get("guest") and not u.get("sandbox")


def pseudonym_of(u, project):
    """Pseudonym of a user in a project (one per person per project; see pseudonym.py). The author (not a guest) has ONE pen name,
    the one of the site's data/profile.yml, in every blind project, so the editor and the site name the same person the same way."""
    if is_real_author(u):
        pen = pseudonym.author_pen()
        if pen:
            return pen
    return pseudonym.get(project, u["id"])


def pseudonym_peek(u, project):
    if is_real_author(u):
        pen = pseudonym.author_pen()
        if pen:
            return pen
    return pseudonym.peek(project, u["id"])


def create(name, role, roots=None, start=None, guest=False, token=None, bundle=False, expires=None, sandbox=False, question=None):
    """New invite. Returns (user id, token). The token is shown once by the caller and is not recoverable."""
    name = " ".join((name or "").replace("<", "").replace(">", "").split())[:60]
    if not name or role not in ROLES:
        raise ValueError("name and a role (author or reviewer) are required")
    token = token or secrets.token_urlsafe(16)  # 128 random bits (a bundle link, R4, brings its own: the same token opens the ideas workspace)
    with locked():
        d = load()
        uid = "u" + secrets.token_hex(3)
        d["users"][uid] = {"id": uid, "name": name, "role": role, "guest": guest, "bundle": bundle, "roots": roots or (["*"] if role == "author" else []),
                           "color": COLORS[len(d["users"]) % len(COLORS)], "start": start, "token_hash": h(token), "revoked": False, "expires": expires, "sandbox": sandbox, "question": " ".join(str(question or "").split())[:200] or None,
                           "created": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "last_seen": None}
        save(d)
    return uid, token


def expired(u):
    return bool(u.get("expires")) and u["expires"] < time.time()


def revoke(uid):
    with locked():
        d = load()
        if uid not in d["users"]:
            return False
        d["users"][uid]["revoked"] = True
        d["sessions"] = {k: v for k, v in d["sessions"].items() if v["uid"] != uid}
        save(d)
    return True


def listing():
    return [{k: u.get(k) for k in ("id", "name", "guest", "role", "roots", "revoked", "created", "last_seen")} for u in load()["users"].values()]


def redeem(token):
    """Invite token -> (user, session cookie value) or (None/revoked user, None)."""
    with locked():
        d = load()
        th = h(token or "")
        for u in d["users"].values():
            if secrets.compare_digest(u["token_hash"], th):
                if u["revoked"] or expired(u):
                    return u, None
                cookie = secrets.token_urlsafe(32)
                d["sessions"][h(cookie)] = {"uid": u["id"], "exp": min(time.time() + SESSION_DAYS * 86400, u.get("expires") or 1e18)}
                u["last_seen"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
                now = time.time()
                d["sessions"] = {k: v for k, v in d["sessions"].items() if v["exp"] > now}
                save(d)
                return u, cookie
    return None, None


_cache = {"mtime": 0, "data": None}


def user_for_cookie(cookie):
    if not cookie:
        return None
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
