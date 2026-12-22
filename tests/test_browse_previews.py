"""Offline directory build. Run python3 -B tests/test_browse_previews.py."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sqlite3
import sys
import unittest
from unittest import mock

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from build_hooks import browse_previews as preview
import fa_check
import ideas
import items_index
import problems
import project_pages
import scale_build
import scale_live
import scale_places
import tidy_queue


def fixture():
    """Use the English graph and public projections without a staging directory."""
    errors = []
    views = ideas.Graph(errors).build()
    if errors:
        raise AssertionError(errors)
    papers = problems.load(ROOT / "site/map/papers.yml")
    for path in (ROOT / "site/projects").glob("*/paper.yml"):
        papers[path.parent.name] = problems.load(path)
    questions = {}
    for slug, paper in papers.items():
        paper.setdefault("title", next(n["title"] for n in views["nodes"] if n["id"] == slug))
        paper.setdefault("url", f"/en/papers/{slug}/")
        paper["project"] = f"/en/projects/{slug}/"
        for item in paper["questions"]:
            key = item["slug"]
            q = questions.setdefault(key, dict(papers=[], url=f"/en/questions/research/{key}/"))
            if "title" in item:
                q["title"] = item["title"]
            q["papers"].append((slug, item))
    projects, _, topics = project_pages.build_rows()
    doors = {r["s"]: dict(home=r["u"]) for r in projects if r["k"] == "project"}
    files = {"graph-views": views, "papers": dict(papers=papers, questions=questions),
             "projects-rows": dict(rows=projects, topics=topics), "doors": dict(projects=doors)}
    dist = Path("/fixture")
    read = Path.read_text

    def reader(path, *args, **kwargs):
        if path.is_relative_to(dist) and path.name == "index.html":
            return f'<main id="main">Finder {path.parent.name}</main>'
        if path.parent == dist / "api":
            return json.dumps(files[path.stem], default=str)
        return read(path, *args, **kwargs)

    is_file = Path.is_file
    paper_pages = {dist / p["url"].strip("/") / "index.html" for p in papers.values()}

    def exists(path):
        return path in paper_pages or is_file(path)

    outputs = {}

    def write(folder, url, text):
        if folder != dist or url in outputs:
            raise AssertionError(url)
        outputs[url] = text

    with mock.patch.object(Path, "read_text", reader), mock.patch.object(items_index, "write", write), \
            mock.patch.object(preview.shutil, "rmtree", side_effect=AssertionError):
        rows = []
        classic, _ = items_index.collect(dist, rows)
        files["items"] = problems.live_items(classic)
        with mock.patch.object(Path, "is_file", exists):
            preview.build(dist)
            rows.extend(scale_build.paper_rows(dist, doors))
        rows.extend(scale_build.project_rows(files["projects-rows"], doors, {}))
    return outputs, rows, files


class Browse(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        outputs, cls.rows, cls.files = fixture()
        cls.outputs = outputs
        cls.pages = {url: BeautifulSoup(text, "html.parser") for url, text in outputs.items()
                     if url.startswith("/en/") and 'class="levels browse-preview"' in text}

    def test_promoted_pages_and_nested_redirects(self):
        for url, doc in self.pages.items():
            name = url.split("/")[2]
            base = f"/en/{name}/"
            suffix = url.removeprefix(base).removeprefix("by-subject/")
            old = BeautifulSoup(self.outputs[f"/en/{name}-preview/" + suffix], "html.parser")
            self.assertEqual(old.select_one("meta[name=robots]")["content"], "noindex")
            self.assertEqual(old.select_one("link[rel=canonical]")["href"], url)
            self.assertEqual(old.select_one("meta[http-equiv=refresh]")["content"], "0; url=" + url)
            self.assertEqual(old.a["href"], url)
            self.assertFalse(doc.select("meta[name=robots]"))
            self.assertNotIn("Preview", doc.get_text())
            self.assertIn("AI draft", doc.footer.get_text())
            if url == base:
                self.assertEqual(doc.select_one("link[rel=alternate]")["href"], f"/fa/{name}/")
            self.assertNotRegex(doc.get_text(), r"\b[A-Z]-\d+|/home/|/tmp/|site/map/")
            self.assertNotIn("q-022/", str(doc))
            self.assertFalse(doc.select("form, [href*='/edit']"))
            self.assertLessEqual(len(doc.select("section")), 20)
            for ul in doc.select("main ul"):
                self.assertLessEqual(len(ul.select("li")), 20)

    def test_public_destinations_and_coverage(self):
        expected = {r["url"] for r in self.rows if r["kind"] in preview.FIELDS and scale_build.project(r)}
        targets = {a["href"] for doc in self.pages.values() for a in doc.select("main li a")}
        self.assertEqual(targets, expected)
        self.assertIn("/en/ideas/i-073/", targets)
        self.assertNotIn("/en/ideas/i-073/", {r["url"] for r in self.files["items"]})
        allowed = expected | self.pages.keys() | {preview.finder_url(f"/en/{k}s/") for k in preview.FIELDS}
        allowed.update(p["url"] for p in self.files["papers"]["papers"].values())
        allowed.update(f'/en/problems/{d["id"]}/' for _, d in problems.problems())
        for doc in self.pages.values():
            for a in doc.select("main a"):
                path, _, fragment = a["href"].partition("#")
                self.assertIn(path, allowed)
                if fragment:
                    self.assertIsNotNone(self.pages[path].find(id=fragment))

    def listed(self, path):
        found = []
        visited = set()
        while path:
            self.assertNotIn(path, visited)
            visited.add(path)
            page = self.pages[path]
            found.extend(x["href"] for x in page.select("main li a"))
            after = page.select_one("a[rel=next]")
            path = after["href"] if after else None
        self.assertEqual(len(set(found)), len(found))
        return set(found)

    def test_counted_links_match_distinct_results_across_pages(self):
        for doc in self.pages.values():
            for a in doc.select(".root, a.all, .breakdown a"):
                count = int(re.search(r"\d+", (a.select_one(".counts") or a).get_text())[0])
                self.assertEqual(len(self.listed(a["href"])), count, a["href"])

    def test_group_headers_and_root_cards_match_part_of(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        graph = preview.idea_map.placement_graph(preview.idea_map.load_graph(), [])
        places = scale_places.Places(graph, {})
        scale_build.compile_index(db, self.rows, places=places)
        # Independently walk down problem branches, never through subjects.
        for kind, field in preview.FIELDS.items():
            cards = self.pages[f"/en/{kind}s/"].select(".root")
            for root, card in zip(preview.ROOTS, cards, strict=True):
                branch = {root}
                while children := {k for k in places.cards if graph[k].get("parent") in branch} - branch:
                    branch.update(children)
                expected = {c.url for k, c in places.cards.items()
                            if graph[k]["kind"] == kind and branch.intersection(graph[k].get(field, ()))}
                self.assertEqual(self.listed(card["href"]), expected, (kind, root))


        def facet(kind, part):
            params = dict(kind=kind, part=part)
            page = scale_live.query(db, params)
            count = page["total"]
            urls = set()
            while True:
                urls.update(r["url"] for r in page["rows"])
                if not page.get("next"):
                    break
                page = scale_live.query(db, dict(params, cursor=page["next"]))
            self.assertEqual(len(urls), count)
            return urls

        for path, doc in self.pages.items():
            kind = path.split("/")[2].removesuffix("s")
            for group in doc.select("section.area"):
                link = group.select_one("h3 a")
                part = link["href"] if link else "unlinked"
                all_link = group.select_one("a.all")
                urls = (self.listed(all_link["href"]) if all_link else
                        {a["href"] for a in group.select("li a")})
                if not all_link:
                    self.assertEqual(len(urls), len(group.select("li")))
                self.assertEqual(group.select_one("h3 span").text, f"({len(urls)})")
                self.assertEqual(urls, facet(kind, part), (kind, part))
            for root, card in zip(problems.ROOTS, doc.select(".root")):
                self.assertEqual(self.listed(card["href"]), facet(kind, f"/en/problems/{root}/"))

    def test_common_frame_and_large_groups(self):
        for kind in preview.FIELDS:
            doc = self.pages[f"/en/{kind}s/"]
            self.assertEqual([x.get_text() for x in doc.select(".root h3")], [c[0] for c in problems.CARDS])
            self.assertEqual(len(doc.select(".filters select")), 3)
            self.assertIn(preview.HEADINGS[kind], doc.get_text())
            self.assertIn("No link yet", doc.get_text())
        doc = self.pages["/en/ideas/"]
        section = doc.select_one('a[href="/en/problems/science-hard-to-understand/"]').find_parent("section")
        self.assertIn("personal teacher", section.get_text())
        unlinked = doc.find(string=re.compile("^No link yet")).find_parent("section")
        self.assertEqual(len(unlinked.select("li")), 3)
        self.assertIn("All " + unlinked["data-count"], unlinked.select_one(".all").get_text())
        self.assertIn("The platform", unlinked.select_one(".breakdown").get_text())

    def test_problem_counts_follow_screened_links(self):
        doc = BeautifulSoup(self.outputs["/en/problems/"], "html.parser")
        self.assertIn("AI draft", doc.footer.get_text())
        self.assertNotIn("Preview", doc.get_text())
        self.assertFalse(doc.select("meta[name=robots]"))
        self.assertEqual(len(doc.select("[data-state]")), 6)
        self.assertTrue(doc.select_one("#area-platform a"))
        self.assertNotRegex(str(doc), r"WLF|P-001|I-073|personal-learning-at-scale|/home/")
        for i, (slug, card) in enumerate(zip(problems.ROOTS, doc.select(".root"), strict=True)):
            self.assertEqual(card["href"], f"/en/problems/{slug}/")
            totals = [int(x.text.split()[0]) for x in card.select(".counts span")]
            for index, name in enumerate(("ideas", "projects"), 1):
                target = self.pages[f"/en/{name}/"].select(".root")[i]["href"]
                self.assertEqual(totals[index], len(self.listed(target)))

    def test_ai_world_branch_and_explicit_proposals(self):
        direct = {"ai-claims": "i-074", "ai-failures": "i-075", "ai-open-science": "i-076"}
        graph = preview.idea_map.placement_graph(preview.idea_map.load_graph(), [])
        world = graph["problem/ai-open-science"]
        self.assertNotIn("parent", world)
        self.assertEqual(world["related"], ["problem/science-hard-to-check"])
        for slug, idea in direct.items():
            self.assertEqual(graph["problem/" + slug]["level"], "world")
            self.assertEqual(graph["osos/" + idea.upper()]["addresses"], ["problem/" + slug])
        for lang in ("en", "fa"):
            index = BeautifulSoup(self.outputs[f"/{lang}/problems/"], "html.parser")
            self.assertEqual({a["href"] for a in index.select("#area-ai li a")},
                             {f"/{lang}/problems/{slug}/" for slug in direct})
            ideas_page = BeautifulSoup(self.outputs[f"/{lang}/ideas/"], "html.parser")
            for slug, idea in direct.items():
                heading = ideas_page.select_one(f'h3 a[href="/{lang}/problems/{slug}/"]')
                group = heading.find_parent("section")
                expected = direct.values() if slug == "ai-open-science" else [idea]
                self.assertEqual({a["href"] for a in group.select("li a")},
                                 {f"/{lang}/ideas/{key}/" for key in expected})
        self.assertTrue(self.listed("/en/ideas/by-subject/science-hard-to-check/").isdisjoint(
            {f"/en/ideas/{key}/" for key in direct.values()}))

    def test_farsi_and_original_finders(self):
        for name in ("problems", "ideas", "questions", "projects"):
            for lang in ("en", "fa"):
                base = f"/{lang}/{name}/"
                if lang == "fa" and name == "projects":
                    self.assertNotIn(base, self.outputs)
                    continue
                page = self.outputs[base]
                finder = preview.finder_url(base)
                self.assertIn(f"Finder {name}", self.outputs[finder])
                self.assertIn(f'location.replace("{finder}"+location.search+location.hash)', page)
                self.assertIn(f'href="{finder}"', page)
                if lang == "fa":
                    doc = BeautifulSoup(page, "html.parser")
                    self.assertEqual(doc.html["dir"], "rtl")
                    self.assertEqual([x.text for x in doc.select(".root h3")], list(problems.CARD_LABELS_FA))
                    self.assertIn(problems.words("fa")["foot"]["note"], doc.footer.text)
                    self.assertTrue(doc.select(".root p wbr"))
                    first = next(d for _, d in problems.problems() if d["id"] == problems.ROOTS[0])
                    self.assertEqual(doc.select_one(".root p").text, first.get("card_fa") or first["summary_fa"])
                    self.assertTrue(all(a["href"].startswith("/fa/") for a in doc.select(".root")))
                    self.assertTrue(doc.select('li a[href^="/fa/"]'))
        self.assertNotIn("/en/questions/page/2/", self.outputs)
        self.assertIn("/en/questions/by-subject/page/2/", self.outputs)
        self.assertIn("هنوز پیوندی ندارد", self.outputs["/fa/ideas/"])

    def test_farsi_audit_including_paginated_groups(self):
        for url, page in self.outputs.items():
            if url.startswith("/fa/") and 'class="levels' in page:
                report = fa_check.check(page)
                self.assertFalse(report["counts"], (url, report))
        for script in ("browse-preview", "problems-preview"):
            js = self.outputs[f"/en/_app/{script}.fa.js"]
            self.assertNotIn("Show fewer", js)
            self.assertIn("toLocaleString('fa')", js)

    def test_late_problem_doors(self):
        existing = "/en/problems/study/"
        late = "/en/problems/project-issue/"
        data = {"projects": {"research": {}, "osos": {}}, "index": {existing: "research"},
                "door_of": {existing: "problems"}}
        rows = [dict(kind="problem", url=existing, project=[]),
                dict(kind="problem", url=late, project=["research"])]
        with mock.patch.object(Path, "is_file", return_value=True), \
                mock.patch.object(Path, "read_text", return_value=json.dumps(data)), \
                mock.patch.object(items_index, "write") as write:
            items_index.problem_doors(Path("/fixture"), rows)
        result = json.loads(write.call_args.args[2])
        self.assertEqual(result["index"], {existing: "research", late: "research", "/en/problems/browse/": "osos"})
        self.assertEqual(result["door_of"], dict.fromkeys(result["index"], "problems"))

    def test_saved_filters_and_fragment_navigation(self):
        node = os.environ.get("NODE") or shutil.which("node")
        if not node:
            self.skipTest("Node unavailable")
        routes = []
        for lang in ("en", "fa"):
            for name in ("ideas", "problems", "questions", "projects"):
                base = f"/{lang}/{name}/"
                if base not in self.outputs:
                    continue
                page = BeautifulSoup(self.outputs[base], "html.parser")
                script = next(s.string for s in page.select("script") if "restoreFinder" in s.text)
                routes.append([script, preview.finder_url(base)])
        check = """
