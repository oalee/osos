"""SEC-RECHECK. Synthetic HTTP messages, in-memory SQLite and release fixtures."""
import base64
import hashlib
from http.client import HTTPResponse
from io import BytesIO
import json
import os
from pathlib import Path
import re
import sqlite3
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

os.environ["OSOS_PRIVACY_LISTS"] = os.devnull
from test_open_signup import SignupFixture, ROOT, auth, identity, intake, server
import test_cj19 as assistant
import test_cj20 as moderation
import test_cj22 as pictures
import test_cjp1 as queue
import test_fp1011 as code
import test_public_copies as copies
from test_search02 import Tree
import account_ui
import following
import for_you
import profile_credits
import proposal_page
import site_search
from say import reader_reports, server as say

ORIGIN = "Origin: https://test.invalid"
JSON = "application/json"
FORM = "application/x-www-form-urlencoded"


def post(handler, path, body=b"{}", *headers, content_type=JSON, length=None):
    lines = [f"POST {path} HTTP/1.0", "Host: test.invalid", *headers,
             "Content-Type: " + content_type, f"Content-Length: {len(body) if length is None else length}"]
    data = BytesIO(("\r\n".join(lines)+"\r\n\r\n").encode() + body)
    buf = BytesIO()
    handler(SimpleNamespace(makefile=lambda *_: data, sendall=buf.write), ("127.0.0.1", 1), None)
    buf.seek(0)
    with HTTPResponse(SimpleNamespace(makefile=lambda *_: buf)) as reply:
        reply.begin()
        return reply.status, reply.read()


def cookies(browser):
    return "Cookie: " + "; ".join(k+"="+v for k, v in browser.jar.items())


def fixture(case, cls):
    obj = cls()
    case.addCleanup(obj.doCleanups)
    obj.setUp()
    return obj


