"""Offline account, HTTP and MCP fixtures. No service or filesystem database."""
from email.message import Message
import io
import json
from pathlib import Path
import sqlite3
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "editor"))
import account_ui
import accounts
import auth
import identity
import mcp_agent as agent
import proposals
import server


class Agent(unittest.TestCase):
    def setUp(self):
        db = self.db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        accounts.initialize(db)
        db.executescript(identity.SCHEMA)
        identity.upgrade(db)
        db.execute("INSERT INTO grants VALUES(?,?,?)", ("u", "fixture", json.dumps(dict(id="u", revoked=False))))
        db.execute("INSERT INTO accounts(id,handle,display_name,created) VALUES('u','ada','Ada',1)")
        self.user = auth.PersonSession(identity.person(db, "u"))
        root = Path("/fixture")
        self.sp = dict(label="Science", slug="science", kind="paper", doc="paper.md", docs=["paper.md"],
                       main=root, path=root/"mirror", released_version=1)
        self.rows = {}
        self.store = SimpleNamespace(cfg={"features":{"mcp_agent":True, "open_copies":True}},
            proposals={"spaces":{"Science":self.sp}, "dir":root}, projects={}, roots={"Science":root},
            blind=set(), private=set(), can_open=lambda *_: True, hidden_for=lambda *_: False,
            threads=SimpleNamespace(load=lambda fid:self.rows), review_dir=root)
        for mock in (patch.object(accounts, "DB", ":memory:"), patch.object(accounts, "connect", return_value=db)):
            mock.start()
            self.addCleanup(mock.stop)

    def issue(self, **kw):
        return agent.manage(self.db, self.store, self.user, dict(op="issue", paper="science", **kw))

    def call(self, key, name, **args):
        return agent.rpc(self.db, self.store, key, dict(jsonrpc="2.0", id=1, method="tools/call",
                                                       params=dict(name=name, arguments=args)))

    def http(self, key, method, path=agent.PATH, cookie=False):
        cls = server.make_handler(self.store, 1234, "example.org")
        req = object.__new__(cls)
        req.path, req.command = path, "POST"
        req.headers = Message()
        raw = json.dumps(dict(jsonrpc="2.0", id=1, method=method)).encode()
        req.rfile = io.BytesIO(raw)
        req.client = lambda: "fixture"
        req.send = lambda code, body, *a, **k: setattr(req, "response", (code, body))
        for k, v in {"Authorization":"Bearer "+key, "Host":"example.org", "Content-Length":str(len(raw)),
                     "Content-Type":"application/json"}.items():
            req.headers[k] = v
        if cookie:
            req.headers["Cookie"] = "fixture=yes"
        req.do_POST()
        return req.response

    def test_http_and_scopes(self):
        key = self.issue(comment="yes")
        self.assertIn("tools", self.http(key,"initialize")[1]["result"]["capabilities"])
        tools = self.http(key,"tools/list")[1]["result"]["tools"]
        self.assertEqual(["read_paper","comment"], [t["name"] for t in tools])
        for name in ("read_copy","read_reviews","suggest","accept","merge","publish","change_account"):
            self.assertIn("error", self.call(key,name)[1])
        self.assertIn("error", self.call(key,"comment",quote="x",text="y",accept=True)[1])
        self.assertEqual(401, self.http(key,"initialize",cookie=True)[0])
        for path in ("/account/agents/", "/api/accept", "/api/agent/draft"):
            self.assertEqual(403, self.http(key,"accept",path)[0])
        self.store.cfg.clear()
        self.assertEqual(404, self.http(key,"initialize")[0])

    def test_decisions_label_and_audit(self):
        key = self.issue(model="Example 1",suggest="yes",comment="yes")
        for name in ("comment","suggest"):
            self.assertIn("result", self.call(key,name,quote="old",text="<new>")[1])
        self.assertNotIn(key, str(list(self.db.iterdump())))
        html = agent.panel(self.store,self.user,str,lambda *a:str(a),"example.org")
        for word in ("suggested by Ada&#x27;s AI agent (Example 1)", "&lt;new&gt;", "suggest · ok", "Claude Code", "Codex"):
            self.assertIn(word, html)
        self.assertNotIn(key,html)
        for (ref,), op in zip(self.db.execute("SELECT ref FROM mcp_queue"), ("accept","decline")):
            form = dict(op=op, ref=ref)
            with self.assertRaises(PermissionError):
                agent.manage(self.db,self.store,dict(self.user),form)
            agent.manage(self.db,self.store,self.user,form)
        self.assertEqual({"accepted","declined"}, {r[0] for r in self.db.execute("SELECT state FROM mcp_queue")})

    def test_revocation_expiry_rate(self):
        key, other = self.issue(), self.issue()
        for _ in range(30):
            self.assertEqual(200,self.call(key,"accept")[0])
        self.assertEqual(429,self.call(key,"accept")[0])
        self.assertEqual(200,self.call(other,"accept")[0])
        ref, = self.db.execute("SELECT ref FROM mcp_keys WHERE digest=?", (auth.h(key),)).fetchone()
        agent.manage(self.db,self.store,self.user,dict(op="revoke",ref=ref))
        self.assertEqual(401,self.call(key,"read_paper")[0])
        self.db.execute("UPDATE mcp_keys SET expires=0")
        self.assertEqual(401,self.call(other,"read_paper")[0])

    def test_account_post_and_cleanup(self):
        from urllib.parse import urlparse, urlencode
        import secrets
        nonce = secrets.token_urlsafe(32)
        session = secrets.token_urlsafe(32)
        self.db.execute("INSERT INTO sessions(digest,uid,expires) VALUES(?, 'u', 4000000000)", (auth.h(session),))
        req = SimpleNamespace(command="POST", headers=Message(), member_budget=lambda *a: None,
                              send=lambda code, body, *a, **k: (code, body))
        req.headers["Cookie"] = f"{account_ui.CSRF}={nonce}; {account_ui.SESSION}={session}"
        req.headers["Origin"] = "https://example.org"
        req.headers["Host"] = "example.org"
        req.headers["Content-Type"] = "application/x-www-form-urlencoded"

        def post(csrf):
            body = urlencode(dict(csrf=csrf, op="issue", paper="science")).encode()
            req.rfile = io.BytesIO(body)
            del req.headers["Content-Length"]
            req.headers["Content-Length"] = str(len(body))
            return account_ui.page(req, urlparse("/account/agents/"), self.store, server.Api)

        self.assertEqual(403, post("bad")[0])
        code, page = post(account_ui.csrf(nonce, session, "agents"))
        self.assertEqual(200, code)
        self.assertIn(b"mcp.", page)
        self.db.execute("UPDATE accounts SET disabled=1")
        self.assertFalse(self.db.execute("SELECT 1 FROM mcp_keys").fetchone())

    def test_stale_session_cannot_issue(self):
        form = dict(op="issue", paper="science")
        self.db.execute("INSERT INTO sessions(digest,uid,expires) VALUES(?, 'u', 0)", (auth.h("fixture"),))
        with self.assertRaises(PermissionError):
            agent.manage_session(self.db, self.store, "fixture", form)
        self.db.execute("UPDATE sessions SET expires=4000000000")
        self.db.execute("UPDATE accounts SET pending=1")
        with self.assertRaises(PermissionError):
            agent.manage_session(self.db, self.store, "fixture", form)

    def test_threads(self):
        key = self.issue(read_reviews="yes")
        self.rows.update(a=dict(id="a",kind="change",uid="u",summary="mine"),
                         b=dict(kind="suggest",change="a",messages=[dict(text="reply")]),
                         c=dict(kind="change",id="c",uid="other",summary="secret"),
                         d=dict(kind="comment",status="withdrawn",quote="hidden"))
        def read(token):
            return self.call(token,"read_reviews")[1]["result"]["content"][0]["text"]
        self.assertEqual("[]", read(key))
        self.db.execute("""INSERT INTO intake(ticket,uid,project,kind,state,created,first,payload)
            VALUES('a','u','Science','proposal','accepted',1,0,'{}')""")
        self.assertIn("mine", read(key))
        self.assertNotIn("reply", read(key))
        self.assertNotIn("secret", read(key))
        self.db.execute("INSERT INTO roles VALUES('u','Science','author')")
        self.assertNotIn("secret", read(key))
        self.db.execute("UPDATE mcp_keys SET scopes=?", (json.dumps(["read_reviews"]),))
        self.assertNotIn("secret", read(key))
        self.user = auth.PersonSession(identity.person(self.db, "u"))
        owner = self.issue(read_reviews="yes")
        self.assertIn("secret", read(owner))
        self.assertIn("reply", read(owner))
        self.assertNotIn("hidden", read(owner))
        self.store.hidden_for = lambda *_: True
        self.assertNotIn("secret", read(owner))
        self.store.hidden_for = lambda *_: False
        self.db.execute("DELETE FROM roles")
        self.assertNotIn("secret", read(owner))
        self.db.execute("INSERT INTO paper_blocks VALUES('u','Science')")
        self.assertEqual(403,self.call(key,"read_reviews")[0])

    def test_copy_and_wlf(self):
        key = self.issue(read_copy="yes")
        record = dict(uid="other", kind="paper", id="123abc", root="Science", slug="science", doc="paper.md",
                      dir="/fixture/123abc", root_path="/fixture/released/science")
        with patch.object(proposals,"load",return_value={"Copy":record}), patch.object(Path,"read_text",return_value="private"):
            self.assertIn("error",self.call(key,"read_copy")[1])
            record["uid"]="u"
            self.assertIn("private",str(self.call(key,"read_copy")[1]))
        with patch.object(proposals,"released_text",return_value="release"):
            self.assertIn("release",str(self.call(key,"read_paper")[1]))
        self.store.projects["Science"]="WLF"
        self.assertEqual(403,self.call(key,"read_paper")[0])
        with self.assertRaises(ValueError):
            self.issue()


if __name__ == "__main__":
    unittest.main()
