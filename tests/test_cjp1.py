"""Offline CJ-P1. No filesystem queue, credential store, external network or listener."""
from contextlib import contextmanager, nullcontext
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3
import shutil
import subprocess
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

from test_fp0304 import server, ROOT
import decisions as review
import journey_account
import stewards
from say import evidence, journeys, notes, receipts, status_page
from say_fixture import request
from tools import brand, journey_drafts as drafts, privacy_scan

AUTHOR = dict(id="author", account="elm", name="Elm", role="author", roots=["*"], roles={"*":"author"})
MAINT = dict(id="keeper", account="oak", name="Oak", role="reader", roots=[], roles={})
DAY = "2026-12-19"


class Draft:
    def __init__(self):
        self.files = {"text.md":"tyop and speling. A sentence.", "refs.bib":"",
                      "contributions.yml":"{}", "answers.yml":"[]"}
        self.changes, self.commits = {}, []

    def read(self, name):
        return self.changes.get(name, self.files[name])

    def commit(self, msg):
        self.commits.append((msg, self.changes.copy()))
        self.files.update(self.changes)
        self.changes.clear()


class Inbox(unittest.TestCase):
    def setUp(self):
        self.flags = dict(inbox=True, inbox_decisions=True, journeys=True)
        self.grant = dict(scopes=["language:fa"], kinds=["wording","question","error","unclear","source","report"])
        self.store = SimpleNamespace(cfg=dict(features=self.flags, journey_grants={"keeper":self.grant},
                                             journey_targets={}), secret="fixture", lock=nullcontext(),
                                     review_dir=Path("/fixture"))
        self.book, self.db = (sqlite3.connect(":memory:") for _ in range(2))
        for db in self.book, self.db:
            self.addCleanup(db.close)
            db.row_factory = sqlite3.Row
        journeys.initialize(self.book)
        self.db.executescript("""CREATE TABLE scheduled(operation PRIMARY KEY, actor, session, day, slot,
            members, action, reason, note);
            CREATE TABLE delivered(operation PRIMARY KEY, actor, day, action, members);""")
        stewards.schema(self.db)
        self.rows, self.answers = [], {}
        self.draft = Draft()
        self.enterContext(patch.dict(os.environ, OSOS_MADE_BY="person"))
        self.enterContext(patch.object(review.accounts, "DB", None))
        self.enterContext(patch.object(review.auth, "load", return_value={"users": {"author":AUTHOR,"keeper":MAINT}}))
        self.enterContext(patch.object(review.inbox, "project", side_effect=lambda *a, **k:dict(waiting=[], yours=[], errors=[])))
        self.enterContext(patch.object(review, "journal", side_effect=lambda *a, **k:self.db))
        self.enterContext(patch.object(journeys, "ledger", side_effect=lambda p:self.book))
        self.enterContext(patch.object(review, "queue", self.queue))
        self.enterContext(patch.object(review.say, "add_outcome", self.outcome))
        self.enterContext(patch.object(receipts, "queue_row", side_effect=lambda p,k,u:self.answers.get(k)))
        self.enterContext(patch.object(privacy_scan, "words", return_value=["privateword"]))
        stage = drafts.stage
        self.enterContext(patch.object(drafts, "stage", side_effect=lambda *a:stage(*a, factory=lambda:self.draft)))
        self.clock = self.enterContext(patch.object(review, "now"))
        self.at(7)

    def at(self, hour):
        self.clock.return_value = datetime(2026,12,19,hour,tzinfo=timezone.utc)

    @contextmanager
    def queue(self, write=False):
        yield self.rows, lambda rows: self.rows.__setitem__(slice(None), rows)

    def outcome(self, pending, pen, mid, kind, part, state, **kw):
        self.answers[kw["receipt_hash"]] = dict(state={"not-published":"declined","published":"accepted"}.get(state,state),
            sent=DAY, credit=kw.get("credit"), outcome=dict(kind=kind, date=DAY, **kw))

    def add(self, kind="unclear", **kw):
        i = len(self.rows)
        item = dict(project="note", private=True, id=str(i), kind=kind, time=DAY, lang="fa",
                    text="Someone asked", part="/fa/questions/one/#p-"+str(i), receipt_hash=receipts.digest(receipts.issue()))
        item.update(kw)
        self.store.cfg["journey_targets"][item["part"]] = dict(file="text.md", bib="refs.bib")
        self.rows.append(item)
        return item

    def send(self, action, actor=AUTHOR, reason="", note="", batch=False, indices=None):
        rows = review.present(self.store, actor)["waiting"]
        choices = []
        for i in indices or range(len(rows)):
            group = rows[i]["group"]
            detail = review.present(self.store, actor, group)
            choices.append(dict(group=group, opened=detail["opened"]))
        data = {"batch":choices} if batch else choices[0]
        review.submit(self.store, actor, dict(data, action=action, reason=reason, note=note), "fixture")

    def flush(self):
        self.at(19)
        review.deliver(self.store, RuntimeError)

    def test_batch_commit_and_undo(self):
        self.add("wording", old="tyop", new="typo", credit="Pine")
        self.add("wording", old="speling", new="spelling", credit="Cedar")
        self.send("accept", batch=True)
        self.assertFalse(self.draft.commits)
        job, = review.scheduled(self.db)
        review.submit(self.store, AUTHOR, {"undo":job["operation"]}, "fixture")
        self.send("accept", batch=True)
        self.flush()
        (msg, changes), = self.draft.commits
        self.assertIn("Pine", msg)
        self.assertIn("Cedar", msg)
        self.assertEqual(changes["text.md"], "typo and spelling. A sentence.")
        self.assertEqual(len(self.answers), 2)

    def test_prohibited_batches(self):
        for kind in ("proposal","review","report","code","reproduction","offer"):
            self.add(kind, project="open")
        view = review.present(self.store, AUTHOR)
        self.assertTrue(all(not r["batch"] for r in view["waiting"]))
        with self.assertRaises(ValueError):
            self.send("decline", batch=True, reason="advertisement")
        for new in ["not","2026","January","Bird","[a]","one two three four five six"]:
            self.assertFalse(review.small_change(dict(old="typo",new=new)))

    def test_reason_and_limit(self):
        for i in range(51):
            self.add()
        with self.assertRaises(ValueError):
            self.send("decline", reason="insult-or-threat", batch=True)
        self.rows.pop()
        with self.assertRaises(ValueError):
            self.send("decline", reason="out-of-scope", batch=True)
        self.send("decline", reason="advertisement", batch=True)
        self.flush()
        self.assertEqual(len(self.answers), 50)

    def test_scope_and_training(self):
        self.add("error", lang="en")
        self.add("unclear", uid=MAINT["id"])
        self.add("offer", project="open")
        self.add("report", project="open")
        self.add("error", part="/fa/papers/wlf/")
        self.add("fault")
        for i in range(20):
            self.add()
        self.assertEqual(review.present(self.store, MAINT)["total"], 20)
        self.send("decline", MAINT, "advertisement", batch=True)
        self.assertFalse(review.scheduled(self.db))
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM recommendations").fetchone()[0], 20)
        self.rows.clear()
        self.add("error", part="/fa/papers/example/#p-one")
        self.send("accept", MAINT)
        self.assertFalse(review.scheduled(self.db))
        row, = review.present(self.store, AUTHOR)["waiting"]
        self.assertIn("Oak", str(review.present(self.store, AUTHOR, row["group"])))
        self.rows.clear()
        self.add()
        self.send("accept", MAINT)
        self.flush()
        digest, = review.present(self.store, AUTHOR)["digest"]
        self.assertTrue(digest["reopen"])
        self.assertEqual(self.book.execute("SELECT actor FROM decisions").fetchone()[0], "keeper")
        review.submit(self.store, AUTHOR, {"reopen":digest["ticket"]}, "session")
        self.assertEqual(review.present(self.store, AUTHOR)["total"], 1)
        self.assertEqual(review.present(self.store, MAINT)["total"], 0)

    def test_ai_and_revocation(self):
        self.add()
        with self.assertRaises(PermissionError):
            review.submit(self.store, dict(AUTHOR, ai=True), {"undo":"forged"}, "fixture")
        with patch.dict(os.environ, OSOS_MADE_BY="agent"), self.assertRaises(PermissionError):
            self.send("accept")
        self.send("accept")
        self.flags["journeys"] = False
        self.flush()
        self.assertFalse(self.answers)

    def test_group_answer_through_status(self):
        for i in range(3):
            self.add("question", part="/fa/questions/", text="علم چیست؟")
        self.send("answer", note="پاسخ یکسان")
        self.flush()
        self.assertEqual(len(self.answers), 3)
        for key, row in self.answers.items():
            self.assertIn("پاسخ یکسان", status_page.page("fa", 7, row))
        self.assertEqual(len(self.draft.commits), 1)

    def test_claim_warning_isolation_request_removal(self):
        code = receipts.issue()
        key = receipts.digest(code)
        self.add(receipt_hash=key)
        self.send("accept")
        self.flush()
        def panel(user):
            return journey_account.panel(self.store,user,lambda en,fa:en,"en",lambda _,content,label:content+label)
        self.assertIn("Someone could identify you",panel(MAINT))
        with self.assertRaises(ValueError):
            journey_account.handle(self.store, MAINT, dict(code=code))
        journey_account.handle(self.store, MAINT, dict(code=code,confirm="yes"))
        with self.assertRaises(PermissionError):
            journey_account.handle(self.store, AUTHOR, dict(code=code,confirm="yes"))
        self.assertIn("Oak",panel(MAINT))
        self.assertEqual(drafts.credit_projection(self.book,{})[1][0]["by"],"Oak")
        self.assertNotIn("Oak",panel(AUTHOR))
        review.submit(self.store,AUTHOR,dict(ask=key,text="Check the next sentence"),"session")
        self.assertIn("Check the next sentence",panel(MAINT))
        self.assertNotIn("Check the next sentence",panel(AUTHOR))
        ticket = self.book.execute("SELECT ticket FROM asks").fetchone()[0]
        journey_account.handle(self.store, MAINT, dict(ticket=ticket, reply="declined"))
        self.assertNotIn("Check the next sentence", panel(MAINT))
        journey_account.handle(self.store, MAINT, dict(receipt=key,action="remove-name",text="Oak"))
        self.at(8)
        self.send("remove",note="/en/questions/one/ /fa/questions/one/")
        self.flush()
        self.assertIn("Name removed",panel(MAINT))
        self.assertEqual(drafts.credit_projection(self.book,{})[1][0]["by"],"a reader")
        self.assertIn("/fa/questions/one/",panel(MAINT))

    def test_appeal_once_and_different_decider(self):
        self.db.executemany("INSERT INTO recommendations VALUES('keeper',?,'Oak','accept','','')",[(str(i),) for i in range(20)])
        code = receipts.issue()
        key = receipts.digest(code)
        self.add(receipt_hash=key)
        self.send("decline",reason="advertisement",note="First decision")
        self.flush()
        body = urlencode(dict(code=code, action="appeal", text="Please read it again")).encode()
        self.enterContext(patch.object(notes, "EDITOR", SimpleNamespace(read_text=lambda: json.dumps(self.store.cfg))))
        with patch.object(review.say,"chipin_value",return_value="true"), patch.object(review.say,"limited",return_value=False):
            self.assertEqual(request("/say?status",body,content_type="application/x-www-form-urlencoded")[0],200)
            self.assertEqual(request("/say?status",body,content_type="application/x-www-form-urlencoded")[0],400)
        self.assertEqual(review.present(self.store, AUTHOR)["total"],0)
        self.at(8)
        self.send("opinion", MAINT, note="Second opinion")
        self.flush()
        html = status_page.page("en",7,journeys.extend(self.book,key,self.answers[key]))
        self.assertIn("First decision",html)
        self.assertIn("Second opinion",html)

    def test_evidence(self):
        for verdict in ("partly","no"):
            kind, values = evidence.validate("check", dict(verdict=verdict,text="The date differs"), "Sentence")
            self.assertEqual((kind,values["sentence"]),("error","Sentence"))
            self.assertIn("The date differs",values["text"])
        with self.assertRaises(ValueError):
            evidence.validate("source",dict(text=" ",source="Source",relation="supports",location="p3"),"A sentence.")
        with patch.object(evidence.http.client,"HTTPSConnection") as client:
            response = client.return_value.getresponse.return_value
            response.status = 200
            response.read.return_value = b'{"message":{"title":["Title"]}}'
            self.assertEqual(evidence.doi_title("10.1234/abc"), "Title")
            client.return_value.request.assert_called_once_with("GET","/works/10.1234%2Fabc")
        self.add("source",source="10.1234/abc",quote="The source",location="p3",sentence="A sentence.")
        self.send("accept")
        self.flush()
        (_,changes), = self.draft.commits
        self.assertIn("10.1234/abc",changes["refs.bib"])
        self.assertIn("[@source",changes["text.md"])

    def test_questions(self):
        self.assertIn(f"{brand.FA} چیست",evidence.matches())
        self.assertIn("Check one claim",evidence.choices())
        with self.assertRaises(notes.Private):
            notes.submit("/fixture/pending","fa","question","/fa/questions/",notes.validate(dict(text="پرسش @someone")))

    def test_open_review(self):
        for kind in ("reason","problem","metoo"):
            self.add(kind,project="open",title="Problem",side="depends", pseudonym="River")
        self.send("publish",indices=[0])
        self.flush()
        self.assertIn("River",self.draft.files["contributions.yml"])
        for kind in ("problem","reason","metoo"):
            self.rows.clear()
            self.add(kind, project="open")
            self.at(7)
            self.send("decline",reason="advertisement")
            self.flush()
            self.assertFalse(self.rows)

    def test_projection(self):
        data = {}
        row = dict(id="one",kind="problem",title="Example",part="new",text="A problem",pseudonym="Stone",pen="secret")
        drafts.record(data,row,"publish",DAY)
        drafts.record(data,dict(row,pseudonym="Oak"),"merge",DAY,"open/one")
        self.assertEqual(data["records"][0]["raised_by"],["Oak"])
        self.assertNotIn("secret",json.dumps(data))
        for kind in ("reason","metoo"):
            drafts.record(data,dict(row,kind=kind,id=kind,part="open/one",side="for"),"publish",DAY)
        self.assertEqual(len(data["comments"]),2)
        for action in ("kept","removed"):
            drafts.record(data,dict(kind="report",part="open/one"),action,DAY)
            self.assertEqual(bool(data["records"]),action=="kept")
        with patch.object(review.say,"chipin_value",return_value="true"), patch.object(review.say,"limited",return_value=False):
            code, body = request("/say",json.dumps(dict(project="problems",kind="newproblem",part="new")).encode())
            self.assertEqual((code,json.loads(body)["project"]),(409,"open"))

    def test_keyboard_and_local_matching(self):
        node = os.getenv("NODE") or shutil.which("node")
        if not node:
            self.skipTest("Set NODE for the offline UI fixture")
        subprocess.run([node, ROOT/"tests/cjp1.mjs"], check=True)

    def test_real_form_handlers(self):
        form = "application/x-www-form-urlencoded"
        place, claim = next(evidence.claims())
        config = dict(journeys=True, answer_days=7)
        with (patch.dict(os.environ, OSOS_NOTE_PUBLIC="/fixture"),
              patch.object(notes, "settings", return_value=config),
              patch.object(notes, "enabled", return_value={"check","source"}),
              patch.object(review.say, "limited", return_value=False),
              patch.object(notes, "submit", return_value=receipts.issue()) as submit):
            data = dict(lang="en",on=place,do="check",verdict="partly",text="Missing evidence")
            code, _ = request("/say?note",urlencode(data).encode(),content_type=form)
            self.assertEqual(code,201)
            self.assertEqual(submit.call_args.args[2],"error")
            self.assertEqual(submit.call_args.args[-1]["quote"],claim["quote"])
            data.update(verdict="yes",text="")
            code, body = request("/say?note",urlencode(data).encode(),content_type=form)
            self.assertEqual(code,201)
            self.assertIn(b"Checks in agreement",body)
            self.assertEqual(submit.call_count,1)
            with patch.object(review.say.note_form,"Reading", return_value=SimpleNamespace(parts={"p-one":"Text"})):
                data = dict(lang="en",do="source",on=notes.PAPER+"#p-one",text=" ",
                            location="Page 5",relation="supports",source="A reference")
                code, _ = request("/say?note",urlencode(data).encode(),content_type=form)
                self.assertEqual(code,400)
                self.assertEqual(submit.call_count,1)

    def test_paper_author_and_grant_revocation(self):
        paper = dict(id="paper", name="Ash", account="ash", roles={"Text":"author"}, roots=["Text"],role="author")
        self.store.review_papers = {"Text":dict(slug="sample")}
        self.store.cfg["journey_authors"] = {"sample":["paper"]}
        self.add("source",part="/fa/papers/sample/#p-one")
        self.assertEqual(review.present(self.store,AUTHOR)["total"],0)
        self.assertEqual(review.present(self.store,paper)["total"],1)
        self.rows.clear()
        self.db.executemany("INSERT INTO recommendations VALUES('keeper',?,'Oak','accept','','')",[(str(i),) for i in range(20)])
        self.add()
        self.send("accept",MAINT)
        self.grant["scopes"].clear()
        self.flush()
        self.assertFalse(self.answers)

    def test_drift_and_stale_text(self):
        entry = self.add("wording", old="tyop", new="typo")
        self.send("accept")
        entry["new"] = "changed"
        self.flush()
        self.assertFalse(self.draft.commits)
        self.at(7)
        self.send("accept")
        self.draft.files["text.md"] = "Moved away"
        self.flush()
        self.assertFalse(self.answers)
        self.assertFalse(self.draft.commits)

    def test_fresh_account_start(self):
        subprocess.run([sys.executable, "-B", "-c", """
from contextlib import nullcontext
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
import json, os, runpy, sqlite3, sys
import accounts, identity
db = sqlite3.connect(":memory:")
accounts.initialize(db)
identity.upgrade(db)
cfg = json.dumps(dict(signup="open", roots=[], review_dir="/fixture/review", public_host="fixture.invalid", collab_start=False))
assert accounts.DB == "/fixture/accounts.db"
with (patch.object(accounts, "connect", return_value=nullcontext(db)),
      patch.object(Path, "exists", return_value=True),
      patch.object(Path, "read_text", return_value=cfg), patch.object(Path, "mkdir"),
      patch.object(os, "chmod"), patch("threading.Thread"), patch("signal.signal"),
      patch("http.server.ThreadingHTTPServer") as http, patch("builtins.print")):
    runpy.run_path("server.py", run_name="__main__")
    http.return_value.serve_forever.assert_called_once()
    handler = http.call_args.args[1]
    for path, expected in [("/account/join/", b'name="suggest"'), ("/account/login/", b"/account/style.css"), ("/api/me", b"signed_in"),
                           ("/account/style.css", b"body")]:
        req = handler.__new__(handler)
        req.rfile = BytesIO(("GET "+path+" HTTP/1.0\\r\\nHost: fixture.invalid\\r\\n\\r\\n").encode())
        req.wfile = BytesIO()
        req.client_address = ("127.0.0.1", 0)
        req.handle_one_request()
        data = req.wfile.getvalue()
        assert b" 200 " in data and expected in data, data[:150]
"""], cwd=ROOT/"editor", env={"OSOS_EDITOR_DB":"/fixture/accounts.db"}, check=True)

    def test_branch_commit_is_one_ref_update(self):
        draft = drafts.Draft.__new__(drafts.Draft)
        draft.head, draft.changes, draft.files = "a"*40, {}, {}
        calls = []
        def git(command, *args, data=None):
            calls.append(command)
            if command == "show":
                return "A sentence." if args[0].endswith(".md") else ""
            if command == "ls-tree":
                return "".join("100644 blob " + "a"*40 + chr(9) + file + chr(10) for file in ("text.md","refs.bib"))
            return "b"*40
        draft.git = git
        drafts.cite(draft,dict(quote="Source",source="10.1234/abc",location="p5",sentence="A sentence."),
                    dict(file="text.md",bib="refs.bib"))
        draft.commit("Fixture")
        self.assertEqual(calls.count("commit-tree"),1)
        self.assertEqual(calls.count("hash-object"),2)
        self.assertEqual(calls[-1],"update-ref")

    def test_defaults(self):
        self.assertFalse(json.loads((ROOT/"editor/config.json").read_text())["features"]["journeys"])
        for switch in ("journeys","doi_lookup"):
            self.assertFalse(notes.settings(None)[switch])


if __name__ == "__main__":
    unittest.main()
