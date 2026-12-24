"""Account routing of the site Caddyfile, plus a start test of editor/server.py run as the live systemd unit runs it
(python3 editor/server.py with OSOS_EDITOR_DB set). Offline: scratch files, one loopback port, no Docker."""
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
CADDY = (ROOT / "deploy/site.Caddyfile").read_text()


class Routes(unittest.TestCase):
    def test_account_paths_reach_the_editor_without_prefix_strip(self):
        m = re.search(r"@accounts path ([^\n]+)\n\s*handle @accounts \{(.*?)\n\t\}", CADDY, re.S)
        self.assertTrue(m, "no @accounts route")
        self.assertEqual(set(m[1].split()), {"/account", "/account/*", "/api/me"})
        self.assertIn("reverse_proxy 127.0.0.1:8130", m[2])
        self.assertIn("header_up -X-Forwarded-Prefix", m[2])
        self.assertNotIn("header_up X-Forwarded-Prefix", m[2])
        self.assertNotIn("strip", m[2])

    def test_does_not_shadow_static_api_files(self):
        for token in re.search(r"@accounts path ([^\n]+)", CADDY)[1].split():
            self.assertNotIn(token, ("/api/*", "/api"))
            self.assertFalse(token.endswith(".json"))
        self.assertFalse((ROOT / "site/_build/html/api/me").exists())

    def test_inbox_goes_to_the_editor_inbox_and_edit_keeps_its_prefix(self):
        self.assertIn("redir /inbox /edit/inbox/", CADDY)
        self.assertIn("redir /inbox/ /edit/inbox/", CADDY)
        self.assertRegex(CADDY, r"handle_path /edit/\*[^}]*\{[^}]*\}?[\s\S]*?reverse_proxy 127\.0\.0\.1:8130 \{\s*header_up X-Forwarded-Prefix /edit")
    def test_closed_message_box_probe_gets_a_closed_answer_not_a_404(self):
        # shell/say.js probes GET /say on every page with a box. On the live site that logged a 404.
        m = re.search(r"@sayClosed expression `([^`]+)`\n\s*handle @sayClosed \{(.*?)\n\t\}", CADDY, re.S)
        self.assertTrue(m, "closed /say answer missing")
        self.assertIn('"{$SAY_PREVIEW:0}" != "1"', m[1])
        self.assertIn("method('GET', 'HEAD')", m[1])
        self.assertIn('respond `{"ok": false, "open": false}` 200', m[2])
        self.assertIn("no-store", m[2])
        # shell/say.js must treat this body as closed.
        self.assertIn("j.ok !== true", (ROOT / "shell/say.js").read_text())


class LiveUnitStart(unittest.TestCase):
    def test_server_starts_as_the_unit_does_and_serves_account_pages(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            sock = socket.socket(); sock.bind(("127.0.0.1", 0)); port = sock.getsockname()[1]; sock.close()
            cfg = json.loads((ROOT / "editor/config.json").read_text())
            self.assertEqual(cfg["signup"], "open")
            # Private roots require real Git histories on startup. Leave them and
            # practice seeding out of this account-only fixture.
            cfg.update(port=port, review_dir=str(tmp / "review"), collab_start=False, sandbox=None)
            cfg["roots"] = [dict(label=r["label"], path=str(tmp / f"root-{i}"))
                            for i, r in enumerate(cfg["roots"]) if r["label"] not in cfg["private_roots"]]
            cfg["proposals"]["dir"] = str(tmp / "copies")
            (tmp / "config.json").write_text(json.dumps(cfg))
            (tmp / "empty.json").write_text(json.dumps({"users": {}, "sessions": {}}))
            subprocess.run([sys.executable, "-B", "-c", "import sys; sys.path.insert(0, sys.argv[1]); import accounts; accounts.migrate(sys.argv[2], sys.argv[3], platform_accounts=True)",
                            str(ROOT / "editor"), str(tmp / "empty.json"), str(tmp / "people.db")], check=True)
            env = {k: v for k, v in os.environ.items() if not k.startswith("OSOS_")}
            env.update(OSOS_EDITOR_DB=str(tmp / "people.db"), HOME=str(tmp))
            p = subprocess.Popen([sys.executable, "-B", str(ROOT / "editor/server.py"), "--config", str(tmp / "config.json")],
                                 cwd=ROOT / "editor", env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            try:
                base = f"http://127.0.0.1:{port}"
                for _ in range(60):
                    try:
                        urllib.request.urlopen(base + "/account/login/", timeout=2).read(); break
                    except (urllib.error.URLError, ConnectionError):
                        if p.poll() is not None:
                            self.fail(p.stderr.read().decode()[-500:])
                        time.sleep(0.5)
                r = urllib.request.urlopen(base + "/account/login/", timeout=5)
                self.assertEqual(r.status, 200)
                self.assertIn(b"/account/style.css", r.read())
                self.assertEqual(json.load(urllib.request.urlopen(base + "/api/me", timeout=5)), {"signed_in": False, "signup": "open"})
                self.assertEqual(urllib.request.urlopen(base + "/account/style.css", timeout=5).status, 200)
            finally:
                p.terminate()
                try: p.wait(10)
                except subprocess.TimeoutExpired: p.kill()
                p.stderr.close()


if __name__ == "__main__":
    unittest.main()
