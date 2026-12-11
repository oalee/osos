"""tools/deliverables.py on a temp copy of project pages: migrate is idempotent, render --check catches a hand edit,
check rejects a hand-typed approval and a ready item without steps; ready refuses without evidence."""
import os, shutil, sys, tempfile, unittest, argparse
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import deliverables as D

PAGE = """# P

## Deliverables

| ID | Deliverable | Measure | Status |
|---|---|---|---|
| F1 | One | It works | done in draft |
| F2 | Two | It also works | not started |
"""


class T(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.tmp, "p"))
        self.page = os.path.join(self.tmp, "p", "p.md")
        open(self.page, "w").write(PAGE)
        D.PROJECTS = self.tmp
        os.environ["OSOS_DELIV_EVENTS"] = os.path.join(self.tmp, "events.jsonl")
        open(os.environ["OSOS_DELIV_EVENTS"], "w").close()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_migrate_idempotent_and_check(self):
        D.do_migrate(False)
        after = open(self.page).read()
        self.assertIn("<!-- deliverables:table -->", after)
        self.assertEqual([i["status"] for i in D.load("p")], ["building", "planned"])
        D.do_migrate(False)
        self.assertEqual(open(self.page).read(), after)
        self.assertFalse(any(ch for _, ch in D.render("p", check=True)))
        open(self.page, "w").write(after.replace("It works", "It works!"))
        self.assertTrue(any(ch for _, ch in D.render("p", check=True)))

    def test_truth_guard(self):
        D.do_migrate(False)
        items = D.load("p")
        items[0]["status"] = "approved"; items[0]["approved"] = {"by": "al", "at": "2026-12-11T10:00:00+01:00"}
        D.save("p", items)
        self.assertTrue(any("no deliverable.approve event" in e or "not a person" in e for e in D.check("p")))
        items[1]["status"] = "ready"
        D.save("p", items)
        self.assertTrue(any("p/F2" in e and "step" in e for e in D.check("p")))

    def test_pay_to_start(self):
        """osos/I-032: start is decided by the proposal's funding list, not by an approval message"""
        D.do_migrate(False)
        prop = os.path.join(self.tmp, "p", "p-proposal.md")
        a = argparse.Namespace(target="p/F2", by="agent")
        open(prop, "w").write("---\nfunding:\n  - {funder: null, what: money, state: sought}\n---\n")
        self.assertEqual(D.funding_state("p")[0], "waiting")
        with self.assertRaises(D.Fail):
            D.cmd_start(a)
        self.assertEqual(D.load("p")[1]["status"], "planned")
        open(prop, "w").write("---\nfunding:\n  - {funder: x, what: time, state: committed}\n  - {funder: null, what: money, state: sought}\n---\n")
        self.assertEqual(D.funding_state("p")[0], "funded")
        D.cmd_start(a)
        self.assertEqual(D.load("p")[1]["status"], "building")
        os.remove(prop)
        self.assertEqual(D.funding_state("p")[0], "not_stated")   # nothing stated: work is not stopped

    def test_ready_refuses(self):
        D.do_migrate(False)
        a = argparse.Namespace(target="p/F1", open=None, step=[], minutes=None, evidence=[], by="agent", ticket=[], result=[])
        with self.assertRaises(D.Fail):
            D.cmd_ready(a)
        a = argparse.Namespace(target="p/F1", open="https://x.org", step=["Open it"], minutes=5, evidence=["abc1234"], by="agent", ticket=[], result=[], label=None)
        D.cmd_ready(a)
        self.assertEqual(D.load("p")[0]["status"], "ready")
        self.assertEqual(D.check("p"), [])


if __name__ == "__main__":
    unittest.main()
