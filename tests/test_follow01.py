"""Offline release, HTTP, account and permission acceptance. No listener or disk database."""
import json
from pathlib import Path
import re
import unittest
from unittest.mock import patch
from xml.sax.saxutils import escape

from test_open_signup import SignupFixture, Browser, ROOT, intake
import feeds
import for_you

PAPER = "/en/papers/first/"
PROJECT = "/en/projects/first/"
PERSON = "/en/people/fern/"
IDEA = "/en/ideas/garden/"
PROBLEM = "/en/problems/soil/"
BASE = for_you.BASE
API = "/api/following"


def atom(entries):
    body = ""
    for i, (day, title) in enumerate(entries):
        dest = PAPER + ("versions/" if title.startswith("Version ") else "")
        body += (f"<entry><title>{escape(title)}</title><id>private-key-{i}</id>"
                 f'<updated>2026-12-{day:02d}T12:00:00Z</updated>'
                 f'<link href="{for_you.ORIGIN}{dest}"/></entry>')
    return (f'<feed xmlns="{for_you.ATOM[1:-1]}"><id>{for_you.ORIGIN}/en/feeds/first.atom</id>'
            f'{body}</feed>').encode()


def item(kind, title, url, day, **extra):
    return dict(kind=kind, id=url.split("/")[-2], url=url, title=title, created=day,
                updated=day, counts={}, project=[], **extra)


