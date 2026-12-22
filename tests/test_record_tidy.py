"""Read-only graph checks and private HTTP journeys in memory. No real accounts."""
import copy
from collections import Counter
from datetime import datetime, timedelta, timezone
import os
import re
import unittest
from unittest.mock import patch

import test_record_edit as base
import test_record_reshape as reshape
import record_tidy as ui
import tidy_queue as tidy
import ideas

NOW = datetime(2026, 12, 22, tzinfo=timezone.utc)
AREA = ui.URL + "=education"
BRANCH = "Proposed for a child of a record you maintain"


def item(title, kind="idea", **kw):
    return dict(title=title, kind=kind, level="world", area="education") | kw


class Checks(unittest.TestCase):
    def actions(self, items, links=()):
        before = copy.deepcopy(items)
        rows = tidy.checks(items, NOW, links=links)
        self.assertEqual(items, before)
        return {(s.key, s.action) for queue in rows.values() for s in queue}

    def test_world_and_open_roots_and_transitive_placement(self):
        items = dict(root=item("Open", "problem", level="open-science"),
                     world=item("World", "problem"), idea=item("Fix", addresses=["world"]),
                     child=item("Detail", parent="idea"), lost=item("Lost"),
                     project=item("Study", "project", works_on=["idea"]),
                     paper=item("Result", "paper", reports_on=["project"]),
                     question=item("Where?", "question", asked_about=["paper"]))
        self.assertEqual(self.actions(items), {("lost", "move")})

    def test_exact_age_and_links_in_both_directions(self):
        old = NOW - timedelta(days=30)
        items = dict(young=item("Young", created=old+timedelta(seconds=1)),
                     old=item("Old", created=old, parent="young"),
                     unknown=item("No date"), target=item("Target", "problem", created=old),
                     linked=item("Source", created=old, addresses=["target"]))
        actions = self.actions(items)
        self.assertEqual({k for k, op in actions if op == "link"}, {"old"})
        self.assertNotIn(("old", "link"), self.actions(items, [("target", "old")]))

    def test_related_items_have_links_but_still_need_a_place(self):
        created = NOW - timedelta(days=31)
        items = dict(one=item("First", created=created, related=["two"]),
                     two=item("Second", created=created))
        self.assertEqual(self.actions(items), {("one", "move"), ("two", "move")})

    def test_flat_children_and_grouping(self):
        items = {"top": item("Branch", "problem")}
        for n in range(20):
            items[str(n)] = item(str(n), "problem", parent="top")
        self.assertFalse(self.actions(items))
        items["extra"] = item("Extra", "problem", parent="top")
        self.assertEqual(self.actions(items), {("top", "split")})
        items["detail"] = item("Detail", "problem", parent="extra")
        self.assertFalse(self.actions(items))

    def test_same_sentence_across_areas_without_fuzzy_merges(self):
        items = dict(a=item("A public library"), b=item(" A  PUBLIC library.", area="science"),
                     c=item("A library"), d=item("A public library?", "question"))
        rows = tidy.checks(items, NOW)
        duplicates = [(area, s.key, s.other) for area, queue in rows.items() for s in queue if s.action == "merge"]
        self.assertEqual(duplicates, [("science", "b", "a")])

    def test_retype_matches_intake_and_body(self):
        items = {str(n): item(title, "problem") for n, title in enumerate(
            ("We need a teacher", "A platform for learning", "An AI that teaches", "Many cannot read"))}
        items.update(body=item("Paywalls", "problem", body="WE NEED better access."),
                     ok=item("We need access"))
        self.assertEqual({k for k, op in self.actions(items) if op == "retype"}, {"0", "1", "2", "body"})

    def test_real_graph_and_existing_ai_reasons(self):
        report = tidy.report()
        self.assertGreaterEqual(report["checked"], 169)
        rows = [s for q in report["areas"].values() for s in q]
        self.assertTrue(any(s["label"] == tidy.AI_LABEL and s["model"] and s["reason"] for s in rows))
        self.assertTrue(all(s["reason"] for s in rows))

    def test_human_link_decisions_override_drafts(self):
        items = {"osos/I-111": item("Title", addresses=["problem/a", "problem/b", "problem/c"])}
        decisions = [dict(idea="I-111", problem=k, state=v) for k,v in (("a","accepted"), ("b","rejected"))]
        with patch("idea_links.load", return_value=decisions):
            self.assertEqual([s.other for s in tidy.proposed_links(items)], ["problem/c"])

    def test_exact_english_preview_coverage_and_no_placement(self):
        import test_browse_previews as browse
        from tools import proposals
        # The editor and the static builder both have a proposals module.
        with patch.dict("sys.modules", proposals=proposals):
            outputs, rows, files = browse.fixture()
        graph = tidy.graph_items()
        cards = browse.preview.public_cards(graph, rows, [], [], {})
        groups, branches = browse.preview.placements(graph, cards)
        expected = set().union(*(group[None] for group in groups.values()))
        self.assertEqual(Counter(graph[k]["kind"] for k in expected),
                         dict(idea=43, question=3, project=10))
        before = copy.deepcopy(graph)
        drafts = list(tidy.link_drafts(graph, {}))
        self.assertEqual(graph, before)
        self.assertEqual(Counter(s.key for s in drafts), Counter(expected))
        data = ideas.load("site/map/link-suggestions.yml")
        self.assertEqual(len(data["suggestions"]), len(expected))
        self.assertEqual(data["label"], tidy.AI_LABEL)
        public = str(files["graph-views"]) + str(outputs)
        self.assertNotIn(tidy.AI_LABEL, public)
        for s in drafts:
            with self.subTest(key=s.key):
                row = graph[s.key]
                self.assertEqual(s.relation, browse.preview.FIELDS[row["kind"]])
                self.assertTrue(ui.record_maintenance.public(s.reason))
                self.assertRegex(s.reason, r'^[^.!?]*“[^“”]+”[^.!?]*\.$')
                quote, = re.findall("“([^”]+)”", s.reason)
                self.assertTrue(any(quote in text for text in row["wording"]))
                self.assertNotIn(s.reason, public)
                if s.other:
                    self.assertIn(s.other, cards)
                    self.assertEqual(graph[s.other]["kind"], "problem")
                    self.assertFalse(s.new_problem)
                else:
                    self.assertTrue(ui.record_maintenance.public(s.new_problem))
                    self.assertNotIn(s.new_problem, public)
                    self.assertTrue(s.reason.startswith("No "))
        report = tidy.report()
        links = [s for q in report["areas"].values() for s in q
                 if s["key"] in expected and s["action"] == "link"]
        self.assertEqual(Counter(s["key"] for s in links), Counter(expected))
        self.assertTrue(all(s["label"] == tidy.AI_LABEL and s["relation"] for s in links))
        for s in links:
            self.assertFalse(s["other"])
            self.assertEqual(bool(s["target"]), not s["new_problem"])
            if s["target"]:
                self.assertEqual(s["target_title"], graph[s["target"]]["title"])
        self.assertEqual(browse.preview.placements(tidy.graph_items(), cards), (groups, branches))

    def test_stale_malformed_or_rejected_drafts_do_not_reappear(self):
        graph = tidy.graph_items()
        data = ideas.load("site/map/link-suggestions.yml")
        draft = next(r for r in data["suggestions"] if r["source"] == "osos/I-002")
        key, target = draft["source"], draft["target"]

        def check(*rows, decisions=None):
            with patch.object(ideas, "load", return_value=dict(data, suggestions=list(rows))):
                return list(tidy.link_drafts(graph, decisions or {}))

        self.assertEqual(len(check(draft)), 1)
        self.assertFalse(check(draft, draft))
        for fields in (dict(relation="works_on"), dict(reason="A “made up” reason."),
                       dict(target="osos/I-005"), dict(target="problem/missing"),
                       dict(target="problem/propaganda"), dict(new_problem="Too many targets")):
            self.assertFalse(check(dict(draft, **fields)))
        self.assertFalse(check(draft, decisions={(key, target): dict(state="rejected")}))
        graph[key]["addresses"] = ["problem/science-background"]
        self.assertFalse(check(draft))


