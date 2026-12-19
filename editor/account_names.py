"""Public name reservations. Linux ICU supplies Unicode confusable skeletons."""
import ctypes as c
from ctypes.util import find_library
from functools import lru_cache
import hashlib
from pathlib import Path
import unicodedata as ud

ROOT = Path(__file__).resolve().parents[1]
RESERVED = ("OSOS", "maintainer", "OSOS maintainer", "OSOS Platform", "admin", "administrator",
            "author", "owner", "AI", "AI agent", "Test account", "a former contributor", "a reviewer",
            "moderator", "support", "security", "system", "staff", "official", "OSOS support",
            "OSOS team", "OSOS admin", "OSOS security", "OSOS moderator", "OSOS editor", "root",
            "پشتیبانی", "تیم اوسوس", "مدیر اوسوس", "نگه‌دارنده", "ناظر",
            "Claude", "Fable", "Codex", "ChatGPT", "OpenAI", "Gemini", "GPT", "GPT-6", "Anthropic",
            "مدیر", "نویسنده", "مشارکت‌کنندهٔ پیشین", "اوسوس", "عامل هوش مصنوعی", "حساب آزمایشی")


@lru_cache(maxsize=1)
def icu():
    # Resolve ICU's versioned Linux symbols once. Fail closed on missing ICU.
    library = find_library("icui18n")
    if not library:
        raise RuntimeError("Account name reservations require system libicui18n")
    lib = c.CDLL(library)
    suffix = "_" + library.rsplit(".", 1)[-1]
    open_checker = getattr(lib, "uspoof_open" + suffix)
    open_checker.restype = c.c_void_p
    open_checker.argtypes = [c.POINTER(c.c_int32)]
    error = c.c_int32()
    checker = open_checker(c.byref(error))
    if error.value > 0 or not checker:
        raise RuntimeError("ICU spoof checker unavailable")
    skeleton = getattr(lib, "uspoof_getSkeletonUTF8" + suffix)
    skeleton.argtypes = [c.c_void_p, c.c_uint32, c.c_char_p, c.c_int32, c.c_char_p,
                         c.c_int32, c.POINTER(c.c_int32)]
    skeleton.restype = c.c_int32
    return checker, skeleton


def login_key(text):
    return ud.normalize("NFKC", text).casefold().translate(str.maketrans("يىك", "ییک")).strip()


def skeleton(text):
    checker, get = icu()
    key = "".join(ch for ch in ud.normalize("NFKD", login_key(text)) if ch.isalnum()).encode()
    buf, error = c.create_string_buffer(8192), c.c_int32()
    n = get(checker, 0, key, len(key), buf, len(buf), c.byref(error))
    if error.value > 0 or n >= len(buf):
        raise ValueError("Invalid name")
    return hashlib.sha256(buf.raw[:n].lower()).hexdigest()


@lru_cache(maxsize=1)
def reserved():
    import yaml
    names = list(RESERVED)
    for p in yaml.safe_load((ROOT/"site/people-of-science.yml").read_text())["people"]:
        names.extend([p["id"], *p["name"].values()])
    blocked = {skeleton(name) for name in names}
    profiles = {}
    for path in (ROOT/"site/people").glob("*.yml"):
        p = yaml.safe_load(path.read_text())
        if not p.get("platform_account"):
            handle, name = path.stem, p["display_name"]
            for key in {skeleton(handle), skeleton(name)}:
                if key in profiles or path.is_symlink() or p.get("id") != handle:
                    blocked.add(key)
                profiles[key] = (handle, name)
    for path in (ROOT/"site/people/agents").glob("*.yml"):
        agent = yaml.safe_load(path.read_text())
        blocked.update((skeleton(path.stem), skeleton(agent["display_name"])))
    return blocked, profiles


def owns(db, uid, handle):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='profile_owners'").fetchone():
        return False
    return bool(db.execute("SELECT 1 FROM profile_owners WHERE uid=? AND handle=?",
                           (uid, handle)).fetchone())


def reserve(db, uid, name, *, handle=False):
    """Retired names stay reserved, without retaining their plaintext."""
    if (not 2 <= len(name) <= 40 or not any(ch.isalpha() for ch in name)
            or any(not (ch.isalnum() or ch in " .’'-_\u200c" or ud.category(ch) in ("Mn", "Mc"))
                   for ch in name)):
        return False
    key = skeleton(name)
    blocked, profiles = reserved()
    if key in blocked:
        return False
    profile = profiles.get(key)
    if profile and (name != profile[0 if handle else 1] or not owns(db, uid, profile[0])):
        return False
    db.execute("INSERT OR IGNORE INTO reservations VALUES(?,?)", (key, uid))
    return db.execute("SELECT uid FROM reservations WHERE skeleton=?", (key,)).fetchone()[0] == uid
