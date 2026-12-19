"""Section acceptance against the real proposal renderer and save path, in memory."""
import hashlib
from io import BytesIO
import json
import os
import unittest
from unittest.mock import patch

import test_fp0304 as fixture

server, FID = fixture.server, fixture.FID
BASE = "## Methods\n\nA bird.\n\n## Results\n\nAnother bird."
EDIT = BASE.replace("A bird.", "A blue bird.").replace("Another bird.", "Another green bird.")


class Part(unittest.TestCase):
    def setUp(self):
        f = self.fixture = fixture.Loop()
        self.addCleanup(f.doCleanups)
        f.setUp()
        self.enterContext(patch.object(fixture, "BASE", BASE))
        f.paper = BASE
        f.send(EDIT)
        self.store = f.store
        self.user = server.auth.PersonSession(id="oak", name="Oak", account="oak", role="reviewer",
                                              roles={"One": "reviewer"}, roots=["One"])
        self.grants = {FID: ["Methods"]}
        f.flags["part_maintainers"] = True
        f.store.cfg["part_grants"] = {"oak": self.grants}
        self.tids = [k for k,t in f.store.threads.rows.items() if t["kind"] == "suggestion"]
        self.assertEqual(len(self.tids), 2)
        self.enterContext(patch.object(server.accounts, "DB", "/fixture/accounts.db"))

    def shown(self):
        return [t["id"] for t in self.store.thread_list(FID, self.fixture.paper, self.user)
                if t.get("can_accept_part")]

    def decide(self, tids, **changes):
        request = dict(status="accepted", tids=tids, section="Methods",
                       version=hashlib.sha1(self.fixture.paper.encode()).hexdigest(),
                       shown={k:self.store.threads.rows[k]["new_plain"] for k in tids})
        request.update(changes)
        return self.store.change_decide(FID, self.user, request)

    def test_only_named_sections(self):
        inside, outside = self.tids
        self.assertEqual(self.shown(), [inside])
        old = self.fixture.paper
        for ids in ([outside], self.tids):
            with self.assertRaises(server.Api) as error:
                self.decide(ids)
            self.assertEqual(error.exception.code, 403)
            self.assertEqual(old, self.fixture.paper)
        result = self.decide([inside])
        self.assertNotIn("undo", result)
        self.assertEqual(server.marks.clean(result["text"]), BASE.replace("A bird.", "A blue bird."))
        self.assertEqual(self.store.threads.rows[inside]["closed_by"], "Oak")
        self.assertEqual(self.user["role"], "reviewer")
        self.grants[FID].append("Results")
        self.assertEqual(self.shown(), [outside])
        self.assertEqual(self.decide([outside])["text"], EDIT)

    def test_revocation_ai_self_and_wrong_paper(self):
        for fields in (dict(flags={"ai": True}), dict(ai=True), dict(role="agent"),
                       dict(revoked=True), dict(blocked_papers=["One"]), dict(roles={})):
            with self.subTest(fields=fields), patch.dict(self.user, fields):
                self.assertFalse(self.shown())
                with self.assertRaises(server.Api):
                    self.decide(self.tids[:1])
        for obj, change in ((self.store.review_papers["One"], dict(slug="wlf-propaganda")),
                            (self.store.cfg["features"], dict(part_maintainers=False)),
                            (os.environ, dict(OSOS_MADE_BY="ai")),
                            (self.store.threads.rows[self.tids[0]], dict(uid="oak"))):
            with patch.dict(obj, change):
                self.assertFalse(self.shown())
                with self.assertRaises(server.Api):
                    self.decide(self.tids[:1])
        self.user = dict(self.user)
        self.assertFalse(self.shown())
        self.user = server.auth.PersonSession(self.user)
        self.grants["One/other.md"] = self.grants.pop(FID)
        self.assertFalse(self.shown())
        with self.assertRaises(server.Api):
            self.decide(self.tids[:1])

    def test_drift_and_boundaries(self):
        for kw in (dict(status="rejected",reason="No"), dict(version="stale"), dict(shown={})):
            with self.assertRaises(server.Api):
                self.decide(self.tids[:1], **kw)
        original = self.fixture.paper
        for header in ("## Elsewhere", "## Methods\n\n### Child", "~~~\n## Methods",
                       "## Methods\n\n## Methods", "## Methods\n\nOther\n====="):
            self.fixture.paper = original.replace("## Methods", header)
            self.assertFalse(self.shown())
        self.fixture.paper = original.replace("A blue bird.", "## Results")
        row = self.store.threads.rows[self.tids[0]]
        row["mark"] = row["mark"].replace("A blue bird.", "## Results")
        self.assertFalse(self.shown())

    def test_api_cannot_promote_reviewer_or_bypass_save(self):
        def post(path, **request):
            body = json.dumps(dict(id=FID, role="author", accepted_part=True, **request)).encode()
            headers = (f"POST /api/{path} HTTP/1.0\r\nHost: test.invalid\r\nOrigin: https://test.invalid\r\n"
                       f"X-OSOS-Editor: 1\r\nContent-Type: application/json\r\nContent-Length: {len(body)}\r\n\r\n")
            handler = self.fixture.handler.__new__(self.fixture.handler)
            handler.rfile, handler.wfile = BytesIO(headers.encode() + body), BytesIO()
            handler.client_address = ("fixture", 0)
            handler.user = lambda: self.user
            handler.handle_one_request()
            return int(handler.wfile.getvalue().split()[1])

        version = hashlib.sha1(self.fixture.paper.encode()).hexdigest()
        self.assertEqual(post("save", text=EDIT, base_version=version, force=True), 403)
        for tid, expected in zip(reversed(self.tids), (403, 200)):
            shown = {tid: self.store.threads.rows[tid]["new_plain"]}
            self.assertEqual(post("changedecide", status="accepted", tids=[tid],
                                  version=version, shown=shown), expected)

    def test_default_off(self):
        self.assertIs(json.loads((fixture.ROOT/"editor/config.json").read_text())["features"]["part_maintainers"], False)


if __name__ == "__main__":
    unittest.main()
