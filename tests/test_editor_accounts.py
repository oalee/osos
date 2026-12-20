"""Offline editor accounts rehearsal. Uses scratch files and connected sockets only."""
import concurrent.futures
import http.client
import json
import os
from pathlib import Path
import shutil
import io
import select
import subprocess
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "editor"))
import accounts, auth, server


class Accounts(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "users.json"
        self.db = self.root / "accounts.db"
        self.enterContext(patch.dict(os.environ, OSOS_EDITOR_USERS=str(self.source), OSOS_MADE_BY="person"))
        self.enterContext(patch.object(auth, "USERS", self.source))
        self.enterContext(patch.object(accounts, "DB", None))
        self.uid, self.link = auth.create("Owner", "author", ["Paper"])
        self.rev, link = auth.create("Reader", "reviewer", ["Paper"])
        self.old = link
        self.cookie = auth.redeem(link)[1]
        self.pen = auth.pseudonym_of(auth.load()["users"][self.rev], "Paper")
        self.original = self.source.read_bytes()
        accounts.migrate(self.source, self.db)
        accounts.DB = str(self.db)
        (self.root / "a.md").write_text("Example")
        store = object.__new__(server.Store)
        store.roots = dict.fromkeys(["Paper", "Other", "WLF"], self.root)
        store.projects, store.copies, store.review_papers = {}, {}, {}
        store.paper_labels, store.blind = set(), set()
        store.collab_port = 0
        self.handler = server.make_handler(store, 0, "test.invalid")

    def request(self, path, cookie="", bearer="", body=None):
        data = b"" if body is None else json.dumps(body).encode()
        method = "GET" if body is None else "POST"
        headers = [f"{method} {path} HTTP/1.0", "Host: localhost:0", "Origin: http://localhost:0", "Content-Type: application/json", "X-OSOS-Editor: 1",
                   f"Content-Length: {len(data)}"]
        if cookie:
            headers.append(f"Cookie: osos_ed={cookie}")
        if bearer:
            headers.append("Authorization: Bearer " + bearer)
        request = io.BytesIO(("\r\n".join(headers) + "\r\n\r\n").encode() + data)
        output = io.BytesIO()
        self.handler(SimpleNamespace(makefile=lambda *args: request, sendall=output.write), ("127.0.0.1", 1), None)
        output.seek(0)
        with http.client.HTTPResponse(SimpleNamespace(makefile=lambda *args: output)) as response:
            response.begin()
            return response.status, json.loads(response.read())

    def test_existing_invites_without_platform_accounts(self):
        self.enterContext(patch.dict(os.environ, OSOS_EDITOR_FORCE_REMOTE="1", OSOS_PRIVACY_LISTS=os.devnull))
        for backend in ("sqlite", "json"):
            with self.subTest(backend=backend):
                accounts.DB = str(self.db) if backend == "sqlite" else None
                self.assertFalse(accounts.enabled())
                reviewer = auth.redeem(auth.renew(self.rev))[1] if accounts.DB else self.cookie
                author = auth.redeem(self.link)[1]
                _, restricted_link = auth.create("Separate reader", "reviewer", ["WLF"])
                restricted_reader = auth.redeem(restricted_link)[1]
                # Redeem before opening the editor. Reuse these cookies for every request.
                home = self.root / backend
                paper, restricted = home / "paper", home / "restricted"
                paper.mkdir(parents=True)
                subprocess.run(["git", "init", "-q", "-b", "main", str(paper)], check=True)
                restricted.mkdir()
                original = "Water flows.\n\nFish swim.\n"
                (paper / "a.md").write_text(original)
                (restricted / "a.md").write_text("Separate manuscript.")
                cfg = dict(features={}, review_dir=str(home / "review"), osos_root=str(home),
                           roots=[dict(label="Paper", path=str(paper)), dict(label="WLF", path=str(restricted))],
                           proposals=dict(allow=["Paper", "WLF"], dir=str(home / "copies"),
                                          papers=dict(Paper=dict(doc="a.md", slug="river"),
                                                      WLF=dict(doc="a.md", slug="wlf"))))
                store = server.Store(cfg)
                self.handler = server.make_handler(store, 0, "test.invalid")
                self.assertEqual(set(store.review_papers), {"Paper"})
                self.assertEqual(set(store.proposals["spaces"]), {"Paper"})

                def api(cookie, path, body=None, status=200):
                    code, response = self.request("/api/" + path, cookie, body=body)
                    self.assertEqual(code, status, (path, response.get("error")))
                    return response

                # A separate legacy reading grant still works, without gaining collaboration.
                self.assertEqual(api(restricted_reader, "file?id=WLF/a.md")["text"], "Separate manuscript.")
                api(restricted_reader, "collab/auth?id=WLF/a.md", status=403)
                api(restricted_reader, "comments?id=WLF/a.md", status=404)
                self.assertFalse(api(restricted_reader, "me")["proposals"])
                fid = "Paper/a.md"
                for role, cookie, word, suffix in (("reviewer", reviewer, "Water", "11111"),
                                                    ("author", author, "Fish", "22222")):
                    me = api(cookie, "me")
                    self.assertEqual(me["role"], role)
                    self.assertFalse(any(me["features"].values()))
                    self.assertFalse(me["comment_papers"] or me["paper_work"] or me["inbox_available"])
                    api(cookie, "comments?id=" + fid, status=404)
                    api(cookie, "file?id=WLF/a.md", status=403)
                    api(cookie, "collab/auth?id=WLF/a.md", status=403)
                    doc = api(cookie, "file?id=" + fid)
                    if role == "reviewer":
                        self.assertEqual(doc["text"], original)
                        api(cookie, "save", dict(id=fid, text="Direct edit", base_version=doc["version"]), 403)
                    marked = "{++More ++}{>>s%s<<}{==%s==}{>>c%s<<}" % (suffix, word, suffix)
                    api(cookie, "save", dict(id=fid, text=doc["text"].replace(word, marked),
                                             base_version=doc["version"]))
                    api(cookie, "thread", dict(id=fid, action="new", tid="c" + suffix,
                                               quote=word, text="Check this word."))
                    other = author if role == "reviewer" else reviewer
                    threads = {t["id"]: t for t in api(other, "file?id=" + fid)["threads"]}
                    for prefix, kind in (("s", "suggestion"), ("c", "comment")):
                        thread = threads[prefix + suffix]
                        self.assertEqual((thread["kind"], thread["status"], thread["anchored"]), (kind, "open", True))
                    self.assertEqual(threads["c" + suffix]["quote"], word)
                self.assertEqual((paper / "a.md").read_text(), original)
                self.assertFalse(accounts.enabled())

    def test_logout(self):
        session = auth.redeem(self.link)[1]
        assert auth.user_for_cookie(session)
        self.assertEqual(self.request("/api/logout", session, body={})[0], 200)
        self.assertIsNone(auth.user_for_cookie(session))
        self.assertEqual(self.request("/api/logout", session, body={})[0], 401)

    def test_import(self):
        self.assertEqual(self.db.stat().st_mode & 0o777, 0o600)
        with self.assertRaises(FileExistsError):
            accounts.migrate(self.source, self.db)
        self.assertIsNone(auth.user_for_cookie(self.cookie))
        self.assertIsNone(auth.redeem(self.old)[1])
        new = auth.redeem(auth.renew(self.rev))[1]
        u = auth.user_for_cookie(new)
        self.assertEqual((u["roots"], u["role"], auth.pseudonym_of(u, "Paper")), (["Paper"], "reviewer", self.pen))
        auth.renew(self.rev)
        self.assertIsNone(auth.user_for_cookie(new))
        self.assertEqual(self.source.read_bytes(), self.original)
        accounts.DB = None
        self.assertEqual(auth.user_for_cookie(self.cookie)["id"], self.rev)

    def test_archived_invite(self):
        from osos_records.api import author_for_token
        os.environ["OSOS_EDITOR_DB"] = str(self.db)
        self.assertIsNone(author_for_token(self.link, self.source))

    def test_race(self):
        barrier = threading.Barrier(2)
        def redeem(_):
            barrier.wait()
            return auth.redeem(self.link)[1]
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            cookies = list(filter(None, pool.map(redeem, range(2))))
        self.assertEqual(len(cookies), 1)
        self.assertEqual(list(auth.load()["sessions"]), [auth.h(cookies[0])])
        for raw in (cookies[0], self.link):
            self.assertNotIn(raw.encode(), self.db.read_bytes())
        uid, link = auth.create_guest(roots=["Paper"], expires=time.time()-1)
        self.assertIsNone(auth.redeem(link)[1])
        self.assertTrue(auth.revoke(uid))

    def test_agent(self):
        aid, key = auth.issue_agent("Paper", "fixture", time.time()+60, 2)
        cookie = auth.redeem(self.link)[1]
        self.assertIsNone(auth.user_for_cookie(key))
        self.assertIsNone(auth.redeem(key)[1])
        body = dict(project="Paper", text="draft", id="Paper/a.md", role="author", uid=self.uid,
                    made_by="person", OSOS_MADE_BY="person", action="decide", status="accepted", tids=["s1"])
        for path in ("/api/changedecide", "/api/decide", "/api/thread", "/api/save", "/api/promote"):
            self.assertEqual(self.request(path, cookie, key, body)[0], 403)
        draft = "/api/agent/draft"
        self.assertEqual(self.request(draft, "", key, dict(body, project="Other"))[0], 403)
        self.assertEqual(self.request(draft, "", key, body)[0], 201)
        with accounts.connect() as db:
            self.assertEqual(db.execute("SELECT agent,draft FROM drafts").fetchall(), [(aid, "draft")])
        auth.revoke_agent(aid)
        self.assertEqual(self.request(draft, "", key, body)[0], 403)
        with self.assertRaises(server.Api):
            server.require_decider(body)
        server.require_decider(auth.user_for_cookie(cookie))
        del os.environ["OSOS_MADE_BY"]
        # JOURNEY-FIX: a signed-in human author decides from the grant itself, so no server-wide setting is needed.
        server.require_decider(auth.user_for_cookie(cookie))

    def test_collab(self):
        cookie = auth.redeem(self.link)[1]
        path = "/api/collab/auth?id=Paper/a.md"
        self.assertEqual(self.request(path)[0], 401)
        for label in ("Other", "WLF"):
            self.assertEqual(self.request(path.replace("Paper", label), cookie)[0], 403)
        self.assertEqual(self.request(path, cookie)[0], 200)
        auth.revoke(self.uid)
        self.assertEqual(self.request(path, cookie)[0], 401)

    @unittest.skipUnless(shutil.which("node"), "Node required for collaboration monitor")
    def test_disconnect(self):
        cookie = auth.redeem(self.link)[1]
        # Model ws.terminate over a duplex stream, with real HTTP handler decisions.
        script = """
        import {watchAccess} from './editor/collab/access.mjs';
        import {Duplex} from 'node:stream';
        import {once} from 'node:events';
        const ws = Duplex.from({readable: process.stdin, writable: process.stdout});
        ws.on('error', e => { if (e.code !== 'ABORT_ERR') throw e; });
        process.exitCode = 1;
        ws.once('close', () => { process.exitCode = 0; });
        ws.terminate = () => ws.destroy();
        watchAccess(ws, process.argv[1], async () => {
          ws.write('?');
          return JSON.parse((await once(ws, 'data'))[0].toString());
        });
        """
        with subprocess.Popen(["node", "--input-type=module", "-e", script, self.uid],
                              cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as child:
            try:
                for code in (200, 401):
                    self.assertTrue(select.select([child.stdout], [], [], 6)[0])
                    self.assertEqual(child.stdout.read(1), b"?")
                    status, payload = self.request("/api/collab/auth?id=Paper/a.md", cookie)
                    self.assertEqual(status, code)
                    child.stdin.write(json.dumps(payload).encode())
                    child.stdin.flush()
                    if code == 200:
                        auth.revoke(self.uid)
                self.assertEqual(child.wait(timeout=3), 0)
            finally:
                if child.poll() is None:
                    child.kill()


if __name__ == "__main__":
    unittest.main()
