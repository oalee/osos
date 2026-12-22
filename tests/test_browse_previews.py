"""Offline comparison build. Run python3 -B tests/test_browse_previews.py."""
import json
from pathlib import Path
import re
import sqlite3
import sys
import unittest
from unittest import mock

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from build_hooks import browse_previews as preview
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
        cls.pages = {url: BeautifulSoup(text, "html.parser") for url, text in outputs.items()
                     if url not in ("/en/_app/browse-preview.css", "/en/_app/browse-preview.js")}

    def test_only_english_noindex_previews(self):
        for url, doc in self.pages.items():
            self.assertRegex(url, r"^/en/(ideas|projects|questions)-preview/")
            self.assertEqual(doc.select_one("meta[name=robots]")["content"], "noindex")
            self.assertFalse(doc.select("link[rel=alternate]"))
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
        allowed = expected | self.pages.keys()
        allowed.update(p["url"] for p in self.files["papers"]["papers"].values())
        allowed.update(f'/en/problems/{d["id"]}/' for _, d in problems.problems())
        for doc in self.pages.values():
            for a in doc.select("main a"):
                self.assertIn(a["href"], allowed)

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
            cards = self.pages[f"/en/{kind}s-preview/"].select(".root")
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
            kind = path.split("/")[2].removesuffix("s-preview")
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
            doc = self.pages[f"/en/{kind}s-preview/"]
            self.assertEqual([x.get_text() for x in doc.select(".root h3")], [c[0] for c in problems.CARDS])
            self.assertEqual(len(doc.select(".filters select")), 3)
            self.assertIn(preview.HEADINGS[kind], doc.get_text())
        doc = self.pages["/en/ideas-preview/"]
        section = doc.select_one('a[href="/en/problems/science-hard-to-understand/"]').find_parent("section")
        self.assertIn("personal teacher", section.get_text())
        unlinked = doc.find(string=re.compile("^No link yet")).find_parent("section")
        self.assertEqual(len(unlinked.select("li")), 3)
        self.assertIn("All " + unlinked["data-count"], unlinked.select_one(".all").get_text())
        self.assertIn("The platform", unlinked.select_one(".breakdown").get_text())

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
