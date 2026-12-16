#!/usr/bin/env python3
"""The home page in English and Farsi (Landing V3, docs/DESIGN-2026-12-12-LANDING-V3.md). Called by tools/landing.py.

One picture: "Open science" in the middle (with what the schools share), the five schools of thought around it, each with its own
drawing and a line to the middle. Choosing one shows what it asks for, how OSOS does it and why (the implementations of its
principle record, site/map/principles.yml), and the ideas for it. Above it: the name, the vision (the objective record), the plain
opening and the video.

All words come from site/landing.yml (v3), the drawings from tools/landing_art.py, the video from the landing's own rule (first
allowed stem of the language), the ideas and the areas from the graph of this build (api/graph-views.json), the case question from
the lead project's case file. Styles and behaviour: shell/landing-v3.css and shell/landing-v3.js.
shell/index.html and shell/index.fa.html are copies written by `python3 tools/landing_v3.py --shell` (without the video and the
ideas, which only a build knows); the build writes the full page over them."""
import html, json, os, re, shutil, sys
import yaml
from landing_art import art

E = lambda s: html.escape(str(s), quote=True)


def scene_times(vid_dir, stem):
    """start of each scene of a video, in seconds: a scene starts where the captions pause for more than 1.3 s (the scenes are
    cut with a breath between them; inside a scene the captions follow each other)"""
    try:
        cues = re.findall(r"(\d+):(\d+):(\d+\.\d+) --> (\d+):(\d+):(\d+\.\d+)", open(os.path.join(vid_dir, stem + ".vtt"), encoding="utf-8").read())
    except OSError:
        return []
    sec = lambda h, m, s: int(h) * 3600 + int(m) * 60 + float(s)
    out, prev = [], None
    for c in cues:
        a, b = sec(*c[:3]), sec(*c[3:])
        if prev is None or a - prev > 1.3:
            out.append(round(a, 1))
        prev = b
    return out


