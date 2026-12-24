"""The editor service must know the released public tree without a unit-file variable."""
import json
import unittest
from pathlib import Path

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "editor"))
import server

ROOT = Path(__file__).resolve().parents[1]


class NotePublicPin(unittest.TestCase):
    def test_config_fills_missing_environment(self):
        env = {}
        self.assertEqual(server.pin_public_tree({"note_public": "/srv/live"}, env), "/srv/live")
        self.assertEqual(env, {"OSOS_NOTE_PUBLIC": "/srv/live"})

    def test_explicit_environment_wins_and_absent_key_is_harmless(self):
        env = {"OSOS_NOTE_PUBLIC": "/pinned"}
        self.assertEqual(server.pin_public_tree({"note_public": "/srv/live"}, env), "/pinned")
        env = {}
        self.assertIsNone(server.pin_public_tree({}, env))
        self.assertEqual(env, {})

    def test_live_config_pins_the_tree_that_serves_the_release_api(self):
        # /api/error-fixes answered 503 because nothing set OSOS_NOTE_PUBLIC.
        cfg = json.loads((ROOT / "editor/config.json").read_text())
        if cfg.get("features", {}).get("error_pilot"):
            self.assertEqual(Path(cfg["note_public"]) / "api", Path(cfg["follow_release_api"]))


if __name__ == "__main__":
    unittest.main()