class Queue(reshape.ReshapeFixture):
    def setUp(self):
        super().setUp()
        self.catalogue["tutor"]["versions"][0]["parts"]["title"] = "We need a personal teacher"
        self.cfg["record_owners"]["why"]["topic"] = "open-science"

    def test_private_english_and_recheck_trust(self):
        self.assertEqual(base.Browser(self.handler).send(AREA)[0], 404)
        self.get(self.b, AREA, 403)
        self.assertNotIn(ui.URL, str(self.get(self.b, base.INBOX)))
        self.db.execute("INSERT INTO proposal_credit VALUES(?)", (self.sender,))
        self.assertIn(ui.URL, str(self.get(self.b, base.INBOX)))
        self.assertIn(AREA, str(self.get(self.b, ui.URL)))
        self.assertNotIn(ui.URL, self.b.send(base.INBOX+"?lang=fa")[2])
        self.get(self.b, AREA+"&lang=fa", 404)
        self.get(self.b, ui.URL+"=unknown", 404)
        self.get(self.b, AREA+"&after=1&after=2", 404)
        with patch.dict(os.environ, OSOS_MADE_BY="agent"):
            self.get(self.b, AREA, 403)
        self.db.execute("DELETE FROM proposal_credit")
        self.get(self.b, AREA, 403)
        self.cfg["features"]["record_proposals"] = False
        self.get(self.d, AREA, 404)

    def test_area_filters_and_person_makes_proposal(self):
        doc = self.get(self.d, AREA)
        self.assertIn("We need a personal teacher", doc.text)
        self.assertNotIn("Why", doc.text)
        self.assertIn("Why", self.get(self.d, ui.URL+"=science").text)
        self.assertFalse(doc.select("article form"))
        self.assertEqual(self.d.send(AREA, {"op":"retype"})[0], 404)
        self.assertFalse(self.db.execute("SELECT * FROM intake").fetchall())
        action = next(a for a in doc.select("article") if "changing the kind" in a.text)
        url = action.find("a", string="Start a proposal")["href"]
        self.assertEqual(url, reshape.HOME)
        self.assertIn("Propose a change of kind", self.get(self.d, url).text)
        self.assertFalse(self.db.execute("SELECT * FROM record_changes").fetchall())
        path = self.send()
        self.decide(self.a, path, "tutor")
        self.assertNotIn("We need a personal teacher", self.get(self.d, AREA).text)

    def test_ai_quota_and_links(self):
        note = dict(record="books", version=1, model="local-model", reason="A teacher could help readers.",
                    action="link", target="access")
        self.cfg["record_tidy_suggestions"] = [note, dict(note, version=2), dict(note, target="missing"),
                                                dict(note, reason="<script>"), dict(note, model="")]
        before = self.db.total_changes
        doc = self.get(self.d, AREA)
        self.assertEqual(doc.text.count(tidy.AI_LABEL), 1)
        self.assertIn("local-model", doc.text)
        self.assertIn("Link proposals are closed", doc.text)
        self.assertNotIn("/account/links/", str(doc))
        self.cfg["features"]["record_links"] = True
        doc = self.get(self.d, AREA)
        self.assertEqual(self.db.total_changes, before)
        url = doc.select_one('a[href*="target=access"]')["href"]
        self.assertIn("Send to maintainer", self.get(self.d, url).text)
        self.assertFalse(self.db.execute("SELECT * FROM intake").fetchall())
        self.db.execute("INSERT INTO paper_blocks VALUES(?,?)", (self.steward, "record:access"))
        self.assertNotIn(tidy.AI_LABEL, self.get(self.d, AREA).text)

    def test_real_graph_binding_only_enrolled_endpoints(self):
        owners = self.cfg["record_owners"]
        owners["books"]["placement_id"] = "osos/I-073"
        owners["access"]["placement_id"] = "problem/science-hard-to-understand"
        doc = self.get(self.d, AREA)
        self.assertIn(tidy.AI_LABEL, doc.text)
        self.assertNotIn("I-073", str(doc))
        self.assertNotIn("problem/science-", str(doc))
        owners["access"]["private"] = True
        self.assertNotIn(tidy.AI_LABEL, self.get(self.d, AREA).text)

    def test_dismiss_is_reversible_and_only_a_person_proposes(self):
        owners = self.cfg["record_owners"]
        owners["books"]["placement_id"] = "osos/I-002"
        owners["access"]["placement_id"] = "problem/ideas-get-lost"
        owners["training"]["placement_id"] = "taiwan-join"
        owners["tutor"]["placement_id"] = "problem/taking-part-between-elections"
        owners["why"]["placement_id"] = "qa/what-is-propaganda"
        owners["language"]["placement_id"] = "problem/science-background"
        before = self.db.total_changes
        doc = self.get(self.d, AREA)
        self.assertEqual(doc.text.count(tidy.AI_LABEL), 2)
        self.assertIn("Link proposals are closed", doc.text)
        self.assertNotIn("I-002", str(doc))
        self.cfg["features"]["record_links"] = True
        for path, key, target, rel in ((AREA, "books", "access", "addresses"),
                                        (AREA, "training", "tutor", "works-on"),
                                        (ui.URL+"=science", "why", "language", "asked-about")):
            doc = self.get(self.d, path)
            url = ui.record_links.pages.address(key) + "&new&target=" + target
            row = doc.find("a", href=url).find_parent("article")
            self.assertIn(ui.record_links.RELATIONS[rel][2], row.text)
            hidden = self.get(self.d, row.find("a", string="Dismiss from this view")["href"])
            self.assertFalse(hidden.find("a", href=url))
            self.assertEqual(hidden.text.count(tidy.AI_LABEL), doc.text.count(tidy.AI_LABEL)-1)
            self.assertEqual(hidden.find("a", string="Show dismissed suggestions")["href"], path)
            form = self.get(self.d, url).select_one(f'input[name=relation][value="{rel}"]').find_parent("form")
            self.assertFalse(form.select_one("textarea[name=why]").text)
        self.assertEqual(self.db.total_changes, before)
        fields = {e["name"]: e["value"] for e in form.select("input[type=hidden]")}
        code, _, body = self.d.send(form["action"], dict(fields, relation=rel, why=base.WHY, location="Opening"))
        self.assertEqual(code, 303, body[:300])
        self.assertEqual(self.db.execute("SELECT source,target,relation,why FROM record_links").fetchall(),
                         [(key, target, rel, base.WHY)])
        self.assertNotIn(tidy.AI_LABEL, self.get(self.d, path).text)

    def test_title_only_and_accepted_elsewhere(self):
        self.cfg["record_owners"]["books"]["placement_id"] = "osos/I-032"
        self.cfg["features"]["record_links"] = True
        with patch.object(ui.record_intake, "opened", return_value=set()):
            doc = self.get(self.d, AREA)
            self.assertIn("Upfront costs", doc.text)
            self.assertIn("New problem proposals are closed", doc.text)
            self.assertNotIn("/account/links/", str(doc))
        with patch.object(ui.record_intake, "opened", return_value={"problem"}):
            doc = self.get(self.d, AREA)
            self.assertIn("?raise=problem", doc.find("a", string="Propose a new problem")["href"])
        self.assertFalse(self.db.execute("SELECT * FROM intake").fetchall())
        self.db.execute("""INSERT INTO intake(ticket,uid,project,kind,created,first,state,payload)
            VALUES('edge',?,'*','record-link',1,0,'screened','{}')""", (self.writer,))
        self.db.execute("""INSERT INTO record_links(source,target,relation,state,
            origin_source,origin_target,uid,ticket,why,location,sent,proposer)
            VALUES('books','access','addresses','accepted','books','access',?,'edge',?,'Evidence',1,'Alder')""",
                        (self.writer, base.WHY))
        self.assertNotIn(tidy.AI_LABEL, self.get(self.d, AREA).text)

    def test_only_unique_enrolled_endpoints_without_a_released_subject(self):
        owners = self.cfg["record_owners"]
        owners["books"]["placement_id"] = "osos/I-002"
        owners["access"]["placement_id"] = "problem/ideas-get-lost"
        owners["language"]["placement_id"] = "problem/ideas-get-lost"
        self.assertNotIn(tidy.AI_LABEL, self.get(self.d, AREA).text)
        self.cfg["record_owners"] = copy.deepcopy(owners)
        self.cfg["record_owners"]["language"].pop("placement_id")
        link = dict(source="books", target="language", relation="addresses")
        with patch.object(ui, "released_links", return_value=[link]):
            self.assertNotIn(tidy.AI_LABEL, self.get(self.d, AREA).text)
        self.cfg["record_owners"] = copy.deepcopy(self.cfg["record_owners"])
        self.assertIn(tidy.AI_LABEL, self.get(self.d, AREA).text)
        owners = self.cfg["record_owners"]
        owners["access"]["wlf_text"] = True
        self.assertNotIn(tidy.AI_LABEL, self.get(self.d, AREA).text)

    def test_withheld_and_closed_items(self):
        for key, flag in zip(("books", "tutor", "language", "training", "access", "why"),
                             ("blind", "wlf_text", "private", "discussion_excluded", "withdrawn", "hidden")):
            self.cfg["record_owners"][key][flag] = True
        self.assertFalse(self.get(self.d, AREA).select("article"))
        self.assertFalse(self.get(self.d, ui.URL+"=science").select("article"))

    def test_cached_queue_rechecks_accepted_links_and_routes(self):
        old = (datetime.now(timezone.utc) - timedelta(days=31)).isoformat()
        for key in ("books", "access"):
            self.catalogue[key]["created"] = old
        self.assertEqual(self.get(self.d, AREA).text.count("30 days"), 2)
        self.db.execute("""INSERT INTO intake(ticket,uid,project,kind,created,first,state,payload)
            VALUES('edge',?,'*','record-link',1,0,'screened','{}')""", (self.writer,))
        self.db.execute("""INSERT INTO record_links(source,target,relation,state,
            origin_source,origin_target,uid,ticket,why,location,sent,proposer)
            VALUES('books','access','addresses','open','books','access',?,'edge',?,'Evidence',1,'Alder')""",
                        (self.writer, base.WHY))
        self.assertEqual(self.get(self.d, AREA).text.count("30 days"), 2)
        self.db.execute("UPDATE record_links SET state='accepted'")
        self.assertNotIn("30 days", self.get(self.d, AREA).text)
        self.db.execute("INSERT INTO record_routes VALUES('tutor',?,NULL,NULL)", (reshape.OLD,))
        self.assertNotIn("We need", self.get(self.d, AREA).text)

    def test_released_links_do_not_mutate_reviewed_entries(self):
        self.catalogue["books"]["addresses"] = ["language"]
        self.catalogue["access"]["created"] = "2024-01-01T00:00:00Z"
        link = dict(source="books", target="access", relation="addresses")
        before = copy.deepcopy(self.catalogue)
        with patch.object(ui, "released_links", return_value=[link]):
            self.assertNotIn("30 days", self.get(self.d, AREA).text)
        self.assertEqual(before, self.catalogue)

    def test_bounded_pages_and_merge_switch(self):
        for n in range(1100):
            key = "books" + str(n)
            self.catalogue[key] = self.catalogue["books"]
            self.cfg["record_owners"][key] = dict(author=self.writer, topic="education")
        doc = self.get(self.d, AREA)
        self.assertEqual(len(doc.select("article")), 20)
        url = doc.select_one("a[rel=next]")["href"]
        self.assertNotIn("Compare for a merge", self.get(self.d, url).text)
        self.cfg["features"]["record_merge"] = True
        with patch.object(tidy, "checks", side_effect=AssertionError):
            for _ in range(55):
                doc = self.get(self.d, url)
                url = doc.select_one("a[rel=next]")["href"]
        self.assertIn("Compare for a merge", doc.text)
        self.assertIn("Start a proposal", doc.text)

    def test_merge_and_split_closed_then_open(self):
        self.catalogue["access"]["versions"][0]["parts"]["title"] = "We need a personal teacher"
        for n in range(21):
            key = "leaf" + str(n)
            self.catalogue[key] = dict(base.entry("problem", key), parent="tutor")
            self.cfg["record_owners"][key] = dict(author=self.writer, topic="open-science")
        doc = self.get(self.d, AREA)
        self.assertEqual(doc.text.count("Merge and split proposals are closed."), 2)
        self.cfg["features"]["record_merge"] = True
        doc = self.get(self.d, AREA)
        self.assertIn(reshape.HOME+"&split", [a["href"] for a in doc.select("article a")])

    def test_current_parent_sees_retype_without_draft_or_vote(self):
        self.catalogue["tutor"]["parent"] = "access"
        path = self.send()
        doc = self.get(self.c, base.INBOX)
        self.assertIn(BRANCH, doc.text)
        self.assertIn("Retype", doc.text)
        self.assertNotIn(reshape.WHY, doc.text)
        self.assertNotIn(path, str(doc))
        self.get(self.c, path, 404)
        self.cfg["record_owners"]["access"]["author"] = self.writer
        self.assertNotIn(BRANCH, self.get(self.c, base.INBOX).text)

    def test_current_parent_sees_move_new_parent_votes(self):
        self.catalogue["tutor"]["parent"] = "access"
        self.catalogue["language"].pop("parent")
        self.cfg["record_owners"]["language"]["author"] = self.steward
        path = self.send("move", parent="language")
        self.assertIn(BRANCH, self.get(self.c, base.INBOX).text)
        self.get(self.c, path, 404)
        self.assertIn("Move", self.get(self.d, base.INBOX).text)
        self.decide(self.d, path, "language")
        self.decide(self.a, path, "tutor")
        self.assertNotIn(BRANCH, self.get(self.c, base.INBOX).text)


if __name__ == "__main__":
    unittest.main()
