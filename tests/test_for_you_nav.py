"""Offline account routes with in-memory sessions, grants and released records."""
import json
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup
import test_discuss as threads
import test_record_edit as edits
import test_record_links as links
import test_record_maintain as care
import test_record_merge as merges
import test_project_join as projects
import inbox

QUEUE = "/account/for-you/"


class ForYou(unittest.TestCase):
    def fixture(self, cls):
        case = cls()
        self.addCleanup(case.doCleanups)
        case.setUp()
        return case

    def page(self, browser, url=QUEUE):
        code, headers, body = browser.send(url)
        self.assertEqual(code, 200, body[:200])
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertNotIn("/home/", body)
        self.assertNotIn("/tmp/", body)
        return BeautifulSoup(body, "html.parser")

    def row(self, browser, kind, heading, href, count):
        page = self.page(browser)
        item, = [li for li in page.select(".queue li") if li.strong.text == kind]
        self.assertEqual(item.find_previous("h2").text, heading)
        self.assertIn(href, [a["href"] for a in item.select("a")])
        self.assertEqual(json.loads(browser.send("/api/me")[2])["waiting"], count)
        return item

    def test_adoption_answers_objections_deadline_and_access(self):
        x = self.fixture(care.Maintenance)
        x.post(x.a, "step")
        x.post(x.c, "ask")
        url = care.pages.address("river")
        self.row(x.c, "Adoption request", "Yours, waiting on others", url, 0)
        row = self.row(x.a, "Adoption request", "Waiting for you · 1", url, 1)
        self.assertNotIn(care.WHY, row.text)
        for browser in (x.d, x.b):
            self.assertNotIn("Adoption request", browser.send(QUEUE)[2])
        x.post(x.a, "answer")
        self.assertNotIn("Adoption request", x.a.send(QUEUE)[2])
        x.post(x.a, "object")
        self.assertNotIn("Adoption request", x.d.send(QUEUE)[2])
        x.now += care.care.WEEK
        self.row(x.d, "Adoption request", "Waiting for you · 1", url, 1)
        x.cfg["record_stewards"] = []
        self.assertNotIn("Adoption request", x.d.send(QUEUE)[2])
        x.cfg["record_stewards"] = [x.steward]
        x.post(x.d, "decline")
        self.assertNotIn("Adoption request", x.c.send(QUEUE)[2])

    def test_public_replies_need_admission_and_an_open_thread(self):
        x = self.fixture(threads.Discussion)
        x.flags.update(notifications=False, inbox=False)
        x.send("create", text="What can I plant?")
        x.decide_next()
        x.send("reply", x.other, post=1, text="Try mint.")
        self.assertNotIn("Thread reply", x.b.send(QUEUE)[2])
        x.decide_next()
        x.send("reply", x.other, post=2, text="Try chives.")
        x.decide_next()
        url = threads.discuss.address(threads.QUESTION, thread=1, focus=3)
        row = self.row(x.b, "Thread reply", "Waiting for you · 1", url, 1)
        self.assertNotIn("Try chives", row.text)
        self.assertIn("Try chives", self.page(x.b, url).text)
        self.assertNotIn("Thread reply", x.other.send(QUEUE)[2])
        with patch.dict(x.flags, moderation=False):
            self.assertNotIn("Thread reply", x.b.send(QUEUE)[2])
        x.send("reply", post=3, text="Thank you.")
        x.decide_next()
        self.assertNotIn("Thread reply", x.b.send(QUEUE)[2])
        self.row(x.other, "Thread reply", "Waiting for you · 1",
                 threads.discuss.address(threads.QUESTION, thread=1, focus=4), 1)
        x.send("resolve", x.mod, post=1, outcome="Answered", reason="We tested this.")
        self.assertNotIn("Thread reply", x.other.send(QUEUE)[2])

    def test_join_status_is_private_and_current(self):
        x = self.fixture(projects.Participation)
        x.ask()
        self.row(x.reader, "Join request", "Yours, waiting on others", projects.FIRST, 0)
        self.row(x.lead, "Join request", "Waiting for you · 1", projects.FIRST, 1)
        status = "Your request is waiting for the project lead"
        self.assertEqual(x.get(x.reader).select_one("main h1 + [role=status]").text, status)
        for who in (x.lead, x.other):
            self.assertNotIn(status, x.get(who).text)
        x.post(x.lead, x.decision("declined"))
        self.assertNotIn(status, x.get(x.reader).text)
        self.row(x.reader, "Join request", "Recent decisions and updates", projects.FIRST, 0)

    def test_record_header_and_separate_split(self):
        x = self.fixture(merges.Structure)
        x.cfg["features"].update(record_proposals=True, record_links=True, record_adopt=True)
        nav = ["Published record", "For you", "Propose a change", "History"]
        public = x.catalogue["rain"]["url"]
        edit = edits.records.address("rain")
        split = merges.HOME + "&split"
        for path in (edit, merges.HOME, split, links.address("rain"), care.pages.address("rain")):
            page = self.page(x.b, path)
            anchors = page.select("nav.record-nav a")
            self.assertEqual([a.text.split(" (")[0] for a in anchors], nav)
            self.assertEqual([a["href"] for a in anchors], [public, QUEUE, edit+"&new", edit+"&history"])
        merge = self.page(x.b, merges.HOME)
        self.assertFalse(merge.select("fieldset"))
        self.assertTrue(merge.select_one(f'a[href="{split}"]'))
        x.catalogue["rain"]["versions"][0]["parts"]["body"] = "One. Two. Three."
        page = self.page(x.b, split)
        self.assertFalse(page.select("[name=keeper], details[open]"))
        self.assertEqual(len(page.select("form > fieldset")), 2)
        self.assertEqual([s.text for s in page.select("details summary")],
                         ["Add part 3", "Add part 4", "Add part 5"])
        self.assertTrue(page.select_one("details > details > details [name=title5]"))
        self.assertTrue(merges.ui.destination(x.store, split))
        self.assertFalse(merges.ui.destination(x.store, split + "&proposal=1"))

    def test_discussion_nav_uses_released_address(self):
        x = self.fixture(threads.Discussion)
        x.flags.update(record_proposals=True)
        entry = edits.entry("question", "shade")
        x.store.cfg["record_owners"] = {"plant": dict(author=x.user["id"])}
        with patch.object(edits.pages, "catalogue", return_value={"plant": entry}):
            page = self.page(x.b, threads.discuss.address(threads.QUESTION))
            self.assertEqual([a["href"] for a in page.select(".record-nav a")],
                             [threads.QUESTION, QUEUE, edits.records.address("plant")+"&new",
                              edits.records.address("plant")+"&history"])
            entry["wlf_text"] = True
            self.assertNotIn(edits.records.address("plant"), x.page())

    def test_merge_and_split_use_the_same_rows(self):
        x = self.fixture(merges.Structure)
        first = x.send()
        second = x.send("split", "lake")
        for who, count, heading in ((x.a, 2, "Waiting for you · 2"), (x.b, 0, "Yours, waiting on others")):
            self.row(who, "Merge", heading, first, count)
            self.row(who, "Split", heading, second, count)
            self.assertNotIn(merges.REASON, self.page(who).text)

    def test_hidden_root_and_withdrawn_release_clear_reply(self):
        x = self.fixture(threads.Discussion)
        x.seed()
        with patch.dict(x.items[2], withdrawn=True):
            self.assertNotIn("Thread reply", x.b.send(QUEUE)[2])
        x.db.execute("UPDATE intake SET state='removed' WHERE kind='discussion'")
        self.assertNotIn("Thread reply", x.b.send(QUEUE)[2])

    def test_paper_rows_and_private_count(self):
        x = self.fixture(threads.Discussion)
        x.flags["inbox"] = True
        item = dict(kind="change", number=3, slug="first", summary="Correct the dates")
        view = dict(errors=[], waiting=[item], yours=[dict(item, number=4, state="sent")])
        with patch.object(inbox, "project", return_value=view):
            page = self.page(x.b)
            self.assertEqual([a["href"] for a in page.select(".queue a")],
                             [f"/edit/en/papers/first/changes/{n}/" for n in (3, 4)])
            self.assertNotIn("Correct the dates", x.b.send("/api/me")[2])
            self.assertEqual([h.text for h in page.select("h2")],
                             ["Waiting for you · 1", "Yours, waiting on others"])


if __name__ == "__main__":
    unittest.main()
