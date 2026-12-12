#!/usr/bin/env python3
"""Prototype for docs/DESIGN-2026-12-12-CONNECTIONS.md (tickets C2, K2): the neighbourhood picture of one record, as plain SVG.
Not part of the build. Reads the newest api/graph-views.json snapshot, writes static HTML files next to this script.
By claude-fable-5-2 (AI), 2026-12-12. A design sketch: the sector rules below are data in the real thing (site/map/views.yml)."""
import glob, html, json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
SNAP = sorted(glob.glob(os.path.join(ROOT, "site/_build/snapshots/*/api/graph-views.json")))[-1]
D = json.load(open(SNAP, encoding="utf-8"))
N = {n["id"]: n for n in D["nodes"]}
KIND = {k["id"]: k for k in D["kinds"]}
REL = {r["type"]: r for r in D["relations"]}
HUB_KINDS = {"area", "person", "infrastructure", "persona"}      # in the real thing: `hub: true` on the kind
# lens = which link words go to which sector; (type, direction seen from the centre) -> sector
LENS = {
  "record": {"up": [("serves", "out"), ("depends-on", "out"), ("led-to", "in"), ("answers", "out"), ("meets", "out")],
             "down": [("implements", "in"), ("led-to", "out"), ("delivers", "in"), ("depends-on", "in"), ("answers", "in")],
             "labels": {"up": "Why", "down": "What came of it", "side": "Linked"}},
  "knowledge": {"up": [("branch", "out")], "down": [("branch", "in")],
                "start": [("prerequisite", "out")], "end": [("prerequisite", "in")],
                "labels": {"up": "Part of", "down": "Inside it", "start": "Learn first", "end": "Opens the way to", "side": "Used by"}},
}
def neighbours(cid, lens):
    sect = {}
    for a, t, b in D["edges"]:
        if cid not in (a, b) or a == b: continue
        o, d = (b, "out") if a == cid else (a, "in")
        if o not in N or N[o]["kind"] in HUB_KINDS: continue
        s = next((k for k in ("up", "down", "start", "end") if (t, d) in LENS[lens].get(k, [])), "side")
        sect.setdefault(s, [])
        if o not in [x for v in sect.values() for x, _ in v]:
            sect[s].append((o, (REL.get(t, {}).get(d) or t)))
    return sect
def short(t, n=22):
    return t if len(t) <= n else t[:n - 1].rstrip() + "…"
def svg(cid, lens, W, H, cap=4):
    sect = neighbours(cid, lens); cx, cy = W / 2, H / 2; R = min(W, H) / 2 - 46
    arcs = {"up": (-150, -30), "down": (30, 150), "start": (160, 200), "end": (-20, 20), "side": None}
    pos = {}; out = []; over = {}
    side = sect.get("side", [])
    if lens == "record":            # Linked goes to both flanks
        half = (len(side[:cap]) + 1) // 2
        groups = [("up", sect.get("up", [])), ("down", sect.get("down", [])), ("sideA", side[:cap][:half]), ("sideB", side[:cap][half:])]
        arcs.update({"sideA": (160, 200), "sideB": (-20, 20)}); over["side"] = max(0, len(side) - cap)
    else:
        groups = [(k, sect.get(k, [])) for k in ("up", "down", "start", "end")]
    for s, items in groups:
        if s in ("up", "down", "start", "end"): over[s] = max(0, len(items) - cap); items = items[:cap]
        a0, a1 = arcs[s]
        for i, (o, word) in enumerate(items):
            ang = math.radians(a0 + (a1 - a0) * ((i + .5) / len(items)))
            pos[o] = (cx + R * math.cos(ang) * (1.15 if s in ("sideA", "sideB", "start", "end") else 1), cy + R * math.sin(ang) * .92, s, word)
    ids = set(pos)
    for a, t, b in D["edges"]:                      # links among the neighbours: what a list cannot show
        if a in ids and b in ids:
            out.append('<line class="among" x1="%.0f" y1="%.0f" x2="%.0f" y2="%.0f"/>' % (pos[a][0], pos[a][1], pos[b][0], pos[b][1]))
    for o, (x, y, s, word) in pos.items():
        out.append('<line class="ln %s" x1="%.0f" y1="%.0f" x2="%.0f" y2="%.0f"/>' % (s[:4], cx, cy, x, y))
    for o, (x, y, s, word) in pos.items():
        n = N[o]; k = KIND.get(n["kind"], {}); hue = k.get("hue", 220)
        dashed = ' stroke-dasharray="3 3"' if n.get("stage") in (None, "proposed", "open") and n["kind"] != "topic" else ""
        out.append('<a href="#%s" class="nd" tabindex="0"><title>%s: %s (%s)</title><circle cx="%.0f" cy="%.0f" r="13" fill="hsl(%s 45%% 42%%)"%s/>'
                   '<text class="mk" x="%.0f" y="%.0f">%s</text><text class="lb" x="%.0f" y="%.0f">%s</text></a>'
                   % (html.escape(o), html.escape(word), html.escape(n["title"]), html.escape(k.get("label", n["kind"])), x, y, hue, dashed,
                      x, y + 4, html.escape(k.get("mark", "?")), x, y + 27, html.escape(short(n["title"]))))
    c = N[cid]
    out.append('<circle class="ctr" cx="%.0f" cy="%.0f" r="20"/><text class="mk big" x="%.0f" y="%.0f">%s</text>' % (cx, cy, cx, cy + 5, html.escape(KIND.get(c["kind"], {}).get("mark", "?"))))
    lab = LENS[lens]["labels"]
    cap_xy = {"up": (cx, 14), "down": (cx, H - 6), "start": (8, cy - R * .5), "end": (W - 8, cy - R * .5), "side": (8, cy - R * .45)}
    for s, (x, y) in cap_xy.items():
        if s in lab and (sect.get(s)):
            more = " · more below" if over.get(s) else ""
            anchor = "middle" if s in ("up", "down") else ("start" if s in ("start", "side") else "end")
            out.append('<text class="cap" text-anchor="%s" x="%.0f" y="%.0f">%s%s</text>' % (anchor, x, y, lab[s].upper(), more))
    return '<svg viewBox="0 0 %d %d" width="%d" height="%d" role="img" aria-label="Picture of what is connected to %s. The same links are listed below.">%s</svg>' % (W, H, W, H, html.escape(c["title"]), "".join(out))
