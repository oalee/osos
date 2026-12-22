"""Offline credit rehearsal with the account, review and error handlers in memory."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup
import test_err_pilot as errors
import test_cj1718 as reviews
import test_journey_fix as journey
import profile_credits
from say import paper_reports

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import people
import people_index
import profile_work


def member():
    return dict(id="brook", display_name="Brook", pseudonym=True, profile_work=True, profile_records=True,
                projects=[dict(slug="river", title="River study",
                               paper=dict(title="Counting birds", url="/en/papers/river/"))],
                work=[dict(kind="accepted", project="river", date="2026-12-01", ai=True)])


def page(person):
    return BeautifulSoup(people_index.member_profile("en", person), "html.parser")


class Public(unittest.TestCase):
    def test_graph_and_snapshot(self):
        pen = member()
        twin = dict(member(), id="brook-two")
        records = [dict(scope="river", id="river/I-999", fields={})]
        graph = [dict(id="person/stream", kind="person", file="site/people/brook.yml"),
                 dict(id="river/I-999", kind="idea", title="Track a flock", by="person/stream"),
                 dict(id="river/I-123", kind="idea", title="Unreleased", by="person/stream")]
        sheet = dict(credit="named", profile="brook", pen="Brook")
        reports = {"river": dict(versions={"2": [sheet, dict(sheet, credit="count"),
                                                dict(sheet, pen="Old pen"), dict(sheet, credit="unnamed"),
                                                dict(credit="named", pen="Brook")]})}
        profile_work.attach([pen, twin], graph, records, reports)
        doc = page(pen)
        self.assertEqual(len(doc.select(".profile-paths section")), 3)
        self.assertEqual(doc.select_one('[href="/en/ideas/river-i-999/"] bdi').text, "Track a flock")
        self.assertEqual(len(doc.select('[href="/en/papers/river/versions/#v2"]')), 1)
        self.assertTrue(doc.select_one('[href$="#paper-changes"]'))
        self.assertIn("AI-assisted", doc.text)
        self.assertIn("Pen name", doc.text)
        self.assertTrue(doc.select_one('[data-profile-edit][hidden][href="/account/#profile"]'))
        self.assertNotRegex(str(doc), "Unreleased|I-999|site/people|person/stream|Old pen")
        self.assertNotRegex(page(twin).text, "Track a flock|Reviewed version")
        for extra in (dict(private=True), dict(visibility="blind"), dict(withdrawn=True)):
            p = member()
            profile_work.attach([p], graph, [dict(records[0], **extra)], {})
            self.assertNotIn("ideas", p)
        curated = member()
        profile_work.attach([curated], [dict(graph[0], author=True, lead=[]), *graph[1:]], records, {})
        self.assertNotIn("ideas", curated)
        hidden = dict(member(), profile_work=False)
        profile_work.attach([hidden], graph, records, reports)
        self.assertNotRegex(page(hidden).text, "Track a flock|Reviewed version")

    def test_public_draft_and_private_projects(self):
        _, _, allowed = people.catalogue(ROOT / "site")
        self.assertTrue(allowed("open-science-civic-tech"))
        self.assertFalse(allowed("wlf-propaganda"))
        for flag in ("blind", "private", "withdrawn", "draft"):
            self.assertTrue(people.withheld({flag: True}))
        self.assertNotRegex(people.public_text("Sage I-123 uab123abc /home/local/file xdeadbeef"),
                            "I-123|uab123abc|/home|xdeadbeef")

    def test_accepted_passages_and_ai_in_release(self):
        fixture = ("\x1e2026-12-01\0An internal message\n\nChange: accept\n"
                   "Account-credit: brook\nAccepted-words: 7\nAI-help: yes (private model)\n"
                   "\0\nsite/projects/river/paper.md\0")
        with patch.object(people.subprocess, "run") as git, patch.object(
                people.subprocess, "check_output", return_value=fixture):
            git.return_value.returncode = 0
            work = people.contributions([], {"brook": dict(member(), platform_account=True)},
                                        lambda slug: slug == "river")
        self.assertEqual(work["brook"], [dict(kind="accepted", project="river", date="2026-12-01",
                                             ai=True, words=7)])
        doc = page(dict(member(), work=work["brook"]))
        self.assertIn("Accepted passage · 7 words · AI-assisted", doc.text)
        self.assertNotRegex(str(doc), "private model|internal message|paper.md")

    def test_report_and_ambiguous_pen(self):
        fixture = ("\x1e2026-12-01\0Fix\n\nChange: fix\nReported-by: Brook\n"
                   "\0\nsite/projects/river/paper.md\0")
        pen = {"display_name": "Brook", "projects": ["river"]}
        with patch.object(people.subprocess, "run") as git, patch.object(
                people.subprocess, "check_output", return_value=fixture):
            git.return_value.returncode = 0
            work = people.contributions([], {"brook": pen}, bool)
            self.assertTrue(work["brook"][0]["report"])
            self.assertFalse(people.contributions([], {"brook": pen, "other": pen}, bool))
            self.assertFalse(people.contributions([], {"brook": dict(pen, platform_account=True)}, bool))
        doc = page(dict(member(), work=work["brook"]))
        self.assertIn("Reported an error", doc.select(".profile-paths section")[0].text)

    def test_pinned_profile(self):
        with patch.dict(os.environ, OSOS_NOTE_PUBLIC=str(ROOT)), patch.object(
                Path, "stat", return_value=journey.SimpleNamespace(st_size=256)), patch.object(
                Path, "read_text", return_value=json.dumps({"people": [member()]})):
            self.assertTrue(profile_credits.released_profile("brook", "Brook", False))
            for args in [("brook", "Other", False), ("brook", "Brook", True), ("other", "Brook", False)]:
                self.assertFalse(profile_credits.released_profile(*args))

    def test_empty_and_marks(self):
        p = dict(id="robin", display_name="<Rob & in>", profile_work=True, projects=[])
        doc = page(p)
        self.assertFalse(doc.select(".profile-paths"))
        self.assertFalse(doc.select(".item-tabs,.profile-empty"))
        self.assertIn("<Rob & in>", doc.text)
        for key, label in (("test", "Test account"), ("ai", "AI agent")):
            marked = page(dict(p, **{key: True}))
            self.assertIn(label, marked.h1.text)
            self.assertTrue(marked.select_one(".initial." + key))
        self.assertFalse(page(dict(p, former=True)).select("[data-profile-edit],.profile-live"))

    def test_snapshot_link_requires_explicit_permission(self):
        f = reviews.Reports()
        self.addCleanup(f.doCleanups)
        f.setUp()
        self.assertNotIn('value="linked"', f.panel(f.reviewer))
        with self.assertRaises(PermissionError):
            f.act(f.reviewer, **dict(reviews.SHEET, credit="linked"))
        f.store.cfg["features"]["profile_credits"] = True
        self.assertIn('value="linked"', f.panel(f.reviewer))
        f.act(f.reviewer, **dict(reviews.SHEET, credit="linked", profile="impostor"))
        self.assertEqual(paper_reports.projection(f.db), {})
        f.resolve()
        f.respond()
        linked = paper_reports.projection(f.db)
        self.assertEqual(linked[reviews.SLUG]["versions"]["2"][0]["profile"], "ash")
        self.assertNotRegex(str(linked), "private-reviewer|impostor")
        receipt, = profile_credits.review_receipts(f.store, f.reviewer, str)
        self.assertTrue(receipt["private"])
        self.assertEqual(receipt["url"], "/account/#reviews")
        self.assertEqual(profile_credits.review_receipts(f.store, f.author, str), [])

    def test_review_consent_can_be_removed(self):
        f = reviews.Reports()
        self.addCleanup(f.doCleanups)
        f.setUp()
        f.store.cfg["features"]["profile_credits"] = True
        f.act(f.reviewer, **dict(reviews.SHEET, credit="linked"))
        f.act(f.reviewer, slug=reviews.SLUG, version=2, revision=1, op="credit", credit="named")
        f.resolve()
        f.respond()
        self.assertNotIn("profile", str(paper_reports.projection(f.db)))

    def test_script(self):
        node = os.getenv("NODE") or shutil.which("node")
        if not node:
            self.skipTest("Set NODE for the account control")
        subprocess.run([node, "tests/account_menu.cjs"], cwd=ROOT, check=True)


ROUTE = "/api/profile-credits?handle=brook"


def credits(browser, status=200):
    code, headers, body = browser.send(ROUTE, prefix="/edit", editor=True)
    assert code == status, (code, body)
    assert headers["Cache-Control"] == "no-store"
    if code == 200:
        return json.loads(body)["credits"]


class Decisions(unittest.TestCase):
    def setUp(self):
        j = self.j = journey.Member()
        self.addCleanup(j.doCleanups)
        j.setUp()
        self.enterContext(patch.dict(os.environ, OSOS_NOTE_PUBLIC=""))
        self.f = j.f

    def test_accepted_before_export(self):
        j = self.j
        credits(j.writer, 404)
        self.f.flags["profile_credits"] = True
        ticket = j.submit("green")["id"]
        self.assertEqual(credits(j.writer), [])
        j.moderate(ticket)
        threads = self.f.threads[journey.FID]
        first, second = journey.proposals.parts(threads, threads[ticket])
        owner = journey.auth.user_for_cookie(j.owner.session)
        j.store.change_decide(journey.FID, owner, dict(tids=[first["id"]], status="accepted"))
        self.assertEqual(j.store.pending[journey.FID, owner["id"]]["accepted_words"], 3)
        j.store.change_decide(journey.FID, owner, dict(tids=[second["id"]], status="rejected", reason="No evidence."))
        self.f.db.execute("UPDATE accounts SET dirty=1 WHERE handle='brook'")
        row, = credits(j.writer)
        self.assertTrue(row["private"])
        self.assertIn("3 words", row["text"])
        self.assertNotRegex(str(row), r"green|bird|evidence|/fixtures|Brook|" + ticket)
        self.assertIn("3 words", j.writer.send("/account/")[2])
        self.assertEqual(credits(self.f.b), [])
        self.assertEqual(credits(j.owner), [])
        with patch.object(profile_credits, "released_profile", return_value=True):
            self.assertEqual(credits(self.f.b), [])
            with patch.object(profile_credits.proposal_page, "published", return_value=True):
                public, = credits(self.f.b)
                self.assertFalse(public["private"])
                self.assertEqual(public["url"], "/edit" + journey.PAGE)
                self.f.db.execute("UPDATE accounts SET listed=0 WHERE handle='brook'")
                self.assertEqual(credits(self.f.b), [])
                self.assertTrue(credits(j.writer)[0]["private"])
                self.f.db.execute("UPDATE accounts SET listed=1 WHERE handle='brook'")
                first.update(status="partial", landed="green", ai=True)
                self.assertIn("1 word · AI-assisted", credits(self.f.b)[0]["text"])
                first.pop("account_credit")
                self.assertEqual(credits(self.f.b), [])
                first["account_credit"] = True
                self.f.store.blind.add("First")
                self.assertEqual(credits(j.writer), [])
                self.f.store.blind.clear()
                self.f.db.execute("UPDATE accounts SET deleted=1 WHERE handle='brook'")
                self.assertEqual(credits(self.f.b), [])


class Fixes(unittest.TestCase):
    def test_named_correction_and_release_drift(self):
        f = errors.Pilot()
        self.addCleanup(f.doCleanups)
        f.setUp()
        f.flags["profile_credits"] = True
        self.enterContext(patch.object(profile_credits, "released_profile", return_value=True))
        self.assertIn('value="profile"', str(f.visit(f.reader, errors.FORM)))
        f.send(byline="profile")
        self.assertEqual(credits(f.b), [])
        f.fix()
        f.visit(f.author_browser, data=dict(f.fields(f.author_browser, "accept"), answer=errors.ANSWER))
        row, = credits(f.b)
        self.assertEqual(row["url"], errors.notes.PAPER + "#" + errors.ANCHOR)
        self.assertIn("fixed in version 3", row["text"])
        self.assertEqual(set(row), {"text", "url", "private"})
        original = json.loads(f.queue)
        for changed in (dict(profile_credit=False), dict(credit=""), dict(submitted_by="someone-else"), dict(test_account=True)):
            f.queue = json.dumps(dict(original, **changed))
            self.assertEqual(credits(f.b), [])
        f.queue = json.dumps(original)
        f.article = f.article.replace("Corrected", "Different")
        self.assertEqual(credits(f.b), [])


if __name__ == "__main__":
    unittest.main()