class Following(SignupFixture):
    def setUp(self):
        super().setUp()
        self.user = self.join()
        self.store.cfg.update(follow_release_api="/fixture/api")
        self.flags = self.store.cfg["features"]
        self.flags["following"] = True
        self.entries = [(5, "Version 2"), (8, "Change accepted · Private-looking credit"),
                        (7, "Error report made public"), (9, "Finding published")]
        self.data = {
            "projects": dict(projects=[dict(slug="first", title="Growing food in cities"),
                                       dict(slug="second", title="Climate records"),
                                       dict(slug="wlf", title="Excluded")]),
            "papers": dict(papers=dict(first=dict(url=PAPER, title="Can a community garden cool a city block?"))),
            "people": dict(people=[dict(id="fern", display_name="Fern Green", work=[
                dict(kind="accepted", project="second", date="2026-12-06"),
                dict(kind="comments", project="first", date="2026-12-04")]),
                dict(id="quiet", display_name="Quiet", listed=False)]),
            "items": [item("idea", "Share a neighbourhood garden", IDEA, "2026-12-03"),
                      item("problem", "How do we restore the soil?", PROBLEM, "2026-12-02"),
                      item("question", "What grows in the shade?", "/en/questions/shade/", "2026-12-01")],
            "qa": dict(questions=[dict(slug="shade", asks_about=["problem/soil"], asked="2026-12-01")])
        }
        self.data["items"][0]["counts"]["replies"] = 2
        self.data["items"][2]["project"] = ["first"]
        self.enterContext(patch.object(Path, "resolve", lambda path, **kw: path))
        self.enterContext(patch.object(Path, "read_text", lambda path: json.dumps(self.data[path.stem])))
        self.enterContext(patch.object(Path, "read_bytes", self.feed))

    def feed(self):
        return atom(self.entries)

    def toggle(self, url, action="follow", status=200, browser=None):
        return self.request(browser or self.b, "following", dict(action=action, url=url), status)

    def page(self, query="", browser=None, status=200):
        code, headers, body = (browser or self.b).send(BASE+query)
        self.assertEqual(code, status, body)
        self.assertIn("no-store", headers["Cache-Control"])
        return body

    def test_rollout_and_signed_out(self):
        self.flags["following"] = False
        self.page(status=404)
        self.toggle(PAPER, status=404)
        self.assertNotIn("following", json.loads(self.b.send("/api/me")[2]))
        with (ROOT/"editor/config.json").open() as config:
            self.assertTrue(json.load(config)["features"]["following"])   # live since 2026-12-22 (decision STEP5)
        self.assertFalse(self.db.execute("SELECT 1 FROM sqlite_master WHERE name='following'").fetchone())
        self.flags["following"] = True
        self.assertTrue(json.loads(self.b.send("/api/me")[2])["following"])
        self.assertIn(BASE, self.b.send("/account/")[2])
        self.assertIn("What would you like to follow?", self.page())
        self.b.jar.clear()
        self.page(status=303)
        self.toggle(PAPER, status=401)

    def test_five_kinds_merged_once(self):
        for url in (PROJECT, PAPER, IDEA, PERSON, PROBLEM):
            self.assertTrue(self.toggle(url)["following"])
            self.toggle(url)
        body = self.page()
        self.assertIn("Following (5)", body)
        self.assertEqual(body.count("Error reported"), 1)
        self.assertEqual(body.count("New question"), 1)
        self.assertIn("New version · 2", body)
        self.assertIn("Change accepted · Fern Green", body)
        self.assertIn("Updated with replies", body)
        self.assertIn("How do we restore the soil?", body)
        self.assertEqual(re.findall('datetime="([^"]+)', body),
                         [f"2026-12-{n:02d}" for n in range(8, 0, -1)])
        for hidden in ("private-key", "Private-looking", "Finding published", "/fixture", self.user["id"]):
            self.assertNotIn(hidden, body)
        self.toggle(PAPER, "unfollow")
        self.assertIn("Error reported", self.page())
        self.toggle(PROJECT, "unfollow")
        self.assertNotIn("Error reported", self.page())
        self.assertIn("New question", self.page())
        self.toggle(PROBLEM, "unfollow")
        self.assertNotIn("New question", self.page())

    def test_pagination_newest_first(self):
        self.entries = [(n, f"Version {n}") for n in range(1, 21)]
        self.toggle(PAPER)
        first = self.page()
        second = self.page("?page=2")
        self.assertIn("Older", first)
        self.assertIn("Newer", second)
        self.assertIn("What grows in the shade?", second)
        self.assertEqual(re.findall(r"New version · (\d+)", first+second),
                         [str(n) for n in range(20, 0, -1)])
        self.page("?page=-1", status=400)
        self.page("?view=secret", status=400)
        self.entries.clear()
        self.data["items"].clear()
        self.assertIn("No updates", self.page())

    def test_one_click_and_isolation(self):
        other = Browser(self.handler)
        self.join(other, name="Second Reader", handle="second-reader")
        initial = self.page("?view=person")
        csrf = re.search('name="csrf" value="([^"]+)', initial)[1]
        form = dict(csrf=csrf, action="follow", url=PERSON)
        self.assertEqual(self.b.send(BASE, form, origin="https://else.invalid")[0], 403)
        self.assertEqual(other.send(BASE, form)[0], 403)
        self.assertEqual(self.b.send(BASE+"?view=person", form)[0], 303)
        self.assertIn("Unfollow Fern Green", self.page("?view=saved"))
        self.assertNotIn("Fern Green", self.page("?view=saved", other))
        self.assertNotIn("Fern Green", self.page(browser=other))
        self.assertFalse(self.request(other, "following?url="+PERSON)["following"])
        self.toggle(PERSON, "unfollow", browser=other)
        self.assertIn("Fern Green", self.page())
        self.assertEqual(self.b.send(BASE, dict(form, action="unfollow"))[0], 303)
        self.assertNotIn("Fern Green", self.page())

    def test_withdrawal_and_guardrails(self):
        self.toggle("/fa/ideas/garden/")
        self.assertTrue(self.request(self.b, "following?url="+IDEA)["following"])
        self.data["items"][0]["private"] = True
        self.assertNotIn("neighbourhood", self.page())
        self.assertIn("No longer available", self.page("?view=saved"))
        self.toggle(IDEA, "unfollow")
        self.data["papers"]["papers"]["first"]["blind"] = True
        for url in (PAPER, IDEA, "/en/projects/wlf/", "/en/people/quiet/", "https://example.org", "/en/papers/../"):
            self.toggle(url, status=404)
        self.toggle(PERSON, "update", status=400)
        self.assertEqual(self.b.send(API, dict(url=PERSON, action="follow"),
                                    origin="https://else.invalid", prefix="/edit", editor=True)[0], 403)
        self.toggle(PERSON)
        self.db.execute("UPDATE accounts SET deleted=1 WHERE id=?", (self.user["id"],))
        self.assertFalse(for_you.subscriptions(self.db, self.user["id"]))

    def test_member_discussion_rechecks_access_and_parent(self):
        self.entries.clear()
        self.toggle(PAPER)
        for ticket, kind, state, parent in [("a", "comment", "accepted", None), ("b", "reply", "accepted", "a"),
                                            ("c", "comment", "held", None), ("d", "reply", "accepted", "c")]:
            self.db.execute("""INSERT INTO intake(ticket,uid,project,kind,created,first,state,payload,parent)
                VALUES(?,?,'First',?,1800000000,0,?,?,?)""",
                (ticket, self.user["id"], kind, state, json.dumps(dict(kind="error", text="Never quote")), parent))
        body = self.page()
        self.assertEqual(body.count("New reply"), 1)
        self.assertEqual(body.count("Error reported"), 1)
        self.assertNotIn("Never quote", body)
        self.store.paragraph_comments = False
        self.assertNotIn("New reply", self.page())
        self.store.paragraph_comments = True
        self.db.execute("INSERT INTO paper_blocks VALUES(?,'First')", (self.user["id"],))
        self.assertNotIn("New reply", self.page())

    def test_released_atom_and_legacy_reader(self):
        reader = "/en/first-paper/"
        self.data["papers"]["papers"]["first"]["url"] = reader
        with (patch.object(Path, "mkdir"), patch.object(Path, "write_bytes") as write,
              patch.object(Path, "replace")):
            feeds.write(Path("/fixture"), "en", "first", ("Research",), reader, [
                ("change", feeds.stamp("2026-12-10"), ("Change accepted",), reader),
                ("error", feeds.stamp("2026-12-11"), ("Error report made public",), reader),
                ("version", feeds.stamp("2026-12-12"), ("Version 7",), "papers/first/versions/"),
                ("wrong", feeds.stamp("2026-12-13"), ("Change accepted",), "/en/other-paper/")],
                feeds.stamp("2026-12-01"))
        self.toggle(reader)
        with patch.object(Path, "read_bytes", return_value=write.call_args.args[0]):
            body = self.page()
        self.assertIn('href="/en/papers/first/versions/"', body)
        self.assertEqual(body.count('href="/en/first-paper/"'), 2)
        self.assertIn("New version · 7", body)
        self.assertEqual(body.count("Change accepted"), 1)

    def test_member_question_approval_reply_and_removal(self):
        admin = self.author(role="maintainer")
        self.data["items"].clear()
        self.entries.clear()
        self.toggle(PROJECT, browser=admin)
        self.assertTrue(self.comment(text="Keep these words out of the feed")["held"])
        self.assertNotIn("New question", self.page(browser=admin))
        ticket = intake.waiting(self.db, {"First"})[0][0]
        self.decide(admin, "accept", ticket=ticket)
        self.assertIn("New question", self.page(browser=admin))
        with patch.object(Path, "read_text", return_value=self.text["First/paper.md"]):
            self.request(self.b, "comments", dict(action="reply", id="First/paper.md",
                                                 thread=ticket, text="Private answer"))
        body = self.page(browser=admin)
        self.assertLess(body.index("New reply"), body.index("New question"))
        for hidden in (ticket, "Private answer", "Keep these words"):
            self.assertNotIn(hidden, body)
        self.decide(admin, "remove")
        self.assertIn("No updates", self.page(browser=admin))

    def test_release_refresh_and_scope(self):
        self.toggle(PERSON)
        self.assertNotIn("Error reported", self.page())
        self.data["people"]["people"][0]["work"].clear()
        self.assertIn("No updates", self.page())
        self.data["people"]["people"][0]["listed"] = False
        self.assertNotIn("Fern Green", self.page("?view=saved"))
        self.data["items"][0]["title"] = "Unsafe /home/example/file"
        self.data["items"][1]["title"] = "Unsafe I-097"
        self.assertNotIn("Unsafe", self.page("?view=idea") + self.page("?view=problem"))
        self.data["projects"]["projects"][0]["private"] = True
        self.toggle(PROJECT, status=404)
        self.toggle(PAPER, status=404)
        self.db.execute("UPDATE accounts SET disabled=1 WHERE id=?", (self.user["id"],))
        self.page(status=303)
        self.toggle(PERSON, status=401)

    def test_missing_release_and_bad_feed(self):
        self.toggle(PAPER)
        with patch.object(Path, "read_bytes", return_value=b"<bad"):
            self.page(status=503)
        self.store.cfg.pop("follow_release_api")
        self.toggle(IDEA, status=503)
        self.assertFalse(self.toggle(PAPER, "unfollow")["following"])


if __name__ == "__main__":
    unittest.main()
