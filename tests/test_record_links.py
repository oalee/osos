"""Offline account, review and reader journeys. No sockets or live repositories."""
import json
import os
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

import test_record_edit as records
import test_open_signup as signup
from test_platform import Browser, ROOT, identity
import record_links as links
from say import record_links as pages, record_maintenance

WHY = "The river gauges measure the missing rainfall."
WHERE = "Result two, paragraph three"
REASON = "The independent readings agree."
END = "The gauge has since moved."
INBOX = "/account/for-you/"
URL = pages.ROUTE
address = pages.address


class Links(signup.SignupFixture):
    account = records.Review.account
    get = records.Review.get

    def setUp(self):
        super().setUp()
        self.writer, self.a = self.account("alder")
        self.sender, self.b = self.account("brook")
        self.other, self.c = self.account("cedar")
        self.reader = Browser(self.handler)
        self.cfg = self.store.cfg
        self.cfg["features"]["record_links"] = True
        self.cfg["record_owners"] = {}
        self.catalogue = {}
        for key, kind in (("river", "idea"), ("lake", "problem"), ("cloud", "question"),
                          ("bank", "project"), ("ford", "idea"), ("pool", "problem")):
            self.add(key, kind)
        self.db.execute("INSERT INTO roles VALUES(?,'project:bank','maintainer')", (self.sender,))
        self.db.execute("INSERT INTO roles VALUES(?,'First','author')", (self.writer,))
        self.enterContext(patch.object(pages.pages, "catalogue", return_value=self.catalogue))
        self.enterContext(patch.object(pages.pages, "settings", return_value=self.cfg))
        self.enterContext(patch.object(record_maintenance, "catalogue", return_value=self.catalogue))
        self.enterContext(patch.object(record_maintenance, "addresses", return_value={}))
        pages.addresses.cache_clear()
        self.addCleanup(pages.addresses.cache_clear)
        self.cfg["follow_release_api"] = str(ROOT)
        self.papers = {k:dict(url=f"/en/papers/{k}/", title="Published study") for k in ("first","private","blind","wlf")}
        self.enterContext(patch.object(links.following, "read_release", return_value=dict(papers=self.papers)))

    def add(self, key, kind):
        self.catalogue[key] = records.entry(kind, key)
        self.catalogue[key]["versions"] = [dict(parts=dict(records.PARTS, title=key.title()+" study"))]
        self.cfg["record_owners"][key] = dict(author=self.sender if key == "river" else self.writer, topic="weather")

    def fields(self, who, path, op):
        doc = self.get(who, path)
        node = doc.select_one(f'input[name=op][value="{op}"], select[name=op] option[value="{op}"]')
        self.assertIsNotNone(node, doc.text)
        form = node.find_parent("form")
        self.assertEqual(form["action"], URL)
        return dict({x["name"]:x.get("value", "") for x in form.select("input[type=hidden]")}, op=op)

    def post(self, who, data, status=303, **kw):
        code, headers, body = who.send(URL, dict(data, **kw))
        self.assertEqual(code, status, body[:450])
        return headers.get("Location")

    def send(self, src="river", dst="lake", rel="addresses", **kw):
        fields = self.fields(self.b, address(src)+"&new&target="+dst, "send")
        return self.post(self.b, fields, relation=rel, why=WHY, location=WHERE, **kw)

    def act(self, who, path, op, reason=REASON, **kw):
        return self.post(who, self.fields(who, path, op), reason=reason, **kw)

    def journey(self, capture):
        def show(name, who, path, expected):
            doc = self.get(who, path)
            self.assertEqual((doc.html["lang"], doc.html["dir"]), ("en", "ltr"))
            self.assertIn(expected, doc.text)
            for value in (self.writer, self.sender, "/home/", "WLF", "paper.md"):
                self.assertNotIn(value, str(doc))
            for control in doc.select("textarea,input:not([type=hidden])"):
                self.assertIsNotNone(control.find_parent("label"))
            capture(name, str(doc), "editor/account.css")
            return doc

        src, dst = address("river"), address("lake")
        show("search", self.b, src+"&new", "Search by title")
        doc = show("found", self.b, src+"&new=&q=Lake", "Lake study")
        path = doc.select_one('a[href*="target="]')["href"]
        show("compose", self.b, path, "Partly addresses")
        url = self.send()
        show("held", self.b, url, "Held for a first look")
        self.get(self.reader, url, 404)
        self.get(self.c, url, 404)
        self.assertNotIn("Lake study", self.get(self.reader, src).text)
        self.assertIn("Waiting for you · 1", self.get(self.a, INBOX).text)
        self.assertIn("Held for a first look", self.get(self.b, INBOX).text)
        show("screen", self.a, url, "Pass first look")
        self.act(self.a, url, "admit")
        show("pending", self.reader, src, "Says it addresses (1)")
        self.assertNotIn("River study", self.get(self.reader, dst).text)
        self.assertNotIn(WHY, self.get(self.reader, src+"&group=pending-addresses").text)
        show("decide", self.a, url, WHERE)
        old = self.fields(self.a, url, "accept")
        self.act(self.a, url, "accept")
        self.post(self.a, old, 409, reason=REASON)
        show("source", self.reader, src, "Addresses (1)")
        doc = show("target", self.reader, dst, "Addressed by (1)")
        page = doc.select_one('a[href*="target-addresses"]')["href"]
        doc = show("evidence", self.reader, page, WHY)
        self.assertIn(WHERE, doc.text)
        self.assertIn(REASON, doc.text)
        self.assertNotIn(url, str(doc))
        show("withdraw", self.b, url, "Withdraw link")
        self.act(self.b, url, "withdraw", END)
        for key in (src,dst):
            self.assertNotIn("addresses", self.get(self.reader, key).text.lower())
            doc = show("history" if key == src else "reverse", self.reader, key+"&group=history", END)
            for word in (REASON, WHY, "Accepted by", "Withdrawn by", "Brook", "Alder"):
                self.assertIn(word, doc.text)

    def test_journey(self):
        self.journey(lambda *args: None)

    def test_closed_and_guards(self):
        self.assertIs(json.loads((ROOT/"editor/config.json").read_text())["features"]["record_links"], False)
        identity.upgrade(self.db)
        src = address("river")
        fields = self.fields(self.b, src+"&new&target=lake", "send")
        for value in (False, 1, "true"):
            with patch.dict(self.cfg["features"], record_links=value):
                self.get(self.reader, src, 404)
                self.post(self.b, fields, 404)
        self.assertIn("Sign in", self.get(self.reader, src+"&new").text)
        self.post(self.b, fields, 403, csrf="bad")
        self.assertEqual(self.b.send(URL, fields, origin="https://elsewhere.invalid")[0], 403)
        for key in ("river","lake"):
            for bad in (dict(wlf_text=True), dict(private=True), dict(blind=True), dict(url="/en/ideas/wlf/")):
                with patch.dict(self.catalogue[key], bad):
                    self.get(self.reader, address(key), 404)
                    self.post(self.b, fields, 404, relation="addresses", why=WHY, location=WHERE)
        for bad in ("paper-wlf","paper-private","paper-blind","paper-unknown","/home/fake","I-109"):
            self.get(self.reader, address(bad), 404)
        self.assertEqual(self.db.execute("SELECT count(*) FROM record_links").fetchone()[0], 0)

    def test_valid_pairs_and_direction(self):
        for src, dst, rel in (("river","lake","partly-addresses"), ("bank","lake","works-on"),
                              ("bank","ford","works-on"), ("cloud","paper-first","asked-about"),
                              ("paper-first","bank","reports-on")):
            self.send(src,dst,rel)
        for rel in ("built-on", "reports-on", "works-on", "unknown"):
            self.send(rel=rel, status=404)
        self.get(self.b, address("lake")+"&new", 404)
        self.assertEqual(len(self.db.execute("SELECT * FROM record_links").fetchall()), 5)

    def test_evidence_and_privacy(self):
        fields = self.fields(self.b, address("river")+"&new&target=lake", "send")
        fields.update(why=WHY, location=WHERE, relation="addresses")
        for value in ("", "  ", "Because", "123"):
            self.post(self.b, fields, 400, why=value)
        for value in ("", " ", "..."):
            self.post(self.b, fields, 400, location=value)
        for value in ("/home/secret", "I-204", "@private", self.writer, "WLF"):
            self.post(self.b, fields, 422, location=value)
        self.store.privacy_ready = lambda: False
        self.post(self.b, fields, 503)
        self.store.privacy_ready = lambda: True
        path = self.post(self.b, fields)
        self.act(self.a, path, "admit")
        self.store.privacy_warn = lambda value: value == WHY
        self.act(self.a, path, "accept", status=422)

    def test_permissions_and_second_maintainer(self):
        path = self.send()
        self.act(self.a, path, "admit")
        data = self.fields(self.a, path, "accept")
        self.post(self.a, data, 400, reason="")
        self.post(self.b, dict(data, csrf=self.fields(self.b, path, "withdraw")["csrf"]), 403, reason=REASON)
        with patch.dict(os.environ, OSOS_MADE_BY="ai"):
            self.post(self.a, data, 403, reason=REASON)
        self.db.execute("UPDATE accounts SET ai=1 WHERE id=?", (self.writer,))
        self.post(self.a, data, 403, reason=REASON)
        self.db.execute("UPDATE accounts SET ai=0 WHERE id=?", (self.writer,))
        self.cfg["record_owners"]["lake"].update(author=self.other, maintainers=[self.sender])
        self.post(self.a, data, 404, reason=REASON)
        self.assertIsNone(self.get(self.b, path).select_one('option[value="accept"]'))
        self.act(self.c, path, "accept")
        self.act(self.c, path, "withdraw", "", status=400)
        self.act(self.c, path, "withdraw", END)
        self.assertIn(END, self.get(self.reader, address("lake")+"&group=history").text)

    def test_adoption_and_revoked_lead(self):
        self.cfg["features"]["record_adopt"] = True
        path = self.send()
        self.act(self.a, path, "admit")
        data = self.fields(self.a, path, "accept")
        self.db.execute("UPDATE record_care SET leads='[]' WHERE record='lake'")
        self.post(self.a, data, 404, reason=REASON)
        self.get(self.a, INBOX, 404)
        self.act(self.b, path, "withdraw", END)
        paper = self.send("cloud","paper-first","asked-about")
        decision = self.fields(self.a, paper, "accept")
        self.db.execute("DELETE FROM roles WHERE project='First'")
        # Still the source maintainer, so review is readable but acceptance is forbidden.
        self.post(self.a, decision, 403, reason=REASON)

    def test_limit_even_after_first_week_and_duplicate(self):
        self.db.execute("UPDATE accounts SET created=0")
        path = self.send()
        self.send(status=409)
        for k in ("east", "west", "north", "south"):
            self.add(k, "problem")
            self.send(dst=k)
        self.send(dst="pool", status=429)
        self.act(self.a, path, "decline", "", status=400)
        self.act(self.a, path, "decline")
        self.assertIn("Not accepted", self.get(self.b, path).text)
        self.assertNotIn(REASON, self.get(self.reader, address("river")+"&group=history").text)
        url = self.send(dst="pool")
        self.assertIn("Held for a first look", self.get(self.b, url).text)

    def test_search_address_and_menu(self):
        url = address("river")+"&new&"
        for query in ("Lake", "/en/problems/lake/", links.for_you.ORIGIN+"/en/problems/lake/"):
            self.assertIn("Lake study",self.get(self.b, url+urlencode(dict(q=query))).text)
        for query in ("https://other.invalid/en/problems/lake/", "wlf", "I-102", "/home/secret"):
            doc = self.get(self.b, url+urlencode(dict(q=query)))
            self.assertNotIn(query, str(doc))
            self.assertIn("No matching records", doc.text)
        self.assertIn("Propose a link", pages.more("/en/ideas/river/", str))
        self.assertNotIn("Propose a link", pages.more("/en/problems/lake/", str))
        self.assertFalse(pages.more("/fa/ideas/river/", str))
        self.assertFalse(pages.more("/en/ideas/wlf/", str))

    def test_sole_target_can_accept_own_with_disclosure(self):
        self.cfg["record_owners"]["lake"]["author"] = self.sender
        url = self.send()
        self.act(self.b, url, "admit")
        self.act(self.b, url, "accept")
        history = self.get(self.reader, address("lake")+"&group=history")
        self.assertIn("Accepted by the proposer", history.text)

    def test_paper_hook_runs_only_for_eligible_english_pages(self):
        import items_index as items
        from test_scale_live import Memory
        folder = Memory("/fixture")
        with patch.object(Memory, "files", {}):
            (folder/"api/papers.json").write_text(json.dumps(dict(papers=self.papers)))
            paper = folder/"en/papers/first/index.html"
            paper.write_text("<main>Study</main>")
            items.link_pages(folder)
            items.link_pages(folder)
            self.assertEqual(paper.read_text().count("Propose a link"), 1)
            self.assertIn("record=paper-first", paper.read_text())
            self.assertNotIn("WLF", paper.read_text())

    def test_closed_to_new_links_survives_merge_switch(self):
        fields = self.fields(self.b, address("river")+"&new&target=lake", "send")
        self.db.execute("CREATE TABLE IF NOT EXISTS record_routes(record TEXT)")
        for closed in ("river", "lake"):
            module = SimpleNamespace(linkable=lambda db, key: key != closed)
            with patch.dict(sys.modules, record_merge=module):
                self.post(self.b, fields, 403, relation="addresses", why=WHY, location=WHERE)
                self.get(self.b, address("river")+"&new&target=lake", 404)

    def test_move_preserves_history_and_invalidates_forms(self):
        path = self.send()
        self.act(self.a, path, "admit")
        self.act(self.a, path, "accept")
        stale = self.fields(self.b, path, "withdraw")
        self.db.execute("UPDATE record_links SET target='pool', revision=revision+1")
        self.db.execute("CREATE TABLE IF NOT EXISTS record_routes(record TEXT)")
        for canonical, word in (("pool","From the merged record"), ("lake","Reassigned after a split")):
            module = SimpleNamespace(canonical=lambda db,key: canonical)
            with patch.dict(sys.modules, record_merge=module):
                self.assertIn(word, self.get(self.reader, address("pool")+"&group=history").text)
                self.assertIn(word, self.get(self.b, path).text)
                self.post(self.b, stale, 409, reason=END)

    def test_static_review_and_papers(self):
        import items_index as items
        entry = dict(source="river",target="lake",relation="addresses",
                     why=WHY,location=WHERE,accepted=1)
        links_ = []
        for i in range(26):
            key = "river" + chr(97+i)
            self.add(key, "idea")
            links_.append(dict(entry, source=key, accepted=i+1))
        panels, routes = pages.reviewed(links_, {}, str, items.anchor)
        html = panels["/en/problems/lake/"]
        self.assertIn("Addressed by (26)", html)
        self.assertEqual(html.count("/en/ideas/"), 3)
        url = "/en/links/lake/addresses/"
        self.assertEqual(routes[url][1].count(WHY), 25)
        self.assertIn("Previous page", routes[url+"2/"][1])
        self.assertIn("Addresses (1)", panels["/en/ideas/rivera/"])
        for bad in (dict(location="/home/private"),dict(why="I-100"),dict(relation="built-on"),
                    dict(target="bank"),dict(uid=self.sender),dict(source="paper-wlf")):
            with self.assertRaises(ValueError):
                pages.reviewed([dict(entry, **bad)], {}, str, items.anchor)
        paper = pages.paper("first",self.papers["first"],{"first"})
        self.assertEqual(paper, ("paper-first","/en/papers/first/","Published study"))
        self.assertFalse(pages.paper("wlf", self.papers["wlf"], {"wlf"}))
        self.assertFalse(pages.paper("first", dict(self.papers["first"], private=True), {"first"}))

    def test_detail_hooks(self):
        import items_index as items
        import project_pages as projects
        from items_fixture import generate
        for key in ("river", "lake", "cloud"):
            entry = self.catalogue[key]
            row = next(generate(kind=entry["kind"]))
            row.update(url=entry["url"], title=key.title())
            detail = dict(people=[], body="Old", original=row["title"], links=[], days=[], record={})
            source = '<main><h1>Question</h1><div id="question-tools"></div></main>' if key == "cloud" else ""
            html = items.item_page(None, row, detail, "en", source)
            self.assertIn(address(key), html)
            self.assertNotIn(address(key), items.item_page(
                None,row,dict(detail,discussion_excluded=True),"en",source))
        data = dict(title="Original", doors=[])
        row = dict(q="Old question", st="Active", f="research", src="", problems=[], n=[])
        with patch.object(projects.project_story, "render", return_value=""):
            self.assertIn(address("bank"), projects.home_body("bank", data, {}, row=row))

    def test_counted_routes(self):
        path = self.send()
        self.act(self.a, path, "admit")
        self.act(self.a, path, "accept")
        for i in range(26):
            key = "river" + chr(97+i)
            self.add(key,"idea")
            self.db.execute("""INSERT INTO intake(ticket,uid,project,kind,created,first,state,payload)
                VALUES(?,?,'record:lake','record-link',0,0,'resolved','{}')""", (key,self.sender))
            self.db.execute("""INSERT INTO record_links(source,target,origin_source,origin_target,relation,uid,
                ticket,state,why,location,sent,proposer,screened,accepted,decided,reviewer,reason)
                VALUES(?,'lake',?,'lake','addresses',?,?,'accepted',?,?,1,'Brook',1,2,2,'Alder',?)""",
                (key,key,self.sender,key,WHY,WHERE,REASON))
        base = address("lake")
        doc = self.get(self.reader, base)
        self.assertIn("Addressed by (27)", doc.text)
        self.assertEqual(len(doc.select("[data-link-summary] li")),3)
        page = base+"&group=target-addresses"
        doc = self.get(self.reader, page)
        self.assertEqual(len(doc.select("main li")), 25)
        self.assertEqual(len(self.get(self.reader, page+"&page=2").select("main li")),2)
        self.get(self.reader, page+"&page=3", 404)
        self.db.execute("UPDATE intake SET state='removed' WHERE ticket='rivera'")
        self.catalogue["riverb"]["blind"] = True
        self.assertIn("Addressed by (25)", self.get(self.reader, base).text)


if __name__ == "__main__":
    unittest.main()
