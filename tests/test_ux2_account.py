"""Offline account journeys with a synthetic store and in-memory HTTP requests."""
import json
import re
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

from bs4 import BeautifulSoup
import yaml

from test_open_signup import Browser, PASSWORD, PERSON, ROOT, SignupFixture, intake

SLUG = "open-science-civic-tech"
TARGET = f"/edit/?do=copy&paper={SLUG}&lang=en#p-method-2"
QUERY = "?" + urlencode(dict(next=TARGET, theme="dark"))


def parse(page):
    return BeautifulSoup(page, "html.parser")


def hidden(form):
    return {i["name"]: i["value"] for i in form.select("input[type=hidden]")}


class AccountEntry(SignupFixture):
    def setUp(self):
        super().setUp()
        self.store.proposals["spaces"]["First"].update(slug=SLUG, label="Internal workspace")
        self.title = yaml.safe_load((ROOT / "site/projects" / SLUG / "paper.yml").read_text())["title"]

    def context(self, page):
        doc = parse(page)
        self.assertIsNone(doc.script)
        self.assertIn("private copy", doc.select_one(".copy-context").text)
        back = doc.select_one(".copy-context a")
        self.assertIn(self.title, back.text)
        self.assertEqual(back["href"], f"/en/papers/{SLUG}/#p-method-2")
        self.assertEqual(doc.select_one("input[name=next]")["value"], TARGET)
        for private in ("/fixtures", "Internal workspace", "paper.md", TARGET, PASSWORD):
            self.assertNotIn(private, doc.text)
        return doc

    def test_preview_has_no_secrets_and_keeps_destination_to_confirmation(self):
        status, headers, page = self.b.send("/account/" + QUERY)
        self.assertEqual(status, 200)
        self.assertIn("default-src 'none'", headers["Content-Security-Policy"])
        start = self.context(page)
        self.assertEqual(start.html["data-theme"], "dark")
        self.assertEqual([x["name"] for x in start.form.select("input:not([type=hidden])")], ["name"])
        self.assertNotIn("seven days", start.text)
        self.assertIn("Step 1 of 2", start.text)
        self.assertIn("Continue: preview my profile address", start.form.button.text)
        self.assertLess(page.index("identify you"), page.index('name="name"'))
        self.assertLess(page.index("/account/login/"), page.index('name="name"'))
        status, _, page = self.b.send(start.form["action"], dict(hidden(start.form), name=PERSON["name"]))
        self.assertEqual(status, 200)
        details = self.context(page)
        self.assertIn("Step 2 of 2", details.text)
        self.assertEqual(details.html["data-theme"], "dark")
        self.assertFalse(self.db.execute("SELECT 1 FROM accounts").fetchone())
        self.assertFalse(details.select("[name=suggest]"))
        self.assertEqual([i["name"] for i in details.form.select("input:not([type=hidden])")][:3],
                         ["name", "handle", "password"])
        self.assertEqual(details.select_one("[name=handle]")["value"], PERSON["handle"])
        self.assertIn("can’t change this address after you join", details.text)
        self.assertIn("seven days", details.text)
        a, b = map(int, re.search(r"(\d+) \+ (\d+)", details.form.text).groups())
        data = dict(hidden(details.form), **PERSON, answer=a + b)
        data["handle"] = "paper-brook"
        status, _, page = self.b.send(details.form["action"], data)
        self.assertEqual(status, 200)
        confirm = self.context(page)
        self.assertEqual(confirm.html["data-theme"], "dark")
        self.assertIn("paper-brook", confirm.form.parent.text)
        with patch.object(self.store, "copy_start") as create:
            status, headers, _ = self.b.send(confirm.form["action"], dict(hidden(confirm.form), saved="yes"))
            self.assertEqual((status, headers["Location"]), (303, TARGET))
            self.assertEqual(create.call_args.kwargs, dict(paper=SLUG, resume=True))

    def test_login_retry_recovery_and_return(self):
        self.join()
        visitor = Browser(self.handler)
        start = self.context(visitor.send("/account/" + QUERY)[2])
        login = self.context(visitor.send(start.select_one('.existing a')["href"])[2])
        self.assertIn("Sign in to open", login.text)
        self.assertEqual(login.html["data-theme"], "dark")
        status, _, page = visitor.send(login.form["action"], dict(hidden(login.form), handle="wrong", password="no"))
        self.assertEqual(status, 400)
        retry = self.context(page)
        for action in ("recover", "signup"):
            link = retry.select_one(f'a[href^="/account/{action}/"]')
            self.context(visitor.send(link["href"])[2])
        with patch.object(self.store, "copy_start") as create:
            status, headers, _ = visitor.send(retry.form["action"], dict(hidden(retry.form), **PERSON))
            self.assertEqual((status, headers["Location"]), (303, TARGET))
            create.assert_called_once()

    def test_only_eligible_copy_intents(self):
        for bad in ("blind", "private", "wlf", "unknown", "wlf-propaganda", SLUG + "&next=bad"):
            page = self.b.send("/account/login/?" + urlencode(dict(next=TARGET.replace(SLUG, bad))))[2]
            self.assertFalse(parse(page).select(".copy-context, [name=next]"))
        for query in (QUERY + "&next=bad", "?next=//invalid.example/"):
            self.assertFalse(parse(self.b.send("/account/signup/" + query)[2]).select(".copy-context, [name=next]"))
        self.store.cfg["features"]["open_copies"] = False
        self.assertFalse(parse(self.b.send("/account/login/" + QUERY)[2]).select(".copy-context, [name=next]"))
        self.assertEqual(self.b.send("/account/" + QUERY)[0], 404)

    def test_preview_and_validation_keep_name_but_never_reflect_password(self):
        suggested = parse(self.b.post("signup", name="", suggest="yes")[2])
        self.assertTrue(suggested.select_one("[name=name]")["value"])
        self.assertTrue(suggested.select_one("[name=handle]")["value"])
        status, _, page = self.b.post("signup", answer="0", next=TARGET, **PERSON)
        self.assertEqual(status, 400)
        doc = self.context(page)
        self.assertNotIn(PASSWORD, page)
        self.assertEqual(doc.select_one("[name=name]")["value"], PERSON["name"])
        self.assertEqual(doc.select_one("[name=handle]")["value"], PERSON["handle"])
        self.assertFalse(doc.select("[name=suggest]"))

    def test_title_matches_every_current_open_paper(self):
        cfg = json.loads((ROOT / "editor/config.json").read_text())
        self.assertEqual({sp["slug"] for label, sp in cfg["proposals"]["papers"].items()
                          if label in cfg["proposals"]["allow"] and sp.get("released_version")}, {SLUG})
        self.context(self.b.send("/account/login/" + QUERY)[2])


