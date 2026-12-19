"""Offline C16 + FP-13 acceptance. No listener, worktree or user store."""
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup
import test_fp0304 as fp
import comments
import inbox
import marks
import plain_texts as plain
import proposals
import server

ROOT = fp.ROOT
sys.path.insert(0, str(ROOT))
from tools import contribute_page, git_guide, site_search

NODE = os.getenv("NODE") or shutil.which("node")
FID = plain.LABEL + "/" + plain.DOC
PAGE = "/fa/texts/changes/1/"
BASE = "او می‌رفت خانه."
FIRST = "او می‌رود خانه."


def member(uid, role):
    return dict(account=True, id=uid, name="سرو" if uid == "sender" else "نیلوفر",
                roles={plain.LABEL: role}, roots=[plain.LABEL], role=role)


def config():
    return dict(roots=[dict(label="Paper", path="/fixture/paper")],
                features=dict(farsi_texts=True, inbox=True, inbox_invited=True,
                              paragraph_comments=True, proposal_pages=True,
                              proposal_rounds=True, proposal_inbox=True),
                proposals=dict(allow=["Paper", plain.LABEL], dir="/fixture/copies",
                               papers={"Paper": dict(slug="sample", doc="paper.md", released_version=2)}))


class Room(unittest.TestCase):
    def setUp(self):
        # Reuse the in-memory proposal HTTP transport and Git boundaries. Keep
        # real scope checks, file resolution, registry lookup and submission.
        self.loop = fp.Loop()
        self.loop.setUp()
        self.addCleanup(self.loop.doCleanups)
        self.store = s = self.loop.store
        self.sender = member("sender", "reviewer")
        self.owner = member("owner", "author")
        self.loop.paper = BASE
        self.enterContext(patch.object(fp, "FID", FID))
        self.enterContext(patch.object(Path, "is_file", return_value=True))
        self.enterContext(patch.object(Path, "exists", return_value=False))
        self.enterContext(patch.object(Path, "is_dir", return_value=True))
        self.enterContext(patch.object(Path, "stat", return_value=type("File", (), {"st_mode": 0o100600, "st_nlink": 1})()))
        self.enterContext(patch.object(Path, "glob", return_value=[]))
        self.enterContext(patch.object(server.auth, "user_for_cookie", return_value=None))
        self.enterContext(patch.object(server.auth, "test_account", return_value=False))
        s.cfg = config()
        s.proposals = proposals.cfg_of(s.cfg, None, s.review_dir)
        s.review_papers = marks.papers(s.cfg, s.review_dir)
        s.roots = {label: sp["main"] for label, sp in s.review_papers.items()}
        s.paper_labels = set(s.roots)
        s.top_cache = {}
        del s.resolve, s.my_copy
        s.threads.base = s.review_dir
        s.paragraph_comments = True
        self.copy = self.loop.copy
        self.copy.update(id="decade", root=plain.LABEL, kind="plain", slug=plain.SLUG, doc=plain.DOC,
                         dir="/fixture/copies/decade", root_path=str(s.review_papers[plain.LABEL]["path"]))
        s.roots["Mine"] = Path(self.copy["dir"])
        self.text = FIRST
        s._copy_units = lambda copy, head=None: (
            proposals.units(BASE, self.text, str, plain.DOC), [(plain.DOC, BASE, self.text, 0)])

    def send(self, **args):
        status = self.store.copy_status(self.sender, "Mine")
        claim = dict(statement="زمان حال", evidence="source", source="دستور زبان",
                     paragraphs=status["outstanding"])
        form = dict(copy="Mine", summary="اصلاح فعل", checked_source=True, claims=[claim],
                    fingerprint=status["fingerprint"])
        return self.store.send_change(self.sender, form | args)

    def test_only_one_place_and_document(self):
        s = self.store
        sp = s.review_papers[plain.LABEL]
        self.assertEqual(sp["kind"], "plain")
        self.assertEqual(sp["docs"], [plain.DOC])
        self.assertEqual(s.copy_info(self.sender)["slug"], plain.SLUG)
        self.assertEqual(comments.available(s, self.sender), [FID])
        self.assertEqual(dict(inbox.allowed(s, self.sender)), {FID: "reviewer"})
        for slug in ("sample", "wlf-propaganda", "open-science-civic-tech", "../sample"):
            self.assertIsNone(s.space_for(self.sender, slug))
            with self.assertRaises(server.Api):
                s.copy_start(self.sender, plain.DOC, slug)
        for doc in ("paper.md", "../paper/paper.md", "./farsi.md", "wlf-paper-1.md"):
            with self.assertRaises(server.Api):
                s.copy_start(self.sender, doc, plain.SLUG)
            for root in (plain.LABEL, "Mine"):
                with self.assertRaises(server.Api):
                    s.resolve(root + "/" + doc, self.sender)
        with self.assertRaises(server.Api):
            s.resolve("Paper/paper.md", self.sender)
        with self.assertRaises(server.Api):
            comments.request(s, self.sender, {"paper": "sample"}, False, server.Api)
        for changes in (dict(roles={}), dict(guest=True), dict(ai=True), dict(revoked=True),
                        dict(blocked_papers=[plain.LABEL]), dict(disabled=True)):
            user = dict(self.sender, **changes)
            for fid in (FID, "Mine/" + plain.DOC):
                with self.assertRaises(server.Api):
                    s.resolve(fid, user)
        self.assertFalse(s.can_open(self.owner, "Mine"))
        self.copy["slug"] = "sample"
        self.assertFalse(s.can_open(self.sender, "Mine"))

    def test_account_grant_and_list(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        server.accounts.initialize(db)
        server.identity.upgrade(db)
        uid = server.identity.grant(db, "reviewer", [plain.LABEL])
        db.execute("UPDATE accounts SET handle='reader',display_name='سرو' WHERE id=?", (uid,))
        s = self.store
        user = server.identity.person(db, uid)
        self.assertTrue(s.can_open(user, plain.LABEL))
        self.assertIsNone(s.space_for(user, "sample"))
        listing = type("Listing", (), dict(returncode=0, stdout="paper.md\nfarsi.md\nother/farsi.md\n"))
        with patch.object(server, "git", return_value=listing), patch.object(Path, "read_text", return_value="# نمونه"):
            files = s.list(user)
        self.assertEqual([(row["id"], row["language"], row["copy_space"]) for row in files],
                         [(FID, "fa", plain.SLUG)])
        db.execute("DELETE FROM roles WHERE uid=?", (uid,))
        self.assertFalse(s.can_open(server.identity.person(db, uid), plain.LABEL))

    def test_switch_and_malformed_configuration(self):
        s = self.store
        for flag in (1, "true", False):
            s.cfg["features"]["farsi_texts"] = flag
            self.assertNotIn(plain.LABEL, marks.papers(s.cfg, s.review_dir))
            self.assertFalse(s.can_open(self.sender, "Mine"))
            self.assertEqual(comments.available(s, self.sender), [])
            self.assertEqual(list(inbox.allowed(s, self.owner)), [])
        for case in range(5):
            cfg = config()
            if case == 0:
                cfg["proposals"]["allow"].remove(plain.LABEL)
            elif case == 1:
                cfg["proposals"]["papers"][plain.LABEL] = dict(slug="sample", doc="paper.md")
            elif case == 2:
                cfg["roots"].append(dict(label=plain.LABEL, path="/fixture/paper"))
            elif case == 3:
                cfg["projects"] = {plain.LABEL: "wlf-propaganda"}
            else:
                cfg["blind_roots"] = [plain.LABEL]
            self.assertNotIn(plain.LABEL, marks.papers(cfg, s.review_dir))
        with patch.object(Path, "stat", return_value=type("File", (), {"st_mode": 0o100600, "st_nlink": 2})()):
            self.assertNotIn(plain.LABEL, marks.papers(config(), s.review_dir))

    def test_copy_and_propose(self):
        s = self.store
        with (patch.object(proposals, "create", return_value=("Mine", self.copy, True)),
              patch.object(proposals, "mirror_sync") as sync):
            self.assertEqual(s.copy_start(self.sender, plain.DOC, plain.SLUG)["start"], "Mine/" + plain.DOC)
            sync.assert_called_once_with(s.review_papers[plain.LABEL], released=False)
        with self.assertRaises(server.Api):
            self.send(checked_source=False)
        with self.assertRaises(server.Api):
            self.send(claims=[dict(statement="ادعا", evidence="needs",
                                   paragraphs=s.copy_status(self.sender, "Mine")["outstanding"])])
        with self.assertRaises(server.Api):
            self.text = BASE + "\n\nپاسخ جدید"
            self.send(wording_only=True, claims=[])
        with self.assertRaises(server.Api):
            self.text = FIRST + " privateword"
            self.send()
        self.text = FIRST
        self.assertEqual(self.send()["number"], 1)
        self.assertEqual(marks.clean(self.loop.paper), BASE)
        page = self.loop.call(self.owner, PAGE)
        for word in ('lang="fa" dir="rtl"', 'پیشنهاد ۱', 'درخواست تغییر', 'چه تغییر کرد',
                     '<del>می‌رفت</del>', '<ins>می‌رود</ins>', 'متن‌های سادهٔ فارسی'):
            self.assertIn(word, page)
        self.assertNotIn("/papers/", page)
        self.assertEqual(self.loop.view(self.owner)["waiting"][0]["slug"], plain.SLUG)
        self.assertEqual(self.loop.view(self.sender)["yours"][0]["number"], 1)
        revision = re.search('name="revision" value="([^"]+)"', page)[1]
        self.loop.call(self.owner, PAGE, dict(revision=revision, action="return", reason="بازبینی فعل"), 303)
        self.assertIn("به شما برگردانده شد", self.loop.call(self.sender, PAGE))
        self.text = "او به خانه می‌رود."
        self.send()
        self.assertIn("دور ۲", self.loop.call(self.sender, PAGE + "?tab=rounds"))
        active = [key for key, row in s.threads.rows.items()
                  if row["kind"] == "suggestion" and row["status"] == "open"]
        self.assertEqual(len(active), 1)
        s.change_decide(FID, self.owner, dict(tids=active, status="accepted"))
        self.assertEqual(marks.clean(self.loop.paper), self.text)
        self.assertEqual(self.loop.view(self.sender)["yours"][0]["state"], "accepted")
        s.cfg["features"]["public_copies"] = True
        self.loop.call(None, PAGE, code=404)
        for path in ("/fa/papers/farsi-texts/changes/1/", "/en/texts/changes/1/"):
            self.loop.call(self.sender, path, code=404)
        s.cfg["features"]["farsi_texts"] = False
        self.loop.call(self.sender, PAGE, code=404)

    def test_paragraph_comment(self):
        s = self.store
        row = comments.paragraphs(BASE)[0]
        data = dict(id=FID, action="create", paragraph=row["id"], text="چرا؟", quote="می‌رفت")
        with (patch.object(Path, "read_text", return_value=BASE),
              patch.object(comments, "save") as save):
            answer = comments.request(s, self.sender.copy(), data, True, server.Api)
            save.assert_called_once()
            self.assertEqual(answer["threads"][0]["anchor"], row["anchor"])
            self.assertNotIn("uid", answer["threads"][0])
            for bad in ("Paper/paper.md", "Mine/farsi.md", plain.LABEL + "/paper.md"):
                with self.assertRaises(server.Api):
                    comments.request(s, self.sender.copy(), dict(data, id=bad), True, server.Api)


class Texts(unittest.TestCase):
    def test_seed(self):
        seed = plain.seed(ROOT / "site")
        rows = comments.paragraphs(seed)
        self.assertEqual(seed.count("### "), 16)
        self.assertIn("پرسش‌های رایج", seed)
        self.assertIn("خلاصه‌های ساده", seed)
        self.assertNotRegex(seed, r"\[C\d+\]|wlf|/home/|\.md\b|\b[A-Z]-\d+|checked_by")
        self.assertEqual(len(rows), len({row["anchor"] for row in rows}))

    def test_guide_and_discovery(self):
        flags = json.loads((ROOT / "editor/config.json").read_text())["features"]
        self.assertFalse(flags["farsi_texts"] or flags["git_guide"])
        self.assertIn("contribute/git", site_search.PAGES)
        for lang in ("fa", "en"):
            cfg = contribute_page.read("contribute.yml")
            link = f"/{lang}/contribute/git/"
            off = contribute_page.page(cfg, lang, 3, True, True)
            on = contribute_page.page(cfg, lang, 3, True, True, room=True, guide=True)
            self.assertNotIn(link, off)
            self.assertNotIn("farsi-texts", off)
            self.assertIn(link, on)
            self.assertEqual("paper=farsi-texts" in on, lang == "fa")
            html = git_guide.page(lang)
            doc = BeautifulSoup(html, "html.parser")
            self.assertEqual(len(doc.select("tbody tr")), 20)
            self.assertEqual(doc.html["dir"], "rtl" if lang == "fa" else "ltr")
            self.assertNotRegex(html, r"/home/|\b[A-Z]-\d+|\.md\b|wlf|/edit/")
            with patch.object(Path, "read_text", return_value=html):
                text = site_search.page(Path("fixture"), link, lang)["text"].lower()
            for word in ("fork", "pull request", "pr"):
                self.assertIn(word, text)

    def test_words(self):
        words = json.loads((ROOT / "editor/src/fa.json").read_text())
        for key, text in words.items():
            if "version" in key.lower():
                self.assertNotIn("نسخه", text, key)
            if re.search(r"\bcop(?:y|ies)\b", key, re.I):
                self.assertNotIn("نگارش", text, key)
        self.assertEqual(words["Make your copy"], "نسخهٔ خودتان را بسازید")
        self.assertEqual(words["Propose these changes"], "این تغییرها را پیشنهاد کنید")
        self.assertEqual(words["In the paper since version {0}"], "از نگارش {0} در متن")
        writer = json.loads((ROOT / "editor/writer.yml").read_text())["fa"]
        for key in ("version", "paperNow"):
            self.assertIn("نگارش", writer[key])
        for key in ("yours", "updateCopy"):
            self.assertIn("نسخه", writer[key])

    @unittest.skipUnless(NODE, "Node required")
    def test_fourteen_screens(self):
        subprocess.run([NODE, "tests/c16.cjs"], cwd=ROOT, check=True)

    def test_server_entry_with_accounts(self):
        # Run the actual __main__ with the unit's DB setting, no user file,
        # isolated Python imports and a memory DB. Trap listener and workers.
        subprocess.run([sys.executable, "-B", "-c", """
from contextlib import nullcontext
import os, runpy, sqlite3, sys
from unittest.mock import patch
from pathlib import Path
import accounts, identity, proposals
db = sqlite3.connect(':memory:')
accounts.initialize(db)
identity.upgrade(db)
assert accounts.DB == os.environ['OSOS_EDITOR_DB']
cfg = '{"roots": [], "review_dir": "/fixture/review", "collab_start": false}'
sys.argv = ['server.py']
with (patch('http.server.ThreadingHTTPServer') as listener,
      patch('threading.Thread'), patch('signal.signal'), patch('os.chmod'),
      patch.object(Path, 'mkdir'), patch.object(Path, 'exists', return_value=True),
      patch.object(Path, 'read_text', return_value=cfg), patch.object(accounts, 'connect', return_value=nullcontext(db)),
      patch('builtins.print')):
    assert accounts.enabled()
    runpy.run_path('server.py', run_name='__main__')
    listener.return_value.serve_forever.assert_called_once()
    assert listener.call_args.args[0] == ('127.0.0.1', 8130)
"""], cwd=ROOT / "editor", env=dict(OSOS_EDITOR_DB="/fixture/accounts.db"), check=True)


if __name__ == "__main__":
    unittest.main()