const assert = require("node:assert/strict")
const vm = require("node:vm")
for (const [source, finder] of JSON.parse(require("node:fs").readFileSync(0))) {
  const events = {}
  let dest
  const location = {search: "", hash: "", replace: url => dest = url}
  const document = {getElementById: id => ["main", "area-platform"].includes(id)}
  vm.runInNewContext(source, {location, document, addEventListener: (key, fn) => events[key] = fn})
  events.DOMContentLoaded()
  assert.equal(dest, undefined)
  location.hash = "#area-platform"
  events.hashchange()
  assert.equal(dest, undefined)
  for (const [search, hash] of [["", "#pg-osos"], ["", "#row-2"], ["?group=problem&needs=check", ""],
                                ["?area=science&area=education&tab=help&page=2", "#row-4"]]) {
    Object.assign(location, {search, hash})
    events.DOMContentLoaded()
    assert.equal(dest, finder + search + hash)
  }
}
"""
        subprocess.run([node, "-e", check], input=json.dumps(routes), text=True, check=True)

    def test_graph_queue_includes_children_with_no_subject(self):
        graph = preview.idea_map.placement_graph(preview.idea_map.load_graph(), [])
        missing = {key for key, row in graph.items()
                   if row["kind"] in preview.FIELDS and not row.get(preview.FIELDS[row["kind"]])}
        self.assertTrue(any(graph[k].get("parent") for k in missing))
        report = tidy_queue.report()
        checks = [s["key"] for group in report["areas"].values() for s in group
                  if s["action"] == "link" and not s["other"]]
        for key in missing:
            self.assertEqual(checks.count(key), 1, key)

    def test_all_four_roots_require_four_explicit_links(self):
        graph = {root: dict(kind="problem") for root in preview.ROOTS}
        for kind, field in preview.FIELDS.items():
            graph[kind] = dict(kind=kind, **{field: preview.ROOTS})
            graph[kind + "-child"] = dict(kind=kind, parent=kind, area="science", topic="science")
            graph[kind + "-three"] = dict(kind=kind, parent=kind, **{field: preview.ROOTS[:3]})
        groups, branches = preview.placements(graph, graph)
        common = set.intersection(*branches.values())
        self.assertEqual(common, set(preview.FIELDS))
        for kind, field in preview.FIELDS.items():
            self.assertEqual(set(graph[kind][field]), set(preview.ROOTS))
            self.assertEqual(groups[kind][None], {kind + "-child"})

    def test_only_problem_ancestry_rolls_up(self):
        root = preview.ROOTS[1]
        graph = {root: dict(kind="problem"), "world": dict(kind="problem"),
                 "language": dict(kind="problem", parent=root),
                 "teacher": dict(kind="idea", addresses=[root, "language"]),
                 "narrow": dict(kind="idea", parent="teacher"),
                 "research": dict(kind="project", works_on=["narrow", "world"]),
                 "paper": dict(kind="paper", reports_on=["research"]),
                 "question": dict(kind="question", asked_about=["paper", "teacher"]),
                 "direct": dict(kind="question", asked_about=["language"]),
                 "also": dict(kind="project", works_on=["language", "language"]),
                 "other": dict(kind="idea", addresses=["world"]),
                 "unknown": dict(kind="idea", project="research"),
                 "hidden": dict(kind="idea", addresses=[root])}
        groups, branches = preview.placements(graph, dict.fromkeys(graph.keys() - {"hidden"}))
        self.assertEqual(branches[root], {"teacher", "direct", "also"})
        self.assertEqual(groups["idea"][None], {"unknown", "narrow"})
        self.assertEqual(groups["idea"]["language"], {"teacher"})
        self.assertEqual(groups["question"]["paper"], {"question"})
        self.assertEqual(groups["project"]["world"], {"research"})

    def test_twenty_and_twenty_one(self):
        pages = list(preview.pages("/group/", list(range(20))))
        self.assertEqual(len(pages), 1)
        self.assertFalse(pages[0][2])
        first, second = preview.pages("/group/", list(range(21)))
        self.assertIn(second[0], first[2])
        self.assertIn(first[0], second[2])
        self.assertEqual(second[1], [20])


if __name__ == "__main__":
    unittest.main()
