"""Offline release routes, decisions, privacy boundaries and the measurement log."""
from contextlib import ExitStack
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlsplit

from bs4 import BeautifulSoup
import walk
import contributor
import reader
import researcher


class Journeys(unittest.TestCase):
    def setUp(self):
        self.stack = self.enterContext(ExitStack())

    def configuration(self, f):
        self.assertEqual(f.store.cfg["features"], walk.FLAGS)
        self.assertEqual(f.store.cfg["signup"], walk.CONFIG["signup"])
        self.assertEqual(set(f.store.review_papers), {"First"})
        self.assertFalse(f.store.paragraph_comments)

    def assets(self, f, pages):
        for text in pages.values():
            doc = BeautifulSoup(text, "html.parser")
            for tag in doc.select("script[src], link[rel=stylesheet]"):
                url = tag.get("src") or tag["href"]
                if url in walk.routes.ASSETS:
                    self.assertTrue(walk.routes.ASSETS[url].is_file(), url)
                else:
                    status, headers, body = walk.public(f, pages, url, SimpleNamespace(method="GET"))
                    self.assertEqual(status, 200, url)
                    self.assertTrue(body and headers["Content-Type"])

    def test_curiosity_and_depth(self):
        f = walk.paper_fixture(self.stack)
        self.configuration(f)
        self.assets(f, {walk.PAPER: f.article})
        html = BeautifulSoup(f.article, "html.parser")
        self.assertEqual(html.select_one("#paper-summary .rp-shortcut")["href"], "#s-lay-summary")
        self.assertIn("Not checked by a person", html.select_one(".rp-review").text)
        self.assertIn("Nothing here has been tested", html.select_one("#p-lay-summary-1").text)
        self.assertIn("Peer review without gatekeeping", html.select_one("#ref-12").text)
        self.assertTrue(html.select('#p-3-12 a[href="#ref-12"]'))
        for target in ("s-lay-summary", "s-3", "s-7", "s-8"):
            self.assertTrue(html.select_one(f'.rp-contents a[href="#{target}"]'))
            self.assertTrue(html.select_one("#reading #" + target))
        for level, anchor in (("new", "s-lay-summary"), ("background", "research-questions"), ("expert", "reading")):
            link = html.select_one(f'.rp-more [data-levels~="{level}"] a')
            self.assertEqual(link["href"], "#" + anchor)
            self.assertTrue(html.find(id=anchor))
        self.assertTrue(html.select_one("details#research-questions li"))

    def test_claims_and_their_sources_in_both_languages(self):
        r = walk.reading
        dist = r.build(changed=False)
        english = dist.html(walk.PAPER)
        for lang in ("en", "fa"):
            page = dist.html(walk.PAPER.replace("/en/", f"/{lang}/"))
            guide = page.select_one(".ds.rp-evidence")
            base = "" if lang == "en" else walk.PAPER
            if lang == "fa":
                self.assertFalse(page.select("[data-feedback]"))
                self.assertIn("چقدر مطمئنیم", guide.text)
            else:
                self.assertEqual(guide.find_previous_sibling()["id"], "s-lay-summary")
                self.assertIn("one user", guide.text)
            self.assertEqual(guide.p.a["href"], base + "#p-7-1")
            self.assertEqual(len(guide.select("li")), 4)
            for row, (paragraph, ref) in zip(guide.select("li"), [(12, 12), (27, 18), (19, 29), (22, 34)]):
                claim, source = row.select("a")
                self.assertEqual(claim["href"], base + f"#p-3-{paragraph}")
                self.assertEqual(source["href"], base + f"#ref-{ref}")
                self.assertTrue(english.select_one(f'#p-3-{paragraph} a[href="#ref-{ref}"]'))
                self.assertTrue(english.select_one(f'#ref-{ref} a[href^="https://"]'))
        guide = r.papers.read(walk.ROOT / "site/projects" / r.SLUG / "in-short.yml")
        # A renumbered or removed citation must never silently point elsewhere.
        with self.assertRaisesRegex(ValueError, "summary source"):
            r.papers.evidence_guide(walk.paper().replace('href="#ref-12"', 'href="#ref-13"'), guide, "en")

    def test_feedback_matches_the_release_and_survives_sign_in(self):
        f = walk.paper_fixture(self.stack)
        page = BeautifulSoup(f.article, "html.parser")
        parts = walk.pilot.pilot.release(f.sp, ValueError).parts
        rows = page.select("#reading .rp-note[data-feedback]")
        self.assertEqual(len(rows), len(page.select('#reading p[id^="p-"]')))
        for row in rows:
            p = row.find_previous_sibling()
            anchor = p["id"]
            self.assertEqual(parts[anchor], p.text.strip())
            self.assertEqual(row["id"], "report-" + anchor)
            report = row.select_one('a[href^="/account/errors/"]')
            self.assertEqual(report["href"], walk.pilot.URL + "?paragraph=" + anchor)
            copy = row.select_one('a[data-copy]')
            self.assertEqual(copy["data-copy"], anchor)
            self.assertEqual(urlsplit(parse_qs(urlsplit(copy["href"]).query)["next"][0]).fragment, anchor)
        self.assertFalse(page.select("#paper-summary [data-feedback], .rp-ref + .rp-note"))
        row = page.select_one("#report-" + reader.ANCHOR)
        form = row.select_one('a[href^="/account/errors/"]')["href"]
        status, headers, _ = f.b.send(form)
        self.assertEqual(status, 303)
        login = urlsplit(headers["Location"])
        self.assertEqual(login.path, "/account/login/")
        self.assertEqual(parse_qs(login.query)["next"], [form])
        self.assertEqual(f.visit(f.reader, form).blockquote.text, parts[reader.ANCHOR])
        signup = BeautifulSoup(f.b.send(row.select_one('a[data-copy]')["href"])[2], "html.parser")
        self.assertEqual(signup.select_one(".copy-context a")["href"], walk.PAPER + "#" + reader.ANCHOR)

    def test_no_feedback_on_ineligible_text(self):
        r = walk.reading
        invalid = ('<p id="p-test-0">Zero</p><p id="p-test-1">One</p>' * 2 +
                   '<p id="p-test-2"><em> </em></p><p id="p-test-3">' + 'a' * 12001 + '</p>')
        bar = f'<div id="paper-bar" data-paper="{r.SLUG}"></div>'
        page = r.paper_workspace.copy_links(bar + r.papers.paragraph_actions(invalid, walk.PAPER), r.SLUG, "en")
        self.assertNotIn("rp-note", page)
        self.assertNotIn('data-copy="p-', page)
        sample = '<p id="p-test-1">Text</p>'
        for url in ("/en/wlf-paper/", "/en/papers/other/", walk.PAPER.replace("/en/", "/fa/")):
            self.assertEqual(r.papers.paragraph_actions(sample, url), sample)
        with patch.object(r.papers.notes, "promise", return_value=0):
            self.assertNotIn("data-feedback", r.papers.paragraph_actions(sample, walk.PAPER))

    def test_member_decision_and_receipt(self):
        f = walk.paper_fixture(self.stack)
        self.configuration(f)
        form = walk.pilot.URL + "?paragraph=" + reader.ANCHOR
        self.assertEqual(f.b.send(form)[0], 303)
        empty = f.visit(f.reader)
        self.assertTrue(empty.find("a", href=walk.PAPER + "#reading"))
        self.assertIn("Report an error", empty.text)
        sent = f.send(path=form, text=reader.REPORT, source=reader.SOURCE)
        code = sent.select_one("[role=status] strong").text
        self.assertIn("Waiting for review", sent.article.text)
        self.assertNotIn(reader.REPORT, f.visit(f.other).text)
        self.assertNotIn(reader.REPORT, f.article)
        f.visit(f.other, data=dict(f.fields(f.other, "lookup"), code=code), status=404)
        decision = dict(f.fields(f.author_browser, "decline"), answer=reader.ANSWER)
        f.visit(f.author_browser, data=decision)
        lookup = dict(f.fields(f.reader, "lookup"), code=code)
        self.assertIn(reader.ANSWER, f.visit(f.reader, data=lookup).article.text)
        self.assertNotIn(reader.ANSWER, f.visit(f.other).text)
        self.assertEqual(f.fixes()["fixes"], [])

    def test_author_and_sender(self):
        r = walk.review
        c = researcher.fixture(self.stack)
        self.configuration(c.f)
        self.assertNotIn(r.SUMMARY, c.member.send(r.ACCOUNT)[2])
        c.admit()
        self.assertEqual(c.member.send(r.PAGE)[0], 404)
        for ticket, status, reason in [(c.ticket, "accepted", r.CONFIRM),
                                       (c.ticket, "rejected", r.NOTE), (c.second, "returned", r.REASON)]:
            detail = c.x.api(c.owner, r.detail(ticket))
            self.assertEqual(c.x.inbox(c.owner)["review_order"][0]["tid"], ticket)
            data = dict(id=r.FID, proposal=ticket, status=status, reason=reason,
                        review_revision=detail["revision"])
            if status == "returned":
                self.assertEqual(detail["claims"][0]["source"], researcher.EVIDENCE)
            if status != "returned":
                part = next(p for p in detail["paragraphs"] if p["state"] == "open")
                data.update(tids=[part["id"]], shown={part["id"]: part["after"]})
            c.x.api(c.owner, "/api/changedecide", data)
        self.assertFalse(c.x.inbox(c.owner)["waiting"])
        self.assertEqual(c.f.text[r.FID], r.BASE.replace("blue", "green"))
        receipt = c.x.writer.send(r.PAGE)[2]
        self.assertIn(researcher.CREDIT, receipt)
        self.assertIn(r.NOTE, receipt)
        self.assertNotIn(r.REASON, receipt)

    def test_contributor_and_separate_pinned_catalogue(self):
        c, pages = contributor.fixture(self.stack)
        self.configuration(c.x)
        self.assets(c.x, pages)
        topic = BeautifulSoup(pages[contributor.TOPIC], "html.parser")
        self.assertTrue(topic.select_one('#problem a[href="' + contributor.DETAIL + '"]'))
        detail = BeautifulSoup(pages[contributor.DETAIL], "html.parser")
        self.assertEqual(detail.select_one("[data-follow]")["data-follow"], contributor.DETAIL)
        self.assertIn("Not open yet", detail.select_one("#needs").text)
        self.assertIn("can’t send a proposal", detail.select_one("#proposals").text)
        if not walk.CONFIG.get("follow_release_api"):
            status, headers, response = c.reader.send(walk.feed.BASE)
            self.assertEqual(status, 503)
            self.assertIn("no-store", headers["Cache-Control"])
            self.assertIn("text/html", headers["Content-Type"])
            self.assertIn("Try again", response)
            c.x.status(contributor.DETAIL, code=503)
        # Separate control, excluded from the measured path. Even with the
        # item's public projection, the umbrella page is not a follow target.
        c.x.store.cfg["follow_release_api"] = "/fixture/api"
        c.x.status(contributor.TOPIC, code=404)
        c.x.toggle(contributor.DETAIL)
        self.assertEqual(c.export(c.reader)["followed_pages"], [contributor.DETAIL])
        self.assertEqual(c.export(c.other)["followed_pages"], [])
        c.x.toggle(contributor.DETAIL, "unfollow")
        self.assertEqual(c.export(c.reader)["followed_pages"], [])

    def test_clicks_and_clock_exclude_capture(self):
        w = walk.Walk("sample", 375, self.stack, None)
        page = Mock()
        with patch.object(walk, "perf_counter", side_effect=[1, 1.1, 1.2, 1.8, 2]), \
                patch.object(walk, "visit"), patch.object(walk.routes, "check"):
            w.open(page, "/en/", "Start")
            w.capture(page, "test")
            w.click(page, "Follow", "Only on this device")
        self.assertEqual(w.result()["ms"], 400)
        self.assertEqual(w.result()["clicks"], 1)
        self.assertEqual(w.events[-1]["explanation"], "Only on this device")


if __name__ == "__main__":
    unittest.main()
