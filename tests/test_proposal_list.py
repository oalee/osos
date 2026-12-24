"""Offline RPR-01 checks using the numbered page's in-memory HTTP fixtures."""
import json
import os
import shutil
import subprocess
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

from bs4 import BeautifulSoup
import test_fp0304 as fixture
from test_fp0304 import FID, OWNER, PAGE, ROOT, SECOND, SENDER, server
import test_journey_fix as journey

LIST = "/en/papers/sample/changes/"


def soup(body):
    return BeautifulSoup(body, "html.parser")


class Index(unittest.TestCase):
    def setUp(self):
        self.f = fixture.Loop()
        self.addCleanup(self.f.doCleanups)
        self.f.setUp()
        self.store = self.f.store
        self.flags = self.f.flags

    def index(self, user=OWNER, **query):
        return soup(self.f.call(user, LIST + "?" + urlencode(query)))

    def count(self, user=OWNER):
        return json.loads(self.f.call(user, LIST + "?count=1"))

    def test_empty_and_scope(self):
        body = self.index(SENDER)
        self.assertIn("No proposals yet.", body.text)
        self.assertEqual(body.select_one("a.copy").text, "Suggest a change")
        self.assertIn("#fork=sample", body.select_one("a.copy")["href"])
        self.assertIsNone(self.index().select_one("a.copy"))
        self.assertEqual(self.count(), {"open": 0})
        for path in (LIST.replace("en/", "fa/"), LIST.replace("sample", "other")):
            self.f.call(OWNER, path, code=404)
        for query in ("?sort=bad", "?count=1&state=open", "?state=x", "?kind=a&kind=b"):
            self.f.call(OWNER, LIST + query, code=400)
        for user in (None, dict(OWNER, revoked=True), dict(OWNER, roots=[]),
                     dict(OWNER, ai=True), dict(OWNER, expires=1)):
            for path in (LIST, LIST + "?count=1"):
                self.f.call(user, path, code=404)
        for field in ("private", "blind"):
            with patch.object(self.store, field, {"One"}):
                self.f.call(OWNER, LIST, code=404)
        with patch.dict(self.store.projects, One="wlf-propaganda"):
            self.f.call(OWNER, LIST, code=404)
        self.flags["proposal_pages"] = False
        for path in (LIST, LIST + "?count=1"):
            self.f.call(OWNER, path, code=404)

    def test_paging_keeps_filters(self):
        cid = self.f.send()["id"]
        threads = self.store.threads.rows
        for n in range(2, 14):
            threads[str(n)] = dict(threads[cid], id=str(n), number=n)
        first = self.index(kind="wording")
        self.assertEqual(len(first.select("li")), 10)
        self.assertIn("kind=wording", first.find("a", string="Next")["href"])
        second = self.index(kind="wording", page=2)
        self.assertEqual(len(second.select("li")), 3)
        self.assertTrue(second.find("a", string="Previous"))
        self.f.call(OWNER, LIST + "?page=0", code=400)

    def test_kinds_sort_filter_and_pending_advice(self):
        cid = self.f.send(title="Clarify <estimate>")["id"]
        threads = self.store.threads.rows
        change = threads[cid]
        change.update(sent_at="2026-12-18T21:41:06Z", requests=[
            dict(name="Birch & Elm", ai=False, answer="right", answered="now"),
            dict(name="Ash", ai=False, answer="needs", answered="now"),
            dict(name="Bot", ai=True, answer="needs", answered="now"),
            dict(name="Waiting", ai=False)])
        threads["second"] = dict(change, number=2, id="second", title="Explain sampling",
                                 affects=["untrusted", "method", "main result"], requests=[],
                                 sent_at="2026-12-19T13:00:00Z")
        self.flags["review_requests"] = True
        body = self.index()
        self.assertEqual(self.count(), {"open": 2})
        self.assertEqual([a["href"] for a in body.select("h2 a")], ["2/", "1/"])
        self.assertEqual([a.text for a in body.select(".proposal-kind")], ["method", "wording"])
        self.assertEqual(body.select("h2")[-1].text, "Clarify <estimate>")
        for text in ("Open 2", "Decided 0", "✓1 ✗1", "✓0 ✗0", "Waiting", "2 paragraphs",
                     "round 1", "sent 18 Dec", "Sent, waiting", "Filter"):
            self.assertIn(text, body.text)
        for hidden in ("Bot", "untrusted", "main result", "21:41", FID, cid):
            self.assertNotIn(hidden, str(body))
        self.assertNotIn("Waiting", self.index(SENDER).text)
        self.assertEqual(self.index(sort="oldest").h2.text, "Clarify <estimate>")
        self.assertEqual(self.index(kind="method").h2.text, "Explain sampling")
        self.assertEqual(self.index(reviewer="Birch & Elm").h2.text, "Clarify <estimate>")
        self.assertFalse(self.index(reviewer="Ash", kind="method").select("li"))
        self.flags["review_requests"] = False
        self.assertNotIn("Birch", self.index().text)
        self.assertIsNone(self.index().select_one('[name="reviewer"]'))
        detail = soup(self.f.call(OWNER, LIST + "2/"))
        self.assertEqual(detail.h1.find_next_sibling().text, "method")
        self.assertEqual(len(detail.select(".proposal-kind")), 1)
        self.assertNotIn("proposal-kind", self.f.call(OWNER, PAGE.replace("en/", "fa/")))

    def test_signed_out_open_signup_without_public_copies(self):
        self.f.send()
        self.store.review_papers["One"].update(main=self.store.roots["One"], docs=["text.md"])
        self.flags.update(open_copies=True, public_copies=False)
        with patch.dict(os.environ, OSOS_SIGNUP="open"), patch.object(self.store.threads, "load") as load:
            body = self.index(None)
            self.assertEqual(self.count(None), {"open": 0})
            self.assertIn("No proposals yet.", body.text)
            self.assertIn("paper%3Dsample", body.select_one("a.copy")["href"])
            self.f.call(None, PAGE, code=404)
            load.assert_not_called()
            self.flags["proposal_pages"] = False
            self.f.call(None, LIST, code=404)

    def test_held_ambiguous_and_unnumbered_do_not_count(self):
        cid = self.f.send(title="First look")["id"]
        threads = self.store.threads.rows
        change = threads[cid]
        change.update(status="held", affects=["method"])
        threads["legacy"] = dict(change, id="legacy", status="open")
        del threads["legacy"]["number"]
        self.assertEqual(self.count(), {"open": 0})
        self.assertNotIn("method", self.index().text)
        self.assertEqual(self.count(SENDER), {"open": 1})
        self.assertIn("Held for a first look", self.index(SENDER).text)
        threads["legacy"]["number"] = 1
        self.assertEqual(self.count(SENDER), {"open": 0})
        self.f.call(SENDER, PAGE, code=404)

    def test_rounds_addresses_and_withdrawal_stub(self):
        link = self.f.link_issue("error")
        body = self.index()
        self.assertIn("Addresses Error", body.text)
        self.assertIn("#paper=sample&fixes=1", body.find("a", string="Addresses Error")["href"])
        self.assertNotIn(link["item"], str(body))
        with patch.dict(self.flags, proposal_links=False):
            self.assertNotIn("Addresses", self.index().text)
        self.f.call(OWNER, PAGE, self.f.form(OWNER, "return", reason="Please clarify."), 303)
        self.assertIn("Returned to Meadow", self.index().text)
        self.f.send(SECOND)
        self.assertIn("round 2", self.index().text)
        self.f.call(data=self.f.form(SENDER, "withdraw"), code=303)
        body = self.index()
        self.assertEqual(self.count(), {"open": 0})
        self.assertIn("Decided 1", body.text)
        self.assertIn("Taken back", body.text)
        for private in ("Addresses", "Meadow", "bird", "wording", "round 2", "sent "):
            self.assertNotIn(private, body.text)

    def test_decided_and_release(self):
        cid = self.f.send()["id"]
        first, second = self.store.threads.rows[cid]["suggestions"]
        self.store.change_decide(FID, OWNER, dict(tids=[first], status="accepted"))
        self.assertEqual(self.count(), {"open": 1})
        self.store.change_decide(FID, OWNER, dict(tids=[second], status="rejected", reason="Needs evidence."))
        self.assertIn("Accepted in part 1 of 2", self.index().text)
        self.assertNotIn("version", self.index().text)
        self.store.threads.rows[cid]["released_version"] = 2
        self.assertIn("version 2", self.index().text)
        self.flags["release_status"] = True
        with patch.object(server.release_status, "listing", return_value=[dict(number=1, version=3)]):
            body = self.index(state="decided")
            self.assertEqual(body.find("a", string="version 3")["href"], "/en/papers/sample/versions/#v3")
            self.assertNotIn("version 2", body.text)
            self.assertIsNone(self.index(state="open").h2)
        with patch.object(server.release_status, "listing", return_value=[dict(number=1, version=None)]):
            self.assertNotIn("version", self.index().text)

    def test_public_requires_acceptance_and_exact_cleared_revision(self):
        cid = self.f.link_issue("question")["proposal"]
        self.flags.update(public_copies=True, review_requests=True)
        self.f.copy.update(visibility="public", public_head=self.f.copy["head"])
        change = self.store.threads.rows[cid]
        change.update(requests=[dict(ai=False, name="Secret", answer="right", answered="now")])
        self.assertIn("A blue bird.", self.f.call(None))
        self.assertNotIn("A blue bird.", self.index(None).text)
        self.store.change_decide(FID, OWNER, dict(tids=change["suggestions"], status="accepted"))
        for reader in (None, dict(OWNER, roots=[]), dict(SENDER, revoked=True)):
            self.assertEqual(self.count(reader), {"open": 0})
            body = self.index(reader)
            self.assertIn("A blue bird.", body.text)
            self.assertIn("Accepted", body.text)
            for hidden in ("wording", "Secret", "Addresses", "✓", "round 1", "Colour", cid, "/fixture"):
                self.assertNotIn(hidden, str(body))
            self.assertNotIn("proposal-kind", self.f.call(reader))
        stale = self.index(None, kind="wording", reviewer="Secret")
        for value in ("wording", "Secret"):
            self.assertNotIn(value, str(stale))
        self.f.copy.update(public_head="different")
        self.assertNotIn("A blue bird.", self.index(None).text)
        self.assertIn("Decided 0", self.index(None).text)

    def test_declined_stays_private(self):
        cid = self.f.send()["id"]
        self.flags.update(public_copies=True)
        self.f.copy.update(visibility="public", public_head=self.f.copy["head"])
        tids = self.store.threads.rows[cid]["suggestions"]
        self.store.change_decide(FID, OWNER, dict(tids=tids, status="rejected", reason="Needs evidence."))
        self.assertIn("Not accepted", self.index().text)
        self.assertFalse(self.index(None).select("li"))


