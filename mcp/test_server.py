#!/usr/bin/env python3
"""Tests for the OSOS MCP server. Run inside the image with the built site mounted at /data:
  docker run --rm -v <repo>/site/_build/html:/data:ro osos-mcp python test_server.py
"""
import json
import os
import sys
import unittest

from starlette.testclient import TestClient

import server

H = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream", "MCP-Protocol-Version": "2025-11-25"}
INIT = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}}}


class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx = TestClient(server.build_app())
        cls.c = cls.ctx.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.ctx.__exit__(None, None, None)

    def rpc(self, method, params=None, headers=None):
        r = self.c.post("/mcp", headers=headers or H, json={"jsonrpc": "2.0", "id": 7, "method": method, "params": params or {}})
        return r

    def tool(self, name, args):
        r = self.rpc("tools/call", {"name": name, "arguments": args})
        self.assertEqual(r.status_code, 200, r.text)
        res = r.json()["result"]
        return res.get("isError"), res["content"][0]["text"]

    def ok(self, name, args):
        err, text = self.tool(name, args)
        self.assertFalse(err, text)
        return json.loads(text)

    def test_initialize(self):
        r = self.c.post("/mcp", headers=H, json=INIT).json()["result"]
        self.assertEqual(r["serverInfo"]["name"], "osos")
        self.assertIn("AI-drafted", r["instructions"].replace("AI drafted", "AI-drafted"))
        self.assertIn("cite", r["instructions"].lower())

    def test_tools(self):
        tools = self.rpc("tools/list").json()["result"]["tools"]
        self.assertEqual(len(tools), 11)
        for t in tools:
            self.assertTrue(t["annotations"]["readOnlyHint"], t["name"])
            self.assertFalse(t["annotations"]["openWorldHint"], t["name"])
            self.assertGreater(len(t["description"]), 80)

    def test_search(self):
        r = self.ok("search", {"query": "translation"})
        self.assertGreaterEqual(r["count"], 1)
        self.assertTrue(all(x["url"].startswith("https://ososcience.duckdns.org/en/") for x in r["results"]))
        fa = self.ok("search", {"query": "ترجمه", "lang": "fa"})
        self.assertGreaterEqual(fa["count"], 1)
        self.assertIn("/fa/", fa["results"][0]["url"])

    def test_records(self):
        r = self.ok("get_record", {"id": "D-001"})
        self.assertEqual(r["type"], "decision")
        self.assertTrue(r["url"].endswith("/en/records/osos/D-001/"))
        self.assertGreaterEqual(self.ok("list_records", {"type": "decision"})["count"], 24)
        self.assertGreaterEqual(self.ok("list_records", {"type": "Q"})["count"], 16)
        self.assertTrue(self.ok("list_records", {"project": "wlf"})["count"] >= 0)
        d = self.ok("get_record", {"id": "D-014"})
        for k in ("Decision", "Context", "Options considered", "Reasons", "How it was decided", "Consequences", "Status history", "Links"):
            self.assertIn(k, d["fields"], k)
        self.assertIn("Supersedes or revisits", d["fields"])

    def test_history_nav_prov_levels_projects(self):
        h = self.ok("get_history", {"slug": "roadmap"})
        self.assertGreaterEqual(h["version_count"], 2)
        n = self.ok("get_navigation", {"slug": "wlf-paper"})
        self.assertGreaterEqual(len(n["breadcrumb"]), 2)
        self.assertTrue(n["tabs"])
        p = self.ok("get_provenance", {"slug": "roadmap"})
        self.assertIn("human_reviewed", p)
        self.assertTrue(p["prompt_url"].startswith("https://"))
        self.assertGreaterEqual(len(self.ok("list_levels", {})["levels"]), 5)
        self.assertGreaterEqual(len(self.ok("list_projects", {})["projects"]), 2)

    def test_idea_map(self):
        r = self.ok("related", {"id": "wlf-propaganda"})
        slugs = [x["to"]["id"] for x in r["outgoing"]] + [x["from"]["id"] for x in r["incoming"]]
        self.assertIn("explaining-propaganda", slugs)
        self.assertIn("collaborative-editor", slugs)
        self.assertTrue(all(x["to"]["url"].startswith("https://") for x in r["outgoing"]))
        d = self.ok("related", {"id": "D-013"})
        self.assertIn("osos/I-010", [x["to"]["id"] for x in d["outgoing"]])
        self.assertEqual(d["item"]["id"], "osos/D-013")
        lst = self.ok("idea_map", {})
        self.assertGreaterEqual(len(lst["views"]), 10)
        v = self.ok("idea_map", {"view": "projects"})
        self.assertGreaterEqual(len(v["nodes"]), 5)
        self.assertGreaterEqual(len(v["links"]), 7)
        a = self.ok("idea_map", {"view": "all"})
        self.assertLessEqual(len(a["nodes"]), 30)
        self.assertTrue(all(n["audience"] in ("general", "feature") for n in a["nodes"] if n["kind"] != "project"))
        # knowledge graph: works, topics, bugs, case studies, proposals
        self.assertIn("work/kermani2023mahsaamini", [x["to"]["id"] for x in r["outgoing"]])
        t = self.ok("related", {"id": "topic/propaganda"})
        self.assertEqual(t["item"]["kind"], "topic")
        self.assertIn("topic/computational-propaganda", [x["from"]["id"] for x in t["incoming"]])
        b = self.ok("related", {"id": "bug/manipulation"})
        self.assertIn("topic/digital-democracy", [x["from"]["id"] for x in b["incoming"] if x["type"] == "addresses"])
        self.assertIn("topic/democracy", [x["to"]["id"] for x in b["outgoing"] if x["type"] == "affects"])
        c = self.ok("related", {"id": "case/vtaiwan"})
        self.assertIn("topic/digital-democracy", [x["to"]["id"] for x in c["outgoing"] if x["type"] == "case-of"])
        pr = self.ok("related", {"id": "proposal/wlf-labelling"})
        self.assertIn("proposal/wlf-research-methodology", [x["to"]["id"] for x in pr["outgoing"]])
        for view in ("topics", "proposals", "works"):
            self.assertTrue(self.ok("idea_map", {"view": view})["nodes"], view)
        err, _ = self.tool("related", {"id": "no-such-thing"})
        self.assertTrue(err)
        err, _ = self.tool("idea_map", {"view": "nope"})
        self.assertTrue(err)

    def test_scoped_record(self):
        r = self.ok("get_record", {"id": "wlf-propaganda/P-001"})
        self.assertEqual(r["id"], "wlf-propaganda/P-001")
        self.assertTrue(r["url"].endswith("/en/records/wlf-propaganda/P-001/"))
        self.assertEqual(self.ok("get_record", {"id": "osos/d-013"})["id"], "D-013")

    def test_errors_and_slug_safety(self):
        for slug in ("../../etc/passwd", "nope", "a b"):
            err, text = self.tool("get_page", {"slug": slug})
            self.assertTrue(err, slug)

    def test_resources(self):
        r = self.rpc("resources/read", {"uri": "osos://levels"}).json()["result"]["contents"][0]["text"]
        self.assertIn("easy", r)
        r = self.rpc("resources/read", {"uri": "osos://page/en/roadmap"}).json()["result"]["contents"][0]["text"]
        self.assertIn("https://ososcience.duckdns.org/en/roadmap/", r)
        self.assertEqual(len(self.rpc("resources/read", {"uri": "osos://records"}).json()["result"]["contents"]), 1)

    def test_origin(self):
        body = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
        self.assertEqual(self.c.post("/mcp", headers={**H, "Origin": "https://evil.example"}, json=body).status_code, 403)
        self.assertEqual(self.c.post("/mcp", headers={**H, "Origin": "https://ososcience.duckdns.org.evil.example"}, json=body).status_code, 403)
        for o in ("https://ososcience.duckdns.org", "http://localhost:5173", "http://127.0.0.1:8000"):
            self.assertEqual(self.c.post("/mcp", headers={**H, "Origin": o}, json=body).status_code, 200, o)

    def test_methods_paths_body(self):
        self.assertEqual(self.c.get("/mcp").status_code, 405)
        self.assertEqual(self.c.post("/other", json={}).status_code, 404)
        self.assertEqual(self.c.post("/mcp", headers=H, content=b"a" * 70000).status_code, 413)

    def test_rate_limit_and_proxy_trust(self):
        g = server.Guard(lambda *a: None, limit=5)
        scope = {"client": ("203.0.113.9", 1)}
        # untrusted peer: X-Forwarded-For ignored
        self.assertEqual(g.client_ip(scope, {b"x-forwarded-for": b"1.2.3.4"}), "203.0.113.9")
        # trusted proxy: use forwarded address
        self.assertEqual(g.client_ip({"client": ("127.0.0.1", 1)}, {b"x-forwarded-for": b"1.2.3.4"}), "1.2.3.4")
        res = [g.allowed("a") for _ in range(8)]
        self.assertEqual(res, [True] * 5 + [False] * 3)
        self.assertTrue(g.allowed("b"))

    def test_truncation(self):
        s = server.out({"text": "x" * 500000, "url": "u"})
        self.assertLessEqual(len(s.encode()), server.MAX_RESPONSE)
        d = json.loads(s)
        self.assertTrue(d["truncated"])
        self.assertIn("truncated", d["text"])


if __name__ == "__main__":
    if not os.path.isdir(os.path.join(server.DATA, "en")):
        sys.exit("No built site at %s: mount site/_build/html there." % server.DATA)
    unittest.main(verbosity=2)
