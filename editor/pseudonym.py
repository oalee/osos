"""One shared pseudonym generator (stdlib only): one random "Adjective Animal" name per person per project.

Used by the editor (double-blind projects), and meant for the public message box and the problem pages: call
    pseudonym.get(project, person_key)        -> "Quiet Heron"   (made on first use, the same afterwards, unique inside the project)
    pseudonym.peek(project, person_key)       -> the name or None (never creates)
    pseudonym.mapping(project)                -> {person_key: name}
`person_key` is any stable private id: the editor's user id (u1a2b3), or a random id the message box keeps for a visitor.
The mapping lives only in editor/pseudonyms.local.json (mode 600, git-ignored via /editor/*.local.*, never sent to a browser, never in Git),
next to users.local.json (override the folder with OSOS_EDITOR_USERS, as tests do). Revealing names is a separate, logged
command (tools/invite.py reveal); until then no public output may contain a real name.
"""
import fcntl, json, os, secrets
from contextlib import contextmanager
from pathlib import Path

ADJ = """Quiet Bright Amber Swift Calm Brave Gentle Silver Golden Misty Rapid Sunny Clever Mellow Hidden Wandering Ivory Crimson Velvet Lucky Nimble Patient Steady Wild Bold Cosmic Dusty Frosty Hollow Jolly Noble Rustic Solar Tidy Umber Vivid Witty Zesty Cobalt Maple Willow""".split()
ANIMAL = """Heron Otter Falcon Badger Lynx Panda Gecko Marmot Finch Walrus Ibis Koala Newt Osprey Puffin Quail Raven Stoat Tapir Vole Wombat Yak Beaver Crane Dingo Egret Ferret Gannet Hare Jackal Kestrel Lemur Magpie Narwhal Ocelot Pika Robin Salmon Toucan Weasel""".split()


def _file():
    users = os.environ.get("OSOS_EDITOR_USERS")
    base = Path(users).parent if users else Path(__file__).resolve().parent
    return base / "pseudonyms.local.json"


@contextmanager
def _locked():
    f = _file()
    lock = f.with_suffix(".lock"); lock.touch(mode=0o600, exist_ok=True)
    with open(lock) as h:
        fcntl.flock(h, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(h, fcntl.LOCK_UN)


def _load():
    try:
        return json.loads(_file().read_text())
    except FileNotFoundError:
        return {}


def _save(d):
    f = _file(); tmp = f.with_suffix(".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as h:
        json.dump(d, h, indent=1)
    os.replace(tmp, f); os.chmod(f, 0o600)


def author_pen():
    """The author's own pen name (data/profile.yml of the site, or the file named by OSOS_AUTHOR_PROFILE): the one name the author has on the site AND in the editor,
    so the same person is not two names inside one blind project. None when no profile was made."""
    p = os.environ.get("OSOS_AUTHOR_PROFILE") or str(Path(__file__).resolve().parent.parent / "data" / "profile.yml")
    try:
        for line in Path(p).read_text("utf-8").splitlines():
            if line.startswith("pseudonym:"):
                v = line.partition(":")[2].strip().strip("\"'")
                return v or None
    except OSError:
        pass
    return None


def peek(project, key):
    return _load().get(project, {}).get(key)


def mapping(project):
    return dict(_load().get(project, {}))


def get(project, key):
    with _locked():
        d = _load(); m = d.setdefault(project, {})
        if key not in m:
            taken = set(m.values()) | ({author_pen()} - {None})
            for _ in range(3000):
                n = secrets.choice(ADJ) + " " + secrets.choice(ANIMAL)
                if n not in taken:
                    break
            else:
                n = "Guest " + secrets.token_hex(3)
            m[key] = n; _save(d)
        return m[key]