def clock(sec, t):
    s = "%d:%02d" % (int(sec) // 60, int(sec) % 60)
    return s.translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")) if t["dir"] == "rtl" else s


def links(s):
    return "".join('<a class="v3-link" href="%s">%s</a>' % (E(l["href"]), E(l["text"])) for l in s.get("links") or [])


def watch(s, t, times):
    n = s.get("scene")
    if not times or not n or n > len(times):
        return ""
    return '<button type="button" class="v3-watch" data-t="%s"><span aria-hidden="true">&#9654;</span> %s <span class="v3-clock">%s</span></button>' % (
        times[n - 1], E(t["watch_part"]), clock(times[n - 1], t))


def ideas(s, G, t, shown):
    """the ideas of the areas that belong to this school (site/landing.yml `areas`): up to two titles, one area after the other,
    the furthest along first, none shown twice on the page; then one link per area to all of its ideas. Read from the graph of
    this build; nothing is shown without it. The records are English: other languages mark them."""
    if not G or not s.get("areas"):
        return ""
    used = shown | ({i["id"] for i in (principle(s, G) or {}).get("implementations") or []} if t.get("impl_h") else set())   # not twice in one panel
    nodes = G["nodes"]; track = G.get("track") or []
    who = next((n for n in nodes if n["kind"] == "person" and n.get("author")), None) or next((n for n in nodes if n["kind"] == "person"), None)
    areas = [a for a in (next((n for n in nodes if n["id"] == "area/" + k), None) for k in s["areas"]) if a]
    rank = lambda n: -(track.index(n["stage"]) if n.get("stage") in track else -1)
    pools = [sorted((n for n in nodes if n["kind"] == "idea" and n.get("area") == a["id"].split("/", 1)[1] and n.get("url") and n["id"] not in used),
                    key=lambda n: (rank(n), n["id"])) for a in areas]
    pick = [n for n in (next((n for n in nodes if n["id"] == i and n.get("url")), None) for i in s.get("ideas") or []) if n and n["id"] not in used][:2]
    pools = [[n for n in pl if n not in pick] for pl in pools]
    while len(pick) < 2 and any(pools):
        for pl in pools:
            if pl and len(pick) < 2:
                pick.append(pl.pop(0))
    if not pick or not who:
        return ""
    shown.update(n["id"] for n in pick)
    L = (lambda x: '<span lang="en" dir="ltr">%s</span>' % E(x)) if t["dir"] == "rtl" else E
    li = "".join('<li><a href="%s">%s</a></li>' % (E(n["url"]), L(n["title"])) for n in pick)
    more = " ".join('<a class="v3-link" href="/explore/#/people/%s/area/%s">%s</a>' % (E(who["id"].split("/", 1)[1]), E(a["id"].split("/", 1)[1]), L(a["title"])) for a in areas)
    return '<div class="v3-ideas"><h4>%s</h4><ul>%s</ul><p class="v3-row"><span class="v3-all">%s</span> %s</p></div>' % (E(t["ideas_h"]), li, E(t["ideas_all"]), more)


def principle(s, G):
    return next((n for n in (G or {}).get("nodes", []) if n["id"] == "principle/%s" % s.get("principle")), None) if s.get("principle") else None


def how(s, G, t):
    """how OSOS does it: the implementations of the principle record, each with its why and a link to its record (the records are
    English, so only a page with `impl_h`, the English one, shows them); otherwise the one `here` sentence of site/landing.yml"""
    P = principle(s, G); by = {n["id"]: n for n in (G or {}).get("nodes", [])}
    if t.get("impl_h") and P and P.get("implementations"):
        li = "".join('<li><a href="%s">%s</a><span>%s</span></li>' % (E(by.get(i["id"], {}).get("url") or "/explore/#/r/" + i["id"]), E(i["name"]), E(i["why"])) for i in P["implementations"])
        return '<div class="v3-here v3-impl"><h4>%s</h4><ul>%s</ul></div>' % (E(t["impl_h"]), li)
    return '<p class="v3-here"><b>%s:</b> %s</p>' % (E(t["here"]), E(s["here"]))


def card(s, t, times, G, used):
    """one school: its drawing, what open science asks, how OSOS does it and why, where to see it, its part of the video, the ideas for it"""
    row = links(s) + watch(s, t, times)
    P = principle(s, G)
    paper = ' %s <q lang="en" dir="ltr">%s</q>' % (E(t["paper_says"]), E(P["assumption"])) if P and P.get("assumption") and t.get("paper_says") else ""
    return ('<div class="v3-card"><div class="v3-plate">%s</div><div class="v3-ctext"><h3 class="v3-ct">%s</h3><p class="v3-school xd">%s%s</p>'
            '<p class="v3-ask"><b>%s:</b> %s</p>%s%s%s</div></div>') % (
        art(s["key"], "open", E(s["alt_open"])), E(s["title"]), E(s["school"]), paper, E(t["ask"]), E(s["asks"]), how(s, G, t),
        '<p class="v3-row">%s</p>' % row if row else "", ideas(s, G, t, used))


def more(G, t):
    """the principles that are not schools, and the rules of how we build, behind one quiet line: read from the records (ring)"""
    if not G or not t.get("more_h"):
        return ""
    out = ""
    for ring, h in (("more", t["more_h"]), ("rule", t.get("rules_h"))):
        ps = [n for n in G["nodes"] if n["kind"] == "principle" and n.get("ring") == ring]
        if ps and h:
            out += '<details class="v3-more"><summary>%s</summary><ul>%s</ul></details>' % (E(h), "".join(
                '<li><a href="%s">%s</a><span>%s</span></li>' % (E(n.get("url") or "/explore/#/r/" + n["id"]), E(n["title"]), E(n["sentence"])) for n in ps))
    return out


def vision(G, t):
    """the vision: the sentence of the objective record (the one record of kind goal), never typed here. In another language the
    translation of site/landing.yml is used while it is still the translation of that sentence; otherwise the sentence, marked English.
    "head: part; part; part" is set as the head and one line per part, each linked to where it happens (vision_links, English block)."""
    g = next((n for n in (G or {}).get("nodes", []) if n["kind"] == "goal" and n.get("sentence")), None)
    if not g:
        return ""
    tr = t.get("vision") or {}
    own = t["_lang"] == "en" or (tr.get("of") == g["sentence"] and tr.get("text"))
    text = g["sentence"] if t["_lang"] == "en" else (tr["text"] if own else g["sentence"])
    mark = "" if own else ' lang="en" dir="ltr"'
    head, _, rest = text.partition(":")
    parts = [x.strip() for x in re.split(r"[;\u061b]", rest) if x.strip()]
    if len(parts) < 2:
        return '<p class="v3-vision"%s>%s</p>' % (mark, E(text))
    L = t.get("_vision_links") or []
    item = lambda i, x: '<li><a href="%s">%s</a></li>' % (E(L[i]), E(x)) if len(L) == len(parts) else "<li>%s</li>" % E(x)
    label = '<span class="v3-vision-label">%s</span> ' % E(t["vision_label"]) if t.get("vision_label") else ""
    return '<div class="v3-vision"%s><p>%s%s</p><ul>%s</ul></div>' % (mark, label, E(head.strip()), "".join(item(i, x) for i, x in enumerate(parts)))


def tabs(items, name, label, cls):
    """a tab list (WAI-ARIA tabs pattern) and its panels. items: (key, tab inner html, panel html). Without scripts every panel shows."""
    tl = "".join('<button type="button" role="tab" class="%s-tab %s-%s" id="%s-t-%s" aria-controls="%s-p-%s" aria-selected="%s"%s>%s</button>' % (
        cls, cls, k, name, k, name, k, "true" if i == 0 else "false", "" if i == 0 else ' tabindex="-1"', tab) for i, (k, tab, _) in enumerate(items))
    pn = "".join('<div role="tabpanel" class="%s-panel" id="%s-p-%s" aria-labelledby="%s-t-%s" tabindex="0">%s</div>' % (cls, name, k, name, k, p) for k, _, p in items)
    return '<div class="%s-tabs" role="tablist" aria-label="%s">%s</div>' % (cls, E(label), tl), '<div class="%s-panels">%s</div>' % (cls, pn)


# where the five schools stand around the middle (per cent of the picture; the page mirrors x in right-to-left)
SPOTS = ((50, 14), (83, 39), (70.5, 82), (29.5, 82), (17, 39))


def body(t, video, times, G):
    S = t["schools"]; used = set()
    areas = {s["key"]: s.get("areas") for s in t.get("_areas") or []}
    for s in S:
        s.setdefault("areas", areas.get(s["key"])); s.setdefault("ideas", next((x.get("ideas") for x in t.get("_areas") or [] if x["key"] == s["key"]), None))
    for s in S:
        s.setdefault("principle", next((x.get("principle") for x in t.get("_areas") or [] if x["key"] == s["key"]), None))
    # the first entry is the middle (what the five share): words only, its drawing is in its panel; the others carry their drawing
    tab = lambda s: ('' if s is S[0] else art(s["key"], "open", "")) + '<span class="wh-n">%s</span><span class="wh-s">%s</span>' % (E(s["name"]), E(s["sub"]))
    tl, pn = tabs([(s["key"], tab(s), card(s, t, times, G, used)) for s in S], "wh", t["x_label"], "wh")
    tl = tl.replace('class="wh-tab wh-%s"' % S[0]["key"], 'class="wh-tab wh-hub wh-%s"' % S[0]["key"], 1)
    lines = "".join('<line class="ln-%s" x1="50" y1="50" x2="%s" y2="%s"/>' % (s["key"], x, y) for s, (x, y) in zip(S[1:], SPOTS))
    pic = '<div class="wh-pic"><svg class="wh-lines" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">%s</svg>%s</div>' % (lines, tl)
    ai = '<p class="v3-ai">%s</p>' % E(t["ai"]) if t.get("ai") else ""
    foot = ('<div class="v3-foot"><label class="v3-depth"><input type="checkbox" class="v3-detail"> <span>%s</span></label>'
            '<p class="v3-source">%s <a href="%s" lang="en" dir="ltr">%s</a></p></div>') % (E(t["expert"]), E(t["source"]), E(t["source_href"]), E(t["source_link"]))
    return ('<section class="v3-top"><div class="v3-text"><h1>%s</h1>%s<p class="v3-lead">%s</p>%s<p class="v3-why"><a href="%s">%s <span aria-hidden="true">%s</span></a></p>%s</div>'
            '<div class="v3-video" id="video"><!-- landing-video %s -->%s<!-- /landing-video --></div></section>'
            '<section class="v3-x" id="open-science" aria-labelledby="x-h"><h2 id="x-h">%s</h2><p class="v3-hint">%s</p>'
            '<div class="wh">%s%s</div>%s%s</section>') % (
        t["h1"], vision(G, t), t["lead"], ai, E(t["why"]["href"]), E(t["why"]["text"]), "&lsaquo;" if t["dir"] == "rtl" else "&rsaquo;", problem(t),
        t["_lang"], video + script_link(t), E(t["x_h"]), E(t["x_hint"]), pic, pn, more(G, t), foot)


def problem(t):
    """the first problem OSOS works on (site/landing.yml `problem`): a heading, a short text and its links; nothing when absent"""
    p = t.get("problem")
    if not p:
        return ""
    links = "".join('<li><a href="%s">%s</a></li>' % (E(x["href"]), E(x["text"])) for x in p.get("links") or [])
    return '<div class="v3-problem"><h2>%s</h2><p>%s</p><ul>%s</ul></div>' % (E(p["h"]), E(p["text"]), links)


def doors(t, root, dist):
    """the three doors; a door whose text asks for the case question is filled from the lead project's case file, or left out"""
    out = []
    for d in t["doors"]:
        text, href = d["text"], d["href"]
        if "{question}" in text or "{slug}" in href:
            try:
                slug = json.load(open(os.path.join(dist, "api", "projects-lead.json"), encoding="utf-8"))["lead"]["slug"]
                f = "case.yml" if t["_lang"] == "en" else "case.%s.yml" % t["_lang"]
                q = (yaml.safe_load(open(os.path.join(root, "site/projects", slug, f), encoding="utf-8")) or {}).get("question")
            except (OSError, KeyError, TypeError, ValueError):
                q = None
            if not q:
                continue
            text, href = text.replace("{question}", q), href.replace("{slug}", slug)
        out.append('<li><a class="v3-door" href="%s"><strong>%s</strong><span>%s</span></a></li>' % (E(href), E(d["title"]), E(text)))
    return "".join(out)


def page(lang, t, body_html, doors_html):
    fa = lang != "en"
    quiet = " &middot; ".join('<a href="%s">%s</a>' % (E(q["href"]), E(q["text"])) for q in t.get("quiet") or [])
    other = "en" if fa else "fa"
    return """<!DOCTYPE html>
<html lang="%(lang)s" dir="%(dir)s">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s</title>
<meta name="description" content="%(desc)s">
<!-- The home page (Landing V3, docs/DESIGN-2026-12-12-LANDING-V3.md). GENERATED by tools/landing_v3.py from site/landing.yml: change the
     words there, not here. AI draft%(tr)s, not reviewed by a person. -->
%(font)s<link rel="stylesheet" href="/en/_app/shell.css">
<link rel="stylesheet" href="/en/_app/ladder.css">
<link rel="stylesheet" href="/en/_app/landing-v3.css">
<link rel="alternate" hreflang="%(lang)s" href="/%(lang)s/"><link rel="alternate" hreflang="%(other)s" href="/%(other)s/">
<script>(function(){try{var v=localStorage.getItem('osos.theme');if(v==='light'||v==='dark')document.documentElement.setAttribute('data-theme',v);}catch(e){}})();</script>
</head>
<body>
<link rel="stylesheet" href="/assets/osos-topbar.css"><script src="/assets/osos-topbar.js"></script>
<main class="v3" id="hero" data-landing="3">
%(body)s
<section class="v3-next" aria-labelledby="next-h"><h2 id="next-h">%(next_h)s</h2><ul class="v3-doors">%(doors)s</ul>
<p class="v3-quiet">%(quiet)s</p>
<p class="v3-honest">%(honest)s</p></section>
</main>
<footer class="bar v3-bar"><span class="note"%(notelang)s>%(foot)s</span></footer>
<script src="/en/_app/landing-v3.js" defer></script>
</body>
</html>
""" % dict(lang=lang, dir=t["dir"], title=E(t["title"]), desc=E(t["description"]), other=other, tr=" and AI translation" if fa else "",
           font='<link rel="stylesheet" href="/assets/vazirmatn.css">\n' if fa else "", body=body_html, next_h=E(t["next_h"]), doors=doors_html, quiet=quiet,
           honest=t["honest"], foot=E(t["foot_note"]), notelang=' lang="en" dir="ltr"' if fa else "")


def script_link(t):
    """the line under the video that opens its page: the text it is made from, the pipeline, suggest a change (tools/video_pages.py)"""
    stem = t.get("_stem")
    if not stem or not t.get("script_link"):
        return ""
    base = re.sub(r"-(%s)$" % re.escape(t["_lang"]), "", stem)
    return '<p class="v3-script"><a href="/%s/video/%s/">%s</a></p>' % (t["_lang"], E(base), E(t["script_link"]))


def render(root, dist, cfg, lang, video="", stem=None, vid_dir=None, G=None):
    t = dict(cfg["v3"][lang]); t["_lang"] = lang; t["_areas"] = cfg["v3"]["en"]["schools"]; t["_vision_links"] = cfg["v3"]["en"].get("vision_links")
    t["schools"] = [dict(s) for s in t["schools"]]
    t["_stem"] = stem
    times = scene_times(vid_dir, stem) if stem and vid_dir else []
    return page(lang, t, body(t, video, times, G), doors(t, root, dist) if dist else "")


def build(root, dist, cfg, block, vid_dir):
    """block(lang) -> (html of the landing's video or of its 'not ready' line, stem or None): the landing's own rule.
    Writes DIST/<lang>/index.html for every language of site/landing.yml v3 and removes the design previews of 2026-12-12."""
    try:
        G = json.load(open(os.path.join(dist, "api", "graph-views.json"), encoding="utf-8"))
    except (OSError, ValueError):
        G = None
    made = []
    for lang in cfg["v3"]:
        d = os.path.join(dist, lang)
        if not os.path.isdir(d):
            continue
        video, stem = block(lang)
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(render(root, dist, cfg, lang, video, stem, vid_dir, G))
        made.append("/%s/" % lang)
        for v in "abc":   # the three design previews are not pages of the site
            shutil.rmtree(os.path.join(d, "landing-" + v), ignore_errors=True)
    for f in ("landing-v3.css", "landing-v3.js"):
        shutil.copy(os.path.join(root, "shell", f), os.path.join(dist, "en/_app", f))
    return made


if __name__ == "__main__":
    ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    CFG = yaml.safe_load(open(os.path.join(ROOT, "site/landing.yml"), encoding="utf-8"))
    if sys.argv[1:] == ["--shell"]:
        for lang, name in (("en", "index.html"), ("fa", "index.fa.html")):
            open(os.path.join(ROOT, "shell", name), "w", encoding="utf-8").write(render(ROOT, None, CFG, lang))
            print("wrote shell/" + name)
    else:
        sys.exit(__doc__)
