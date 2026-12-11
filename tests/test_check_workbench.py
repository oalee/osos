import json, shutil, subprocess, sys, tempfile, unittest, io, contextlib
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import check_workbench as cw

DEMO = ROOT / "dashboard/demo"


def run(*args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out): code = cw.main(list(args))
    return code, out.getvalue()


class CheckTests(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp()); self.dd = self.d / "data"; shutil.copytree(DEMO, self.dd)
    def tearDown(self): shutil.rmtree(self.d)
    def edit(self, name, old, new):
        p = self.dd / name; s = p.read_text(); self.assertIn(old, s); p.write_text(s.replace(old, new, 1))

    def test_demo_clean(self):
        code, out = run("--data-dir", str(DEMO)); self.assertEqual(code, 0, out)

    def test_demo_config_clean(self):
        code, out = run("--config", str(DEMO / "config.json")); self.assertEqual(code, 0, out)

    def test_bad_enum_names_line(self):
        self.edit("questions.yml", "status: open", "status: maybe")
        code, out = run("--data-dir", str(self.dd))
        self.assertEqual(code, 1); self.assertRegex(out, r"questions\.yml:\d+: 0/status: 'maybe' not one of")

    def test_line_number_is_right(self):
        self.edit("questions.yml", "status: open", "status: maybe")
        line = next(i for i, l in enumerate((self.dd / "questions.yml").read_text().splitlines(), 1) if "maybe" in l)
        self.assertIn(f"questions.yml:{line}:", run("--data-dir", str(self.dd))[1])

    def test_yaml_syntax_error(self):
        self.edit("options.yml", "id: O-001", "id: [O-001")
        code, out = run("--data-dir", str(self.dd)); self.assertEqual(code, 1); self.assertIn("cannot parse", out)

    def test_json_error_and_missing_field(self):
        (self.dd / "activity.json").write_text(json.dumps([{"time": "2026-12-10T09:00:00", "who": "a", "status": "done"}]))
        code, out = run("--data-dir", str(self.dd)); self.assertEqual(code, 1); self.assertIn("missing required 'what'", out)
        (self.dd / "activity.json").write_text("[{")
        self.assertIn("cannot parse", run("--data-dir", str(self.dd))[1])

    def test_csv_bad_status_and_duplicate(self):
        self.edit("plan.csv", "t2,1 Build,Set up the data model,In progress", "t2,1 Build,Set up the data model,Doing")
        self.edit("plan.csv", "t3,1 Build", "t1,1 Build")
        code, out = run("--data-dir", str(self.dd)); self.assertEqual(code, 1)
        self.assertIn("plan.csv:3:", out); self.assertIn("duplicate ticket id 't1'", out)

    def test_unknown_reference(self):
        self.edit("architecture.yml", "uses: [t_static]}\n  - {id: p_docs", "uses: [t_nope]}\n  - {id: p_docs")
        code, out = run("--data-dir", str(self.dd)); self.assertEqual(code, 1); self.assertIn("unknown node 't_nope'", out)

    def test_current_option_must_exist(self):
        self.edit("options.yml", "current: {option: simple", "current: {option: ghost")
        self.assertEqual(run("--data-dir", str(self.dd))[0], 1)

    def test_answered_without_answer(self):
        self.edit("questions.yml", "status: open", "status: answered")
        self.assertIn("no answer", run("--data-dir", str(self.dd))[1])

    def test_missing_file(self):
        (self.dd / "results.yml").unlink()
        code, out = run("--data-dir", str(self.dd)); self.assertEqual(code, 1); self.assertIn("file not found", out)

    def test_cli_exit_code(self):
        r = subprocess.run([sys.executable, str(ROOT / "tools/check_workbench.py"), "--data-dir", str(DEMO)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)


if __name__ == "__main__":
    unittest.main()
