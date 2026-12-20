"""Offline contributor returns. Only memory databases and synthetic HTTP."""
from datetime import date
import shutil
import subprocess
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlencode, urlsplit

from test_contribution_audit import ROOT, contribute_page as guide, doc, signup
import test_cj1216 as journeys
from say import notes, receipts, report_form, status_page
from say_fixture import request, server as say

FORM = "application/x-www-form-urlencoded"


class Receipts(signup.SignupFixture):
    def test_same_site_and_service(self):
        self.assertIs(guide.read("chipin.yml")["receipt_lookup"], False)
        for reports in (False, True):
            for lookup in (False, True):
                html = status_page.entry("en", 7, lookup=lookup, reports=reports)
                page = doc(html)
                if not reports and not lookup:
                    self.assertIn("We can’t check this receipt here", page.text)
                    self.assertIsNone(page.form)
                    continue
                self.assertEqual(page.form["method"], "post")
                targets = [button.get("formaction", page.form["action"]) for button in page.form.select("button")]
                self.assertEqual(targets, ["/say?status"] * lookup + ["/edit/api/reader-reports/status"] * reports)
                for target in targets:
                    report = target.startswith("/edit/")
                    code = receipts.issue()
                    issue = doc(status_page.page("en", 7, code=code, issued=True, report=report))
                    self.assertIn("only on that preview", issue.text)
                    self.assertIn("Paper report" if report else "Notes and requests", issue.text)
                    self.assertEqual(issue.form["action"], target)
                    self.assertTrue(issue.select_one('a[href="/en/contribute/status/"]'))
                    self.assertFalse(any(code in a["href"] for a in issue.select("a")))
                    fields = dict(lang="en", code=code)
                    row = dict(state="sent", sent=date.today().isoformat())
                    if report:
                        self.store.reports = object()
                        with patch.object(report_form, "status", return_value=row) as find, \
                                patch.object(notes.meter, "pauses", return_value={"error": "2099-01-01"}):
                            result, _, body = self.b.send(target.removeprefix("/edit"), fields, prefix="/edit")
                            find.assert_called_once_with(self.store.reports, code)
                    else:
                        with patch.object(receipts, "lookup", return_value=row) as find, \
                                patch.object(say, "limited", return_value=False):
                            result, data = request(target, urlencode(fields).encode(), content_type=FORM)
                            body = data.decode()
                            self.assertEqual(find.call_args.args[1], code)
                    self.assertEqual(result, 200)
                    self.assertIn("Sent, waiting", body)

    def test_static_build_keeps_report_lookup_during_pause(self):
        from pathlib import Path
        pages = {}
        dist = Path("/fixture/site")
        read = Path.read_text
        def content(path, *args, **kwargs):
            if path == ROOT / "editor/config.json":
                return '{"features":{"reader_reports":true}}'
            return read(path, *args, **kwargs)
        with (patch.object(Path, "read_text", content), patch.object(Path, "mkdir"),
              patch.object(Path, "write_text", lambda p, s: pages.update({p: s})),
              patch.object(shutil, "copy"), patch.object(shutil, "copytree"),
              patch.object(notes.meter, "pauses", return_value={"error":"2099-01-01"})):
            guide.build(dist)
        status = doc(pages[dist / "en/contribute/status/index.html"])
        self.assertEqual(status.form["action"], "/edit/api/reader-reports/status")
        self.assertNotIn("/edit/api/reader-reports/form", pages[dist / "en/contribute/index.html"])

    def test_live_notes_need_lookup(self):
        cfg = dict(receipt_withdraw=True, answer_days=7, note_kinds=dict(live=["error"]))
        with patch.object(notes, "EDITOR", SimpleNamespace(read_text=lambda:'{"features":{"reader_reports":true}}')):
            self.assertFalse(notes.enabled(cfg))
            self.assertEqual(notes.enabled(dict(cfg, receipt_lookup=True)), {"error"})


