import datetime, json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "dev"))
import log as wlog

T0 = datetime.datetime(2026, 12, 11, 12, 0, tzinfo=datetime.timezone.utc)


def at(h): return T0 + datetime.timedelta(hours=h)


class LogTests(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory(); self.f = Path(self.d.name) / "activity.json"
    def tearDown(self): self.d.cleanup()
    def L(self, who, st, t, what="x", h=0, **kw): return wlog.log(who, st, t, what, file=self.f, now=at(h), **kw)
    def rows(self): return json.loads(self.f.read_text())

    def test_done_closes_same_who_ticket(self):
        self.L("a", "running", "t1"); self.L("a", "done", "t1", h=0.1)
        r = self.rows(); self.assertEqual(r[0]["status"], "closed"); self.assertIn("ended", r[0]); self.assertEqual(r[1]["status"], "done")

    def test_other_ticket_or_who_untouched(self):
        self.L("a", "running", "t1"); self.L("b", "running", "t1"); self.L("a", "done", "t2", h=0.1)
        self.assertEqual([r["status"] for r in self.rows()][:2], ["running", "running"])

    def test_no_ticket_closes_all_of_who(self):
        self.L("a", "running", "t1"); self.L("a", "running", "t2"); self.L("b", "running", "-")
        self.L("a", "done", "-", h=0.1)
        self.assertEqual([r["status"] for r in self.rows()], ["closed", "closed", "running", "done"])

    def test_dash_ticket_not_stored(self):
        self.L("a", "running", "-"); self.assertNotIn("ticket", self.rows()[0])

    def test_new_running_replaces_old_running(self):
        self.L("a", "running", "-", "one"); self.L("a", "running", "-", "two", h=0.1)
        self.assertEqual([r["status"] for r in self.rows()], ["closed", "running"])

    def test_stale_sweep(self):
        self.L("a", "running", "t1"); self.L("b", "running", "t2", h=1.5); self.L("c", "running", "t3", h=3)
        r = self.rows()
        self.assertEqual(r[0]["status"], "closed"); self.assertTrue(r[0]["stale"])
        self.assertEqual(r[1]["status"], "running")  # 1.5 h old at the time of c's entry
        self.assertEqual(wlog.sweep(2, file=self.f, now=at(10)), 2)

    def test_sweep_off(self):
        self.L("a", "running", "t1"); self.L("b", "running", "t2", h=50, stale_hours=0)
        self.assertEqual(self.rows()[0]["status"], "running")

    def test_malformed_file_is_not_overwritten(self):
        self.f.write_text("{oops")
        with self.assertRaises(SystemExit): self.L("a", "done", "-")
        self.assertEqual(self.f.read_text(), "{oops")

    def test_cli(self):
        env = dict(os.environ, WORKBENCH_ACTIVITY=str(self.f))
        for args in (["a", "running", "t1", "go"], ["a", "done", "t1", "end", "doc:x.md"]):
            subprocess.run([sys.executable, str(ROOT / "dev/log.py")] + args, env=env, check=True)
        r = self.rows(); self.assertEqual(r[1]["link"], "doc:x.md"); self.assertEqual(r[0]["status"], "closed")
        self.assertEqual(subprocess.run([sys.executable, str(ROOT / "dev/log.py")], env=env).returncode, 2)

    def test_parallel_writers_lose_nothing(self):
        code = ("import sys; sys.path.insert(0, %r); import log; "
                "[log.log(sys.argv[1], 'done', '-', 'n%%d' %% i, file=sys.argv[2]) for i in range(50)]" % str(ROOT / "dev"))
        ps = [subprocess.Popen([sys.executable, "-c", code, w, str(self.f)]) for w in "abcd"]
        for p in ps: self.assertEqual(p.wait(), 0)
        self.assertEqual(len(self.rows()), 200)


if __name__ == "__main__":
    unittest.main()
