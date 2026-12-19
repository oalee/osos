"""Offline journey acceptance. Real request parsing with isolated stores and no listener."""
from contextlib import nullcontext
import json
import os
import re
import shutil
import subprocess
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

import test_cjp1 as base
import test_collab_p1c as owners
from say import evidence, notes, note_form
from say_fixture import request


class Evidence(unittest.TestCase):
    def setUp(self):
        self.inbox = base.Inbox()
        self.addCleanup(self.inbox.doCleanups)
        self.inbox.setUp()
        self.settings = dict(answer_days=7, journeys=True, receipt_withdraw=True,
                             receipt_lookup=True, note_kinds=dict(live=["check", "source"]))
        self.enterContext(patch.dict(os.environ, OSOS_NOTE_PUBLIC="/fixture"))
        self.enterContext(patch.object(notes, "settings", return_value=self.settings))
        self.enterContext(patch.object(notes, "EDITOR", SimpleNamespace(
            read_text=lambda: '{"features":{"reader_reports":true,"journeys":true}}')))
        self.enterContext(patch.object(base.review.say, "SITE", "live"))
        self.enterContext(patch.object(base.review.say, "limited", return_value=False))
        self.enterContext(patch.object(notes, "locked", side_effect=lambda *a: nullcontext(self.inbox.rows)))
        self.enterContext(patch.object(notes, "persist", side_effect=lambda path,rows,row,prior:rows.append(row)))
        self.enterContext(patch.object(note_form, "Reading", return_value=SimpleNamespace(
            parts={"p-one":"First sentence. A sentence."})))
        self.place = notes.PAPER + "#p-one"
        self.data = dict(do="source", on=self.place, source="10.1234/edition", text="Exact words",
                         sentence="A sentence.", relation="supports", location="Section 2")
        evidence.doi_title.cache_clear()
        self.addCleanup(evidence.doi_title.cache_clear)

    def post(self, **data):
        return request("/say?note", urlencode(data).encode(), content_type="application/x-www-form-urlencoded")

    def test_check_to_filled_report(self):
        place, claim = next(evidence.claims())
        code, page = request("/say?note&" + urlencode(dict(do="check", on=place)))
        self.assertEqual(code, 200)
        self.assertIn(claim["source_url"].encode(), page)
        for verdict in ("partly", "no"):
            data = dict(do="check", on=place, verdict=verdict, text="   ")
            self.assertEqual(self.post(**data)[0], 400)
            data["text"] = "The figure excludes the first year."
            self.assertEqual(self.post(**data)[0], 201)
            row = self.inbox.rows[-1]
            self.assertEqual((row["kind"],row["part"],row["verdict"]), ("error",place,verdict))
            self.assertIn(data["text"], row["text"])
            self.assertEqual(row["sentence"], claim["statement"])
            self.assertEqual(row["quote"], claim["quote"])
        view = base.review.present(self.inbox.store, base.AUTHOR)
        group, = view["waiting"]
        details = base.review.present(self.inbox.store, base.AUTHOR, group["group"])
        self.assertEqual({i["verdict"] for i in details["items"]}, {"partly","no"})
        self.assertTrue(all(i["source_url"] == claim["source_url"] for i in details["items"]))

    def test_quote_location_target_and_contradiction(self):
        for changes in (dict(text=" \n"), dict(location=" "), dict(sentence="Elsewhere."), dict(source="")):
            self.assertEqual(self.post(**(self.data | changes))[0], 400)
        self.assertFalse(self.inbox.rows)
        self.assertEqual(self.post(**(self.data | dict(relation="contradicts")))[0], 201)
        self.assertEqual(self.inbox.rows[0]["kind"], "error")

    def test_lookup_is_optional_cached_and_sends_only_doi(self):
        with patch.object(evidence.http.client, "HTTPSConnection") as https:
            response = https.return_value.getresponse.return_value
            response.status = 200
            response.read.return_value = b'{"message":{"title":["Title <A>"]}}'
            self.assertEqual(self.post(**self.data, lookup="yes")[0], 400)
            self.settings.update(doi_lookup=True)
            self.assertEqual(self.post(**(self.data | dict(source="10.1234/abc?pen=test")), lookup="yes")[0], 400)
            https.assert_not_called()
            for _ in range(2):
                code, page = self.post(**self.data, lookup="yes", credit="pen", pen="Elm")
                self.assertEqual(code, 200)
                self.assertIn(b"Title &lt;A&gt;", page)
                self.assertIn(b'name="source"', page)
                self.assertIn(b"Exact words", page)
                self.assertIn(b'value="Section 2"', page)
            https.assert_called_once_with("api.crossref.org", timeout=4)
            https.return_value.request.assert_called_once_with("GET", "/works/10.1234%2Fedition")
            self.assertFalse(self.inbox.rows)

    def test_accept_both_files_once(self):
        box = self.inbox
        box.store.cfg["journey_targets"][self.place] = dict(file="text.md",bib="refs.bib")
        self.assertEqual(self.post(**self.data)[0], 201)
        box.send("accept")
        box.flush()
        (_,changes), = box.draft.commits
        key = re.search(r"@misc\{(\w+),", changes["refs.bib"])[1]
        self.assertIn(self.data["source"], changes["refs.bib"])
        self.assertIn("A sentence. [@" + key + "]", changes["text.md"])
        self.assertNotIn("Exact words", str(changes))
        self.assertFalse(box.rows)
        result, = box.answers.values()
        self.assertEqual(result["state"], "accepted")
        self.assertNotIn(key, result["outcome"]["note"])