class BrowserBoundary(SignupFixture):
    account = copies.Copies.account

    def test_origin_precedes_route_dispatch(self):
        forms = ("report", "safety", "moderation", "projects", "following", "inbox", "assistant",
                 "propose", "patch-code", "copy", "reports", "contributions",
                 "latex", "reviewers", "agents", "errors", "notifications")
        routes = [("/account/" + action + "/", FORM) for action in forms]
        routes.extend((path, JSON) for path in ("/api/copy", "/api/follow", "/api/following",
                                                "/api/comments", "/api/inbox/decide", "/api/first-contributions",
                                                "/api/ai-review", "/api/copyupdate"))
        routes.append(("/en/papers/first/changes/1/", FORM))
        routes.extend((path, FORM if path in server.REPORT_FORMS else JSON) for path in server.REPORT_ROUTES)
        for handler, paths in [(self.handler, routes),
                               (say.H, [("/say?note", FORM), ("/say?note", pictures.TYPE),
                                        ("/say?status", FORM), ("/contribute/status/", FORM)])]:
            for path, mime in paths:
                for headers in [(), ("Origin: null",), ("Origin: https://elsewhere.invalid",),
                                (ORIGIN, ORIGIN), (ORIGIN, "Sec-Fetch-Site: cross-site")]:
                    with self.subTest(path=path, mime=mime, headers=headers):
                        self.assertEqual(post(handler, path, b"x=1", *headers, content_type=mime)[0], 403)

    def test_csrf_is_specific_to_action_and_session(self):
        self.store.cfg["features"].update(project_start=True, following=True, moderation=True, inbox=True,
                                          journeys=True, reader_reports=True, inbox_decisions=True,
                                          assistant_drafts=True, latex_import=True, mcp_agent=True, reviewers=True)
        _, owner = self.account("maple")
        _, other = self.account("birch")
        nonce = owner.jar[account_ui.CSRF] = identity.secret()
        for action in ("report", "safety", "projects", "following", "inbox", "assistant", "patch-code", "copy",
                       "latex", "reviewers", "agents"):
            for session, key in [(owner.session, "logout"), (other.session, action)]:
                with self.subTest(action=action, proof=key):
                    fields = dict(csrf=account_ui.csrf(nonce, session, key))
                    self.assertEqual(owner.send("/account/"+action+"/", fields)[0], 403)
        for route in ("/api/follow", "/api/following", "/api/copy", "/api/ai-review", "/api/copyupdate"):
            self.assertEqual(post(self.handler, route, b"{}", ORIGIN, cookies(owner))[0], 403)

    def test_anonymous_read_boundaries(self):
        self.store.cfg["features"].update(latex_import=True, reviewers=True, mcp_agent=True)
        for route in ("/api/copy", "/api/ai-review", "/api/mcp", "/account/agents/",
                      "/account/latex/?draft=" + "a"*32 + "&download=1", "/account/notifications/"):
            status, headers, body = self.b.send(route)
            self.assertIn(status, (303, 401, 403, 404, 405), route)
            self.assertEqual(headers["Cache-Control"], "no-store")
            self.assertNotIn("Original words.", body)
        status, _, guide = self.b.send("/account/reviewers/")
        self.assertEqual(status, 200)
        self.assertNotIn("<form", guide)
        self.assertNotIn("First", guide)

    def test_draft_bearer_only_and_strict_body(self):
        aid, secret = auth.issue_agent("First", "Fixture", 4102444800, 1)
        header = "Authorization: Bearer " + secret
        raw = b'{"project":"First","text":"A draft."}'
        def send(*extra, data=raw, **opts):
            return post(self.handler, assistant.API, data, header, *extra, **opts)[0]
        for extra in [(header,), ("Cookie: osos_ed=example",), ("Origin: null",),
                      ("Sec-Fetch-Site: cross-site",), ("Origin: https://other.invalid",)]:
            self.assertEqual(send(*extra), 403)
        self.assertEqual(send(content_type="text/plain"), 400)
        self.assertEqual(send(length=len(raw)+1), 400)
        self.assertEqual(send(data=b'{"project":"First","text":"one","text":"two"}'), 400)
        self.assertEqual(send(data=raw.replace(b"First", b"WLF")), 403)
        self.assertEqual(send(), 201)
        self.assertEqual(send(), 403)
        self.assertEqual(self.db.execute("SELECT agent,draft FROM drafts").fetchall(), [(aid, "A draft.")])

    def test_follow_forms_and_api_share_account_and_site_limits(self):
        self.store.cfg["features"]["following"] = True
        uid, a = self.account("birch")
        _, b = self.account("elm")
        nonce = a.jar[account_ui.CSRF] = identity.secret()
        url = "/en/ideas/garden/"
        form = dict(action="follow", url=url)
        with patch.object(for_you, "Release", return_value=SimpleNamespace(targets={url: ()})):
            for _ in range(60):
                self.assertEqual(a.send("/api/following", form, editor=True)[0], 200)
            proof = account_ui.csrf(nonce, a.session, "following")
            self.assertEqual(a.send(for_you.BASE, dict(form, csrf=proof, action="unfollow"))[0], 429)
            self.assertEqual(b.send("/api/following?url="+url)[0], 200)
            self.assertEqual(b.send("/api/following", form, editor=True)[0], 200)
            self.assertIn(url, for_you.subscriptions(self.db, uid))
        limits = server.Limits()
        with patch.object(server, "Limits", return_value=limits):
            handler = server.make_handler(self.store, 0, "test.invalid")
        for _ in range(600):
            self.assertTrue(limits.ok(("following", "GET"), 600))
        with patch.object(for_you, "Release") as release:
            self.assertEqual(b.__class__(handler).send("/api/following?url="+url)[0], 401)
            b.handler = handler
            self.assertEqual(b.send(for_you.BASE)[0], 429)
            self.assertEqual(b.send("/api/following?url="+url)[0], 429)
            release.assert_not_called()

    def test_site_intake_across_owners_and_admitted_rounds(self):
        _, a = self.account("birch")
        _, b = self.account("ash")
        def submit(browser):
            with self.connect(write=True) as db:
                return intake.admit(db, auth.user_for_cookie(browser.session), "First", "comment",
                                    dict(text="A question"), server.Api)
        with patch.object(intake, "SITE_SUBMISSIONS", 2):
            ticket, held = submit(a)
            self.assertTrue(held)
            self.db.execute("UPDATE intake SET state='accepted' WHERE ticket=?", (ticket,))
            self.assertFalse(submit(a)[1])
            with self.assertRaises(server.Api) as caught:
                submit(b)
            self.assertEqual(caught.exception.code, 429)
        with patch.object(intake, "SITE_BYTES", 4096), self.assertRaises(server.Api) as caught:
            submit(b)
        self.assertEqual(caught.exception.code, 429)
        self.assertEqual(self.db.execute("SELECT count(*) FROM intake").fetchone()[0], 2)

    def test_csp_covers_only_the_static_inline_script(self):
        _, reader = self.account("spruce")
        status, headers, shell = reader.send("/", prefix="/edit")
        self.assertEqual(status, 200)
        boot, = re.findall(r"<script>(.*?)</script>", shell, re.S)
        digest = base64.b64encode(hashlib.sha256(boot.encode()).digest()).decode()
        csp = headers["Content-Security-Policy"]
        self.assertEqual(re.search(r"script-src ([^;]+)", csp)[1], f"'self' 'sha256-{digest}'")
        self.assertIn("form-action 'self'", csp)
        for path in ("/account/", "/account/report/", "/account/inbox/"):
            status, headers, html = reader.send(path)
            self.assertEqual(status, 200)
            self.assertNotIn("<script", html)
            self.assertNotIn("script-src", headers["Content-Security-Policy"])
            self.assertIn("default-src 'none'", headers["Content-Security-Policy"])
            self.assertEqual(headers["Cache-Control"], "no-store")


