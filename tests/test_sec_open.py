"""SEC-OPEN. Offline HTTP messages, in-memory SQLite, synthetic papers and a stub DOM."""
import base64
from contextlib import nullcontext
from email.message import Message
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from types import SimpleNamespace
import unittest
from unittest.mock import patch

os.environ["OSOS_PRIVACY_LISTS"] = os.devnull
from test_open_signup import (SignupFixture, Browser, PERSON, ROOT, auth, identity,
                              intake, proposals, server)
from test_claim_name import admin
from say_fixture import request
from say import notes, request_guard as guard, server as say
import account_data
import account_ui
import for_you
import patch_mail
import platform_proposals
import proposal_page


def headers(**values):
    message = Message()
    for key, value in values.items():
        message[key.replace("_", "-")] = value
    return message


class Boundary(unittest.TestCase):
    def test_only_loopback_can_forward_addresses(self):
        def client(peer, *fields):
            message = Message()
            for field in fields:
                message["X-Forwarded-For"] = field
            return guard.client(SimpleNamespace(client_address=(peer, 1), headers=message))

        ip = "192.0.2.3"
        self.assertEqual(client(ip, "192.0.2.4"), ip)
        self.assertEqual(client("127.0.0.1", ip), ip)
        self.assertEqual(client("::1", "192.0.2.5, 192.0.2.3, 127.0.0.1"), ip)
        self.assertEqual(client("::1", "::ffff:" + ip), ip)
        self.assertEqual(client("::1", ip, ip), "::1")
        self.assertEqual(client("::1", "invalid"), "::1")
        self.assertEqual(client("::1", "2001:db8:1::12"), client("::1", "2001:db8:1::34"))

    def test_caddy_boundaries(self):
        config = (ROOT / "deploy/site.Caddyfile").read_text()
        self.assertIn("trusted_proxies static 127.0.0.1/32 ::1/128", config)
        self.assertIn("trusted_proxies_strict", config)
        self.assertEqual(config.count("header_up X-Forwarded-For {client_ip}"), 4)
        self.assertIn("header_up -Cookie", config)
        self.assertIn("header_up -X-Forwarded-Prefix", config)

    def test_origin_and_framing(self):
        msg = headers(Host="example.invalid", Origin="https://example.invalid", Content_Length="10")
        self.assertTrue(guard.same_origin(msg))
        self.assertTrue(guard.framed(msg, 10))
        self.assertFalse(guard.framed(msg, 9))
        msg["Origin"] = msg["Origin"]
        msg["Content-Length"] = "10"
        self.assertFalse(guard.same_origin(msg))
        self.assertFalse(guard.framed(msg, 10))
        self.assertFalse(guard.framed(headers(Transfer_Encoding="chunked", Content_Length="1"), 10))
        self.assertFalse(guard.same_origin(headers(Host="example.invalid")))
        self.assertFalse(guard.same_origin(headers(Host="example.invalid", Origin="https://example.invalid",
                                                   Sec_Fetch_Site="same-site")))

    def test_say_origin_type_and_wlf(self):
        with patch.object(say, "store") as write, patch.dict(say.HITS, clear=True):
            for origin in ("null", "https://other.invalid", "http://fixture.test"):
                self.assertEqual(request("/say", b"{}", origin=origin)[0], 403)
            self.assertEqual(request("/say", b"{}", content_type="text/plain")[0], 415)
            self.assertEqual(request("/say", b'{"kind":"note","kind":"note"}')[0], 400)
            self.assertEqual(request("/say", b'{"project":"WLF"}')[0], 404)
            write.assert_not_called()

    def test_say_budget_and_disclosure(self):
        with patch.dict(say.HITS, clear=True):
            self.assertFalse(say.limited("fixture", 1))
            self.assertTrue(say.limited("fixture", 1))
        for value in ("/en/wlf/", "/en/foo/\x00", "//example.invalid/en/"):
            with self.assertRaises(ValueError):
                notes.target(value, "en", "example.invalid")
        for value in (dict(ai="yes"), dict(model="example"), dict(made_by="person")):
            with self.assertRaises(ValueError):
                notes.validate(dict(text="A note.", **value))
        self.assertEqual(notes.validate(dict(text="A note.", ai="yes", model="example"))["ai_model"], "example")

    def test_queue_size_includes_encoded_history(self):
        prior = {"text": "old"}
        others = {"text": "x"*50}
        with patch.object(notes, "QUEUE_BYTES", 70), patch.object(Path, "exists", return_value=False):
            with self.assertRaises(OverflowError):
                notes.persist("unused", [], {"text": "x"*100}, None)
            rows = [prior, others]
            with self.assertRaises(OverflowError):
                notes.persist("unused", rows, {"history": [prior]}, prior)
            self.assertEqual(rows, [prior, others])

    def test_references_and_public_errors(self):
        for value in ("/home/example/paper.md", "file:///example", "u123456", "c123456"):
            self.assertTrue(server.Store.handle_hit(value))
        self.assertFalse(server.Store.handle_hit("See [@paper] for details."))
        self.assertFalse(server.Store.handle_hit("c"*64))  # reproduction report checksum
        with patch.object(proposals.subprocess, "run",
                          return_value=SimpleNamespace(returncode=1, stderr="/fixtures/private")):
            with self.assertRaises(proposals.Refused) as refused:
                proposals._git(Path("/fixtures"), "status")
        self.assertNotIn("/fixtures", str(refused.exception))

    def test_patch_paths_and_total_work(self):
        def change(path):
            return f"diff --git a/{path} b/{path}\n--- a/{path}\n+++ b/{path}\n@@ -1 +1 @@\n-old\n+new"
        patch_mail.validate_diff(change("docs/paper.md"))
        for path in ("WLF/paper.md", "draft.local.md", "../paper.md", ".git/config",
                     "a"*256, "docs/"*33 + "paper.md"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                patch_mail.validate_diff(change(path))
        with self.assertRaises(ValueError):
            patch_mail.validate_diff("\n".join([change("paper.md")]*129))
        with self.assertRaises(ValueError):
            patch_mail.validate_diff("x"*(patch_mail.LIMIT+1))

    def test_proposal_markup_and_ai(self):
        form = dict(summary="Wording", wording_only=True)
        for data in (dict(ai="no"), dict(ai=False, ai_model="model"), dict(reviewed=True),
                     dict(checked_by="reviewer"), dict(made_by="person"), dict(wording_only="false"),
                     dict(uid="other"), dict(author="other"), dict(test_account=False)):
            with self.assertRaises(proposals.Refused):
                proposals.check_form({**form, **data}, [], lambda _: False)
        result = proposals.check_form(dict(form, ai=True, ai_model="model"), [], lambda _: False)
        self.assertTrue(result["ai"])
        self.assertEqual(result["ai_model"], "model")
        self.assertFalse(proposals.valid_link("https://name@example.invalid"))
        diff = proposal_page.diff("", "<strong>suggestion</strong>")
        self.assertIn("&lt;strong&gt;", diff)
        self.assertNotIn("<strong>", diff)

    @unittest.skipUnless(shutil.which("node"), "Node required for editor renderer")
    def test_render_policy(self):
        source = (ROOT / "editor/src/render.js").read_text()
        policy = source[source.index("const MARKUP"):source.index("export function math")]
        subprocess.run(["node", "-e", policy.replace("export function", "function") + """
const assert = require('node:assert/strict');
const node = (tag, attrs) => ({
  localName: tag, namespaceURI: 'http://www.w3.org/1999/xhtml',
  attributes: Object.entries(attrs).map(([name,value]) => ({name,value})),
  removeAttribute(name) { delete attrs[name]; }, remove() { this.removed = true; }
});
const a = {title: 'text', href: '#paragraph', id: 'outside', style: 'position:fixed', onclick: 'unused'};
const img = {src: 'https://other.invalid/picture', alt: 'example'};
const mark = {'data-text': 'words', 'data-c': 'cmt'};
const frame = node('iframe', {});
const nodes = [node('a',a), node('img',img), node('mark',mark), frame];
global.document = {createElement: tag => {
  assert.equal(tag,'template');
  return {content: {querySelectorAll: () => nodes}};
}};
sanitize('fixture');
assert.deepEqual(a,{title:'text', href:'#paragraph'});
assert.deepEqual(img,{alt:'example'});
assert.equal(mark['data-text'],'words');
assert.equal(frame.removed,true);
assert.equal(keepAttribute('a','href','file:///example'),false);
assert.equal(keepAttribute('img','src','api/asset?id=example&p=fig.png'),true);
"""], check=True)
        rich = (ROOT / "editor/src/rich.js").read_text()
        self.assertIn("sanitize(render(...args))", rich)
        self.assertIn("transformPastedHTML: sanitize", rich)


class Account(SignupFixture):
    def test_session_rotation_duplicate_and_legacy_cookie(self):
        _, response, page = self.b.post("signup", confirm=False, **PERSON)
        pending = self.b.session
        self.assertTrue(pending)
        self.assertFalse(auth.user_for_cookie(pending))
        self.b.confirm(page)
        self.assertNotEqual(pending, self.b.session)
        self.assertIsNone(auth.user_for_cookie(pending))
        for flag in ("Secure", "HttpOnly", "SameSite=Lax"):
            self.assertIn(flag, str(response))
        other = Browser(self.handler)
        other.jar["osos_ed"] = self.b.session
        self.request(other, "copy", {"action": "start"}, 401)
        header = headers(Cookie=f"{account_ui.SESSION}={self.b.session}")
        header["Cookie"] = f"{account_ui.SESSION}=second"
        self.assertFalse(account_ui.cookie(SimpleNamespace(headers=header), account_ui.SESSION))

    def test_session_bound_to_grant_and_account(self):
        user = self.join()
        uid = user["id"]
        self.db.execute("UPDATE grants SET profile=json_set(profile,'$.id','different') WHERE uid=?", (uid,))
        self.assertIsNone(identity.person(self.db, uid))
        self.assertIsNone(auth.user_for_cookie(self.b.session))

    def test_fresh_logins_limit_other_sessions(self):
        user = self.join()
        first = self.b.session
        with patch.object(identity, "SESSION_LIMIT", 2), patch.object(identity, "matches", return_value=True):
            for _ in range(2):
                result = identity.submit(self.db, "login", PERSON, "", "192.0.2.1")
                self.assertEqual(auth.user_for_cookie(result[0])["id"], user["id"])
        self.assertFalse(auth.user_for_cookie(first))

    def test_aliases_share_failure_budget_recovery_remains_available(self):
        _, _, page = self.b.post("signup", **PERSON)
        code = re.search(r'<pre dir="ltr">([^<]+)</pre>', page)[1].split()[0]
        old = self.b.session
        with patch.object(identity, "SUBJECT_TRIES", 2), patch.object(identity, "matches", return_value=False) as verify:
            for i, handle in enumerate((PERSON["handle"], PERSON["name"], PERSON["handle"])):
                self.assertFalse(identity.submit(self.db, "login", dict(handle=handle, password="invalid"),
                                                 "", f"192.0.2.{i+1}"))
            self.assertEqual(verify.call_count, 2)
            result = identity.submit(self.db, "recover", dict(PERSON, code=code), "", "192.0.2.4")
            self.assertTrue(result)
            self.assertIsNone(auth.user_for_cookie(old))
            self.assertIsNone(identity.submit(self.db, "recover", dict(PERSON, code=code), "", "192.0.2.4"))

    def test_origin_on_cookie_writes(self):
        self.join()
        for path in ("/api/copy", "/api/comments", "/api/leave", "/account/logout/", "/account/propose/"):
            for origin in ("null", "https://other.invalid", "http://test.invalid"):
                with self.subTest(path=path, origin=origin):
                    self.assertEqual(self.b.send(path, {}, origin=origin, editor=True)[0], 403)
        self.assertEqual(self.b.send("/api/me", prefix="/wrong")[0], 403)
        self.assertEqual(self.b.send("/account/logout/", {"csrf": "invalid"})[0], 403)
        self.assertTrue(auth.user_for_cookie(self.b.session))

    def test_shell_headers_and_boot_script(self):
        self.join()
        status, response, page = self.b.send("/?lang=en", prefix="/edit")
        self.assertEqual(status, 200)
        self.assertEqual(response["Referrer-Policy"], "same-origin")
        boot = re.search(r"<script>(.*?)</script>", page, re.S)[1]
        digest = base64.b64encode(hashlib.sha256(boot.encode()).digest()).decode()
        csp = response["Content-Security-Policy"]
        self.assertIn("script-src 'self' 'sha256-" + digest + "'", csp)
        self.assertIn("frame-ancestors 'none'", csp)
        self.assertEqual(response["Cache-Control"], "no-store")

    def test_comment_identity_and_held_markup(self):
        self.join()
        owner = self.author()
        self.request(self.b, "comments", dict(action="create", id="First/paper.md",
                                             text="Sample", made_by="person"), 400)
        self.assertTrue(self.comment(text="Read <em>carefully</em>")["held"])
        page = owner.send("/account/inbox/")[2]
        self.assertIn("Read &lt;em&gt;carefully&lt;/em&gt;", page)
        self.assertNotIn("<em>carefully</em>", page)
        self.assertEqual(self.read(), [])

    def test_login_site_limit_before_password_work(self):
        self.join()
        with patch.object(identity, "LOGIN_TRIES", 1), patch.object(identity, "matches", return_value=False) as verify:
            for address in ("192.0.2.1", "192.0.2.2"):
                self.assertIsNone(identity.submit(self.db, "login", PERSON, "", address))
            verify.assert_called_once()

    def test_private_following_and_download(self):
        user = self.join()
        other = auth.user_for_cookie(self.author().session)
        self.store.cfg["features"]["following"] = True
        url = "/en/people/example/"
        with patch.object(for_you, "Release", return_value=SimpleNamespace(targets={url})):
            def follow(actor, **data):
                return for_you.request(self.store, actor, dict(url=url, **data), bool(data), server.Api)
            self.assertTrue(follow(user, action="follow")["following"])
            self.assertFalse(follow(other)["following"])
            with self.assertRaises(server.Api):
                follow(other, action="follow", uid=user["id"])
        with patch.object(account_data.following, "subscriptions", return_value=[]):
            self.assertIn(url, json.loads(account_data.download(self.store, user, "en"))["followed_pages"])
            self.assertNotIn(url.encode(), account_data.download(self.store, other, "en"))
        self.assertNotIn(url, self.b.send("/api/me")[2])

    def test_reserved_names_scope_and_credit(self):
        for name in ("<em>Example</em>", "cabcdef", "a/path", "example@contact", "u123456"):
            with self.assertRaises(identity.Refused):
                identity.public(name, 60)
        for scope in ("WLF", "w%6cf", " First", "*"):
            with self.assertRaises(identity.Refused):
                admin.issue_invitation(self.db, "reviewer", [scope])
        self.assertFalse(self.db.execute("SELECT 1 FROM invites").fetchone())

    def paper(self, user):
        label = "Copy by Paper Reader"
        record = dict(uid=user["id"], id="abc123", slug="first", root="First", kind="paper",
                      doc="paper.md", branch="copy/paper-reader/abc123",
                      dir="/fixtures/osos-copies/abc123", root_path="/fixtures/osos-copies/_mirror/released/first")
        self.store.copies[label] = record
        self.store.roots[label] = Path(record["dir"])
        return label, record

    def test_copy_owner_mirror_and_manuscript(self):
        user = self.join()
        other = auth.user_for_cookie(self.author(scope="*").session)
        label, record = self.paper(user)
        self.assertTrue(self.store.can_open(user, label))
        self.assertFalse(self.store.can_open(other, label))
        for key, value in (("id", "invalid"), ("dir", "/fixtures/elsewhere"), ("doc", "../paper.md"),
                           ("root_path", "/fixtures/osos-copies/_mirror/first"), ("slug", "wlf")):
            with patch.dict(record, {key: value}):
                self.assertFalse(self.store.can_open(user, label))
        for rel in ("../paper.md", ".private.md", "other.md", "/paper.md", "inner/paper.md"):
            with self.assertRaises(server.Api):
                self.store.resolve(label + "/" + rel, user)

    def test_only_the_manuscript_enters_the_mirror(self):
        space = self.store.proposals["spaces"]["First"]
        def output(path, command, *args, **kwargs):
            return SimpleNamespace(returncode=0, stdout="paper.md\0other.md\0" if command == "ls-files" else "test")
        with (patch.object(proposals, "_git", side_effect=output) as git,
              patch.object(Path, "mkdir"), patch.object(Path, "is_file", return_value=True),
              patch.object(Path, "write_text"), patch.object(proposals, "released_text", return_value="Released")):
            with self.assertRaises(proposals.Refused):
                proposals.mirror_sync(space, released=True)
            self.assertFalse(any(c.args[1] in ("add", "commit") for c in git.call_args_list))

    def test_stale_copy_cannot_discard_replacement(self):
        label, copy = self.paper(self.join())
        with (patch.object(proposals, "locked", return_value=nullcontext()),
              patch.object(proposals, "_git") as git, patch.object(proposals.shutil, "rmtree") as remove):
            self.assertFalse(proposals.discard(self.store.review_dir, label, expected=dict(copy, uid="different")))
            with patch.dict(copy, dir="/fixtures/other"):
                self.assertFalse(proposals.discard(self.store.review_dir, label))
            git.assert_not_called()
            remove.assert_not_called()

    def test_wlf_blocked_with_or_without_feature(self):
        user = self.join()
        for enabled in (True, False):
            self.store.cfg["features"]["open_copies"] = enabled
            self.assertIsNone(self.store.space_for(user, "wlf"))
            self.request(self.b, "copy", {"action": "start", "paper": "wlf"}, 403)
            self.assertFalse(self.store.can_open(user, "WLF"))
            if not enabled:
                self.assertIsNone(self.store.space_for(user, "first"))

    def test_budget_precedes_merge_and_writes(self):
        user = self.join()
        label, _ = self.paper(user)
        fid = label + "/paper.md"
        with (patch.object(Path, "is_file", return_value=True), patch.object(self.store, "merge3") as merge,
              patch.object(self.store, "write_document") as write):
            for value in ("a"*(intake.SAVE_BYTES+1), "line\n \n"*2001, "line\n"*10001):
                with self.assertRaises(server.Api) as error:
                    self.store.save(fid, value, "", "", user)
                self.assertEqual(error.exception.code, 413)
            with self.assertRaises(server.Api) as error:
                self.store.merge(fid, "before", "a"*(intake.SAVE_BYTES+1), user)
            self.assertEqual(error.exception.code, 413)
            merge.assert_not_called()
            write.assert_not_called()

    def test_daily_starts_storage_and_bytes(self):
        user = self.join()
        for _ in range(12):
            intake.copy_budget(user, self.store.review_dir)
        with self.assertRaises(proposals.Refused) as refused:
            intake.copy_budget(user, self.store.review_dir)
        self.assertEqual(refused.exception.code, 429)
        with patch.object(intake, "DAILY_BYTES", 4100):
            intake.copy_budget(user, self.store.review_dir, "one")
            with self.assertRaises(proposals.Refused):
                intake.copy_budget(user, self.store.review_dir, "two")
        with patch.object(intake.shutil, "disk_usage", return_value=SimpleNamespace(free=0)):
            with self.assertRaises(proposals.Refused) as refused:
                intake.copy_budget(user, self.store.review_dir, "a")
            self.assertEqual(refused.exception.code, 503)

    def test_patch_budget_per_account_and_site(self):
        for i in range(60):
            platform_proposals.limit_submission({"id": str(i//10)})
        for uid in ("0", "new"):
            with self.assertRaises(OverflowError):
                platform_proposals.limit_submission({"id": uid})


if __name__ == "__main__":
    unittest.main()
