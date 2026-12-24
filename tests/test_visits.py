"""Offline page counts. Set VISITS_TEST_DIR to exercise Caddy over a private Unix socket."""
from datetime import date
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest

from bs4 import BeautifulSoup
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import finances, visits

PRIVATE = ("192.0.2.48", "2001:db8::4", "CookieCanary", "RefCanary", "AgentCanary", "QueryCanary")


def adapted(enabled):
    env = dict(os.environ)
    env.pop("SITE_VISITS", None)
    if enabled:
        env["SITE_VISITS"] = "visits.caddy"
    return json.loads(subprocess.check_output([
        "caddy", "adapt", "--adapter", "caddyfile", "--config", str(ROOT / "deploy/site.Caddyfile")
    ], env=env))


@unittest.skipUnless(shutil.which("caddy"), "Caddy unavailable")
class SiteLog(unittest.TestCase):
    def test_logging_is_optional_private_and_rotated(self):
        self.assertNotIn("logging", adapted(False))
        logs = adapted(True)["logging"]["logs"]
        self.assertIn("http.log.access.visits", logs["default"]["exclude"])
        encoder = logs["visits"]["encoder"]
        for key in ("request", "resp_headers", "user_id", "write_error"):
            self.assertEqual(encoder["fields"][key]["filter"], "delete")
        writer = logs["visits"]["writer"]
        self.assertEqual(writer["filename"], "/visits/pages.log")
        self.assertEqual(writer["roll_at"], ["00:00"])
        self.assertLessEqual(writer["roll_keep_days"], 5)
        self.assertLessEqual(writer["roll_keep"], 5)
        self.assertIn("--tmpfs /visits:", (ROOT / "deploy/run-site.sh").read_text())

    @unittest.skipUnless(os.environ.get("VISITS_TEST_DIR"), "optional isolated Caddy fixture")
    def test_filtered_access_log(self):
        # Use the actual snippet with only file_server, no public listener or upstreams.
        with tempfile.TemporaryDirectory(dir=os.environ["VISITS_TEST_DIR"]) as folder:
            root = Path(folder)
            for lang in ("en", "fa"):
                (root / lang).mkdir()
                (root / lang / "index.html").write_text("ok")
            sock = str(root / "test.sock")
            source = (ROOT / "deploy/visits.caddy").read_text()
            source = source.replace("/srv/_build/{$SITE_HTML:html}", folder).replace("/visits/", folder + "/")
            fixture = ("{\nadmin off\n persist_config off\n}\nhttp://:8091 {\n" + source
                       + f'\nheader Set-Cookie CookieCanary\nroot * {folder}\nfile_server\n}}\n')
            config = json.loads(subprocess.check_output(
                ["caddy", "adapt", "--adapter", "caddyfile", "--config", "-"], input=fixture.encode()))
            config["apps"]["http"]["servers"]["srv0"]["listen"] = ["unix/" + sock]
            with subprocess.Popen(["caddy", "run", "--config", "-"], cwd=root,
                                  env={"HOME": folder, "PATH": os.environ["PATH"]},
                                  stdin=subprocess.PIPE, stderr=subprocess.PIPE) as proc:
                try:
                    proc.stdin.write(json.dumps(config).encode())
                    proc.stdin.close()
                    for _ in range(100):
                        if proc.poll() is not None:
                            self.fail(proc.stderr.read().decode())
                        if Path(sock).exists():
                            break
                        time.sleep(.02)

                    def hit(path, agent="AgentCanary", method="GET"):
                        request = (f"{method} {path}?q=QueryCanary HTTP/1.1\r\nHost: example.test\r\n"
                                   "X-Forwarded-For: 192.0.2.48, 2001:db8::4\r\n"
                                   "Cookie: session=CookieCanary\r\nReferer: https://example.test/RefCanary\r\n")
                        if agent:
                            request += f"User-Agent: {agent}\r\n"
                        with socket.socket(socket.AF_UNIX) as client:
                            client.settimeout(3)
                            client.connect(sock)
                            client.sendall((request + "Connection: close\r\n\r\n").encode())
                            while client.recv(4096):
                                pass

                    hit("/en/")
                    hit("/fa/")
                    for agent in ("Googlebot", "curl/8", "python-requests", "OSOS-health", ""):
                        hit("/en/", agent)
                    hit("/en/", method="HEAD")
                    for path in ("/edit/", "/en/missing/", "/account/", "/en/index.html", "/en/%3FQueryCanary/"):
                        hit(path)
                finally:
                    if proc.poll() is None:
                        proc.terminate()
                    proc.wait(timeout=5)
            log = (root / "pages.log").read_text()
            for value in PRIVATE:
                self.assertNotIn(value, log)
            events = [json.loads(line) for line in log.splitlines()]
            self.assertEqual(len(events), 7)
            self.assertEqual([e["page"] for e in events if e.get("reader") == "1"], ["/en/", "/fa/"])
            self.assertEqual(sum(visits.aggregate(log.splitlines(), root).values()), 2)
            for event in events:
                self.assertEqual(event["status"], 200)
                self.assertRegex(event["day"], r"^\d{4}-\d\d-\d\d$")
                self.assertLessEqual(set(event), {"day", "page", "reader", "status", "logger", "level", "msg"})