class PrivateReview(unittest.TestCase):
    def test_patch_upload_is_flat_bounded_escaped_and_bound_to_preview(self):
        box = fixture(self, code.AccountFixture)
        box.fixture_queue()
        route = "/account/propose/"
        status, _, page = box.b.send(route)
        self.assertEqual(status, 200)
        proof = re.search('name="csrf" value="([^"]+)"', page)[1]
        fields = dict(csrf=proof, title="<em>Draft</em>", why="Check", credit="yes", patch=code.MAIL)

        def upload(raw, **kwargs):
            return post(box.handler, route, raw, ORIGIN, cookies(box.b), content_type=pictures.TYPE, **kwargs)

        def encoded(**changes):
            return pictures.encoded(dict(fields, **changes)).replace(
                b'name="patch"', b'name="patch"; filename="change.patch"\r\nContent-Type: text/plain')

        with patch.object(code.patch_box, "check", return_value=True) as check:
            for body in (pictures.encoded(fields), encoded(extra="x"), encoded().replace(b'"why"', b'"title"'),
                         encoded(patch="a" * (code.intake.LIMIT+1)), encoded(why="/srv/private/source"),
                         encoded(why="u123abc45")):
                self.assertEqual(upload(body)[0], 400)
            self.assertEqual(upload(encoded(), length=len(encoded())+1)[0], 400)
            self.assertEqual(upload(encoded(csrf="wrong"))[0], 403)
            check.assert_not_called()
            status, body = upload(encoded())
            self.assertEqual(status, 200)
            self.assertIn(b"&lt;em&gt;Draft&lt;/em&gt;", body)
            self.assertNotIn(b"<em>Draft", body)
            data = dict(re.findall('name="(csrf|preview)" value="([^"]+)"', body.decode()))
            data["preview"] += "x"
            self.assertEqual(upload(pictures.encoded(data))[0], 403)
            check.assert_called_once()
            self.assertFalse(box.rows)
            with patch.object(code.intake, "upload") as parse:
                self.assertEqual(upload(encoded())[0], 429)
                parse.assert_not_called()

    def test_patch_code_site_budget_includes_other_accounts(self):
        box = fixture(self, code.AccountFixture)
        other = box.browser("birch")
        self.assertTrue(identity.throttle(box.db, "patch-code:all", 120, cost=119))
        self.assertIsNotNone(code.intake.issue(box.b.session))
        self.assertIsNone(code.intake.issue(other.session))

    def test_only_site_author_can_read_private_code_in_review_groups(self):
        box = fixture(self, queue.Inbox)
        box.flags.update(platform_proposals=True)
        box.grant.update(scopes=["language:en"], kinds=["code"])
        box.add("code", lang="en", part="/en/contribute/tasks/", submitted_by="other",
                new="Private diff", number=1)
        view = queue.review.present
        row, = view(box.store, queue.AUTHOR)["waiting"]
        self.assertIn("Private diff", str(view(box.store, queue.AUTHOR, row["group"])))
        self.assertEqual(view(box.store, queue.MAINT)["waiting"], [])
        with self.assertRaises(LookupError):
            view(box.store, queue.MAINT, row["group"])
        with patch.dict(os.environ, OSOS_MADE_BY="ai"):
            self.assertFalse(view(box.store, queue.AUTHOR)["waiting"])

    def test_moderation_escapes_evidence_and_never_renders_it_in_summary(self):
        box = fixture(self, moderation.Safety)
        markup = '<b title="example">private</b>'
        box.post(text=markup)
        box.report(box.read(box.reader)[0]["report"], moderation.SPAM, note=markup)
        html = box.get(box.other)
        self.assertNotIn(markup, html)
        self.assertGreaterEqual(html.count("&lt;b title="), 2)
        self.assertNotIn("private", box.get(box.b, moderation.SUMMARY))

    def test_assistant_site_limits_survive_discard_and_new_owner(self):
        box = fixture(self, assistant.Assistant)
        first = box.issue()
        second = box.issue(box.author())
        raw = json.dumps(assistant.DRAFT).encode()
        self.assertEqual(post(box.handler, assistant.API, raw, "Authorization: Bearer "+first,
                              length=len(raw)+1)[0], 403)
        with patch.object(assistant.drafts, "SITE_DAILY", 1):
            self.assertEqual(box.agent(first), 201)
            ref, = box.book.execute("SELECT ref FROM assistant_drafts").fetchone()
            self.assertEqual(box.post(op="discard", ref=ref)[0], 303)
            self.assertEqual(box.agent(second), 429)
            box.book.execute("UPDATE assistant_drafts SET created=created-90000, sent=created")
            box.book.commit()
            self.assertEqual(box.agent(first), 201)
            self.assertEqual(box.post(**box.review())[0], 429)
            self.assertFalse(box.rows)

    def test_report_form_framing_and_lookup_limit(self):
        raw = urlencode(dict(do="support", resource="time", text="A day")).encode()
        with patch.dict(say.HITS, clear=True), patch.object(say.note_form, "respond") as write:
            self.assertEqual(post(say.H, "/say?note", raw, ORIGIN, content_type=FORM,
                                  length=len(raw)+1)[0], 400)
            write.assert_not_called()
            self.assertEqual(post(say.H, "/say", b"{}", ORIGIN, length=3)[0], 400)
            for _ in range(600):
                self.assertFalse(say.limited("lookup", 600))
            self.assertEqual(post(say.H, "/say?status", b"code=x", ORIGIN, content_type=FORM)[0], 429)

    def test_paper_reports_exclude_approved_and_resolved_test_rows(self):
        # Exercise the real queue and transactions with shared in-memory SQLite.
        connect = sqlite3.connect
        location = "file:sec-recheck?mode=memory&cache=shared"
        keeper = connect(location, uri=True)
        self.addCleanup(keeper.close)
        with (patch.object(reader_reports, "Path") as path,
              patch.object(sqlite3, "connect", lambda _: connect(location, uri=True))):
            folder = path.return_value.resolve.return_value
            folder.stat.return_value.st_mode = 0o700
            folder.__truediv__.return_value.is_symlink.return_value = False
            reports = reader_reports.Queue("/fixture", "x"*32, lambda _: False, enabled=True)
            for i, test in enumerate((True, False, True, False), 1):
                key = reports.submit("visitor", slug=reader_reports.PAPER, lang="en", version=1,
                                     anchor=f"p-intro-{i}", problem="Private", pen="Test Pen" if test else "Brook",
                                     test_account=test)
                self.assertEqual(len(reports.waiting()), 1)
                with self.assertRaises(ValueError):
                    reports.moderate(key, "accept", "u123abc45")
                reports.moderate(key, "accept", "Clarify this")
                if i > 2:
                    with patch.dict(os.environ, OSOS_MADE_BY="person"):
                        reports.decide(key, "closed")
            self.assertEqual([x["pen"] for x in reports.public()], ["Brook"])
            self.assertEqual([x["pen"] for x in reports.public(True)], ["Brook", "Brook"])
            keeper.execute("UPDATE reviews SET summary='/srv/private/example'")
            keeper.commit()
            self.assertEqual(reports.public(True), [])

    def test_design_upload_capacity_and_mislabelled_file(self):
        box = fixture(self, pictures.Findings)
        fields = dict(pictures.BASE, mode="design", affected="Readers", unchanged="Hard to read")
        with patch.object(pictures.findings, "READERS") as readers:
            readers.acquire.return_value = False
            self.assertEqual(pictures.send(pictures.sample(), fields)[0], 429)
            readers.release.assert_not_called()
        self.assertEqual(pictures.send(b"ordinary text", fields)[0], 400)
        self.assertFalse(box.rows)
        self.assertEqual(pictures.send(pictures.sample("PNG"), fields)[0], 201)
        self.assertNotIn("Private", str(box.rows))


