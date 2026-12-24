"""Offline editor walk. Run python3 -B tests/test_editor_ux.py with cached editor dependencies."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import unittest

import test_cj1216 as rooms

ROOT = Path(__file__).resolve().parents[1]
NODE = os.environ.get("NODE") or shutil.which("node")


class EditorUX(unittest.TestCase):
    def test_scoped_section_and_owner(self):
        # Real temporary SQLite, accounts, grants, HTTP handler and draft store.
        # Only pass display values to the simulated clients.
        f = rooms.Writing()
        self.addCleanup(f.doCleanups)
        f.setUp()
        clients = []
        for browser in (f.client, f.owner):
            room, = f.api(browser, "collab/rooms")["rooms"]
            info = f.api(browser, f.auth)
            self.assertEqual(info["role"], room["role"])
            clients.append(dict(name=info["name"], role=info["role"], title=room["title"], paper=room["paper"]))
        self.assertEqual([x["role"] for x in clients], ["co_writer", "author"])
        before = f.store.collab_load(f.room_id)
        saved = f.store.collab_write(f.room_id, "New section", before["version"], before["text"], [f.user["id"]])
        self.assertEqual(f.store.collab_load(f.room_id), saved)
        self.assertEqual(f.fixture.fixture.text["First/paper.md"], "Original words.")
        for path in ("save", "decide", "changedecide"):
            f.api(f.client, path, dict(id="First/paper.md", text="Direct edit"), 403)
        if NODE:
            subprocess.run([NODE, "tests/editor_ux.cjs"], cwd=ROOT, check=True, timeout=15,
                           text=True, input=json.dumps(clients))

    @unittest.skipUnless(NODE, "Node required")
    def test_relay_pending_writes_and_reconnect(self):
        subprocess.run([NODE, "tests/cj1216.cjs"], cwd=ROOT, check=True, timeout=20)

    @unittest.skipUnless(NODE, "Node required")
    def test_rich_suggestions(self):
        # Exercise the actual ProseMirror transactions, CriticMarkup, undo and
        # shared edits without writing a temporary bundle or opening sockets.
        modules = os.environ.get("NODE_PATH") or str(ROOT / "editor/node_modules")
        subprocess.run([NODE, "-e", """
const {buildSync} = require('esbuild');
const result = buildSync({entryPoints:['tests/suggest.mjs'], bundle:true, write:false,
  nodePaths:process.env.NODE_PATH.split(require('node:path').delimiter),
  platform:'node', loader:{'.css':'empty'}});
new Function("require", result.outputFiles[0].text)(require);
"""], cwd=ROOT, env=dict(os.environ, NODE_PATH=modules), check=True, timeout=20)

    def test_save_authors(self):
        from server import Store
        store = object.__new__(Store)
        store.blind = set()
        for name in ("OSOS editor", "OSOS"):
            self.assertEqual(store.hide_commit("Copy", dict(author=name, subject="Import"))["author"],
                             "the platform")
        self.assertEqual(store.hide_author("Copy", "Dana Reed"), "Dana Reed")

    def test_shell(self):
        from editor_brand import brand, shell as brand_shell
        shell = brand_shell((ROOT / "editor/static/index.html").read_text())
        self.assertIn('id="status-text" role="status"', shell)
        self.assertIn('<button id="people" aria-haspopup="dialog"', shell)
        self.assertIn('aria-pressed="true" data-view="rich"', shell)
        self.assertIn(f'<title>{brand.EN} Writing</title>', shell)
        self.assertIn(f'title="{brand.EN} home">{brand.EN}</a>', shell)
        # Compare with the 22 December release, including the signed-in pilots.
        features = json.loads((ROOT / "editor/config.json").read_text())["features"]
        self.assertEqual({key for key, enabled in features.items() if enabled}, {
            "open_copies", "proposal_pages", "proposal_rounds", "inbox", "inbox_invited",
            "mentions", "issue_lists", "assignments", "proposal_links", "review_requests",
            "review_session", "following", "error_pilot", "proposal_checks", "latex_write",
        })


if __name__ == "__main__":
    unittest.main()