class Writing(unittest.TestCase):
    def setUp(self):
        self.fixture = fx = owners.Invitations()
        self.addCleanup(fx.doCleanups)
        fx.setUp()
        fx.store.collab_port = 8131
        fx.flags["co_writers"] = True
        self.api = fx.fixture.request
        self.store = fx.store
        self.owner = fx.owner
        link, self.key = fx.create("co_writer")
        self.client, self.user = fx.redeem(link)
        self.room, = self.api(self.client, "collab/rooms")["rooms"]
        self.room_id = self.room["id"]
        self.auth = "collab/auth?" + urlencode(dict(id=self.room_id))

    def test_scoped_live_draft(self):
        self.assertEqual(self.room["title"], "Discussion")
        for client, role in [(self.owner, "author"), (self.client, "co_writer")]:
            result = self.api(client, self.auth)
            self.assertEqual((result["room"], result["role"]), (self.room_id, role))
        start = self.store.collab_load(self.room_id)
        saved = self.store.collab_write(self.room_id, "New words", start["version"], "", [self.user["id"]])
        self.assertEqual(self.store.collab_load(self.room_id), saved)
        self.assertEqual(saved["text"], "New words")
        self.assertEqual(self.fixture.fixture.text["First/paper.md"], "Original words.")
        with self.assertRaises(base.server.Api):
            self.store.collab_write(self.room_id, "Old words", start["version"], "", [self.user["id"]])
        data = dict(self.fixture.form(), role="co_writer", section="Methods")
        self.assertEqual(self.owner.send(self.fixture.url, data)[0], 200)
        other, = [r for r in self.api(self.owner, "collab/rooms")["rooms"] if r["title"] == "Methods"]
        self.api(self.client, "collab/auth?" + urlencode(dict(id=other["id"])), status=403)
        self.assertEqual(self.api(self.client, "collab/rooms")["rooms"], [self.room])
        with patch.object(owners.Path, "is_file", return_value=True):
            self.api(self.client, "file?id=First/paper.md", status=403)
            self.api(self.client, "collab/auth?id=First/paper.md", status=403)
            self.assertEqual(self.api(self.owner, "collab/auth?id=First/paper.md")["role"], "author")

    def test_no_decision_publication_invitation_or_save(self):
        for path in ("save", "publish", "promote", "decide", "changedecide", "guest", "inbox/decide"):
            with self.subTest(path=path):
                self.api(self.client, path, dict(id="First/paper.md", root="First", role="author",
                         write=True, force=True, action="accept", text="Overwrite"), 403)
        self.api(self.client, "thread", dict(id="First/paper.md", action="decide", status="accepted"), 403)
        self.assertEqual(self.client.send(self.fixture.url)[0], 403)
        self.assertEqual(self.client.send(self.fixture.url, self.fixture.form())[0], 403)
        self.assertEqual(self.fixture.fixture.text["First/paper.md"], "Original words.")

    def test_revoked_cannot_reconnect(self):
        self.api(self.client, self.auth)
        self.assertEqual(self.owner.post("invitations", project="First", revoke=self.key)[0], 303)
        self.api(self.client, self.auth, status=401)
        self.assertEqual(self.client.post("login", handle=owners.PERSON["handle"],
                                         password=owners.PERSON["password"])[0], 303)
        self.api(self.client, self.auth, status=403)
        self.assertFalse(self.api(self.client, "collab/rooms")["rooms"])
        self.api(self.owner, self.auth)

    def test_wlf_and_off(self):
        self.assertFalse(json.loads((base.ROOT/"editor/config.json").read_text())["features"]["co_writers"])
        for label, section in (("WLF", "Methods"), ("First", "  ")):
            form = dict(self.fixture.form(), project=label, role="co_writer", section=section)
            self.assertEqual(self.owner.send(self.fixture.url, form)[0], 403)
        for changed in (patch.dict(self.store.projects, First="wlf-propaganda"),
                        patch.dict(self.fixture.flags, co_writers=False)):
            with changed:
                for client in (self.owner, self.client):
                    self.api(client, self.auth, status=403)
                    self.assertFalse(self.api(client, "collab/rooms")["rooms"])
                with self.assertRaises(base.server.Api):
                    self.store.collab_load(self.room_id)


class Relay(unittest.TestCase):
    def test_reconnect(self):
        node = os.getenv("NODE") or shutil.which("node")
        if not node:
            self.skipTest("Set NODE for the offline relay fixture")
        subprocess.run([node, base.ROOT/"tests/cj1216.cjs"], cwd=base.ROOT, check=True, timeout=20)


if __name__ == "__main__":
    unittest.main()