class Visits(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=os.environ.get("VISITS_TEST_DIR"))
        self.addCleanup(tmp.cleanup)
        self.dist = Path(tmp.name)
        self.ledger = self.dist / "visits.yml"
        for lang in ("en", "fa"):
            (self.dist / lang / "finances").mkdir(parents=True)
            (self.dist / lang / "index.html").write_text(f"<title>{lang} home</title>")
            (self.dist / lang / "finances/index.html").write_text(
                '<title>Costs &amp; totals</title><main><p class="lead">Costs</p><p>Ledger</p></main>')

    def hit(self, **kw):
        return json.dumps({"day": "2026-12-27", "page": "/en/", "status": 200, "reader": "1", **kw})

    def test_only_successful_flagged_requests_for_public_pages(self):
        data = [self.hit(), self.hit(status=304), self.hit(page="/fa/finances/"),
                self.hit(reader=None), self.hit(reader="0"), self.hit(reader="Googlebot"),
                self.hit(status=404), self.hit(status=301), self.hit(day="2026-02-31"),
                self.hit(page=None), "null", "[]", "{", b"\xff", self.hit(method="HEAD")]
        for page in ["/", "/fr/", "/account/", "/edit/", "/en/foo/", "/en/../fa/",
                     "/en/assets.js", "/fa/?x=y", "/en//", "/en/%2e%2e/"]:
            data.append(self.hit(page=page))
        self.assertEqual(visits.aggregate(data, self.dist), {
            (date(2026, 12, 27), "/en/"): 2, (date(2026, 12, 27), "/fa/finances/"): 1})

    def test_repeated_and_overlapping_snapshots_keep_history(self):
        first = [self.hit()] * 3 + [self.hit(day="2026-12-26")]
        for data in [first, first, [self.hit(), self.hit(page="/fa/")], [self.hit()] * 4]:
            visits.update(self.ledger, visits.aggregate(data, self.dist))
        self.assertEqual(yaml.safe_load(self.ledger.read_text()), [
            {"day": "2026-12-26", "page": "/en/", "count": 1},
            {"day": "2026-12-27", "page": "/en/", "count": 4},
            {"day": "2026-12-27", "page": "/fa/", "count": 1}])
        self.assertNotIn("visits", finances.slugs())

    def test_private_input_never_reaches_any_output(self):
        lines = [self.hit(), self.hit(msg=" ".join(PRIVATE)),
                 self.hit(request={"remote_ip": PRIVATE[0], "headers": {"User-Agent": [PRIVATE[4]]}})]
        for value in PRIVATE:
            lines += [value, self.hit(day=value), self.hit(page=f"/en/{value}/"), self.hit(reader=value)]
        run = [sys.executable, "-B", str(ROOT / "tools/visits.py"), "--ledger", str(self.ledger)]
        output = ""
        for args in (["count", "--dist", str(self.dist)], ["render", str(self.dist)]):
            proc = subprocess.run(run + args, input="\n".join(lines), text=True, capture_output=True, check=True)
            output += proc.stdout + proc.stderr
        self.assertEqual(yaml.safe_load(self.ledger.read_text()),
                         [{"day": "2026-12-27", "page": "/en/", "count": 2}])
        output += self.ledger.read_text()
        for lang in ("en", "fa"):
            output += (self.dist / lang / "finances/index.html").read_text()
        for value in PRIVATE:
            self.assertNotIn(value, output)
        self.assertNotRegex(output, r"\b(?:\d{1,3}\.){3}\d{1,3}\b|[0-9a-f]+::[0-9a-f]+|User-Agent|Referer")

    def test_invalid_prior_ledger_fails_without_echo_or_replacement(self):
        for text in ("[AgentCanary", "- day: '2026-12-27'\n  page: /en/\n  count: true\n",
                     "- day: '2026-12-27'\n  page: /en/192.0.2.48/\n  count: 2\n"):
            self.ledger.write_text(text)
            with self.assertRaises(SystemExit) as result:
                visits.main(["--ledger", str(self.ledger), "render", str(self.dist)])
            self.assertEqual(self.ledger.read_text(), text)
            self.assertEqual(str(result.exception), "visits: check the public build, aggregate file and input format")

    def test_week_boundaries_top_pages_and_rerender_in_both_languages(self):
        visits.render(self.dist, {})
        en = self.dist / "en/finances/index.html"
        self.assertIn("Not measured yet", en.read_text())
        data = [self.hit()] * 2 + [self.hit(day="2026-12-28", page="/fa/finances/")] * 3
        data += [self.hit(day="2027-01-01", page="/fa/"), self.hit(day="2026-06-01")]
        counts = visits.aggregate(data, self.dist)
        visits.render(self.dist, counts)
        once = en.read_text()
        visits.render(self.dist, counts)
        self.assertEqual(en.read_text(), once)
        self.assertIn("counted without addresses or cookies; bots partly excluded", once)
        for lang in ("en", "fa"):
            html = (self.dist / lang / "finances/index.html").read_text()
            doc = BeautifulSoup(html, "html.parser")
            self.assertEqual(len(doc.select("#visits")), 1)
            self.assertIn("Ledger", doc.get_text())
            weeks, top = doc.select("#visits table")
            self.assertEqual([int(td.text) for td in weeks.select("td")], [4, 2])
            self.assertEqual([a["href"] for a in top.select("a")], ["/fa/finances/", "/en/", "/fa/"])
            self.assertEqual(top.a.text, "Costs & totals")
            self.assertNotIn("Not measured yet", html)
        self.assertIn("2026-12-28", once)
        self.assertIn("2026-12-21", once)
        self.assertNotIn("2026-06", once)


if __name__ == "__main__":
    unittest.main()
