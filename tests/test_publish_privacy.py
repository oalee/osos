"""publish.sh privacy scan, argument checks and dry run (BUGHUNT-01 items 3, 4, 5, 14). AI draft, not reviewed by a person.
Works in a temporary Git repository with a copy of publish.sh and an INVENTED word list (OSOS_PRIVACY_WORDS); never commits or pushes.
Run: python3 -m unittest tests.test_publish_privacy"""
import os, shutil, stat, subprocess, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GIT = shutil.which("git")


def run(cwd, *a, env=None, check=False):
    return subprocess.run(list(a), cwd=cwd, capture_output=True, text=True, env=env)


class Publish(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        shutil.copy(os.path.join(ROOT, "publish.sh"), self.d)
        for c in (["init", "-q"], ["config", "user.name", "t"], ["config", "user.email", "t@t"]):
            run(self.d, GIT, *c)
        self.w("a.txt", "one\ntwo\n")
        run(self.d, GIT, "add", "a.txt"); run(self.d, GIT, "commit", "-q", "-m", "base")
        self.wd = tempfile.mkdtemp()
        self.words = os.path.join(self.wd, "words-test.txt")   # outside the repository, like the real git-ignored list
        self.env = {**os.environ, "OSOS_PRIVACY_WORDS": self.words}

    def tearDown(self):
        shutil.rmtree(self.d); shutil.rmtree(self.wd)

    def w(self, name, text):
        with open(self.words if name == "words-test.txt" else os.path.join(self.d, name), "w") as f:
            f.write(text)

    def pub(self, *args, env=None):
        return run(self.d, "bash", os.path.join(self.d, "publish.sh"), *args, env=env or self.env)

    def test_last_word_without_newline_is_scanned_and_never_printed(self):
        self.w("words-test.txt", "zzfirstword\nzzlastword")        # no newline at the end
        self.w("b.txt", "this mentions ZZLASTWORD here\n")
        p = self.pub("m", "--dry-run")
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertIn("PRIVACY HIT: word #2", p.stdout)
        self.assertNotIn("zzlastword", (p.stdout + p.stderr).lower())

    def test_clean_tree_passes_dry_run(self):
        self.w("words-test.txt", "zzfirstword\nzzlastword\n")
        p = self.pub("m", "--dry-run")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("Privacy check: 0 hits.", p.stdout)

    def test_empty_or_missing_list_is_refused(self):
        self.w("words-test.txt", "\n\n" + "pass" + "word\n" + "User" + "name:\n")
        p = self.pub("m", "--dry-run")
        self.assertEqual(p.returncode, 1)
        self.assertIn("no effective entry", p.stderr)
        os.remove(self.words)
        self.assertEqual(self.pub("m", "--dry-run").returncode, 1)

    def test_a_git_grep_error_aborts(self):
        self.w("words-test.txt", "zzfirstword\n")
        shim = tempfile.mkdtemp()
        try:
            g = os.path.join(shim, "git")
            with open(g, "w") as f:
                f.write('#!/bin/sh\nfor a in "$@"; do [ "$a" = grep ] && exit 2; done\nexec %s "$@"\n' % GIT)
            os.chmod(g, os.stat(g).st_mode | stat.S_IXUSR)
            p = self.pub("m", "--dry-run", env={**self.env, "PATH": shim + os.pathsep + os.environ["PATH"]})
            self.assertEqual(p.returncode, 3, p.stdout + p.stderr)
            self.assertIn("scan failed", p.stderr)
            self.assertNotIn("Privacy check: 0 hits.", p.stdout)
        finally:
            shutil.rmtree(shim)

    def test_unknown_argument_is_refused_before_staging(self):
        self.w("words-test.txt", "zzfirstword\n")
        self.w("new.txt", "x\n")
        for args in (("m", "--dry-runn"), ("m", "--dry-run", "extra"), ("m", "go")):
            p = self.pub(*args)
            self.assertEqual(p.returncode, 2, args)
        self.assertEqual(run(self.d, GIT, "diff", "--cached", "--name-only").stdout, "")

    def test_dry_run_keeps_the_callers_partial_staging(self):
        self.w("words-test.txt", "zzfirstword\n")
        self.w("a.txt", "one\nTWO\nthree\n")
        # part of the change is staged, a later edit is not: the dry run must leave exactly this
        self.w("a.txt", "one\nTWO\n"); run(self.d, GIT, "add", "a.txt")
        self.w("a.txt", "one\nTWO\nthree\n"); self.w("untracked.txt", "u\n")
        before = run(self.d, GIT, "diff", "--cached").stdout
        p = self.pub("m", "--dry-run")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(run(self.d, GIT, "diff", "--cached").stdout, before)
        self.assertEqual(run(self.d, GIT, "ls-files", "--others", "--exclude-standard").stdout.split(), ["publish.sh", "untracked.txt"])

    def test_real_publish_refuses_a_custom_staging(self):
        self.w("words-test.txt", "zzfirstword\n")
        p = self.pub("m", env={**self.env, "OSOS_STAGING": "site/_build/other"})
        self.assertEqual(p.returncode, 2)
        self.assertIn("OSOS_STAGING", p.stderr)
        self.assertEqual(run(self.d, GIT, "log", "--oneline").stdout.count("\n"), 1)   # nothing committed


class PromoteMarker(unittest.TestCase):
    def test_promote_refuses_a_staging_from_another_run(self):
        d = tempfile.mkdtemp()
        try:
            os.makedirs(os.path.join(d, "tools")); os.makedirs(os.path.join(d, "site/_build/staging/html/en"))
            shutil.copy(os.path.join(ROOT, "tools/promote_staging.sh"), os.path.join(d, "tools"))
            st = os.path.join(d, "site/_build/staging")
            for n, t in ((".build-ok", "now"), (".build-run", "run-A")):
                with open(os.path.join(st, n), "w") as f:
                    f.write(t + "\n")
            with open(os.path.join(st, "html/en/index.html"), "w") as f:
                f.write("x")
            p = run(d, "sh", os.path.join(d, "tools/promote_staging.sh"), env={**os.environ, "OSOS_EXPECT_RUN": "run-B"})
            self.assertEqual(p.returncode, 1)
            self.assertIn("not built by this run", p.stderr)
            self.assertFalse(os.path.exists(os.path.join(d, "site/_build/releases")))
        finally:
            shutil.rmtree(d)


if __name__ == "__main__":
    unittest.main()