class Profile(SignupFixture):
    def profile(self):
        doc = parse(self.b.send("/account/")[2])
        self.assertIn("public history even if you delete your profile", doc.select_one("#profile").text)
        self.assertTrue(doc.select_one("#private"))
        return doc

    def test_visibility_follows_moderation_then_export(self):
        user = self.join()
        admin = self.author()
        self.comment()
        for state in ("decline", "accept"):
            doc = self.profile()
            self.assertIn("Your profile is private", doc.select_one("#profile").text)
            self.assertIn("moderator accepts your first contribution", doc.text)
            self.assertNotIn("Public", doc.select_one("#profile legend").text)
            self.assertFalse(doc.select('a[href="/en/people/paper-reader/"]'))
            for claim in ("Anyone can read", "stay public", "Saved changes appear"):
                self.assertNotIn(claim, doc.text)
            self.decide(admin, state, ticket=intake.waiting(self.db, {"First"})[0][0])
            if state == "decline":
                self.comment(text="Another suggestion.")
        waiting = self.profile()
        self.assertNotIn("profile is private", waiting.text)
        self.assertIn("when we next publish updated profiles on the site", waiting.select_one("#profile").text)
        self.assertNotIn("Anyone can read", waiting.text)
        self.db.execute("UPDATE accounts SET dirty=0 WHERE id=?", (user["id"],))
        published = self.profile()
        self.assertTrue(published.select_one('a[href="/en/people/paper-reader/"]'))
        self.assertIn("Anyone can read the published version", published.select_one("#profile").text)
        self.assertNotIn("profile is private", published.text)

    def test_removed_profile_does_not_promise_privacy(self):
        self.join()
        self.db.execute("UPDATE self_registered SET removed=1")
        removed = self.profile()
        self.assertIn("Earlier releases", removed.text)
        self.assertNotIn("profile is private", removed.text)
        self.assertNotIn("first contribution", removed.text)


if __name__ == "__main__":
    unittest.main()
