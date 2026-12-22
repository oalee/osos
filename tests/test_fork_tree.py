"""Offline FORK-TREE from first look to released credit. No listeners or accounts on disk."""
from copy import deepcopy
import json
import os
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from bs4 import BeautifulSoup
import test_public_copies as copies
import test_project_start as projects
from items_fixture import generate
import a11y_check
import items_index
import safety
from say import project_lineage as lineage


class Fixtures(unittest.TestCase):
    def fixture(self, cls):
        case = cls()
        self.addCleanup(case.doCleanups)
        case.setUp()
        return case


class Family(Fixtures):
    def setUp(self):
        self.f = f = self.fixture(copies.Copies)
        f.c["created"] = "2026-03-01T10:00:00Z"
        f.share()
        f.approve()

    def add(self, handle):
        uid, _ = self.f.account(handle)
        c = deepcopy(self.f.c)
        c.update(uid=uid, branch="private-" + handle)
        c["edition"].update(handle=handle, pen=handle.title())
        self.f.store.copies[handle] = c
        return c

    def test_reading_bar(self):
        node = os.getenv("NODE") or shutil.which("node")
        if not node:
            self.skipTest("Node required for the reading bar")
        subprocess.run([node, "--input-type=module", "-"], cwd=copies.ROOT, check=True, text=True, input="""
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const script = readFileSync('shell/paper-bar.js','utf8');
for (const enabled of [false, true]) {
  const element = tag => ({tag, children:[], dataset:{}, setAttribute(){},
    append(...items){this.children.push(...items)}, appendChild(item){this.append(item)}});
  const bar = {...element('div'), getAttribute:k=>k==='data-paper'?'first':null, querySelector:()=>null};
  const document = {documentElement:{lang:'en'}, createElement:element, getElementById:()=>bar,
    querySelector:()=>null, querySelectorAll:()=>[]};
  const me = {account:true, features:{public_copies:enabled, own_paper_from_this:enabled},
    proposals:{slug:'first'}};
  const fetch = async path=>({ok:true, json:async()=>path.includes('?view=family')?
    {count:201,total:1,papers:[{title:'Another study',handle:'heron',by:'Heron',version:2}]}:
    path.startsWith('/edit/')?me:{propose_url:'/edit/#paper=first'}});
  vm.runInNewContext(script, {document,fetch,window:{},URLSearchParams});
  await new Promise(setImmediate);
  const family = bar.children.find(x=>x.tag==='details');
  assert.equal(Boolean(family), enabled);
  if (!enabled) continue;
  assert.ok(bar.children.some(x=>x.textContent==='Copies of this paper (201)'));
  assert.ok(bar.children.some(x=>x.textContent==='Start a new paper from this'));
  assert.equal(family.children[0].textContent,'Papers based on this (1)');
  const link=family.children[1].children[0].children[0];
  assert.equal(link.href,'/edit/en/papers/first/copies/paper/heron/');
  assert.equal(link.textContent,'Another study');
}
""")

    def test_keyboard_and_reader_labels(self):
        self.add("heron")
        for path in ("", "copy/brook/compare/?against=copy-heron&view=side",
                     "copy/brook/compare/?view=pick", "make/compare/"):
            html = self.f.call(path, self.f.writer)
            self.assertEqual(list(a11y_check.check_html(html)), [])
            page = BeautifulSoup(html, "html.parser")
            self.assertEqual(len(page.select("h1")), 1)
            self.assertFalse(page.select("nav:not([aria-label])"))
            self.assertIn("prefers-color-scheme:dark", html)
            self.assertIn("focus-visible", html)
            if not path:
                self.assertEqual(page.select_one('form[role=search] label input')["type"], "search")
                self.assertIn("Brook", page.select_one("article a")["aria-label"])
            if path == "make/compare/":
                self.assertEqual(page.select_one("del .sr").text.strip(), "Removed")
                self.assertEqual(page.select_one("ins .sr").text.strip(), "Added")

    def test_compact_copy(self):
        page = BeautifulSoup(self.f.call(""), "html.parser")
        card = page.select_one(".copy-list article")
        self.assertEqual(card.select_one("small").text, "3 ahead · 2 behind · No proposal")
        self.assertEqual([a["href"] for a in card.select("span a")],
                         ["copy/brook/compare/?view=pick", "copy/brook/compare/"])
        for detail in card.select("span"):
            detail.decompose()
        self.assertEqual([(a.text, a["href"]) for a in card.select("a")], [("Read", "copy/brook/")])
        self.assertNotIn("Last change", card.text)
        detail = BeautifulSoup(self.f.call("copy/brook/"), "html.parser")
        self.assertTrue(detail.select_one('a[href="compare/"]'))
        self.assertTrue(detail.select_one('a[href="compare/?view=pick"]'))

    def test_scale_and_search(self):
        f = self.f
        for n in range(2000):
            self.add("finch" + str(n))
        self.add("unlisted")["visibility"] = "private"
        with patch.object(copies.pub, "read", side_effect=AssertionError("per-row Git")):
            body = f.call("?q=FiNcH&page=40")
            self.assertIn("2000 · Recently changed", body)
            self.assertEqual(body.count("<article>"), 50)
            self.assertIn("page=39&amp;q=FiNcH", body)
            self.assertNotIn("Unlisted", body)
            self.assertNotIn("Brook", body)
            one = BeautifulSoup(f.call("?q=brook"), "html.parser")
            self.assertEqual(one.select_one(".family ul ul a")["href"], "copy/brook/")
            for word in ("Copies of this paper", "From version 2", "ahead", "behind", "Last change", "2026-03-01"):
                self.assertIn(word, one.text)
            self.assertEqual(len(one.select("article")), 1)
            self.assertIn("No public matches", f.call("?q=unlisted"))
            self.assertEqual(json.loads(f.call("?view=family"))["count"], 2001)
        for q in ("I-012", "%2Fhome%2Fme", "%3Cscript%3E", "x"*81):
            f.call("?q=" + q, code=404)

    def test_compare_two_snapshots_and_withdraw(self):
        f = self.f
        c = self.add("heron")
        c["public_head"] = "peer"
        c["edition"].update(head="peer", version=4)
        f.drafts["peer"] = copies.CURRENT.replace("Old copy.", "Peer wording.") + "\n\nI-032 /home/person"
        f.head = "later"
        root = "copy/brook/compare/"
        select = BeautifulSoup(f.call(root + "?view=pick&q=her"), "html.parser")
        target = select.select_one("article a")["href"]
        self.assertIn("Compare with Heron", select.text)
        self.assertNotIn("Compare with Brook", select.text)
        page = f.call(root + target)
        for word in ("Peer wording.", "My edit.", "Heron", "Brook", 'class="pair"'):
            self.assertIn(word, page)
        for word in ("Private newer", "I-032", "/home", "private-heron", c["uid"], "The paper changed"):
            self.assertNotIn(word, page)
        self.assertIn("Private newer", f.call("make/compare/" + target, f.writer))
        f.call("make/compare/" + target, code=404)
        self.assertIn("Anchor.", f.call(root + "?view=whole&against=copy-heron"))
        self.assertIn("<del>", f.call(root + "?against=copy-heron"))
        self.assertIn("The wording is the same", f.call(root + "?against=copy-brook"))
        for changes in (dict(visibility="private"), dict(visibility="held"), dict(root="Second"),
                        dict(wlf_text=True), dict(public_head="later")):
            with patch.dict(c, changes):
                f.call(root + target, code=404)
        f.db.execute("INSERT INTO safety_cases(ref,target,hidden) VALUES('hold',?,1)", (safety.edition_key(c),))
        f.call(root + target, code=404)
        self.assertNotIn("Heron", f.call(root + "?view=pick"))
        f.share("private")
        self.assertEqual(json.loads(f.call("?view=family"))["count"], 0)
        f.call(root + target, code=404)

    def test_private_update_and_propose(self):
        f = self.f
        f.flags.update(public_copies=False, copy_updates=False)
        user = copies.identity.person(f.db, f.uid)
        self.assertEqual(f.store.update_space(user, f.c)["released_version"], 4)
        self.assertIsNone(f.store.update_space(dict(user, ai=True), f.c))
        self.assertIsNone(f.store.update_space(dict(user, id="stranger"), f.c))
        f.call("?view=family", code=404)
        f.call("make/compare/?against=copy-brook", f.writer, code=404)
        body = f.call("make/compare/", f.writer)
        self.assertIn('update=1#fork=first', body)
        self.assertIn('propose=1#fork=first', body)
        self.assertNotIn("Compare with another copy", body)
        f.call("make/compare/", code=404)
        f.flags["open_copies"] = False
        f.call("make/compare/", f.writer, code=404)
        self.assertIsNone(f.store.update_space(user, f.c))

    def test_independent_paper(self):
        f = self.f
        self.assertIn("Start a new paper from this", f.call("own/", f.writer))
        name = "b" * 32
        c = dict(deepcopy(f.c), kind="independent", branch=name, dir="/fixtures/osos-copies/_papers/" + name,
                 title="A different study", based="Based on a study by Finch.", license="CC BY 4.0")
        f.projects[name] = c
        result = json.loads(f.call("?view=family"))
        self.assertEqual(result, dict(count=1, total=1, papers=[dict(title=c["title"], by="Brook",
                                                                     version=2, handle="brook")]))
        body = f.call("paper/brook/")
        self.assertIn(c["based"], body)
        self.assertIn("Brook", body)
        self.assertIn(c["title"], f.call("?view=papers&q=different"))
        f.flags["own_paper_from_this"] = False
        self.assertEqual(json.loads(f.call("?view=family"))["total"], 0)


