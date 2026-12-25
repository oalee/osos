"""Checked-in switches, real HTTP handlers and SQLite, synthetic people and files only."""
import json
import re
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import urlencode

import test_err_pilot as errors
import test_open_step3 as team
import test_open_step5 as feed
from test_journey_fix import auth, BASE, FID, PAGE, ROOT, REASON, proposals, server, soup

CONFIG = json.loads((ROOT / "editor/config.json").read_text())
FLAGS = CONFIG["features"]
COPY = "Copy by Brook"
DRAFT = "Unsent field observation"
COPY_FILE = "/api/file?" + urlencode(dict(id=COPY + "/paper.md"))
COPY_STATUS = "/api/copy?" + urlencode(dict(label=COPY))
LANDING = "/?do=copy&paper=first&lang=en"
ENTRY = "/account/?" + urlencode(dict(next="/edit" + LANDING))
INDEX = PAGE.removesuffix("1/")
MENTION = "@[Ash] inspect the figures"
TITLE = "Bird colours"
SUMMARY = "Colour correction"
INBOX = "/api/inbox"
FOLLOW = "/api/following"
STATUS = FOLLOW + "?url=" + feed.PAPER


def request(client, path, data=None):
    account = path.startswith("/account/")
    return client.send(path, data, prefix="" if account else "/edit", editor=path.startswith("/api/"))


def roles(db, uid, guest, member, second, invited):
    """Keep the original cookie, remove just the paper role and repeat every probe."""
    yield "visitor", guest
    yield "member", member
    yield "second", second
    yield "invited", invited
    changed = db.execute("DELETE FROM roles WHERE uid=? AND project='First' AND role='reviewer'", (uid,))
    assert changed.rowcount == 1
    yield "revoked", invited


