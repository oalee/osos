"""Offline checks for the Docker rehearsal. No services, sockets or disk database."""
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

import e2e_journey as walk
import test_open_step1
from test_journey_fix import Browser, PAGE, soup
from test_open_signup import SignupFixture, proposals

RUNNER = walk.ROOT / "tests/e2e_journey.sh"


class Journey(unittest.TestCase):
    def test_isolated_step_and_public_fixture(self):
        cfg = walk.configuration("step1", walk.WORK)
        self.assertEqual({k for k, v in cfg["features"].items() if v}, set(test_open_step1.FLAGS))
        self.assertEqual(cfg["proposals"]["allow"], [walk.LABEL])
        self.assertFalse(cfg["proposals"]["wlf_text"])
        self.assertNotIn("/home/", json.dumps(cfg))
        self.assertNotIn("public_host", cfg)
        with self.assertRaises(ValueError):
            walk.configuration("unknown", walk.WORK)
        for theme in ("light", "dark"):
            page = soup(walk.public_page(theme))
            self.assertEqual(page.html["data-theme"], theme)
            self.assertEqual(page.select_one("#paper-bar")["data-paper"], walk.SLUG)
            self.assertEqual(len(page.select("#reading p")), 3)
            self.assertNotIn(walk.FID, str(page))
            self.assertNotIn(str(walk.WORK), str(page))

    def test_cli_fails_closed_before_docker(self):
        subprocess.run(["bash", "-n", RUNNER], check=True)
        for args in [[], ["step2", "shots"], ["step1", ".."], ["step1", "/"]]:
            self.assertEqual(subprocess.run([RUNNER, *args], capture_output=True).returncode, 2)

    @unittest.skipUnless(shutil.which("caddy"), "No local Caddy binary")
    def test_proxy_adapts_without_installing_trust_or_listening(self):
        data = json.loads(subprocess.check_output(
            ["caddy", "adapt", "--config", "-", "--adapter", "caddyfile"],
            input=walk.CADDY, text=True))
        self.assertTrue(data["admin"]["disabled"])
        servers = list(data["apps"]["http"]["servers"].values())
        self.assertEqual([s["listen"] for s in servers], [[walk.HOST]])
        self.assertIn("127.0.0.1:9140", str(servers))
        self.assertIn("X-Forwarded-Prefix", str(servers))
        self.assertNotIn("8130", str(data))

    def test_signed_out_copy_signup_and_moderator_login(self):
        f = SignupFixture()
        self.addCleanup(f.doCleanups)
        f.setUp()
        f.db.close()
        f.db = sqlite3.connect(":memory:")
        self.addCleanup(f.db.close)
        walk.accounts_fixture(f.db)
        store = f.store
        store.cfg = cfg = walk.configuration("step1", Path("/fixtures"))
        store.roots = {walk.LABEL: Path(cfg["roots"][0]["path"])}
        store.proposals = proposals.cfg_of(cfg, None, store.review_dir)
        store.review_papers = store.proposals["spaces"]
        store.paper_labels = {walk.LABEL}
        entry = json.loads(f.b.send("/api/me?paper=" + walk.SLUG)[2])
        self.assertTrue(entry["may_copy"])
        self.assertFalse(entry["signed_in"])
        target = f"/edit/?do=copy&paper={walk.SLUG}&lang=en"
        url = "/account/?" + urlencode(dict(lang="en", next=target))
        signup = soup(f.b.send(url)[2]).select_one('form[action="/account/signup/"]')
        self.assertEqual(signup.select_one("[name=next]")["value"], target)
        self.assertTrue(signup.select_one("label:has([name=answer]) bdi"))
        status, _, text = f.b.post("signup", name="Brook", handle="", password=walk.PASSWORD,
                                   next=target, confirm=False)
        self.assertEqual(status, 200)
        confirm = soup(text).select_one('form[action="/account/confirm/"]')
        fields = {el["name"]: el["value"] for el in confirm.select("input")}
        with patch.object(store, "copy_start") as start:
            status, headers, _ = f.b.send("/account/confirm/", fields)
            self.assertEqual((status, headers["Location"]), (303, target))
            self.assertEqual(start.call_args.kwargs, dict(paper=walk.SLUG, resume=True))
        owner = Browser(f.handler)
        status, headers, _ = owner.post("login", handle="river-editor", password=walk.PASSWORD)
        self.assertEqual((status, headers["Location"]), (303, "/account/"))
        self.assertEqual(owner.send("/account/inbox/")[0], 200)

    def test_mixed_review_second_hold_and_private_comments(self):
        case = test_open_step1.Opening()
        self.addCleanup(case.doCleanups)
        case.setUp()
        f = case.fixture
        f.store.cfg["features"].update(walk.configuration("step1", walk.WORK)["features"])
        case.test_admit_ask_resend_partial_credit_and_next_first_look()
        other = f.f.b
        other.post("signup", name="Cedar", handle="", password=walk.PASSWORD)
        self.assertEqual(json.loads(other.send("/api/me")[2])["handle"], "cedar")
        self.assertEqual(other.send(PAGE)[0], 404)
        self.assertEqual(other.send(PAGE, dict(action="comment", text="When?"))[0], 404)
        data = dict(id="First/paper.md", action="create", text="When?")
        self.assertEqual(other.send("/api/comments", data, prefix="/edit", editor=True)[0], 404)
        self.assertNotIn("When?", f.owner.send("/account/inbox/")[2])


if __name__ == "__main__":
    unittest.main()