class Entry(unittest.TestCase):
    def setUp(self):
        self.page = doc(guide.page(guide.read("contribute.yml"), "en", 7, True, True))

    def test_join(self):
        self.assertIn("author sends a separate invitation", self.page.select_one("#ask").text)
        self.assertIn("founder can offer you a role", self.page.select_one("[data-action=maintain]").text)
        self.assertIsNone(self.page.select_one('#ask form'))

    def test_discussion(self):
        row = self.page.select_one("[data-action=discussion]")
        self.assertEqual(row.a["href"], "/en/decisions/#opening-writing")
        self.assertEqual(row["data-state"], "off")
        self.assertIn("openingReasons.map", (ROOT / "reader/src/pages/[lang]/decisions/index.astro").read_text())

    @unittest.skipUnless(shutil.which("node"), "Node required")
    def test_reasons_stay_with_subject(self):
        subprocess.run(["node", "--input-type=module", "-e", """
        import { reasonsFor } from './reader/src/lib/decision-reasons.mjs';
        import assert from 'node:assert/strict';
        const r = {kind:'reason', parent:'decision', side:'against', text:'Too costly', id:'private'};
        assert.deepEqual(reasonsFor([r, {...r,parent:'other'}, {...r,kind:'report'},
            {...r,text:'/home/private'}, {...r,text:'P-123'}], 'decision'),
            [{side:'against',text:'Too costly'}]);
        """], cwd=ROOT, check=True)

    def test_source_beside_passage(self):
        form = journeys.note_form
        n = status_page.words()["en"]["forms"]["note"]
        with patch.object(form, "Reading", return_value=SimpleNamespace(parts={"":"Paper"})):
            page = doc(form.picker("en", "error", n, {"source", "error"}))
            self.assertIn("#p-2-1", page.form.text)
            self.assertEqual(page.form.select_one('[value=source]')["name"], "do")
            self.assertIsNone(doc(form.picker("en", "error", n, {"error"})).select_one('[value=source]'))
        place = notes.PAPER + "#p-2-1"
        link = doc(form.form("en", "error", place, "A sentence.", 0, 7, {"source", "error"})).find("a", string="Add a source")
        self.assertEqual(parse_qs(urlsplit(link["href"]).query)["on"], [place])

    def test_source_handoff(self):
        fixture = journeys.Evidence()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        _, html = request("/say?note&" + urlencode(dict(do="source", on=fixture.place)))
        page = doc(html.decode())
        self.assertIn("A sentence.", page.blockquote.text)
        self.assertIn("error report", page.select_one('[name=relation]').parent.find_next_sibling("p").text)
        self.assertIsNone(page.select_one("[name=lookup]"))
        self.assertEqual(fixture.post(**dict(fixture.data, relation="contradicts"))[0], 201)
        row, = fixture.inbox.rows
        self.assertEqual((row["kind"], row["sentence"]), ("error", "A sentence."))

    def test_outcome_actions(self):
        for state, action, phrase in [("sent", "withdraw", "While this is waiting"),
                                      ("accepted", "remove-name", "Older copies"),
                                      ("declined", "appeal", "ask once")]:
            row = dict(state=state, sent=date.today().isoformat(), outcome=dict(note="Reviewed"))
            row.update(dict(withdraw=True) if action == "withdraw" else dict(request=action))
            page = doc(status_page.result(row, "en", 7, "fixture", False))
            self.assertIn(phrase, page.text)
            self.assertIn("Deleting your account", page.text)
            self.assertEqual(len(page.select("form")), 1)
            self.assertEqual(page.select_one('[name=action]')["value"], "confirm" if action=="withdraw" else action)
        import test_fp0304
        loop = test_fp0304.Loop()
        self.addCleanup(loop.doCleanups)
        loop.setUp()
        loop.send()
        self.assertIn("before the first paragraph decision", loop.call())


