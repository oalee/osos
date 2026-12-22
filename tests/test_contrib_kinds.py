"""Private proposal delivery with in-memory SQLite and socket-free HTTP."""
import re
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

import test_support as fixture
from say import support, notes
from say_fixture import request
from tools import contribute_page

base = fixture.base


class Kinds(unittest.TestCase):
    def setUp(self):
        self.flow = fixture.Support()
        self.addCleanup(self.flow.doCleanups)
        self.flow.setUp()
        self.box = self.flow.box
        self.live = self.flow.settings["note_kinds"]["live"]

    def post(self, **fields):
        return request("/say?note", urlencode(fields).encode(),
                       content_type="application/x-www-form-urlencoded")

    def check(self, kind, fields, bad):
        url = "/say?note&lang=en&do=" + kind
        data = dict(do=kind, text="Check the rainfall average", credit="named", name="Pine", **fields)
        self.assertNotIn(kind, notes.enabled(contribute_page.read("chipin.yml")))
        self.assertEqual(request(url)[0], 403)
        self.assertEqual(self.post(**data)[0], 403)
        self.live.append(kind)
        with patch.dict(self.box.flags, inbox_decisions=False):
            self.assertEqual(self.post(**data)[0], 403)
        status, form = request(url)
        self.assertEqual(status, 200)
        for key in data:
            self.assertIn(f'name="{key}"'.encode(), form)
        for change in bad + [dict(lang="fa"), dict(on="/en/wlf/"), dict(name=""), dict(text="privateword"),
                             dict(credit="none"), dict(website="spam"), dict(action="accept")]:
            self.assertEqual(self.post(**dict(data, **change))[0], 400, change)
        self.assertFalse(self.flow.waiting())
        status, page = self.post(**data)
        self.assertEqual(status, 201)
        code = re.search(rb'<strong dir="ltr">([A-Z2-9-]+)</strong>', page)[1].decode()
        row, = self.flow.waiting()
        self.assertEqual(row["lane"], "Private")
        self.assertFalse(row["batch"])
        detail = base.review.present(self.box.store, base.AUTHOR, row["group"])["items"][0]
        self.assertEqual(detail["resource"], kind)
        for value in fields.values():
            self.assertIn(value, detail.values())
        with self.assertRaises(PermissionError):
            base.review.submit(self.box.store, dict(base.AUTHOR, ai=True), {}, "fixture")
        if kind == "mediated":
            with self.assertRaises(ValueError):
                self.box.send("accept", note="Helper checked")
            key, = self.flow.db.execute("SELECT key FROM support").fetchone()
            with self.assertRaises(ValueError):
                support.answer(self.flow.db, key, "accept", "Helper checked", "2026-12-20")
            self.box.send("verified_accept", note="We can use this")
        else:
            self.box.send("accept", note="We can use this")
        self.assertNotIn("Pine", self.flow.post("/say?status", code=code)[1])
        self.box.flush()
        result = self.flow.post("/say?status", code=code)[1]
        for word in ("Proposal accepted", "We can use this", "Pine"):
            self.assertIn(word, result)
        for word in ("rainfall", "helper@example.org", "Willow", "example.org", "fixture"):
            self.assertNotIn(word, page.decode() + result)
        self.assertFalse(self.box.rows or self.box.draft.commits)
        self.assertFalse(self.flow.waiting())

    def test_data(self):
        self.check("data", dict(claim="Rain fell", source="https://example.org/study", license="CC BY"),
                   [dict(source="file:///tmp/x"), dict(license=" "), dict(claim=""), dict(project="wlf")])

    def test_resources(self):
        self.check("resources", dict(project="civic", resource="compute", contact="helper@example.org"),
                   [dict(resource="money"), dict(project="wlf"), dict(contact="x"*161)])

    def test_mediated(self):
        self.check("mediated", dict(project="platform", helper="Willow", consent="yes"),
                   [dict(consent="no"), dict(verified_accept="yes"), dict(helper=" "), dict(contact="helper@example.org")])

    def test_withdraw(self):
        self.live.append("mediated")
        data = dict(do="mediated", project="civic", helper="Oak", text="Study rainfall", credit="anonymous")
        self.assertEqual(self.post(**data)[0], 400)
        _, page = self.post(**data, consent="yes")
        code = re.search(rb'<strong dir="ltr">([A-Z2-9-]+)</strong>', page)[1].decode()
        self.box.send("verified_accept", note="Thanks")
        self.assertEqual(self.flow.post("/say?status", code=code, action="withdraw")[0], 200)
        self.box.flush()
        self.assertFalse(self.flow.db.execute("SELECT * FROM support").fetchall())

    def test_cross_origin_mediated(self):
        self.live.append("mediated")
        data = dict(do="mediated", project="civic", helper="Oak", text="Study rainfall",
                    credit="anonymous", consent="yes")
        status, _ = request("/say?note", urlencode(data).encode(), origin="https://other.invalid",
                            content_type="application/x-www-form-urlencoded")
        self.assertEqual(status, 403)
        self.assertFalse(self.flow.waiting())

    def test_credit_choices(self):
        self.live.append("resources")
        for action, credit in (("accept", "anonymous"), ("accept", "none"), ("decline", "anonymous")):
            self.box.at(7)
            _, page = self.post(do="resources", project="platform", resource="time",
                                text="Two hours", credit=credit)
            code = re.search(rb'<strong dir="ltr">([A-Z2-9-]+)</strong>', page)[1].decode()
            self.box.send(action, note="Thanks")
            self.box.flush()
            result = self.flow.post("/say?status", code=code)[1]
            self.assertEqual("Anonymous contributor" in result, action == "accept" and credit == "anonymous")
            self.assertEqual("Credited to" in result, action == "accept" and credit == "anonymous")

    def test_links(self):
        from tools import paper_results
        kinds = set(support.RESEARCH)
        cfg = contribute_page.read("contribute.yml")
        page = contribute_page.page(cfg, "en", 7, True, True, kinds=kinds)
        for kind in kinds:
            self.assertIn("do=" + kind, page)
        with patch.object(paper_results.report_pages, "live_kinds", return_value=kinds):
            for url in (notes.PAPER, "/en/papers/wlf/"):
                _, html = paper_results.render(dict(findings=[], claims=[]), dict(url=url, title="Paper"), False)
                self.assertEqual("do=data" in html, url == notes.PAPER)


if __name__ == "__main__":
    unittest.main()
