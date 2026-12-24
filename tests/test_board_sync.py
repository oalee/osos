"""Offline repository REST and project web API fixtures. No server or login."""
from contextlib import redirect_stdout
from copy import deepcopy
from datetime import date
from io import StringIO
from pathlib import Path
import sys
import unittest
from unittest.mock import MagicMock, patch
from urllib.parse import parse_qs, urlsplit

from bs4 import BeautifulSoup
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import board_sync as board


class ForgeFixture:
    def __init__(self, slug="osos"):
        self.slug = slug
        self.repo = "/osos/" + slug
        self.projects = self.repo + "/projects"
        self.labels, self.milestones, self.issues = [], [], []
        self.columns, self.cards, self.writes = {}, {}, []
        self.board = self.projects + "/7"

    def login(self):
        pass

    def page(self, url):
        path = urlsplit(url).path
        if path == self.projects:
            html = f'<a href="/git{self.board}">{board.board_title(self.slug)}</a>' if self.columns else ""
        elif path == self.board:
            html = ""
            for cid, title in self.columns.items():
                html += (f'<div class="project-column" data-id="{cid}">'
                         f'<div class="project-column-title-text">{title}</div>')
                for i, c in self.cards.items():
                    if c == cid:
                        html += f'<div class="issue-card" data-issue="{i}"></div>'
                html += "</div>"
        else:
            raise AssertionError(url)
        return BeautifulSoup(html, "html.parser")

    def post(self, url, **fields):
        self.writes.append(url)
        if url == self.projects + "/new":
            assert not self.columns and fields["title"] == board.board_title(self.slug)
            self.columns[31] = "Uncategorized"
        elif url == self.board + "/columns/new":
            self.columns[len(self.columns) + 31] = fields["title"]
        elif url.startswith(self.repo + "/issues/projects?issue_ids="):
            iid = int(url.split("=")[1])
            assert fields["id"] == 7 and iid not in self.cards
            self.cards[iid] = 31
        else:
            raise AssertionError(url)

    def request(self, method, url, data=None, *, web=False):
        path = urlsplit(url).path
        if method == "GET":
            if path == "":
                return dict(full_name=self.repo[1:], private=False, archived=False)
            args = parse_qs(urlsplit(url).query)
            if path != "/labels":
                assert args["state"] == ["all"]
            # The server may enforce a smaller page size than requested.
            start = (int(args["page"][0]) - 1) * 17
            return deepcopy(getattr(self, path[1:])[start:start + 17])
        self.writes.append((method, url))
        if web:
            assert path.startswith(self.board + "/")
            if path == self.board + "/move":
                self.columns = {c["columnID"]: self.columns[c["columnID"]] for c in data["columns"]}
                return
            cid = int(path.split("/")[5])
            if method == "PUT":
                self.columns[cid] = data["title"]
            else:
                assert method == "POST" and path.endswith("/move")
                for n, card in enumerate(data["issues"]):
                    assert n == card["sorting"] and card["issueID"] in self.cards
                    self.cards[card["issueID"]] = cid
            return
        if path in ("/labels", "/milestones"):
            assert method == "POST"
            values = getattr(self, path[1:])
            values.append(dict(data, id=len(values) + 1))
            return values[-1]
        if path.startswith("/milestones/"):
            assert method == "PATCH"
            item = self.milestones[int(path.split("/")[-1])-1]
            item.update(data)
            return item
        assert path.startswith("/issues")
        if method == "POST":
            self.issues.append(dict(number=len(self.issues)+1, id=1001+len(self.issues),
                                    user={"login": "fixture-only"}, state="open"))
            issue = self.issues[-1]
        else:
            issue = self.issues[int(path.split("/")[2])-1]
            assert method == ("PUT" if path.endswith("/labels") else "PATCH")
        for key, value in data.items():
            if key == "labels":
                value = [self.labels[k-1] for k in value]
            if key == "milestone":
                value = self.milestones[value-1]
            issue[key] = value
        return deepcopy(issue)


class BoardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = board.inventory()

    def setUp(self):
        self.api = ForgeFixture()

    def test_apply_project_isolated_board_and_snapshot(self):
        slug = "taiwan-digital-democracy"
        api = ForgeFixture(slug)
        rows = board.inventory(slug)
        with patch.object(board, "Forge", return_value=api) as make, \
                patch.object(sys, "argv", ["board_sync.py", "apply", "--project", slug]):
            board.main()
            make.assert_called_once_with(slug)
            self.assertEqual(len(api.cards), len(rows))
            self.assertEqual(list(api.columns.values()), list(board.COLUMNS.values()))
            self.assertEqual({m["title"] for m in api.milestones}, set(board.calendar(rows, slug)))
            self.assertNotIn("Step 1", {m["title"] for m in api.milestones})
            self.assertTrue(all("/en/projects/" + slug + "/" in i["body"] and "AI draft" in i["body"]
                                for i in api.issues))
            api.writes.clear()
            board.main()
            self.assertFalse(api.writes)
            self.assertEqual(board.snapshot(api), sorted(
                [dict(r, number=i, state="open") for i, r in enumerate(rows, 1)], key=lambda r: r["id"]))
            for meta in [dict(private=True), dict(archived=True, private=False),
                         dict(full_name="osos/osos", private=False)]:
                with patch.object(api, "request", return_value=dict({"full_name": "osos/" + slug}, **meta)), \
                        self.assertRaises(board.BoardError):
                    board.main()
                self.assertFalse(api.writes)

    def test_transport_uses_project_and_no_parent(self):
        with patch.object(board.mirror, "admin_secret", return_value="fixture"), \
                patch.object(board.http.client, "HTTPConnection") as make:
            api = board.Forge("taiwan-polis")
            conn = make.return_value
            conn.getresponse.return_value.status = 200
            conn.getresponse.return_value.read.return_value = b"[]"
            api.request("GET", "/issues")
            self.assertEqual(conn.request.call_args.args[1], "/api/v1/repos/osos/taiwan-polis/issues")

    def test_inventory_and_plan_without_login(self):
        with patch.object(board.mirror, "admin_secret", side_effect=AssertionError), \
                patch.object(sys, "argv", ["board_sync.py"]), redirect_stdout(StringIO()) as out:
            board.main()
        self.assertIn("Ensure board", out.getvalue())
        rows = {r["id"]: r for r in self.rows}
        for key in ["RPR-01", "ORG-07", "STEP1", "STEP2", "PEOPLE-ONE", "LINKS-FIX", "PREVIEWS-LIVE"]:
            self.assertEqual(rows[key]["status"], "done")
        # decided by Claude on 2026-12-22 (docs/board/decisions-2026-12-22.md); rows needing a trusted person stay with the author
        for key in ["STEP3", "STEP4", "STEP5", "STEP6", "GITHUB-HISTORY",
                    "VIDEO-V5-SCRIPT", "LANDING-LEAD", "CLASSROOM-LAB", "LIVE-LISTS"]:
            self.assertEqual(rows[key]["status"], "done")
        for key in ["FIRST-LOOK", "HOSTING", "PILOT-PEOPLE"]:
            self.assertEqual(rows[key]["status"], "waiting-author")
        for r in rows.values():
            self.assertEqual(board.privacy_scan.scan(board.body(r)), 0)

    def test_all_rows_twice_with_pagination(self):
        board.apply(self.api, self.rows)
        self.assertEqual(list(self.api.columns.values()), list(board.COLUMNS.values()))
        self.assertEqual(len(self.api.issues), len(self.rows))
        self.assertEqual(len(self.api.milestones), len(board.calendar(self.rows)))
        self.assertEqual(len(self.api.labels), len(board.LABELS))
        self.api.writes.clear()
        board.apply(self.api, self.rows)
        self.assertEqual(self.api.writes, [])
        restored = board.snapshot(self.api)
        for row, item in zip(sorted(self.rows, key=lambda x: x["id"]), restored, strict=True):
            self.assertEqual(row, {k: v for k, v in item.items() if k not in ("number", "state")})

    def test_schedule_and_templates(self):
        for r in self.rows:
            if r["status"] in ("ready", "in-progress"):
                self.assertEqual(r["iteration"], "2026-W52")
            if r["status"] == "waiting-author":
                self.assertNotIn("iteration", r)
        names = set()
        for source in (board.ROOT / ".forgejo/issue_template").glob("*.md"):
            self.assertEqual(source.read_bytes(), (board.ROOT / ".github/ISSUE_TEMPLATE" / source.name).read_bytes())
            front = yaml.safe_load(source.read_text().split("---")[1])
            self.assertIn(front["labels"], board.LABELS)
            names.add(front["name"])
        self.assertEqual(names, {"Bug report", "Idea for the platform"})

    def test_week_milestone_survives_year_boundary_and_export(self):
        r = dict(self.rows[0], type="bug", priority="p1", iteration="2026-W53",
                 start=date(2026, 12, 21), due=date(2027, 1, 10))
        other = dict(r, id="OTHER", milestone="Step 3")
        board.apply(self.api, [r, other])
        first, second = self.api.issues
        self.assertEqual(first["milestone"], second["milestone"])
        self.assertEqual(first["milestone"]["title"], "2026-W53")
        self.assertEqual(first["milestone"]["due_on"], "2027-01-03T00:00:00Z")
        self.assertIn("type:bug", [v["name"] for v in first["labels"]])
        self.assertEqual(board.snapshot(self.api)[0], dict(r, number=1, state="open"))
        for key in ("iteration", "priority", "type"):
            del r[key]
        r.update(due=date(2027, 1, 12))
        board.apply(self.api, [r, other])
        self.assertEqual(first["milestone"]["title"], r["milestone"])
        self.assertEqual(first["milestone"]["due_on"], "2027-01-12T00:00:00Z")
        self.assertEqual(board.snapshot(self.api)[0], dict(r, number=1, state="open"))
        with redirect_stdout(StringIO()) as out:
            target = MagicMock()
            target.read_text.return_value = board.dump([dict(r, number=1, state="open", priority="p3")])
            board.plan([r], target)
        self.assertIn("Update OPEN-BOARD", out.getvalue())

    def test_invalid_schedule_stops_before_writes(self):
        r = dict(self.rows[0], start="2026-12-01")
        for extra in [dict(iteration="2025-W53"), dict(iteration="2026-W1"), dict(type="issue"),
                      dict(priority="high"), dict(due="2026-11-30"), dict(due="2026-12-32"),
                      dict(start="2026-12-02"), dict(start=123)]:
            with self.subTest(extra=extra), self.assertRaises(board.BoardError):
                board.apply(self.api, [r, dict(r, id="OTHER", **extra)])
        self.assertFalse(self.api.writes)

    def test_update_move_close_reopen_and_preserve_unmanaged(self):
        r = self.rows[0]
        board.apply(self.api, [r])
        issue = self.api.issues[0]
        self.api.labels.append(dict(id=len(self.api.labels)+1, name="other"))
        issue["labels"].append(self.api.labels[-1])
        self.api.issues.append(dict(id=500, body="unrelated"))
        self.api.cards[500] = 35
        for status in ("done", "ready", "waiting-author", "in-progress"):
            changed = dict(r, status=status, title="New title", owner="claude", milestone="Step 2")
            board.apply(self.api, [changed])
            self.assertEqual(len(self.api.issues), 2)
            self.assertIn(self.api.labels[-1], issue["labels"])
            self.assertEqual(self.api.cards[500], 35)
            state = "closed" if status == "done" else "open"
            self.assertEqual(board.snapshot(self.api), [dict(changed, number=1, state=state)])
        self.api.cards[1001] = 31
        board.apply(self.api, [changed])
        self.assertEqual(self.api.cards[1001], 33)

    def test_duplicate_markers_stop_before_mutation(self):
        r = self.rows[0]
        board.apply(self.api, [r])
        self.api.issues.append(deepcopy(self.api.issues[0]))
        self.api.writes.clear()
        with self.assertRaises(ValueError):
            board.apply(self.api, [r])
        self.assertFalse(self.api.writes)

    def test_partial_retry_and_reordered_columns(self):
        board.apply(self.api, self.rows[:2])
        self.api.cards.clear()
        self.api.columns = dict(reversed(self.api.columns.items()))
        board.apply(self.api, self.rows[:2])
        self.assertEqual(list(self.api.columns.values()), list(board.COLUMNS.values()))
        self.assertEqual(len(self.api.issues), 2)
        self.assertEqual(len(self.api.cards), 2)

    def test_real_transport_is_loopback_only_and_does_not_follow_redirects(self):
        with patch.object(board.mirror, "admin_secret", return_value="fixture"), \
                patch.object(board.http.client, "HTTPConnection") as make:
            forge = board.Forge()
            conn = make.return_value
            response = conn.getresponse.return_value
            response.status = 200
            response.read.return_value = b"[]"
            self.assertEqual(forge.request("GET", "/issues"), [])
            make.assert_called_once_with("127.0.0.1", 3001, timeout=30)
            self.assertEqual(conn.request.call_args.args[1], "/api/v1/repos/osos/osos/issues")
            response.headers.get_all.return_value = ["session=example; Path=/git/; HttpOnly"]
            response.read.return_value = b'<input name="_csrf" value="example">'
            forge.login()
            _, path, payload, headers = conn.request.call_args.args
            self.assertEqual(path, "/user/login")
            self.assertEqual(headers["Cookie"], "session=example")
            self.assertEqual(parse_qs(payload.decode())["_csrf"], ["example"])
            self.assertNotIn("Authorization", headers)
            response.status = 302
            with self.assertRaises(ValueError):
                forge.request("GET", "/issues")
            self.assertEqual(make.call_count, 4)

    def test_screen_before_writes(self):
        r = self.rows[0]
        for bad in ["/home/example", "fixture.invalid", "127.0.0.1", "localhost",
                    "https://ososcience.duckdns.org/account/", "/account/", "user@example",
                    "W" + "LF", "sk-fake", "api_key", "private key", "<!-- hidden -->"]:
            with self.subTest(value=bad), self.assertRaises(ValueError):
                board.apply(self.api, [r, dict(r, id="OTHER", why=bad)])
        with patch.object(board.privacy_scan, "scan", return_value=1), self.assertRaises(ValueError):
            board.apply(self.api, [r])
        for extra in [dict(links=["I-072", "../private.md"]), dict(id="bad marker"),
                      dict(extra="unexpected"), dict(status="typo"), dict(id="W" + "LF")]:
            with self.assertRaises(ValueError):
                board.apply(self.api, [dict(r, **extra)])
        self.assertFalse(self.api.writes)
        with patch.object(board, "INVENTORY") as source:
            source.read_text.return_value = board.dump([r]) + "# /home/example\n"
            with self.assertRaises(ValueError):
                board.inventory()

    def test_screen_export_and_use_as_plan_baseline(self):
        r = self.rows[0]
        board.apply(self.api, [r])
        target = MagicMock()
        target.with_suffix.return_value.is_symlink.return_value = False
        board.export(self.api, target)
        saved = target.with_suffix.return_value.write_text.call_args.args[0]
        self.assertNotIn("fixture-only", saved)
        self.assertEqual(yaml.safe_load(saved)[0]["number"], 1)
        target.read_text.return_value = saved
        with redirect_stdout(StringIO()) as out:
            board.plan([r], target)
            board.plan([dict(r, status="done")], target)
        self.assertEqual(out.getvalue().count("Update OPEN-BOARD"), 1)
        for key in ("title", "body"):
            target.reset_mock()
            with patch.dict(self.api.issues[0], {key: self.api.issues[0][key] + "/account/"}):
                with self.assertRaises(ValueError):
                    board.export(self.api, target)
            target.with_suffix.return_value.write_text.assert_not_called()


if __name__ == "__main__":
    unittest.main()
