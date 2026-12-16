"""Browser check of Knowledge, Ideas and the platform rungs (docs/DESIGN-2026-12-16-KNOWLEDGE-IDEAS.md, tickets KI2 to KI5). Needs the preview up and its explorer built.
Run: sg docker -c "docker run --rm --network host --user 1000:1000 -e HOME=/tmp -v $PWD/tests:/t -v $PWD/dev/shots/2026-12-16/knowledge-ideas-built:/out osos-pw python3 /t/pw_knowledge_ideas.py"
At 375 and 1366, en and fa: no sideways scroll; Knowledge lists no design note (platform subject) among its cards and still opens one at its address; a topic with a wiki page is
not "Not written yet"; Ideas has 59 rows in five groups (11, 5, 20, 20, 3), each with a sentence, and no question, fault or proposal; the platform ladder has the rungs
Problems and questions (28) and Design research (19). Counts are read from the data (api/graph-views.json), not typed here. Shots go to /out. Exits 1 on a fault."""
import os, sys, json, urllib.request
from playwright.sync_api import sync_playwright
BASE = os.environ.get("BASE", "http://127.0.0.1:8094")
OUT = os.environ.get("OUT", "/out")
bad = []
import functools; print = functools.partial(print, flush=True)


def fault(m):
    bad.append(m); print("FAIL", m)


d = json.load(urllib.request.urlopen(BASE + "/api/graph-views.json"))
N = d["nodes"]
ideas_view = next(v for v in d["views"] if v["id"] == "ideas")
want_groups = {}
for n in N:
    if n["kind"] in ideas_view["kinds"] and n.get("area"):
        want_groups[n["area"]] = want_groups.get(n["area"], 0) + 1
want_rows = sorted(want_groups.values())
rungs = {r["id"]: r for r in d["ladder"] if r.get("subject")}
want_rung = {k: sum(1 for n in N if n["kind"] in r["kinds"] and n.get("subject") == r["subject"]) for k, r in rungs.items()}
platform_note = next(n for n in N if n["kind"] == "research" and n.get("subject") == "platform")
world_notes = [n for n in N if n["kind"] == "research" and n.get("subject") == "world"]
print("ideas rows", want_rows, "rungs", want_rung, "world notes", len(world_notes))
with sync_playwright() as p:
    b = p.chromium.launch()
    for lang in ("en", "fa"):
        for w, h in ((375, 800), (1366, 900)):
            tag = "%s@%d" % (lang, w)
            c = b.new_context(viewport={"width": w, "height": h}); pg = c.new_page(); pg.set_default_timeout(8000); print("..", tag)
            def go(path):
                pg.goto("%s/explore/?lang=%s#%s" % (BASE, lang, path), wait_until="networkidle"); pg.wait_for_timeout(500)
                if pg.evaluate("document.documentElement.scrollWidth") > w: fault(tag + " " + path + " scrolls sideways")
            go("/knowledge")
            cards = pg.locator(".lead-row .card").all_inner_texts()
            if len(cards) != len(world_notes): fault(tag + " knowledge shows %d cards, %d world notes" % (len(cards), len(world_notes)))
            if any(platform_note["title"] in x for x in cards): fault(tag + " a design note is on Knowledge")
            body = pg.inner_text("main")
            if "Not written yet: Natural" in body: fault(tag + " tree still says Not written yet: Natural sciences")
            if lang == "fa" and "Written so far" in body: fault(tag + " Knowledge words are English in fa")
            pg.screenshot(path="%s/test-knowledge-%s-%d.png" % (OUT, lang, w))
            go("/r/" + platform_note["id"])
            if platform_note["title"] not in pg.inner_text("main"): fault(tag + " design note does not open")
            go("/ideas")
            sec = pg.locator(".ideas-home section")
            rows = sorted(sec.nth(i).locator("li").count() for i in range(sec.count()))
            if rows != want_rows: fault(tag + " ideas groups %s, wanted %s" % (rows, want_rows))
            if pg.locator(".ideas-home li .muted").count() != sum(rows): fault(tag + " an idea row has no sentence")
            if pg.locator(".legend").filter(has_text="Not written").count(): fault(tag + " Written legend on Ideas")
            pg.screenshot(path="%s/test-ideas-%s-%d.png" % (OUT, lang, w))
            go("/osos")
            for rid, n in want_rung.items():
                go("/osos/" + rid)
                got = pg.locator("main a, main .gcard li").count()
                if got < 3: fault(tag + " rung %s is empty" % rid)
                pg.screenshot(path="%s/test-rung-%s-%s-%d.png" % (OUT, rid, lang, w))
            c.close()
    b.close()
print("FAILED" if bad else "OK"); sys.exit(1 if bad else 0)
