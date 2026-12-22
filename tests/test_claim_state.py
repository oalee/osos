"""Offline regression for evidence decisions in private proposals."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "editor"))
import proposals
from test_fp05c8 import Fixture, OWNER, SENDER, FID
import test_fp0304 as fp
import claims_promote
import paper_journal


class ClaimState(unittest.TestCase):
    def setUp(self):
        self.claim = dict(statement="The rate fell in the pilot only.", evidence="source",
                          source="Pilot report", source_url="https://example.org/pilot",
                          supports=["language", "qualification"])
        submission = dict(head="a" * 40, claims=[self.claim["statement"]], suggestions=self.claim["supports"])
        self.change = dict(id="c1", kind="change", suggestions=self.claim["supports"],
                           claims=[self.claim], submissions=[submission])
        self.threads = dict(c1=self.change,
                            language=dict(old_plain="Rates falls.", new_plain="Rates fall.",
                                          status="accepted"),
                            qualification=dict(new_plain="Only in the pilot.", status="rejected"))
        proposals.refresh(self.threads, "c1")

    def test_accept_language_decline_qualification(self):
        self.assertEqual(self.change["status"], "decided")
        self.assertEqual(self.claim["accepted_supports"], ["language"])
        self.assertEqual((proposals.claim_state(self.claim, self.threads),
                          self.claim["state"], proposals.records(self.change)), ("open", "open", []))

    def test_legacy_and_partial_states_cannot_prepare_records(self):
        for status in ("accepted", "rejected", "withdrawn", "open", "partial"):
            self.threads["qualification"]["status"] = status
            proposals.refresh(self.threads, "c1")
            self.assertEqual(self.claim["state"], "open")
            self.claim["state"] = "accepted"
            self.assertEqual(proposals.records(self.change), [])

    def test_journal_decisions_have_no_evidence_verdict(self):
        journal = paper_journal.Workspace.__new__(paper_journal.Workspace)
        for status in ("accepted", "rejected"):
            edits = proposals.anchored_units("Old.", "New.", "paper.md")
            thread = dict(items=edits, status="open", credits={}, uid="writer")
            choices = {k: dict(status=status, before="Old.", after="New.") for k in edits}
            journal._decide({}, thread, "Old.", "author", "edit", dict(reason="Wording", choices=choices))
            self.assertEqual(thread["claim_review"], "pending")


class Assessment(Fixture):
    def setUp(self):
        super().setUp()
        self.flags["review_session"] = True
        self.store.cfg["proposals"] = {"claim_assessments": True}
        self.text = fp.FIRST
        view = self.store.copy_status(SENDER, "Mine")
        claim = dict(statement="The birds are blue.", evidence="source",
                     source="Field guide", source_url="https://example.org/guide",
                     paragraphs=view["outstanding"], state="supported", assessment={"by": "person"})
        self.cid = self.store.send_change(SENDER, dict(
            copy="Mine", summary="Colour correction", claims=[claim], fingerprint=view["fingerprint"]))["id"]
        self.path = "/api/inbox?id=" + FID + "&review=" + self.cid

    @property
    def change(self):
        return self.store.threads.rows[self.cid]

    def view(self):
        return json.loads(self.call(OWNER, self.path))

    def packet(self):
        return dict(id=FID, proposal=self.cid, review_revision=self.view()["revision"],
                    claim=0, verdict="supported", reason="Field notes cover only this site.")

    def decide(self, second="accepted"):
        for sid, state in zip(self.change["suggestions"], ("accepted", second)):
            self.post("changedecide", OWNER, dict(id=FID, tids=[sid], status=state,
                      reason="Keep this wording.", verdict="supported"))
        self.assertNotIn("assessment", self.change["claims"][0])
        self.assertEqual(proposals.records(self.change), [])

    def test_mixed_returns_to_reviewer_and_never_promotes_a_subset(self):
        self.decide("rejected")
        self.change["claims"][0]["state"] = "accepted"  # Old YAML
        row, = self.view()["claims"]
        self.assertEqual(row["state"], "open")
        self.assertEqual([e["status"] for e in row["edits"]], ["accepted", "declined"])
        self.assertEqual(json.loads(self.call(OWNER, "/api/inbox"))["review_order"][0]["tid"], self.cid)
        self.post("claim-assess", OWNER, self.packet())
        self.assertTrue(self.view()["done"])
        self.assertEqual(proposals.records(self.change), [])

    def test_assessment_is_private_and_bound_to_revision_and_source(self):
        self.decide()
        paper = self.paper
        packet = self.packet()
        self.post("claim-assess", OWNER, packet)
        self.post("claim-assess", OWNER, packet, 409)
        self.assertEqual(self.paper, paper)
        claim, = self.change["claims"]
        self.assertEqual(claim["assessment"]["reviewer"], OWNER["id"])
        self.assertEqual(claim["state"], "supported")
        record, = proposals.records(self.change)
        self.assertEqual(record["claim"]["refs"], self.change["suggestions"])
        visible = self.store.thread_list(FID)
        for data in (visible, record, self.store.request_status(self.store.threads.rows, self.change)):
            self.assertNotIn(packet["reason"], str(data))
            self.assertNotIn("assessment", str(data))
        for key in ("source", "source_url", "statement", "evidence", "unmapped", "supports"):
            stale = deepcopy(self.change)
            stale["claims"][0][key] = "changed"
            self.assertFalse(proposals.records(stale))
        for key in ("reviewer", "reason", "at", "revision", "by"):
            stale = deepcopy(self.change)
            stale["claims"][0]["assessment"].pop(key)
            self.assertFalse(proposals.records(stale))
        self.change["submissions"][-1]["head"] = "new-head"
        self.assertEqual(self.view()["claims"][0]["state"], "open")
        self.assertFalse(proposals.records(self.change))

    def test_promotion_rechecks_assessment_and_actual_landed_text(self):
        self.decide()

        def read(path):
            thread = self.store.threads.rows[path.stem]
            return yaml.safe_dump(fp.review.thread_record(thread, claims_promote.PAPER, "text.md"))

        def preview():
            with patch.object(Path, "read_text", read):
                return claims_promote.accepted(Path(self.cid + ".yml"), "text.md", 1)

        self.change["claims"][0]["state"] = "accepted"
        with self.assertRaises(claims_promote.core.RecordError):
            preview()
        self.post("claim-assess", OWNER, self.packet())
        self.assertEqual(preview()[2]["source"], "Field guide")
        self.store.threads.rows[self.change["suggestions"][1]]["landed"] = "Different wording."
        with self.assertRaises(claims_promote.core.RecordError):
            preview()

    def test_scope_and_explicit_choice(self):
        self.post("claim-assess", OWNER, self.packet(), 409)
        self.decide()
        packet = self.packet()
        for user, code in ((SENDER, 403), (dict(OWNER, ai=True), 403), (dict(OWNER, revoked=True), 404),
                           (dict(OWNER, id=SENDER["id"]), 409), (dict(OWNER, test=True), 404)):
            self.post("claim-assess", user, packet, code)
        for fields, code in ((dict(verdict="accepted"), 400), (dict(reason=""), 400),
                             (dict(reviewer="other"), 400), (dict(reason="privateword"), 422),
                             (dict(claim=True), 400), (dict(review_revision="old"), 409)):
            self.post("claim-assess", OWNER, packet | fields, code)
        with patch.dict(self.store.review_papers["One"], wlf_text=True):
            self.post("claim-assess", OWNER, packet, 404)
        self.store.cfg.pop("proposals")
        self.assertFalse(self.view()["claims"][0]["can_assess"])
        self.post("claim-assess", OWNER, packet, 404)
        self.assertNotIn("assessment", self.change["claims"][0])

    def test_a_missing_source_needs_a_separate_check(self):
        claim, = self.change["claims"]
        claim.update(evidence="needs", source="", source_url="", settle="Observe another site.")
        self.decide()
        packet = self.packet()
        self.post("claim-assess", OWNER, packet, 400)
        self.post("claim-assess", OWNER, dict(packet, verdict="needs"))
        check, = proposals.records(self.change)
        self.assertEqual(check["check"]["state"], "open")
        self.assertEqual(check["check"]["settle"], claim["settle"])

    def test_resubmission_does_not_reuse_an_assessment(self):
        self.decide()
        self.post("claim-assess", OWNER, self.packet())
        self.change["submissions"].append(deepcopy(self.change["submissions"][0]))
        self.change["claims"].append(deepcopy(self.change["claims"][0]))
        self.assertFalse(proposals.records(self.change))
        row, = self.view()["claims"]
        self.assertEqual(row["state"], "open")

    def test_negative_verdict_does_not_change_wording(self):
        self.decide()
        self.post("claim-assess", OWNER, dict(self.packet(), verdict="unsupported"))
        self.assertEqual(self.change["claims"][0]["state"], "unsupported")
        self.assertFalse(proposals.records(self.change))
        self.assertEqual(self.paper, fp.FIRST)


if __name__ == "__main__":
    unittest.main()
