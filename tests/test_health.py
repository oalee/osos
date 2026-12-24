"""Offline monitoring drill. AI draft, not reviewed by a person."""
from contextlib import redirect_stdout, redirect_stderr
from datetime import datetime, timedelta, timezone
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import health


NOW = datetime(2026, 12, 18, tzinfo=timezone.utc)
BODIES = {
    "/en/": b'<html lang="en" dir="ltr">landing-next.css',
    "/fa/": b'<html lang="fa" dir="rtl">landing-next.css',
    "/en/papers/": b'<h1>Papers</h1>/en/papers/open-science-civic-tech/',
    "/en/papers/open-science-civic-tech/": b'data-paper="open-science-civic-tech" id="reading"',
    "/papers/open-science-civic-tech/latest.pdf": b"%PDF-1.6",
    "/api/papers/open-science-civic-tech/activity.json":
        b'{"schema_version":1,"slug":"open-science-civic-tech","counts":{"versions":{"total":3}}}',
    "/edit/": f"<title>The {health.escape(health.brand.EN)} writing space (invite only)</title>".encode(),
    "/git/": b'<link href="/git/assets/style.css"><nav class="osos-back">',
}


def stamp(seconds):
    return (NOW - timedelta(seconds=seconds)).strftime("%Y-%m-%dT%H:%M:%SZ")


class Transport(unittest.TestCase):
    @patch("health.ssl.create_default_context")
    @patch("health.HTTPSConnection")
    def test_signed_out_get_and_verified_handshake(self, connection, context):
        conn = connection.return_value
        response = conn.getresponse.return_value.__enter__.return_value
        response.status = 302
        self.assertEqual(health.probe("example.invalid", "/edit/"), (302, b""))
        connection.assert_called_once_with("example.invalid", timeout=6, context=context.return_value)
        conn.request.assert_called_once_with("GET", "/edit/")
        response.read.assert_not_called()
        conn.close.assert_called_once()
        response.status = 200
        response.read.return_value = b"%PDF-"
        self.assertEqual(health.probe("example.invalid", health.PDF), (200, b"%PDF-"))
        response.read.assert_called_once_with(5)
        conn.sock.getpeercert.return_value = {"notAfter": "Dec 18 00:00:00 2026 GMT"}
        self.assertEqual(health.probe("example.invalid", None), NOW.timestamp())
        conn.connect.assert_called_once()


class Health(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.args = SimpleNamespace(host="example.invalid", disk=root,
                                    services=root / "services.json", backup=root / "status.yml")
        self.evidence()
        self.responses = {path: (200, body) for path, body in BODIES.items()}
        self.responses[None] = NOW.timestamp() + 14 * 86400
        self.start_patch("socket.getaddrinfo", side_effect=AssertionError("network"))
        self.start_patch("health.probe", side_effect=self.probe)
        self.disk = self.start_patch("health.shutil.disk_usage", return_value=SimpleNamespace(total=100, free=20))

    def start_patch(self, name, **kwargs):
        p = patch(name, **kwargs)
        self.addCleanup(p.stop)
        return p.start()

    def evidence(self, backup=129600, snapshot=600, say="active"):
        self.args.backup.write_text(f'last_run: "{stamp(backup)}"\n')
        self.args.services.write_text(json.dumps(dict(at=stamp(snapshot), editor="active", say=say)))

    def probe(self, host, path):
        response = self.responses[path]
        if isinstance(response, Exception):
            raise response
        return response

    def test_boundaries_and_no_writes(self):
        before = self.args.services.read_bytes()
        adapter = Mock()
        report = health.check(self.args, NOW, adapter)
        self.assertTrue(report["ok"])
        self.assertEqual(set(report["checks"]), set(BODIES) | {"tls", "backup", "disk", "editor", "say"})
        self.assertEqual(self.args.services.read_bytes(), before)
        adapter.notify.assert_not_called()

    def test_wrong_content_each_route(self):
        for path in BODIES:
            with self.subTest(path=path):
                with patch.dict(self.responses, {path: (200, b"<html>maintenance</html>")}):
                    self.assertFalse(health.check(self.args, NOW)["checks"][path]["ok"])
        self.responses[health.ACTIVITY] = (200, BODIES[health.ACTIVITY].replace(b"civic", b"other"))
        self.assertFalse(health.check(self.args, NOW)["ok"])

    def test_outage_and_alert(self):
        self.responses.update({"/edit/": TimeoutError("private detail"),
                               "/git/": (302, BODIES["/git/"]), "/en/": (503, BODIES["/en/"]),
                               None: health.ssl.SSLError("private detail")})
        self.disk.return_value.free = 19
        self.evidence(129601, 0, "inactive")
        adapter = Mock()
        report = health.check(self.args, NOW, adapter)
        self.assertFalse(report["ok"])
        self.assertNotIn("private detail", json.dumps(report))
        adapter.notify.assert_called_once_with(("/en/", "/edit/", "/git/", "tls", "disk", "backup", "say"))

    def test_stale_future_missing_invalid(self):
        self.responses[None] -= 1
        self.disk.side_effect = OSError()
        for age in (601, -1, None, "invalid"):
            with self.subTest(age=age):
                if age is None:
                    self.args.services.unlink()
                    self.args.backup.unlink()
                elif age == "invalid":
                    self.args.services.write_text("[]")
                    self.args.backup.write_text("last_run: [")
                else:
                    self.evidence(-1, age)
                checks = health.check(self.args, NOW)["checks"]
                for key in ("backup", "editor", "say", "tls", "disk"):
                    self.assertFalse(checks[key]["ok"])

    def test_cli(self):
        self.start_patch("health.datetime", wraps=datetime).now.return_value = NOW
        args = ["--host", self.args.host, "--services", str(self.args.services),
                "--backup", str(self.args.backup)]
        with redirect_stdout(StringIO()) as out:
            self.assertEqual(health.main(args + ["--json"]), 0)
        self.assertEqual(json.loads(out.getvalue())["checks"]["tls"]["days_left"], 14)
        self.responses["/git/"] = (404, b"")
        with redirect_stdout(StringIO()) as out:
            self.assertEqual(health.main(args), 1)
        self.assertIn("FAIL /git/ http=404", out.getvalue())
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit) as exc:
            health.main([])
        self.assertEqual(exc.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