class Audit(unittest.TestCase):
    def fixture(self, case):
        x = case()
        self.addCleanup(x.doCleanups)
        x.setUp()
        x.flags.clear()
        x.flags.update(FLAGS)
        return x

    def check(self, client, path, status, data=None, *, has=(), hidden=()):
        code, headers, raw = request(client, path, data)
        self.assertEqual(code, status, (path, raw[:90]))
        self.assertIn("no-store", headers["Cache-Control"], path)
        for word in has:
            self.assertIn(word, raw, path)
        for word in hidden:
            self.assertNotIn(word, raw, path)
        return raw

    def paper(self):
        x = self.fixture(team.Step3)
        x.store.requests_root = {}
        x.store.seen_load = lambda: {}
        x.store.paragraph_comments = FLAGS["paragraph_comments"]
        _, x.other = x.f.account("fern")
        self.enterContext(patch.object(server.copy_update, "read_revision", return_value=BASE))
        return x

    def admitted(self):
        x = self.paper()
        x.ticket = x.admit()
        x.f.text[COPY + "/paper.md"] = DRAFT
        x.thread(x.first)
        x.thread(x.owner, "reply", MENTION)
        x.item = x.issue(x.first)["item"]
        x.link(dict(id=FID, proposal=x.ticket, item=x.item, action="link"))
        x.submit_form(x.owner, x.form(x.owner, "ask", pen="Ash"))
        return x

    def test_documented_switches_and_public_entry(self):
        self.assertEqual(CONFIG["signup"], "open")
        self.assertTrue(CONFIG["proposals"]["wlf_text"])
        self.assertEqual([p["slug"] for p in CONFIG["proposals"]["papers"].values()],
                         ["open-science-civic-tech", "wlf-propaganda"])
        self.assertTrue(CONFIG["follow_release_api"])
        doc = (ROOT / "docs/design/access-audit.md").read_text()
        names = re.findall(r"^\| `([a-z_]+)` \|", doc, re.M)
        self.assertCountEqual(names, [key for key, value in FLAGS.items() if value is True])
        plan = (ROOT / "docs/design/opening-plan.md").read_text()
        for key in names:
            self.assertIn(f"| `{key}` | on |", plan)
        page = soup(errors.contribute_page.page(errors.papers.CONTRIBUTE, "en", 7, True, True))
        self.assertEqual(page.select_one('[data-action="error"]')["data-state"], "open")
        self.assertIn("authors or maintainers", page.text)
        self.assertIn(errors.URL, [a.get("href") for a in page.select("a")])
        self.assertIn(errors.FORM, errors.papers.paragraph_actions(
            f'<p id="{errors.ANCHOR}">Passage</p>', errors.notes.PAPER))

    def test_new_copy_and_resume(self):
        x = self.paper()
        del x.store.copies[COPY], x.store.roots[COPY]
        start = dict(action="start", paper="first")
        x.api(x.guest, "/api/copy", start, 401)
        with (patch.object(proposals, "mirror_sync") as mirror,
              patch.object(proposals, "create", return_value=(COPY, x.f.c, True)) as create):
            self.assertTrue(x.api(x.writer, "/api/copy", start)["created"])
            self.assertTrue(mirror.call_args.kwargs["released"])
            x.api(x.writer, "/api/copy", start, 409)
            create.assert_called_once()
        self.assertEqual(request(x.writer, ENTRY)[1]["Location"], "/edit" + LANDING)
        for client, suffix in ((x.other, "abc124"), (x.first, "abc125")):
            form = soup(self.check(client, ENTRY, 200)).select_one('form[action="/account/copy/"]')
            fields = {i["name"]: i["value"] for i in form.select("input[type=hidden]")}
            self.assertEqual(fields["next"], "/edit" + LANDING)
            with (patch.object(proposals, "mirror_sync"),
                  patch.object(proposals, "create", side_effect=proposals.Refused(proposals.MISSING_RELEASE, 503))):
                self.check(client, "/account/copy/", 503, fields, hidden=(COPY,))
            user = auth.user_for_cookie(client.session)
            name = "Copy by " + user["name"]
            copy = dict(x.f.c, uid=user["id"], id=suffix, branch="copy/" + suffix,
                        dir="/fixtures/osos-copies/" + suffix)
            with (patch.object(proposals, "mirror_sync"),
                  patch.object(proposals, "create", return_value=(name, copy, True))):
                self.check(client, "/account/copy/", 303, fields, hidden=(COPY,))
            self.check(client, COPY_STATUS, 404, hidden=(COPY,))
        x.revoke(x.ash)
        self.check(x.first, ENTRY, 303)
        self.check(x.first, COPY_STATUS, 404, hidden=(COPY,))
        x.api(x.other, "/api/copy", dict(start, paper="wlf"), 403)

    def test_paper(self):
        x = self.admitted()
        event, = [r["event"] for r in x.inbox(x.first)["waiting"] if r["state"] == "mention"]
        answer = x.form(x.first, "right", summary=team.ANSWER)
        link = dict(id=FID, proposal=x.ticket, item=x.item, action="link")
        decision = dict(id=FID, status="accepted", tids=x.f.threads[FID][x.ticket]["suggestions"])
        send_back = x.form(x.owner, "return", reason=REASON)
        people = roles(x.db, x.ash, x.guest, x.writer, x.other, x.first)
        for role, client in people:
            with self.subTest(role=role):
                guest, mine, reviewer = role == "visitor", role == "member", role == "invited"
                forbidden = () if mine else (DRAFT, COPY)
                if not reviewer:
                    forbidden += (MENTION, team.ISSUE, event, x.item)
                if not (mine or reviewer):
                    forbidden += (TITLE, SUMMARY, x.ticket, "green", "Give a second opinion")

                def read(path, status, *words, post=None):
                    if guest and path.startswith("/api/"):
                        status = 401
                    return self.check(client, path, status, post, has=tuple(filter(None, words)) if status == 200 else (),
                                      hidden=forbidden)

                public = json.loads(client.send("/api/me?paper=first")[2])
                self.assertEqual(public["signed_in"], not guest)
                if guest:
                    self.assertTrue(public["may_copy"])
                else:
                    self.assertEqual(public["waiting"], 2 if reviewer else 0)
                entry = read(ENTRY, 303 if mine else 200)
                if guest:
                    self.assertIn("Join", entry)
                elif not mine:
                    self.assertIn("Continue to your copy", entry)
                read(LANDING, 200 if mine else 404, DRAFT)
                read("/api/me?paper=first", 200, COPY if mine else '"copy": null')
                with patch.object(server, "git", return_value=SimpleNamespace(returncode=0, stdout="paper.md")):
                    read("/api/files", 200, COPY if mine else FID if reviewer else '"roots": []')
                read(COPY_FILE, 200 if mine else 403, DRAFT)
                read(COPY_STATUS, 200 if mine else 404, SUMMARY)
                if not mine:
                    for action in ("check", "send"):
                        read("/api/copy", 404, post=dict(action=action, copy=COPY))
                read("/api/copyupdate", 200 if mine else 404, post=dict(label=COPY, action="preview"))
                read("/api/proposal?paper=first&id=" + x.ticket, 200 if mine else 404, SUMMARY, '"checks"')
                read(INDEX, 200, TITLE if reviewer else "Open 0")
                self.assertEqual(json.loads(read(INDEX + "?count=1", 200)), {"open": int(reviewer)})
                tabs = [PAGE + tab for tab in ("", "?tab=rounds", "?tab=changes", "?tab=discussion", "?tab=checks")]
                for path in tabs + [PAGE.replace("/en/", "/fa/")]:
                    read(path, 200 if mine or reviewer else 404, TITLE)
                if reviewer:
                    self.check(client, PAGE, 200, has=("Submit review", team.ISSUE))
                    self.check(client, PAGE + "?tab=checks", 200, has=("Checks are unavailable",))
                else:
                    read(PAGE, 403 if mine else 404, post=answer)

                read(PAGE, 403 if mine or reviewer else 404, post=send_back)
                read("/account/", 303 if guest else 200)
                read("/account/inbox/", 303 if guest else 200, SUMMARY if mine else None)
                read("/account/for-you/", 303 if guest else 200,
                     "Give a second opinion" if reviewer else TITLE if mine else "You have no pending requests")
                read("/inbox/", 404 if guest else 302)
                view = json.loads(read(INBOX, 200))
                if reviewer:
                    self.assertEqual({r["state"] for r in view["waiting"]}, {"asked", "mention"})
                    self.assertNotIn(MENTION, str(view))
                elif not guest:
                    self.assertEqual(view, dict(waiting=[], yours=[], errors=[]))
                if not guest:
                    self.assertEqual(json.loads(read(INBOX + "?count=1", 200)), {"waiting": 2 if reviewer else 0})
                read(INBOX + "/read", 200 if reviewer else 404, post=dict(event=event))
                for key in ("proposal", "review"):
                    read(INBOX + "?id=" + FID + "&" + key + "=" + x.ticket, 404)
                read("/api/file?id=" + FID, 200 if reviewer else 403, MENTION, TITLE)
                read("/api/paper-work?paper=first", 200 if reviewer else 404)
                for suffix in ("", "&suggest=1"):
                    read(team.LIST + suffix, 200 if reviewer else 404, team.ISSUE, MENTION, '"mentions"', x.item)
                read("/api/assignment", 200 if reviewer else 403, post=dict(id=FID, item=x.item, person="me"))
                read("/api/proposal-link", 403, post=link)
                read("/api/changedecide", 403, post=decision)
                read("/api/thread", 200 if reviewer else 403,
                     post=dict(id=FID, action="reply", tid="c12345", text="Checking now"))
                self.check(client, "/api/paper-waiting?paper=first", 404)
                self.check(client, team.PUBLIC, 404)
        self.assertNotIn("Ash", str(x.api(x.owner, team.LIST)["mentions"]))

    def test_held_checks_admission_and_return(self):
        x = self.paper()
        draft = "A green bird.\n\nAnother small bird."
        units = proposals.units(BASE, draft, str, "paper.md")
        x.store._copy_units = lambda _: (units, [("paper.md", BASE, draft, 0)])
        data = dict(copy=COPY, action="check", wording_only=True, summary=SUMMARY,
                    fingerprint=proposals.fingerprint("start", [u["key"] for u in units]))
        for client, code in ((x.guest, 401), (x.other, 404), (x.first, 404), (x.writer, 200)):
            x.api(client, "/api/copy", data, code)
        ticket = x.fixture.submit("green")["id"]
        status = "/api/proposal?paper=first&id=" + ticket
        self.assertTrue(x.api(x.writer, status)["held"])
        self.check(x.owner, "/account/inbox/", 200, has=("green",))
        for client in (x.guest, x.other, x.first):
            self.check(client, "/account/inbox/", 303 if client is x.guest else 200, hidden=("green", ticket))
            self.check(client, status, 401 if client is x.guest else 404, hidden=("green", ticket))
            self.check(client, PAGE, 404)
        x.fixture.moderate(ticket)
        for key in ("proposal", "review"):
            self.check(x.owner, INBOX + "?id=" + FID + "&" + key + "=" + ticket, 200, has=(SUMMARY,))
        self.check(x.owner, PAGE + "?tab=checks", 200, has=("data-check",))
        self.check(x.writer, PAGE + "?tab=checks", 200, has=("Checks are unavailable",))
        x.thread(x.first)
        x.submit_form(x.owner, x.form(x.owner, "ask", pen="Ash"))
        x.submit_form(x.first, x.form(x.first, "right", summary=team.ANSWER))
        self.check(x.owner, PAGE, 200, has=(team.ANSWER,))
        self.check(x.writer, PAGE, 200, hidden=(team.ANSWER,))
        x.revoke(x.ash)
        x.submit_form(x.owner, x.form(x.owner, "return", reason=REASON))
        self.assertEqual(x.fixture.submit("red")["id"], ticket)
        for client in (x.writer, x.owner):
            self.check(client, PAGE + "?tab=rounds", 200, has=("Round 2", REASON))
        for client in (x.other, x.first):
            self.check(client, PAGE + "?tab=rounds", 404, hidden=(REASON, team.ANSWER))
            self.check(client, status, 404, hidden=(REASON, team.ANSWER))

    def test_author_session(self):
        x = self.admitted()
        item = x.api(x.owner, INBOX + "?id=" + FID + "&review=" + x.ticket)
        part = item["paragraphs"][0]
        data = dict(id=FID, proposal=x.ticket, review_revision=item["revision"], status="accepted",
                    tids=[part["id"]], shown={part["id"]: part["after"]}, reason="Verified in the field.")
        x.revoke(x.ash)
        for client in (x.writer, x.other, x.first):
            x.api(client, "/api/changedecide", data, 403)
        x.api(x.owner, "/api/changedecide", data)
        x.api(x.owner, "/api/changedecide", data, 409)
        for client in (x.other, x.first):
            self.check(client, PAGE, 404, hidden=(TITLE,))
            self.check(client, INDEX + "?state=decided", 200, hidden=(TITLE,))

    def test_addressed_member(self):
        # A copy alone cannot receive a paper mention. Give its owner a separate grant.
        x = self.paper()
        x.db.execute("INSERT INTO roles VALUES(?, 'First', 'reviewer')", (x.f.uid,))
        x.thread(x.writer)
        x.thread(x.owner, "reply", "@[Brook] please check the footnote")
        row, = x.inbox(x.writer)["waiting"]
        self.assertEqual(row["state"], "mention")
        event = dict(event=row["event"])
        x.api(x.first, INBOX + "/read", event, 404)
        x.revoke(x.ash)
        for client in (x.other, x.first):
            x.api(client, INBOX + "/read", event, 404)
            self.assertEqual(x.inbox(client)["waiting"], [])
            self.check(client, "/account/for-you/", 200, hidden=("Reply to or resolve comments",))
        self.assertEqual(x.api(x.writer, INBOX + "/read", event)["state"], "mention")

    def report(self):
        x = self.fixture(errors.Pilot)
        x.ash, x.first = x.account("ash")
        x.db.execute("INSERT INTO roles VALUES(?, 'First', 'reviewer')", (x.ash,))
        x.code = x.send().select_one("[role=status] strong").text
        return x

    def test_report_and_decision_without_group_inbox(self):
        x = self.report()
        self.assertFalse(FLAGS["inbox_decisions"])
        self.assertIn("authors or maintainers", x.visit(x.reader, errors.FORM).text)
        self.assertIn(errors.SECRET, x.visit(x.author_browser).text)
        withdraw = x.fields(x.reader, "withdraw")
        self.check(x.b, errors.URL, 403, withdraw, hidden=(errors.SECRET,))
        self.check(x.b, errors.URL, 403, dict(op="lookup", code=x.code), hidden=(errors.SECRET,))
        for role, client in roles(x.db, x.ash, x.b, x.reader, x.other, x.first):
            with self.subTest(role=role):
                mine = role == "member"
                guest = role == "visitor"
                hidden = (x.code, errors.SECRET)
                self.check(client, errors.FORM, 303 if guest else 200,
                           has=() if guest else ("First year.",), hidden=hidden)
                self.check(client, errors.URL, 303 if guest else 200,
                           has=(errors.SECRET,) if mine else (), hidden=() if mine else hidden)
                self.check(client, "/api/error-fixes", 200, has=('"fixes": []',), hidden=hidden)
                if not guest:
                    lookup = dict(x.fields(client, "lookup"), code=x.code)
                    if not mine:
                        self.check(client, errors.URL, 404, dict(withdraw, csrf=lookup["csrf"]), hidden=hidden)
                    self.check(client, errors.URL, 200 if mine else 404, lookup,
                               has=(errors.SECRET,) if mine else (), hidden=() if mine else hidden)
        self.check(x.author_browser, INBOX + "/decide", 404, {})
        x.fix()
        x.visit(x.author_browser, data=dict(x.fields(x.author_browser, "accept"), answer=errors.ANSWER))
        for client in (x.b, x.reader, x.other, x.first, x.author_browser):
            self.check(client, "/api/error-fixes", 200, has=(errors.ANSWER,), hidden=hidden)
        self.assertIn("Accepted", x.visit(x.reader).text)

    def following(self):
        x = self.fixture(feed.Members)
        x.first = feed.Browser(x.x.handler)
        x.ash = x.x.join(x.first, name="Ash", handle="ash")["id"]
        x.x.db.execute("INSERT INTO roles VALUES(?, 'First', 'reviewer')", (x.ash,))
        x.x.toggle(feed.PAPER)
        return x

    def test_following(self):
        x = self.following()
        for role, client in roles(x.x.db, x.ash, x.guest, x.reader, x.other, x.first):
            with self.subTest(role=role):
                mine = role == "member"
                guest = role == "visitor"
                for suffix in ("", "?view=saved"):
                    self.check(client, feed.BASE + suffix, 303 if guest else 200,
                               has=("Paper title",) if mine else (), hidden=() if mine else ("Paper title",))
                self.check(client, "/api/follow?url=" + feed.PAPER, 401 if guest else 404)
                state = self.check(client, STATUS, 401 if guest else 200)
                if not guest:
                    self.assertEqual(json.loads(state), dict(following=mine))
                    self.assertEqual(x.export(client)["followed_pages"], [feed.PAPER] if mine else [])
                    if not mine:
                        html = self.check(client, feed.BASE + "?view=paper", 200, has=("Paper title",))
                        form = soup(html).select_one("form:has(button[value=follow])")
                        self.check(client, form["action"], 303, dict(action="follow", url=feed.PAPER,
                                   csrf=form.select_one("[name=csrf]")["value"]))
                        self.assertTrue(x.x.status(feed.PAPER, client)["following"])
                else:
                    self.check(client, feed.DATA, 303)
                self.check(client, FOLLOW, 401 if guest else 200, dict(action="unfollow", url=feed.PAPER))
                if not guest:
                    self.assertFalse(x.x.status(feed.PAPER, client)["following"])
                if mine:
                    x.x.toggle(feed.PAPER)
        self.assertTrue(x.x.status(feed.PAPER)["following"])
        del x.x.store.cfg["follow_release_api"]
        self.check(x.reader, STATUS, 503)
        self.check(x.reader, feed.BASE, 503)


if __name__ == "__main__":
    unittest.main()