class Account(signup.SignupFixture):
    def test_report_and_sign_in_return(self):
        page = doc(guide.page(guide.read("contribute.yml"), "en", 7, True, True, selected="support"))
        path = page.select_one('[data-action=moderate] a[href="/account/report/"]')["href"]
        self.join()
        visitor = signup.Browser(self.handler)
        status, headers, _ = visitor.send(path)
        self.assertEqual(status, 303)
        login = doc(visitor.send(headers["Location"])[2])
        target = login.select_one('[name=next]')["value"]
        self.assertEqual(target, path)
        status, headers, _ = visitor.post("login", **signup.PERSON, next=target)
        self.assertEqual((status, headers["Location"]), (303, path))
        self.assertIn("Only site moderators", visitor.send(path)[2])

    def test_answer_grant_and_return(self):
        import test_cj19
        import journey_account
        fx = test_cj19.Assistant()
        self.addCleanup(fx.doCleanups)
        fx.setUp()
        with patch.object(journey_account.evidence, "catalog", return_value=[
                ("other", {"title":"Other"}), ("topic", {"title":"A question?"}), ("wlf", {"title":"Blocked"})]):
            self.assertNotIn('name="answer"', fx.page())
            fx.store.cfg["journey_answerers"] = [fx.owner["id"]]
            page = doc(fx.b.send("/account/?question=topic")[2])
            form = page.select_one('[name=answer]').find_parent("form")
            self.assertNotIn("Blocked", form.text)
            data = dict(answer="topic", text="A reply", source="Chapter two", checked="yes",
                        csrf=form.select_one("[name=csrf]")["value"])
            fx.store.cfg["journey_answerers"] = []
            self.assertEqual(fx.b.send(form["action"], data)[0], 400)
            fx.store.cfg["journey_answerers"] = [fx.owner["id"]]
            self.assertEqual(fx.b.send(form["action"], dict(data, answer="wlf"))[0], 400)
            status, headers, _ = fx.b.send(form["action"], data)
            self.assertEqual(status, 303)
            self.assertEqual(fx.rows[0]["part"], "/en/questions/topic/")
            page = doc(fx.b.send(headers["Location"].partition("#")[0])[2])
            self.assertEqual(page.select_one("[name=answer] option[selected]").text, "A question?")
            self.assertTrue(page.select_one('a[href="/en/questions/topic/"]'))

    @unittest.skipUnless(shutil.which("node"), "Node required")
    def test_section_arrival(self):
        source = (ROOT / "editor/src/writing.js").read_text()
        script = source[source.index("function writingPage"):source.index("function openRoom")]
        subprocess.run(["node", "-e", script + """
        const assert = require('node:assert/strict');
        const lang='en', ui=x=>x, document={body:{append(){}},getElementById:()=>({style:{}})};
        const el=(tag, attrs)=>({append(){},click:attrs.onclick});
        const rooms=['a','b'].map(key=>({id:'Paper/.writing/'+key, title:key, paper:'Paper'}));
        const calls=[], api=path=>calls.push(path), location={hash:'#section=b'};
        function openRoom() {}
        writingPage(rooms, api, el);
        location.hash='#section=stale';
        writingPage(rooms, api, el);
        assert.deepEqual(calls, ['api/collab/auth?id=Paper%2F.writing%2Fb']);
        """], check=True)

    def test_section_link(self):
        fx = journeys.Writing()
        self.addCleanup(fx.doCleanups)
        fx.setUp()
        page = doc(fx.client.send("/account/")[2])
        link = page.select_one('a[href*="#section="]')
        self.assertIn("private section draft", link.text)
        self.assertIn("Discussion", link.text)
        self.assertEqual(link["href"], "/edit/?write&lang=en#section=" + fx.room_id.split("/")[-1])
        self.assertNotIn(".writing/", link["href"])
        fx.store.cfg["features"]["co_writers"] = False
        self.assertNotIn("#section=", fx.client.send("/account/")[2])


if __name__ == "__main__":
    unittest.main()