class Navigation(unittest.TestCase):
    def test_copy_only_and_forwarded_prefix(self):
        member = journey.Member()
        self.addCleanup(member.doCleanups)
        member.setUp()
        path = "/en/papers/first/changes/"
        ticket = member.submit("green")["id"]
        member.moderate(ticket)
        self.assertEqual(member.writer.send(journey.PAGE)[0], 200)
        for browser in (member.writer, member.f.b):
            self.assertNotIn("Bird colours", browser.send(path)[2])
        code, headers, body = member.owner.send(path, prefix="/edit")
        self.assertEqual(code, 200)
        self.assertIn("no-store", headers["Cache-Control"])
        self.assertIn("default-src 'none'", headers["Content-Security-Policy"])
        self.assertEqual(soup(body).h2.a["href"], "1/")

    @unittest.skipUnless(os.getenv("NODE") or shutil.which("node"), "Node required for paper bar")
    def test_bar_reads_only_the_server_count(self):
        subprocess.run([os.getenv("NODE") or "node", "--input-type=module", "-"], cwd=ROOT, check=True,
                       text=True, input="""
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const source = readFileSync('shell/paper-bar.js', 'utf8');
for (const mode of ['member', 'public', 'off', 'denied', 'fa', 'wlf']) {
  const links = [], counts = [];
  const node = () => ({dataset:{}, setAttribute(){}, append(){}, appendChild(){}, querySelector(){}});
  const bar = {...node(), getAttribute:k=>k==='data-paper'?(mode==='wlf'?'wlf-study':'sample'):null};
  const read = {after:a=>links.push(a), closest:()=>null};
  const document = {documentElement:{lang:mode==='fa'?'fa':'en'}, createElement:node,
    getElementById:id=>id==='paper-bar'?bar:null, querySelector:s=>s.includes('data-tab="read"')?read:null,
    querySelectorAll:()=>[]};
  const fetch = async (path, opts) => {
    if (path.endsWith('?count=1')) {
      counts.push(path);
      assert.equal(opts.cache, 'no-store');
      assert.equal(opts.credentials, 'same-origin');
      return {ok:mode!=='denied', json:()=>({open:mode==='member'?3:0})};
    }
    if (path.startsWith('/edit/api/me')) return {ok:mode!=='public',
      json:()=>({features:{proposal_pages:mode!=='off'}})};
    if (path.startsWith('/api/me')) return {ok:true,json:()=>({features:{public_copies:true}})};
    return {ok:true, json:()=>({propose_url:'/edit/'})};
  };
  vm.runInNewContext(source, {document, fetch, window:{}, URLSearchParams});
  await new Promise(setImmediate);
  const url = '/edit/en/papers/sample/changes/';
  if (['member','public'].includes(mode)) {
    assert.equal(links[0].textContent, mode==='member'?'Proposals 3':'Proposals 0');
    assert.equal(links[0].href, url);
  } else assert.equal(links.length, 0);
  assert.deepEqual(counts, ['member','public','denied'].includes(mode)?[url+'?count=1']:[]);
}
""")


if __name__ == "__main__":
    unittest.main()
