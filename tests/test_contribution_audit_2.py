"""English first visits. Run python3 -B tests/test_contribution_audit_2.py offline."""
import json
import os
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import test_fp0102 as copies
from test_paper_reading import PAPER, ROOT, SLUG, papers, paper_workspace, parse
from test_uxfix03 import Fixture, tasks
import contribute_page

CONFIG = json.loads((ROOT / "editor/config.json").read_text())
BASE = "Opening paragraph.\n\n## 3. Evidence\n\nAll reports are public.\n\n## 6. Questions\n\nWho can read them."


def guide(selected=None, config=CONFIG):
    with patch.dict(os.environ, OSOS_SIGNUP=config["signup"]):
        return parse(contribute_page.page(papers.CONTRIBUTE, "en", 7, True, True,
                                           skills={"code"}, selected=selected, editor=config))


class FirstVisits(unittest.TestCase):
    def test_closed_reports_and_open_copy_are_distinct(self):
        page = guide()
        card = page.select_one(f'#paper [data-paper="{SLUG}"]')
        self.assertIn("free account", card.text)
        self.assertEqual(card.select_one(".paper-copy")["href"], PAPER + "#paper-bar")
        self.assertNotIn("ask to join (step 2)", card.text)
        self.assertFalse(page.select('[data-paper="wlf-propaganda"] .paper-copy'))
        for key, task in (("fix", "wording"), ("review", "check")):
            sheet = page.find(id="sheet-" + key)
            link = sheet.select_one(".paper-copy")
            self.assertEqual(link, guide(key).select_one(".paper-copy"))
            self.assertEqual(link["href"], PAPER + "#paper-bar")
            self.assertEqual(link["data-copy-start"], paper_workspace.copy_url(SLUG, "en"))
            self.assertIn("private copy", link.text)
            self.assertIn("paragraph", link["data-passage"])
            self.assertEqual(sheet.select_one(f'[data-action="{task}"]')["data-state"], "off")
        for config in (dict(CONFIG, signup="invite"), dict(CONFIG, features={}), dict(CONFIG, roots=[])):
            self.assertFalse(guide(config=config).select("[data-copy-start], .paper-copy"))

    def test_typo(self):
        self.propose("p-6-1", "Who can read them.", "Who can read them?", "End the question with a question mark")

    def test_disputed_claim(self):
        self.propose("p-3-1", "All reports are public.", "Some reports are public.",
                     "Qualify the claim", source="Sample catalogue, table 2")

    def propose(self, anchor, old, new, summary, source=None):
        article = papers.paragraph_actions(papers.manuscript(BASE), PAPER)
        markup = f'<div id="paper-bar" data-paper="{SLUG}"></div>' + article
        menu = parse(paper_workspace.copy_links(markup, SLUG, "en")).select_one(f"#{anchor} + .rp-note")
        self.assertIn("Propose an edit", menu.select_one(".rp-copy-cue").text)
        self.assertNotIn("Submissions are closed", menu.text)
        href = menu.select_one("[data-copy]")["href"]
        f = copies.Copies()
        self.addCleanup(f.doCleanups)
        f.setUp()
        store = f.store
        store.cfg.update(signup=CONFIG["signup"], features=CONFIG["features"])
        store.paragraph_comments = False
        store.proposals["spaces"]["First"].update(slug=SLUG)
        f.text["First/paper.md"] = BASE
        f.git.side_effect = lambda _, cmd, *a, **kw: SimpleNamespace(
            stdout="start" if cmd == "rev-parse" else "", returncode=0)
        self.enterContext(patch.object(copies.proposals, "released_text", return_value=BASE))
        self.enterContext(patch.object(copies.server, "git", return_value=SimpleNamespace(stdout="edit")))
        status, _, page = f.b.send(href)
        self.assertEqual(status, 200)
        for action, fields in (("signup", dict(name=copies.PERSON["name"])), ("signup", copies.PERSON),
                               ("confirm", dict(saved="yes"))):
            self.assertEqual(parse(page).select_one(".copy-context a")["href"], PAPER + "#" + anchor)
            url, data = f.form(page, action)
            status, headers, page = f.b.send(url, dict(data, **fields))
            self.assertEqual(status, 303 if action == "confirm" else 200)
        self.assertEqual(headers["Location"], parse_qs(urlsplit(href).query)["next"][0])
        target = urlsplit(headers["Location"])
        self.assertEqual(target.fragment, anchor)
        label, = store.copies
        f.text[label + "/paper.md"] = BASE
        page = f.b.send("/?" + target.query, prefix="/edit")[2]
        self.assertEqual(parse(page).find(id=anchor).text, old)
        draft = BASE.replace(old, new)
        units = copies.proposals.units(BASE, draft, store.plain, "paper.md")
        store._copy_units = lambda *a: (units, [("paper.md", BASE, draft, 0)])
        status = store.copy_status(copies.auth.user_for_cookie(f.b.session), label)
        claims = [dict(statement=new, source=source, evidence="source",
                       paragraphs=[units[0]["key"]])] if source else []
        result = f.request(f.b, "copy", dict(action="send", copy=label, summary=summary, claims=claims,
                                             wording_only=not source, fingerprint=status["fingerprint"]))
        self.assertTrue(result["held"])
        self.assertEqual(f.text["First/paper.md"], BASE)
        panel = parse(f.b.send("/account/")[2]).select_one("#submissions")
        self.assertIn(summary, panel.text)
        self.assertIn("Held for a first look", panel.text)

    def test_code_handoff_from_task_fragment(self):
        dist = Fixture("/audit")
        self.addCleanup(dist.files.clear)
        tasks.build(dist)
        listing = dist.html(guide("skills").select_one('[data-action="code"] a')["href"])
        link = urlsplit(listing.select_one('a[href$="#send"]')["href"])
        page = dist.html(link.path)
        self.assertIn("locally", page.h1.text)
        instructions = page.find(id=link.fragment)
        self.assertIn("upload is closed", instructions.p.text)
        self.assertEqual(instructions.a["href"], "/en/contribute/code/")
        self.assertIn("Code submissions are not open yet", dist.html(instructions.a["href"]).text)
        self.assertFalse(page.select('form, a[href^="/account/"]'))


if __name__ == "__main__":
    unittest.main()
