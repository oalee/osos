"""Platform rehearsal, real KDF, in-memory HTTP transport and disposable stores only."""
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPResponse
from http.cookies import SimpleCookie
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))  # Account routes import the shared say package.
sys.path.insert(0, str(ROOT / "editor"))
import account_names
import account_ui
import accounts
import auth
import identity
import server

PASSWORD = "a temporary fixture phrase"
PERSON = dict(name="Paper Reader", handle="paper-reader", password=PASSWORD)


class Browser:
    def __init__(self, handler):
        self.handler = handler
        self.jar = {}

    def send(self, path, form=None, origin="https://test.invalid", prefix="", *, editor=False):
        body = (json.dumps(form or {}) if editor else urlencode(form or {})).encode()
        method = "POST" if form is not None else "GET"
        head = [f"{method} {path} HTTP/1.0", "Host: test.invalid", "Origin: " + origin,
                "Cookie: " + "; ".join(k+"="+v for k, v in self.jar.items()),
                "X-Forwarded-Prefix: " + prefix,
                "Content-Type: application/json" if editor else "Content-Type: application/x-www-form-urlencoded",
                f"Content-Length: {len(body)}"]
        if editor:
            head.append("X-OSOS-Editor: 1")
        req = io.BytesIO(("\r\n".join(head)+"\r\n\r\n").encode() + body)
        buf = io.BytesIO()
        self.handler(SimpleNamespace(makefile=lambda *_: req, sendall=buf.write), ("127.0.0.1", 1), None)
        buf.seek(0)
        with HTTPResponse(SimpleNamespace(makefile=lambda *_: buf)) as r:
            r.begin()
            for item in r.headers.get_all("Set-Cookie", []):
                for key, value in SimpleCookie(item).items():
                    self.jar[key] = value.value
            return r.status, r.headers, r.read().decode()

    def post(self, action, confirm=True, **data):
        url = f"/account/{action}/"
        _, _, page = self.send(url if action != "profile" else "/account/")
        form = page.split('action="' + url + '"')[1].split("</form>")[0]
        token = re.search('name="csrf" value="([^"]+)"', form)[1]
        if action == "signup" and 'name="suggest"' in form and "suggest" not in data:
            _, _, page = self.send(url, dict(csrf=token, suggest="yes", name=data.get("name", "")))
            form = page.split('action="' + url + '"')[1].split("</form>")[0]
            token = re.search('name="csrf" value="([^"]+)"', form)[1]
        if action == "signup" and 'name="challenge"' in form:
            data.setdefault("challenge", re.search('name="challenge" value="([^"]+)"', form)[1])
            data.setdefault("answer", sum(map(int, re.search(r'>([0-9]+) \+ ([0-9]+)<', form).groups())))
        reply = self.send(url, dict(data, csrf=token))
        if confirm and 'action="/account/confirm/"' in reply[2]:
            self.confirm(reply[2])
        return reply

    def confirm(self, page):
        token = re.search('name="csrf" value="([^"]+)"', page)[1]
        assert self.send("/account/confirm/", dict(csrf=token, saved="yes"))[0] == 303

    @property
    def session(self):
        return self.jar.get(account_ui.SESSION, "")


