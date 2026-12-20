"""Opt-in local editor rehearsal. Run as a standalone process."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
import io
import json
import math
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import time
from urllib.parse import urlsplit
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "editor"))
PASSWORD = "load fixture only 12345"
DOC = "digital-democracy-iran.md.orig"
SPACE = dict(slug="study", doc=DOC.removesuffix(".orig"), released_version=1)


def report(name, samples, errors, start):
    times = sorted(samples)
    def pct(q):
        return round(times[math.ceil(q * len(times))-1] * 1000, 1) if times else None
    print(name, len(times), "ok", dict(errors), "p50/p95 ms", pct(.5), pct(.95),
          "wall s", round(time.monotonic()-start, 3), flush=True)


def phase(name, indices, operation, workers=16):
    start = time.monotonic()
    def attempt(i):
        before = time.monotonic()
        try:
            return operation(i), time.monotonic()-before, None
        except sqlite3.OperationalError as e:
            return None, None, e.sqlite_errorname
        except Exception as e:
            return None, None, type(e).__name__
    with ThreadPoolExecutor(workers) as pool:
        results = list(pool.map(attempt, indices))
    errors = Counter(e for _, _, e in results if e)
    report(name, [t for _, t, e in results if not e], errors, start)
    return [v for v, _, _ in results]


@contextmanager
def memory():
    # Separate connections and normal SQLite busy timeout, no disk or shared cache.
    uri = "file:/load01?vfs=memdb"
    connect = sqlite3.connect
    with closing(connect(uri, uri=True)), patch.object(sqlite3, "connect",
            lambda path, **kw: connect(uri, **kw)):
        yield


def run(n):
    import accounts, identity, auth, writing
    print(n, "accounts", "argon2" if identity.PasswordHasher else "scrypt", flush=True)
    with accounts.connect(write=True) as db:
        accounts.initialize(db)
        identity.upgrade(db)
        encoded = identity.encode(PASSWORD)
        for i in range(n):
            role = "co_writer" if i < 20 else "reviewer"
            uid = identity.grant(db, role, ["Paper"])
            name = f"reader{i}"
            db.execute("UPDATE accounts SET handle=?,display_name=?,login_name=? WHERE id=?",
                       (name, name, name, uid))
            db.execute("INSERT INTO credentials VALUES(?,?)", (uid, encoded))
            if i < 20:
                db.execute("INSERT INTO paper_invitations VALUES(?,NULL,?,'Paper',?,0,NULL)",
                           (name, uid, role))
                writing.invite(db, "Paper", SPACE, "Draft", name)

    def login(i):
        with accounts.account_write("login") as db:
            if db is None:
                raise OverflowError("login queue full")
            result = identity.submit(db, "login", dict(handle=f"reader{i}", password=PASSWORD),
                                     "", f"192.0.2.{i+1}")
            if not result:
                raise ValueError
            return result[0]

    sessions = phase("login", range(n), login)
    missing = [i for i, session in enumerate(sessions) if not session]
    for i, value in zip(missing, phase("retry", missing, login, 1)):
        sessions[i] = value

    def lookup(i):
        user = auth.user_for_cookie(sessions[i])
        if not user or user["account"] != f"reader{i}":
            raise ValueError
        return user

    users = phase("session", range(n), lookup)
    if not all(users):
        raise RuntimeError("session check failed")
    if missing and os.getenv("OSOS_LOGIN_QUEUE") == "1":
        raise RuntimeError("queued sign-ins needed retries")
    return sessions


def sockets(store, sessions):
    import account_ui, server, writing
    room = writing.room_id("Paper", SPACE, "Draft")
    handler = server.make_handler(store, 0, "fixture.invalid")
    modules = Path(os.environ.get("LOAD_MODULES", ROOT / "editor/node_modules")).resolve()
    env = dict(PATH=os.environ["PATH"], LOAD_MODULES=str(modules))
    with subprocess.Popen(["node", ROOT / "tests/load01.mjs"], env=env,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as node:
        try:
            print(json.dumps(dict(room=room, cookies=[account_ui.SESSION+"="+s for s in sessions[:20]])),
                  file=node.stdin, flush=True)
            for line in node.stdout:
                message = json.loads(line)
                if "joins" in message:
                    text = message["text"]
                    assert text == store.collab_load(room)["text"]
                    assert all(text.count(f"[{i}]") == 1 for i in range(20))
                    for key in ("joins", "syncs"):
                        values = sorted(message[key])
                        print(key, "20 ok p50/p95 ms", round(values[9], 1), round(values[18], 1))
                    print("save ms", round(message["saved"], 1))
                    return
                url = urlsplit(message["url"])
                assert url.path.startswith("/api/collab/")
                body = message.get("body", "")
                method = "POST" if body else "GET"
                header = ("Cookie: " + message["cookie"] if message.get("cookie")
                          else "X-Collab-Secret: fixture")
                req = (f"{method} {url.path}?{url.query} HTTP/1.0\r\nHost: 127.0.0.1:0\r\n"
                       f"{header}\r\nContent-Length: {len(body.encode())}\r\n\r\n{body}")
                h = handler.__new__(handler)
                h.rfile, h.wfile = io.BytesIO(req.encode()), io.BytesIO()
                h.client_address = ("127.0.0.1", 1)
                h.handle_one_request()
                headers, payload = h.wfile.getvalue().split(b"\r\n\r\n")
                if headers.split()[1] != b"200":
                    raise RuntimeError((url.path, headers.split()[1]))
                print(json.dumps(json.loads(payload)), file=node.stdin, flush=True)
            raise RuntimeError("relay failed")
        finally:
            if node.poll() is None:
                node.kill()


def workload(sessions):
    import accounts, auth, comments, contributions, proposals, server
    store = object.__new__(server.Store)
    main = ROOT / "tests/fixtures/proposals"
    space = dict(SPACE, main=main, label="Paper", kind="paper", docs=[SPACE["doc"]])
    store.roots = {"Paper": main}
    store.proposals = dict(spaces={"Paper": space})
    store.cfg = dict(features=dict(co_writers=True))
    store.copies, store.projects = {}, {}
    store.private, store.blind, store.paper_labels = set(), set(), {"Paper"}
    store.secret, store.collab_port = "fixture", 0
    store.privacy_ready = lambda: True
    store.privacy_warn = lambda text: False
    sockets(store, sessions)

    def user(i):
        return auth.user_for_cookie(sessions[i])

    def read(i):
        assert "Paper" in dict(contributions.papers(store, user(i)))
        return subprocess.check_output(["git", "-C", main, "show", "HEAD:./" + DOC], text=True)

    indices = range(len(sessions))
    texts = phase("paper", indices, read)
    assert all(texts) and len(set(texts)) == 1
    text = texts[0]
    rows = comments.paragraphs(text)

    def propose(i):
        person = user(i)
        changes = proposals.units(text, text.replace("Can people", "Could people", 1), store.plain)
        assert changes
        with accounts.connect(write=True) as db:
            return contributions.admit(db, person, "Paper", "proposal",
                                       dict(changes=changes), server.Api)

    def comment(i):
        data = dict(action="create", paragraph=rows[0]["id"], text=f"Check wording {i}")
        return contributions.comments(store, user(i), "Paper", rows, data, True, server.Api)

    for name, operation in [("proposal", propose), ("comment", comment)]:
        results = phase(name, indices, operation)
        assert all(result and result[1] for result in results)
        with accounts.connect() as db:
            assert db.execute("SELECT count(DISTINCT uid) FROM intake WHERE kind=? AND state='held'",
                              (name,)).fetchone()[0] == len(sessions)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--memory", action="store_true")
    args = parser.parse_args()
    if not args.memory:
        parser.error("pass --memory to run the rehearsal")
    os.environ.update(OSOS_EDITOR_DB="fixture.db", OSOS_EDITOR_USERS=os.devnull,
                      OSOS_PRIVACY_LISTS=os.devnull)
    for n in (50, 200):
        with memory():
            workload(run(n))
