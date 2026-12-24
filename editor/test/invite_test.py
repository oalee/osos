"""Invitation entry through the proxy prefix, using only in-memory HTTP and temporary stores."""
import http.client
import io
import re
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import accounts, auth, server
from editor_brand import brand


class Invitations(unittest.TestCase):
    sqlite = False

    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(accounts, "DB", None))
        self.enterContext(patch.object(auth, "USERS", root / "users.json"))
        self.enterContext(patch.object(auth, "_cache", {"mtime": 0, "data": None}))
        self.uid, self.link = auth.create_guest(real="Private reader")
        if self.sqlite:
            accounts.migrate(auth.USERS, root / "accounts.db")
            accounts.DB = str(root / "accounts.db")
        self.handler = server.make_handler(SimpleNamespace(sandbox=None), 0, "test.invalid")

    def get(self, path, cookie=""):
        request = io.BytesIO((f"GET {path} HTTP/1.0\r\nHost: test.invalid\r\n"
                              f"X-Forwarded-Prefix: /edit\r\nCookie: {cookie}\r\n\r\n").encode())
        output = io.BytesIO()
        self.handler(SimpleNamespace(makefile=lambda *args: request, sendall=output.write), ("127.0.0.1", 1), None)
        output.seek(0)
        with http.client.HTTPResponse(SimpleNamespace(makefile=lambda *args: output)) as response:
            response.begin()
            return response.status, response.headers, response.read().decode()

    def failure(self, link, en, fa, cookie=""):
        for prefix in ("/i/", "/?i="):
            status, headers, body = self.get(prefix + link, cookie)
            self.assertEqual(status, 410)
            self.assertNotIn("Set-Cookie", headers)
            self.assertEqual(headers["Referrer-Policy"], "no-referrer")
            self.assertEqual(headers["Cache-Control"], "no-store")
            for part in (en, fa, 'lang="fa" dir="rtl"', "new link", "پیوند تازه", "/en/contribute/", "/fa/contribute/"):
                self.assertIn(part, body)
            for private in (link, self.uid, "Private reader"):
                self.assertNotIn(private, body)

    def test_errors(self):
        self.failure("unknown_link", "not valid", "معتبر نیست")
        _, expired = auth.create_guest(expires=1)
        self.failure(expired, "expired", "پایان")
        cookie = self.get("/i/" + self.link)[1]["Set-Cookie"].split(";")[0]
        auth.revoke(self.uid)
        self.failure(self.link, "revoked", "لغو", cookie)

    def test_bad_inputs_do_not_consume_invite(self):
        for path in ("/i/", "/?i=", "/?i=bad", "/i/bad", "/?i=" + self.link + "&i=", "/i/" + self.link + "?i=x"):
            self.assertEqual(self.get(path)[0], 410)
        self.assertEqual(self.get("/?i=" + self.link)[0], 302)

    def test_session(self):
        status, headers, _ = self.get("/?i=" + self.link)
        self.assertEqual(status, 302)
        self.assertEqual(headers["Location"], "/edit/")
        cookie = headers["Set-Cookie"].split(";")[0]
        self.assertEqual(auth.user_for_cookie(cookie.split("=")[1])["id"], self.uid)
        for prefix in ("/i/", "/?i="):
            status, headers, _ = self.get(prefix + self.link, cookie)
            self.assertEqual(status, 302)
            self.assertEqual(headers["Location"], "/edit/")
            self.assertNotIn("Set-Cookie", headers)
        if self.sqlite:
            self.failure(self.link, "already used", "استفاده شده")
            _, other = auth.create_guest()
            wrong = self.get("/i/" + other)[1]["Set-Cookie"].split(";")[0]
            self.failure(self.link, "already used", "استفاده شده", wrong)
        else:
            self.assertEqual(self.get("/i/" + self.link)[0], 302)  # legacy reusable grants

    def test_bundle(self):
        for prefix in ("/i/", "/?i="):
            _, link = auth.create_guest(bundle=True)
            status, headers, _ = self.get(prefix + link)
            self.assertEqual(status, 302)
            self.assertEqual(headers["Location"], "/edit/#osos-i=" + link)

    def test_shared_limit(self):
        for i in range(10):
            self.assertEqual(self.get(("/i/", "/?i=")[i % 2] + "unknown_link")[0], 410)
        self.assertEqual(self.get("/?i=" + self.link)[0], 429)

    def test_landing(self):
        status, _, page = self.get("/")
        self.assertEqual(status, 200)
        bar = page.split('<div class="bar">')[1].split("</div>")[0]
        self.assertEqual(re.sub("<[^>]+>", "", bar), brand.EN + "&rsaquo;Writing space")
        self.assertEqual(self.get("/api/me?i=" + self.link)[0], 401)


class SQLiteInvitations(Invitations):
    sqlite = True

    def test_renewal(self):
        old = self.get("/i/" + self.link)[1]["Set-Cookie"].split(";")[0]
        replacement = auth.renew(self.uid)
        self.failure(self.link, "not valid", "معتبر نیست", old)
        self.assertEqual(self.get("/?i=" + replacement, old)[0], 302)


if __name__ == "__main__":
    unittest.main()
