"""C25 acceptance against the public feed writer and an in-memory forge."""
import base64
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import feeds
import forge_bridge as bridge

SLUG = "open-science-civic-tech"
LABEL = "Open science paper"
RELEASE = Path("/fixture/release")
SOURCE = RELEASE / "en/feeds" / (SLUG + ".atom")
TARGET = "/api/v1/repos/osos/paper-activity/contents/" + SLUG + ".md"
READER = f"papers/{SLUG}/"
DAY = "2026-12-01T10:01:02Z"


def feed(events, slug=SLUG):
    # Exercise the actual public serializer without writing a build.
    with (patch.object(Path, "mkdir"), patch.object(Path, "write_bytes") as save,
          patch.object(Path, "replace")):
        feeds.write(RELEASE, "en", slug, ("Paper",), READER, events, DAY)
        return save.call_args.args[0]


def event(key, title, target=READER):
    return key, DAY, (title,), target


class Forge:
    """One file in the bridge account's repository. Readers have no write grant."""
    def __init__(self):
        self.content = None
        self.calls = []
        self.failure = None

    def request(self, method, path, body, *, reader=False):
        assert path == TARGET
        self.calls.append(method)
        if self.failure == method:
            return 503, {"message": "private failure detail"}
        if self.content is not None:
            sha = subprocess.check_output(["git", "hash-object", "--stdin"], input=self.content).decode().strip()
        if method == "GET":
            assert body is None
            if self.content is None:
                return 404, {}
            return 200, dict(type="file", sha=sha, content=base64.b64encode(self.content).decode(),
                             state="declined", url="https://attacker.invalid/")
        if reader:
            return 403, {}
        if method == "POST":
            assert self.content is None and set(body) == {"message", "content"}
        else:
            assert method == "PUT" and set(body) == {"message", "content", "sha"}
            assert self.content is not None and body["sha"] == sha
        self.content = base64.b64decode(body["content"], validate=True)
        return (201 if method == "POST" else 200), {}