class Sources(Fixtures):
    def setUp(self):
        self.rows = [dict(next(generate(1, kind)), title="River levels", url=f"/en/{kind}s/river/")
                     for kind in ("idea", "problem")]
        self.details = {r["url"]: dict(people=["Finch"], original=r["title"], body="Water", record={},
                                       links=[], days=[], proposed=[]) for r in self.rows}
        self.sources = lineage.catalogue(self.rows, self.details)

    def test_catalogue(self):
        self.assertEqual(set(self.sources), {"problem-river-levels", "idea-river-levels"})
        r = self.rows[0]
        for extra in (dict(visibility="private"), dict(test=True), dict(project=["wlf"]),
                      dict(title="I-020"), dict(title="/home/me"), dict(url=r["url"], blind=True)):
            self.assertFalse(lineage.catalogue([dict(r, **extra)], self.details))
        self.assertFalse(lineage.catalogue([r, r], self.details))
        self.details[r["url"]]["discussion_excluded"] = True
        self.assertFalse(lineage.catalogue([r], self.details))

    def test_release_is_pinned_and_validated(self):
        key = "problem-river-levels"
        with (patch.dict(os.environ, OSOS_NOTE_PUBLIC="/fixtures/release"),
              patch.object(Path, "resolve", lambda p, **kw: p),
              patch.object(Path, "stat", return_value=SimpleNamespace(st_size=200)),
              patch.object(Path, "read_text", return_value=json.dumps(self.sources)) as read):
            self.assertEqual(lineage.released(key), self.sources[key])
            for bad in (dict(url="/en/ideas/river/"), dict(by="I-020"), dict(url="//example.org/"),
                        dict(private=True), dict(title="WLF"), dict(by="/home/me")):
                read.return_value = json.dumps({key: dict(self.sources[key], **bad)})
                self.assertIsNone(lineage.released(key))

    def test_project_journey(self):
        f = self.fixture(projects.Journey)
        self.enterContext(patch.object(lineage, "released", self.sources.get))
        key = "idea-river-levels"
        start = "?from=" + key
        location = f.b.send(projects.URL + start)[1]["Location"]
        self.assertEqual(parse_qs(urlparse(location).query)["next"], [projects.URL + start])
        f.get(f.member, "?from=idea-missing", 404)
        f.get(f.member, "?from=../../private", 404)
        q = f.save(start)
        self.assertIn("Built on", f.get(f.member, q).text)
        edit = q.replace("view", "edit")
        f.post(f.member, dict(f.fields(f.member, edit, "save"), **projects.DRAFT, source="problem-river-levels"), 400)
        f.save(edit)
        f.send(q)
        self.assertIn("Finch", f.get(f.author, q).text)
        decision = f.decision(q)
        with patch.dict(self.sources[key], by="Someone else"):
            f.post(f.author, decision, 409)
        f.repo.assert_not_called()
        f.post(f.author, decision)
        files = f.repo.call_args.args[-1]
        for text in files.values():
            self.assertIn("Built on", text)
            self.assertIn("River levels", text)
            self.assertIn("Finch", text)
            self.assertNotIn(f.uid, text)
        self.assertEqual(f.get(f.member, q.replace("view", "page")).select_one(".built-on a")["href"],
                         self.rows[0]["url"])

    def test_both_published_directions(self):
        self.fixture(projects.Journey)
        for key, source in self.sources.items():
            text = projects.projects.files(dict(projects.DRAFT, source=source, pen="Brook", test=False), str)["index.html"]
            page = Path("/fixtures/en/projects/river-watch/index.html")
            with (patch.object(Path, "glob", return_value=[page]),
                  patch.object(Path, "resolve", lambda p: p),
                  patch.object(Path, "stat", return_value=SimpleNamespace(st_size=len(text))),
                  patch.object(Path, "read_text", return_value=text)):
                links = lineage.backlinks(Path("/fixtures"), self.sources)
            self.assertEqual(links, {source["url"]: [("/en/projects/river-watch/", "River watch", "Brook · AI assistance · Example model")]})
            row = next(r for r in self.rows if r["url"] == source["url"])
            detail = dict(self.details[source["url"]], start_project=key, built_on=links[source["url"]])
            page = items_index.item_page(Path("/fixtures"), row, detail, "en", "")
            self.assertIn(projects.URL + "?from=" + key, page)
            self.assertIn("Projects built on this", page)
            self.assertIn("/en/projects/river-watch/", page)
            self.assertNotIn("Start a project from this", items_index.item_page(
                Path("/fixtures"), row, self.details[source["url"]], "en", ""))


if __name__ == "__main__":
    unittest.main()