class Platform(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.db = self.tmp / "account.db"
        self.users = self.tmp / "users.json"
        self.enterContext(patch.dict(os.environ, OSOS_EDITOR_USERS=str(self.users),
                                     OSOS_PRIVACY_LISTS=os.devnull, OSOS_MADE_BY="person",
                                     OSOS_EDITOR_DB=str(self.db)))
        self.enterContext(patch.object(accounts, "DB", str(self.db)))
        self.enterContext(patch.object(auth, "USERS", self.users))
        self.enterContext(patch.object(identity, "SIGNUP", "invite"))
        self.enterContext(patch.object(identity, "EMAIL", False))
        self.cli("migrate", "--apply")
        (self.tmp / "example.md").write_text("Example")
        self.store = server.Store({"roots": [{"label": label, "path": str(self.tmp)}
                                 for label in ("Paper", "Other", "Read", "WLF")],
                                 "review_dir": str(self.tmp / "review")})
        self.handler = server.make_handler(self.store, 0, "test.invalid")
        self.client = Browser(self.handler)

    def cli(self, *args):
        return subprocess.check_output([sys.executable, "-B", ROOT / "tools/accounts.py", *args,
                                        "--db", self.db], text=True, cwd=self.tmp)

    def signup(self, role="reviewer"):
        self.uid, self.code = auth.create("Private", role, ["Paper"])
        status, headers, body = self.client.post("signup", invite=self.code, **PERSON)
        self.assertEqual(status, 200)
        for flag in ("Secure", "HttpOnly", "SameSite=Lax", "Path=/"):
            self.assertIn(flag, headers["Set-Cookie"])
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.codes = re.search(r'<pre dir="ltr">([^<]+)</pre>', body)[1].split()
        self.assertEqual(len(set(self.codes)), 8)

    def login(self, browser, password=PASSWORD):
        self.assertEqual(browser.post("login", handle=PERSON["handle"], password=password)[0], 303)

    def test_invite_required_and_public_me(self):
        self.assertEqual(self.client.post("signup", **PERSON)[0], 400)
        self.assertEqual(self.client.post("signup", invite="wrong", **PERSON)[0], 400)
        self.signup()
        self.assertEqual(Browser(self.handler).post("signup", invite=self.code, **PERSON)[0], 400)
        self.assertIsNone(auth.redeem(self.code)[1])
        _, _, result = self.client.send("/api/me")
        me = json.loads(result)
        self.assertTrue(me.pop("can_edit"))
        self.assertFalse(me.pop("can_decide"))
        self.assertIsNone(me.pop("waiting"))
        self.assertTrue(me.pop("logout_csrf"))
        self.assertEqual(me, dict(signed_in=True, display_name=PERSON["name"],
                                  handle=PERSON["handle"], test_account=False, profile_ready=False, platform_proposals=False))
        self.assertNotIn(self.uid, result)
        _, _, private = self.client.send("/api/me", prefix="/edit")
        self.assertEqual(json.loads(private)["name"], PERSON["name"])
        for secret in [PASSWORD, self.client.session, self.code, *self.codes]:
            self.assertNotIn(secret.encode(), self.db.read_bytes())
            self.assertNotIn(secret, self.client.send("/account/")[2])
        with accounts.connect() as db:
            encoded = db.execute("SELECT password FROM credentials").fetchone()[0]
            self.assertTrue(encoded.startswith("$argon2id$") or len(encoded.split("$")[1]) == 128)

    def test_parallel_claim(self):
        self.cli("invite", "--out", self.tmp / "invite")
        code = (self.tmp / "invite").read_text().strip()
        def claim(handle):
            return Browser(self.handler).post("signup", invite=code, **dict(PERSON, handle=handle))[0]
        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sorted(pool.map(claim, ["one", "two"])), [200, 400])

    def test_csrf_and_language(self):
        _, headers, page = self.client.send("/account/signup/?lang=fa")
        self.assertIn('lang="fa" dir="rtl"', page)
        self.assertEqual(headers["Referrer-Policy"], "same-origin")
        self.assertIn("frame-ancestors 'none'", headers["Content-Security-Policy"])
        csrf = re.search('name="csrf" value="([^"]+)"', page)[1]
        data = dict(PERSON, csrf=csrf)
        self.assertEqual(self.client.send("/account/signup/", PERSON)[0], 403)
        self.assertEqual(self.client.send("/account/signup/", data, "https://other.invalid")[0], 403)
        self.assertEqual(self.client.send("/account/login/", data)[0], 403)
        self.assertEqual(Browser(self.handler).send("/account/signup/", data)[0], 403)
        self.signup()
        self.assertEqual(self.client.send("/account/signup/", data)[0], 403)
        page = self.client.send("/account/")[2]
        self.assertNotIn('type="email"', page)
        self.assertEqual(page.count("<form "), page.count('name="csrf"'))

    def test_lockout_and_no_enumeration(self):
        self.signup()
        b = Browser(self.handler)
        for action in ("login", "recover"):
            for _ in range(identity.MAX_TRIES):
                errors = [b.post(action, handle=h, password="wrong", code="wrong")
                          for h in ("missing", PERSON["handle"])]
                self.assertEqual([r[0] for r in errors], [400, 400])
                self.assertEqual(*[re.sub('name="csrf" value="[^"]+"', "", r[2]) for r in errors])
        self.assertEqual(b.post("login", **PERSON)[0], 400)
        with patch.object(identity.time, "time", return_value=time.time()+identity.WINDOW+1):
            self.login(b)

    def test_recovery_change_and_signout(self):
        self.signup()
        other = Browser(self.handler)
        self.login(other)
        old = self.client.session
        updated = PASSWORD + " new"
        self.assertEqual(self.client.post("password", current="wrong", password=updated)[0], 400)
        _, _, page = self.client.post("password", current=PASSWORD, password=updated)
        new_code = re.search(r'<pre dir="ltr">([^<]+)</pre>', page)[1].split()[0]
        for gone in (old, other.session):
            self.assertIsNone(auth.user_for_cookie(gone))
        self.assertNotEqual(old, self.client.session)
        self.assertEqual(other.post("recover", code=self.codes[0], **PERSON)[0], 400)
        self.assertEqual(other.post("recover", code=new_code, **PERSON)[0], 200)
        self.assertEqual(self.client.post("recover", code=new_code, **PERSON)[0], 400)
        self.assertIsNone(auth.user_for_cookie(self.client.session))
        self.login(self.client)
        self.assertEqual(self.client.post("logout")[0], 303)
        self.assertFalse(self.client.session)
        self.assertTrue(auth.user_for_cookie(other.session))
        self.login(self.client)
        self.assertEqual(other.post("everywhere")[0], 303)
        self.assertIsNone(auth.user_for_cookie(self.client.session))
        self.login(other)
        with patch.object(identity.time, "time", return_value=time.time()+identity.TTL+1):
            self.assertIsNone(auth.user_for_cookie(other.session))

    def test_roles_ai_and_wlf(self):
        self.signup("author")
        with accounts.connect(write=True) as db:
            db.executemany("INSERT INTO roles VALUES(?,?,?)",
                           [(self.uid, k, v) for k, v in [("Other", "maintainer"), ("Read", "reader"), ("WLF", "author")]])
        for label, status in (("Paper", 200), ("Other", 200), ("Read", 403), ("WLF", 403)):
            self.assertEqual(self.client.send("/api/collab/auth?id="+label+"/example.md")[0], status)
        with accounts.connect(write=True) as db:
            db.execute("UPDATE roles SET role='reviewer' WHERE project='Other'")
        self.assertEqual(self.client.send("/api/collab/auth?id=Other/example.md")[0], 403)
        self.assertEqual(self.client.send("/api/collab/auth?id=Paper/example.md")[0], 200)
        person = auth.user_for_cookie(self.client.session)
        self.assertEqual(auth.pseudonym_of(person, "Other"), PERSON["name"])
        with self.assertRaises(server.Api):
            server.require_decider(auth.PersonSession(person, role="author", ai=True))
        with accounts.connect(write=True) as db:
            db.execute("UPDATE accounts SET ai=1")
        self.assertIsNone(auth.user_for_cookie(self.client.session))
        self.assertEqual(self.client.send("/api/changedecide", {"status": "accepted"})[0], 401)
        self.assertEqual(Browser(self.handler).post("login", **PERSON)[0], 400)

    def test_json_and_sqlite_migration(self):
        with patch.object(accounts, "DB", None):
            uid, code = auth.create("Legacy", "reviewer", ["Paper"])
            old = auth.redeem(code)[1]
        self.db = self.tmp / "new.db"
        accounts.DB = str(self.db)
        source = self.users.read_bytes()
        self.assertIn("Dry run", self.cli("migrate", "--source", self.users))
        self.assertFalse(self.db.exists())
        self.cli("migrate", "--source", self.users, "--apply")
        self.assertEqual(source, self.users.read_bytes())
        self.assertIsNone(auth.user_for_cookie(old))
        for path in ("/?i="+code, "/i/"+code):
            status, headers, page = self.client.send(path)
            self.assertEqual((status, headers["Location"]), (303, "/account/signup/"))
            self.assertNotIn(code, page + headers["Location"])
        self.assertFalse(self.client.session)
        self.assertEqual(self.client.post("signup", **PERSON)[0], 200)
        self.assertEqual(self.client.send("/i/"+code)[0], 410)
        self.cli("migrate", "--apply")
        self.assertEqual(auth.user_for_cookie(self.client.session)["id"], uid)
        self.assertTrue(auth.revoke(uid))
        self.assertIsNone(auth.user_for_cookie(self.client.session))
        self.db = self.tmp / "legacy.db"
        accounts.DB = str(self.db)
        accounts.migrate(self.users, self.db)
        uid, link = auth.create("Legacy", "author", ["Paper"])
        self.cli("migrate", "--apply")
        self.assertEqual(Browser(self.handler).post("signup", invite=code, **PERSON)[0], 400)
        self.assertEqual(Browser(self.handler).post("signup", invite=link, **PERSON)[0], 200)

    def test_author_and_test_accounts(self):
        out = self.tmp / "private"
        self.assertFalse(self.cli("create-author", "--out", out))
        self.assertEqual(out.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.client.send("/i/"+out.read_text().strip().split("/")[-1])[0], 303)
        self.assertEqual(self.client.post("signup", **PERSON)[0], 200)
        server.require_decider(auth.user_for_cookie(self.client.session))
        target = self.tmp / "test-reviews"
        stdout = subprocess.check_output([sys.executable, "-B", ROOT / "tools/testusers.py",
                                          "create", "2", "--out", target], cwd=self.tmp)
        self.assertEqual((stdout, target.stat().st_mode & 0o777), (b"", 0o600))
        fixture = json.loads(target.read_text())
        self.assertEqual(len(fixture), 2)
        for handle, password in fixture.items():
            b = Browser(self.handler)
            self.assertEqual(b.post("login", handle=handle, password=password)[0], 303)
            self.assertTrue(auth.test_account(auth.user_for_cookie(b.session)))
            self.assertIn("Test account", b.send("/account/")[2])
            info = json.loads(b.send("/api/me")[2])
            self.assertTrue(info["test_account"])
            self.assertFalse(info["display_name"].startswith("TEST "))

    def test_profile_and_delete(self):
        self.signup()
        old = self.client.session
        for bad in ("u0123abc", "path/to/file", "<script>", "I-017", "a@b"):
            self.assertEqual(self.client.post("profile", name=bad)[0], 400)
        with patch.object(identity, "EMAIL", True):
            self.assertEqual(self.client.post("profile", name="New Pen", about="My work", about_fa="کار من",
                                              projects="osos", email="private@example.invalid")[0], 303)
        self.assertIsNone(auth.user_for_cookie(old))
        self.assertEqual(auth.user_for_cookie(self.client.session)["name"], "New Pen")
        repo = self.tmp / "public"
        (repo / "site/people").mkdir(parents=True)
        subprocess.check_call(["git", "init", "-q", repo])
        self.cli("export", "--repo", repo)
        path = repo / "site/people/paper-reader.yml"
        text = path.read_text()
        self.assertIn("کار من", text)
        self.assertNotIn("private@", text)
        self.assertNotIn(self.uid, text)
        log = subprocess.check_output(["git", "-C", repo, "log", "-1", "--format=%an %B"], text=True)
        self.assertTrue(log.startswith("OSOS Platform Profile credited to New Pen"))
        self.assertEqual(self.client.post("delete", current=PASSWORD, name="New Pen", credit="former")[0], 303)
        self.assertEqual(Browser(self.handler).post("login", **PERSON)[0], 400)
        self.cli("export", "--repo", repo)
        self.assertFalse(path.exists())
        self.assertNotIn("projects: [osos]", text)
        with accounts.connect() as db:
            for table in ("sessions", "credentials", "invites", "roles", "recovery"):
                self.assertFalse(db.execute(f"SELECT * FROM {table}").fetchall())
            self.assertEqual(db.execute("SELECT email,disabled FROM accounts").fetchone(), (None, 1))

    def test_pending_confirm_and_persistent_login(self):
        uid, link = auth.create("Private", "author", ["Paper"])
        status, headers, body = self.client.post("signup", invite=link, confirm=False, **PERSON)
        self.assertEqual(status, 200)
        self.assertNotIn("Max-Age", headers["Set-Cookie"])
        self.assertEqual(self.client.send("/api/collab/auth?id=Paper/example.md")[0], 401)
        token = re.search('name="csrf" value="([^"]+)"', body)[1]
        self.assertEqual(self.client.send("/account/confirm/", dict(csrf=token))[0], 400)
        b = Browser(self.handler)
        _, _, page = b.post("login", confirm=False, **PERSON)
        self.assertIn('name="saved"', page)
        self.assertFalse(auth.user_for_cookie(b.session))
        self.assertEqual(b.send("/api/me")[2], '{"signed_in": false}')
        b.confirm(page)
        self.assertTrue(auth.user_for_cookie(b.session))
        self.assertFalse(auth.user_for_cookie(self.client.session))
        status, headers, _ = Browser(self.handler).post("login", handle="Paper Reader",
                                                        password=PASSWORD, remember="yes")
        self.assertIn("Max-Age=", headers["Set-Cookie"])
        self.assertEqual(status, 303)

    def test_name_confusables_and_lockout_scope(self):
        self.signup()
        self.assertEqual(account_names.skeleton("كريم"), account_names.skeleton("کریم"))
        self.assertEqual(account_names.skeleton("Ρаper Reаder"), account_names.skeleton("Paper Reader"))
        for bad in ("аdmin", "ＯＳＯＳ", "Claude", "OSOS maintainer", "ارسطو", "a former contributor"):
            self.assertEqual(self.client.post("profile", name=bad)[0], 400)
        _, link = auth.create("Guest", "reviewer", [])
        for name in ("PAPER READER", "Pаper Reader", "paper-reader"):
            self.assertEqual(Browser(self.handler).post("signup", name=name, handle="unique-address",
                                                        password=PASSWORD, invite=link)[0], 400)
        with accounts.connect(write=True) as db:
            for _ in range(identity.MAX_TRIES):
                self.assertIsNone(identity.submit(db, "login", dict(PERSON, password="wrong"), "", "client-a"))
            self.assertIsNone(identity.submit(db, "login", PERSON, "", "client-a"))
            self.assertTrue(identity.submit(db, "login", PERSON, "", "client-b"))
            keys = {row[0] for row in db.execute("SELECT key FROM attempts")}
            self.assertNotIn(identity.digest("ip:client-a"), keys)

    def test_no_privilege_from_signup_or_profile(self):
        with patch.object(identity, "SIGNUP", "open"):
            self.assertEqual(self.client.post("signup", **PERSON, role="author", test="1", ai="1")[0], 200)
        person = auth.user_for_cookie(self.client.session)
        self.assertEqual(person["roles"], {})
        self.assertFalse(person["test"])
        self.assertFalse(self.store.can_open(person, "Paper"))
        self.assertFalse(json.loads(self.client.send("/api/me")[2])["can_edit"])
        self.assertEqual(self.client.post("profile", name=PERSON["name"], projects="osos", email="fake@invalid")[0], 303)
        with accounts.connect() as db:
            self.assertEqual(identity.public_projects(db, person["id"]), [])
            self.assertIsNone(db.execute("SELECT email FROM accounts").fetchone()[0])
        b = Browser(self.handler)
        status, headers, _ = b.post("login", **PERSON, next="//other.invalid/")
        self.assertEqual((status, headers["Location"]), (303, "/account/"))
        data = json.loads(b.send("/api/me")[2])
        self.assertEqual(b.send("/account/logout/", {"csrf": data["logout_csrf"], "next": "/fa/people/"})[1]["Location"],
                         "/fa/people/")
        self.assertFalse(b.session)

    def test_public_project_and_failure_rollback(self):
        _, code = auth.create("Private", "reviewer", ["Open science paper", "WLF"])
        self.assertEqual(self.client.send("/i/"+code)[1]["Referrer-Policy"], "no-referrer")
        page = self.client.send("/account/signup/")[2]
        self.assertIn("Open science and civic technology", page)
        self.assertNotIn("WLF", page)
        self.assertNotIn(code, page)
        self.assertEqual(self.client.post("signup", **dict(PERSON, password="tiny"))[0], 400)
        self.assertEqual(self.client.post("signup", **PERSON)[0], 200)
        uid = auth.user_for_cookie(self.client.session)["id"]
        with accounts.connect() as db:
            self.assertEqual(identity.public_projects(db, uid), ["open-science-civic-tech"])
        before = self.db.read_bytes()
        self.assertIn("Dry run", self.cli("migrate"))
        self.assertEqual(before, self.db.read_bytes())
        self.assertTrue(auth.user_for_cookie(self.client.session))

    def test_keep_pen(self):
        self.signup()
        self.assertEqual(self.client.post("delete", current=PASSWORD, name=PERSON["name"], credit="keep")[0], 303)
        with accounts.connect() as db:
            self.assertEqual(db.execute("SELECT display_name FROM accounts").fetchone()[0], PERSON["name"])

    def test_export_retry(self):
        self.signup()
        self.assertEqual(self.client.post("profile", name=PERSON["name"], unlisted="yes",
                                          about="First line\r\nNext line")[0], 303)
        repo = self.tmp / "profiles"
        repo.mkdir()
        subprocess.check_call(["git", "init", "-q", repo])
        other = repo / "unrelated"
        other.write_text("pending edit")
        command = [sys.executable, "-B", ROOT/"tools/accounts.py", "export", "--db", self.db, "--repo", repo]
        self.assertNotEqual(subprocess.run(command, cwd=self.tmp, capture_output=True).returncode, 0)
        self.assertEqual(other.read_text(), "pending edit")
        self.assertFalse(json.loads(self.client.send("/api/me")[2])["profile_ready"])
        other.rename(self.tmp / "saved")
        (repo / "site/people").mkdir(parents=True)
        self.cli("export", "--repo", repo)
        self.assertTrue(json.loads(self.client.send("/api/me")[2])["profile_ready"])
        profile = (repo / "site/people/paper-reader.yml").read_text()
        self.assertIn("listed: false", profile)
        self.assertIn("First line Next line", profile)
        self.cli("export", "--repo", repo)
        self.assertEqual(subprocess.check_output(["git", "-C", repo, "rev-list", "--count", "HEAD"]), b"1\n")


if __name__ == "__main__":
    unittest.main()