CSS = """
:root{--bg:#faf9f6;--fg:#1c2430;--mut:#5d6675;--line:#8a93a3;--why:#c2562c;--down:#2e8b62;--card:#fff;--bd:#d8dbe2}
.dark{--bg:#14181f;--fg:#e8ebf0;--mut:#a3acba;--line:#6c7686;--why:#ef8a5f;--down:#58c093;--card:#1c222b;--bd:#343c49}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.4 system-ui,sans-serif;padding:12px}
h1{font-size:19px;margin:0 0 4px}p{margin:0 0 10px;color:var(--mut)}
.box{background:var(--card);border:1px solid var(--bd);border-radius:12px;padding:8px;display:inline-block;max-width:100%}
svg{max-width:100%;height:auto;display:block}
.ln{stroke:var(--line);stroke-width:1.5}.ln.up{stroke:var(--why)}.ln.down{stroke:var(--down)}
.among{stroke:var(--line);stroke-width:1;opacity:.45;stroke-dasharray:2 3}
.mk{fill:#fff;font-size:11px;text-anchor:middle;font-weight:600}.mk.big{font-size:14px}
.lb{fill:var(--fg);font-size:10.5px;text-anchor:middle}.cap{fill:var(--mut);font-size:9.5px;letter-spacing:.06em}
.ctr{fill:var(--fg)}.dark .mk.big{fill:#14181f}.ctr+.mk.big{fill:var(--bg)}
.nd:focus circle,.nd:hover circle{stroke:var(--fg);stroke-width:3}
"""
def page(name, cid, lens, W, H, dark=False, rtl=False):
    c = N[cid]
    body = '<h1>%s</h1><p>%s</p><div class="box">%s</div>' % (html.escape(c["title"]), html.escape(c.get("sentence", "")), svg(cid, lens, W, H))
    open(os.path.join(HERE, name), "w", encoding="utf-8").write(
        '<!doctype html><html lang="en" dir="%s"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Prototype: connections</title><style>%s</style><body class="%s">%s</body></html>'
        % ("rtl" if rtl else "ltr", CSS, "dark" if dark else "", body))
for dark in (False, True):
    t = "dark" if dark else "light"
    page("record-375-%s.html" % t, "osos/I-012", "record", 343, 300, dark)
    page("record-1366-%s.html" % t, "osos/I-012", "record", 420, 340, dark)
    page("topic-375-%s.html" % t, "research/cognitive-load", "knowledge", 343, 300, dark)
    page("topic-1366-%s.html" % t, "topic/open-science", "knowledge", 420, 340, dark)
page("record-375-rtl.html", "osos/I-012", "record", 343, 300, False, True)
print("written from", os.path.relpath(SNAP, ROOT))