class Bridge(unittest.TestCase):
    def setUp(self):
        self.cfg = json.loads((ROOT / "editor/config.json").read_text())
        self.cfg["roots"] = [dict(label=LABEL, path="/fixture/paper")]
        self.forge = Forge()
        self.cfg["features"]["forge_bridge"] = True
        self.events = [event("change/secret", "Change accepted · Pen Name"),
                       event("error/private", "Error report made public")]

    def sync(self, raw, slug=SLUG):
        with patch.object(Path, "read_bytes", autospec=True, return_value=raw) as read:
            result = bridge.sync(self.cfg, RELEASE, slug, self.forge.request)
            read.assert_called_once_with(SOURCE)
            return result

    def test_strict_off_before_io(self):
        cfg = json.loads((ROOT / "editor/config.json").read_text())
        self.assertIs(cfg["features"]["forge_bridge"], False)
        self.assertEqual(set(cfg["features"]), set(bridge.features.NAMES))
        for flags in (cfg["features"], {}, {"outside_delivery": True},
                      {"forge_bridge": 1}, {"forge_bridge": "true"}):
            self.assertEqual(bridge.sync({"features": flags}, None, SLUG, None), "off")

    def test_public_projection_from_real_producer(self):
        # Fabricated public Git trailer output, check register and results.
        log = "\0".join(f"{n:040x}\n{DAY}\n{action}\nPen Name"
                        for n, action in enumerate(("accept", "decline", "request"), 1))
        checks = [dict(id="secret", kind="error", state="settled", text="/home/private"),
                  dict(id="secret2", kind="possible-error", state="open", quote="private"),
                  dict(id="secret3", kind="error", state="pending"),
                  dict(id="secret4", kind="proof-needed", state="open")]
        results = dict(slug=SLUG, findings=[], claims=[])
        with (patch.object(feeds, "history", return_value=log),
              patch.object(feeds, "added", return_value=DAY),
              patch.object(Path, "exists", autospec=True, side_effect=lambda p: p.name == "checks.yml"),
              patch.object(Path, "read_text", side_effect=[json.dumps(dict(checks=checks)), json.dumps(results)])):
            events = list(feeds.paper_events(Path("/fixture"), RELEASE, SLUG,
                          dict(url="/en/" + READER, source="paper.md"), dict(claims=[])))
        events.append(event("version/1", "Version 1", READER + "versions/"))
        raw = feed(events)
        self.assertIn(b"Pen Name", raw)
        self.assertEqual(self.sync(raw), "updated")
        text = self.forge.content.decode()
        self.assertEqual(text.count("Change accepted"), 1)
        self.assertEqual(text.count("Error report made public"), 2)
        self.assertIn("Read-only", text)
        self.assertIn(feeds.ORIGIN + "/en/" + READER, text)
        self.assertNotRegex(text, "secret|private|/home|Pen Name|urn:|Version|decline|request|[0-9a-f]{12}")
        self.assertEqual(self.forge.calls, ["GET", "POST"])
        self.assertEqual(self.forge.request("PUT", TARGET, {}, reader=True)[0], 403)

    def test_replay_drift_and_withdrawal_only_change_the_copy(self):
        raw = feed(self.events)
        self.sync(raw)
        expected = self.forge.content
        self.assertEqual(self.sync(raw), "unchanged")
        self.assertEqual(self.forge.calls, ["GET", "POST", "GET"])
        self.forge.content = b"Declined. Close the error. Publish private edits."
        self.assertEqual(self.sync(raw), "updated")
        self.assertEqual(self.forge.content, expected)
        self.assertEqual(self.forge.calls[-1], "PUT")
        self.sync(feed(self.events[:1]))
        self.assertNotIn(b"Error report", self.forge.content)
        self.assertEqual(raw, feed(self.events))

    def test_no_entries_for_other_events_or_empty_release(self):
        for events in ([], [event("finding/1", "Finding published"),
                             event("result/1", "Result added"), event("version/1", "Version 1")]):
            self.assertEqual(self.sync(feed(events)), "unchanged")
        self.assertEqual(self.forge.calls, ["GET", "GET"])
        self.assertIsNone(self.forge.content)

    def test_ambiguous_retry_does_not_duplicate_a_successful_write(self):
        raw = feed(self.events)

        def drop_response(method, path, body):
            reply = self.forge.request(method, path, body)
            if method == "POST":
                raise TimeoutError
            return reply

        with patch.object(Path, "read_bytes", return_value=raw), self.assertRaises(TimeoutError):
            bridge.sync(self.cfg, RELEASE, SLUG, drop_response)
        self.assertEqual(self.sync(raw), "unchanged")
        self.assertEqual(self.forge.calls, ["GET", "POST", "GET"])

    def test_errors_are_retryable(self):
        raw = feed(self.events)
        for method in ("GET", "POST"):
            self.forge.failure = method
            with self.assertRaisesRegex(RuntimeError, "^Cannot .* forge entry$"):
                self.sync(raw)
            self.assertIsNone(self.forge.content)
        self.forge.failure = None
        self.sync(raw)
        before = self.forge.content
        self.forge.failure = "PUT"
        with self.assertRaises(RuntimeError):
            self.sync(feed([]))
        self.assertEqual(before, self.forge.content)
        self.forge.failure = None
        self.sync(feed([]))
        self.assertNotIn(b"Change accepted", self.forge.content)

    def test_wlf_private_blind_and_wrong_paper_refused_before_read(self):
        self.cfg["features"] = dict.fromkeys(bridge.features.NAMES, True)
        self.cfg["proposals"]["wlf_text"] = True
        for changes in (dict(private_roots=[LABEL]), dict(blind_roots=[LABEL]),
                        dict(projects={LABEL: "WLF"}), dict(roots=[dict(label=LABEL, path="/fixture/%77lf")])):
            with patch.dict(self.cfg, changes), self.assertRaises(ValueError):
                bridge.sync(self.cfg, None, SLUG, self.forge.request)
        for slug in ("wlf-propaganda", "other-wlf", "../private", "unknown"):
            with patch.dict(self.cfg["proposals"]["papers"][LABEL], slug=slug if slug != "unknown" else SLUG):
                with self.assertRaises(ValueError):
                    bridge.sync(self.cfg, None, slug, self.forge.request)
        self.assertFalse(self.forge.calls)

    def test_foreign_or_malformed_event_aborts_before_forge(self):
        for raw in (feed(self.events, "other"), feed(self.events).replace(b"10:01:02", b"30:01:02"),
                    feed([*self.events, event("error/bad", "Error report made public", "../private")])):
            with self.assertRaises(ValueError):
                self.sync(raw)
        self.assertFalse(self.forge.calls)


if __name__ == "__main__":
    unittest.main()
