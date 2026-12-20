"""Credit from scratch Git trailers, including the editor's actual accept workflow."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import pw_collab_journey as journey
import people
import people_pages


class Credit(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(patch.dict("os.environ"))
        self.f = journey.Fixture(Path(tmp.name), slug="open-science-civic-tech")
        self.folder = self.f.repo / "site/people"
        self.folder.mkdir()
        for slug in ("mira-halloway", "linden-dunmore"):
            # Exercise real credit using ordinary profiles in the isolated repo.
            path = journey.ROOT / "site/people" / (slug + ".yml")
            (self.folder / path.name).write_text(path.read_text().replace(" (test account)", ""))

    def profiles(self):
        dist = self.f.repo / "dist"
        with patch.object(people, "ROOT", str(self.f.repo)), patch.object(
                people.fin, "repo_of", return_value=str(self.f.repo)):
            people.main([str(dist)])
        raw = (dist / "api/people.json").read_text()
        for private in ("nobody", "hidden@", "private-note", str(self.f.repo)):
            self.assertNotIn(private, raw)
        self.people = json.loads(raw)["people"]
        return {p["display_name"]: p["contributions"] for p in self.people}

    def commit(self, trailers, path=None):
        path = path or self.f.path
        path.write_text(path.read_text() + "Change.\n")
        self.f.git("add", str(path))
        self.f.git("commit", "-qm", "private-note\n\n" + trailers)

    def test_editor_accept(self):
        store = self.f.store
        import auth
        import privacy_scan
        self.enterContext(patch.object(privacy_scan, "LISTS", [self.f.work / "words"]))
        self.enterContext(patch.object(auth, "USERS", self.f.work / "users.json"))
        def sign(name, role):
            _, link = auth.create(name, role, [journey.LABEL], start=self.f.fid)
            return auth.redeem(link)[0]
        owner = sign("Ola Owner", "author")
        reviewer = sign("Mira Halloway", "reviewer")
        copy = store.copy_start(reviewer)
        doc = store.read(copy["start"], user=reviewer)
        edited = doc["text"].replace("Water flows", "{++Firstly, ++}Water flows")
        store.save(copy["start"], edited, doc["version"], None, reviewer)
        status = store.copy_status(reviewer, copy["copy"])
        sent = store.send_change(reviewer, dict(copy=copy["copy"], fingerprint=status["fingerprint"],
                                                summary="Clarify order", wording_only=True, ai=False))
        self.assertEqual(self.profiles()["Mira Halloway"]["accepted"], 0)
        tids = [t["id"] for t in store.thread_list(self.f.fid) if t.get("change") == sent["id"]]
        store.change_decide(self.f.fid, owner, dict(status="accepted", tids=tids))
        self.assertEqual(self.profiles()["Mira Halloway"]["accepted"], 1)

    def test_credit(self):
        pen = "Mira Halloway"
        self.commit("Change: accept\nSuggested-by: Mira Halloway\nSuggested-by: Mira Halloway\nSuggested-by: nobody")
        self.commit("Change: edit\nCommented-by: Mira Halloway\nReported-by: Mira Halloway")
        self.commit("Change: fix\nReported-by: Linden Dunmore")
        for kind in ("comment", "suggest", "request", "decline", "restore"):
            self.commit("Change: " + kind + "\nSuggested-by: Mira Halloway\nCommented-by: Mira Halloway")
        self.commit("Change: accept\nSuggested-by: Mira Halloway <hidden@example.invalid>")
        self.commit("Change: accept\nSuggested-by: Mira Halloway\n\nThis was quoted prose.")
        other = self.f.repo / "other.md"
        other.touch()
        self.commit("Change: accept\nSuggested-by: Mira Halloway", other)
        profiles = self.profiles()
        self.assertEqual(profiles[pen]["accepted"], 1)
        self.assertEqual(profiles[pen]["comments"], 1)
        self.assertEqual(profiles["Linden Dunmore"]["accepted"], 0)
        self.assertEqual(profiles["Linden Dunmore"]["comments"], 1)
        person = next(p for p in self.people if p["display_name"] == pen)
        for lang, count in (("en", "1"), ("fa", "۱")):
            html = people_pages.member_profile(lang, {"members_h": "People"}, person)
            for kind in ("accepted", "comments"):
                self.assertIn(f'href="/{lang}/people/mira-halloway/browse/tab/{kind}/"', html)
                tab = html.split(f'data-tab="{kind}"', 1)[1].split('</a>', 1)[0]
                self.assertIn(f"<span>{count}</span>", tab)
            self.assertNotIn("private-note", html)
        self.commit("Change: accept\nSuggested-by: Mira Halloway\nAccount-credit: retired")
        self.assertEqual(self.profiles()[pen]["accepted"], 1)
        path = self.folder / "mira-halloway.yml"
        original = path.read_text()
        path.write_text(original + "\nplatform_account: true\n")
        self.assertEqual(self.profiles()[pen]["accepted"], 0)
        path.write_text(original.replace("commits: true", "commits: false"))
        self.assertEqual(self.profiles()[pen]["accepted"], 0)


if __name__ == "__main__":
    unittest.main()
