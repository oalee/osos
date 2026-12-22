"""tools/records.py: the loader and the check of schema/record.schema.json and schema/rules.yml. AI draft, not reviewed by a person.
Run: python3 -m unittest tests.test_records"""
import copy, json, os, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import jsonschema  # noqa: E402
from osos_records import loader, rules  # noqa: E402

GOOD = {"id": "osos/I-900", "kind": "idea", "scope": "osos", "title": "A test idea", "sentence": "One short sentence.", "status": "proposed",
        "audience": "general", "date": "2026-12-16", "lang": "en", "provenance": {"by": "ai", "model": "claude-sonnet-5-5"},
        "area": "platform", "extra": {"outside_platform": True}}
AREA = {"id": "area/platform", "kind": "area", "scope": "area", "title": "The platform"}
WAY = {"id": "way/w-1", "kind": "way", "scope": "way", "title": "A way", "status": "untested"}
GOOD_LINKS = [("osos/I-900", "serves", "way/w-1")]       # a bank idea serves a way and has an area (tools/ideas.py)


def store_with(*recs, links=()):
    s = loader.Store()
    links = list(links) + GOOD_LINKS
    for r in recs:
        s.records[r["id"]] = copy.deepcopy(r)
        s.where[r["id"]] = ("test.yml", 1)
    for a, t, b in links:
        s.links.append({"from": a, "type": t, "to": b, "by": None, "note": None, "file": "test.yml", "line": 2, "origin": "graph.yml links"})
    return s


def mine(out, rid):
    return [d for d in out if d.id == rid]


class T(unittest.TestCase):
    def test_schema_is_valid(self):
        jsonschema.Draft202012Validator.check_schema(rules.load_schema())

    def test_good_record_passes(self):
        out, _ = rules.validate(store_with(GOOD, AREA, WAY))
        self.assertEqual(mine(out, GOOD["id"]), [])

    def test_bad_records_fail(self):
        cases = [
            ("status not in the list", dict(GOOD, status="done"), "enum status"),
            ("no title", {k: v for k, v in GOOD.items() if k != "title"}, "required title"),
            ("unknown kind", dict(GOOD, kind="thing"), "enum kind"),
            ("sentence too long", dict(GOOD, sentence="x" * 141), "maxLength sentence"),
            ("ai without model", dict(GOOD, provenance={"by": "ai"}), None),
            ("bad id", dict(GOOD, id="I-900"), "pattern id"),
        ]
        for name, rec, sub in cases:
            out, _ = rules.validate(store_with(rec, AREA, WAY))
            got = mine(out, rec["id"])
            self.assertTrue(got, name)
            if sub:
                self.assertIn(sub, [d.sub for d in got], name)

    def test_missing_date_lang_provenance_is_a_note_not_a_disagreement(self):
        rec = {k: v for k, v in GOOD.items() if k not in ("date", "lang", "provenance")}
        out, notes = rules.validate(store_with(rec, AREA, WAY))
        self.assertEqual(mine(out, rec["id"]), [])
        self.assertIn(rec["id"], notes["missing date"][1])

    def test_link_table(self):
        other = dict(GOOD, id="osos/I-901")
        topic = {"id": "topic/x", "kind": "topic", "scope": "topic", "title": "X"}
        out, _ = rules.validate(store_with(GOOD, other, topic, AREA, WAY, links=[(GOOD["id"], "about", "topic/x"), (GOOD["id"], "about", other["id"]),
                                                                       (GOOD["id"], "relates-to", "osos/I-999")]))
        types = [(d.type, d.msg.split(" ")[0]) for d in mine(out, GOOD["id"])]
        self.assertIn(("link-table", "about"), types)          # about must point to a topic
        self.assertIn(("link-dangling", "dangling"), types)    # no such record
        self.assertEqual(len([t for t in types if t[0] == "link-table"]), 1)   # the good about link passes

    def test_real_files_load(self):
        s = loader.load_all()
        self.assertGreater(len(s.records), 500)
        self.assertIn("osos/I-048", s.records)
        self.assertIn("project/osos", s.records)
        out, _ = rules.validate(s)
        world = "problems/ai-open-science"
        self.assertEqual(s.record_links(world)[0]["type"], "relates-to")
        self.assertEqual(s.record_links(world)[0]["to"], "problems/science-hard-to-check")
        for idea, target in (("I-074", "ai-claims"), ("I-075", "ai-failures"), ("I-076", "ai-open-science")):
            pid = "problems/" + target
            self.assertFalse(mine(out, pid))
            self.assertEqual(s.records[pid]["area"], "ai")
            self.assertEqual(s.records[pid]["extra"]["facts"], [])
            links = [l for l in s.record_links("osos/" + idea) if l["type"] == "addresses"]
            self.assertEqual([l["to"] for l in links], [pid])
            self.assertTrue(links[0]["note"].startswith("Proposed"))
        # what the old checks already guarantee must hold here too
        for t in ("link-type", "link-dangling", "link-self", "duplicate-id", "missing-in-graph", "missing-in-decisions", "kind-audience-differs"):
            self.assertEqual([d for d in out if d.type == t], [], t)
        for d in out:
            self.assertTrue(d.file and d.file != "?", d)

    def test_rules_file_matches_the_code(self):
        r = rules.load_rules()
        from importlib import import_module
        idea_map = import_module("idea_map")
        self.assertEqual(list(r["link_types"]), list(idea_map.LINK_TYPES))
        self.assertEqual(r["reserved_slugs"], list(idea_map.RESERVED))
        enum = rules.load_schema()["$defs"]["link"]["properties"]["type"]["enum"]
        self.assertEqual(enum, list(idea_map.LINK_TYPES))
        words = {w for b in rules.load_schema()["allOf"] for w in (b["then"].get("properties", {}).get("status", {}).get("enum") or [])}
        for w in idea_map.RECORD_STATUS + idea_map.PROJECT_STATUS + idea_map.WAY_STATUS + idea_map.OUTCOMES:
            self.assertIn(w, words)

    def test_old_checks_still_pass(self):
        import subprocess
        for cmd in (["tools/ideas.py", "--check"], ["tools/check_views_data.py"], ["tools/problems.py", "--check"], ["tools/idea_map.py", "--check"]):
            r = subprocess.run([sys.executable, "-W", "ignore"] + cmd, cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, cmd + [r.stdout[-300:], r.stderr[-300:]])


if __name__ == "__main__":
    unittest.main()