class Projections(unittest.TestCase):
    def test_held_test_unlisted_and_local_details_never_reach_search(self):
        Tree.files.clear()
        self.addCleanup(Tree.files.clear)
        root = Tree("/fixture")
        (root/"en/about/index.html").write_text('<main><h1>About</h1>Public words u123abc45 /srv/private/example '
                                               '<p data-status="held">Secret</p><p data-test-account>Test pen</p></main>')
        people = []
        for handle, flags in [("birch", {"listed": False}), ("tree", {"test_account": True}),
                              ("ash", {"test": True}), ("oak", {"role": "Test account"})]:
            people.append(dict(id=handle, **flags))
            (root/f"en/people/{handle}/index.html").write_text("<main><h1>Secret</h1></main>")
        (root/"api/people.json").write_text(json.dumps(dict(people=people)))
        (root/"en/faq/index.html").write_text('<body data-visibility="held"><main><h1>Secret</h1></main></body>')
        (root/"en/ask/index.html").write_text('<article data-test-account><h1>Secret</h1></article>')
        (root/"en/ideas/garden/index.html").write_text("<main><h1>Secret</h1></main>")
        item = dict(kind="idea", status="held", url="/en/ideas/garden/", languages=["en"], title="Secret", summary="")
        (root/"api/items.json").write_text(json.dumps([item]))
        (root/"fa/about/index.html").write_text("<main><h1>About</h1></main>")
        site_search.build(root)
        index = str([data for path, data in root.files.items()
                     if path.name == "search.json" or (root/"en/search") in path.parents])
        self.assertIn("Public words", index)
        self.assertNotRegex(index, "Secret|Test pen|u123abc45|/srv/")

    def test_follow_catalogues_recheck_release_and_profile_flags(self):
        item = dict(kind="idea", url="/en/ideas/garden/", project=[], title="Garden")
        data = dict(items=[item], people=dict(people=[]), projects=dict(projects=[]), papers=dict(papers={}))
        store = SimpleNamespace(cfg=dict(follow_release_api="/fixture/api"))
        with (patch.object(Path, "resolve", lambda p, **kw: p),
              patch.object(Path, "read_text", lambda p: json.dumps(data[p.stem]))):
            for flags in ({}, {"status":"held"}, {"private":True}, {"test":True}, {"state":"hidden"},
                          {"test_account":True}, {"public":False}, {"listed":False}):
                data["items"] = [dict(item, **flags)]
                self.assertEqual(bool(following.catalogue(store)), not flags)
                self.assertEqual(bool(for_you.Release(store).targets), not flags)
        with patch.object(Path, "resolve", return_value=Path("/elsewhere")), self.assertRaises(ValueError):
            following.read_release(Path("/fixture/api"), "items")
        with patch.dict(os.environ, OSOS_NOTE_PUBLIC=str(ROOT)), patch.object(Path, "stat", return_value=SimpleNamespace(st_size=1)):
            for flags in (dict(test=True), dict(test_account=True), dict(listed=False)):
                profile = dict(id="brook", display_name="Brook", profile_work=True, **flags)
                with patch.object(Path, "read_text", return_value=json.dumps(dict(people=[profile]))):
                    self.assertFalse(profile_credits.released_profile("brook", "Brook", bool(flags.get("test"))))
        store.cfg["features"] = dict(public_copies=True)
        self.assertFalse(proposal_page.published(store, {}, dict(status="open", test_account=True), {}))


if __name__ == "__main__":
    unittest.main()
