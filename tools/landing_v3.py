#!/usr/bin/env python3
"""The home page in English and Farsi (Landing V3, docs/DESIGN-2026-12-12-LANDING-V3.md). Called by tools/landing.py.

One picture: "Open science" in the middle, its parts (the schools of thought) around it, each with its own drawing and a line to
the middle. Choosing a part shows what open science asks for there, what OSOS does about it, and the ideas in it.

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


def ideas(s, G, t, used):
    """the ideas of the areas that belong to this part (site/landing.yml `areas`): up to three titles, one area after the other,
    the furthest along first, none shown twice on the page; then one link per area to all of its ideas. Read from the graph of
    this build; nothing is shown without it. The records are English: other languages mark them."""
    if not G or not s.get("areas"):
        return ""
    nodes = G["nodes"]; track = G.get("track") or []
    who = next((n for n in nodes if n["kind"] == "person" and n.get("author")), None) or next((n for n in nodes if n["kind"] == "person"), None)
    areas = [a for a in (next((n for n in nodes if n["id"] == "area/" + k), None) for k in s["areas"]) if a]
    rank = lambda n: -(track.index(n["stage"]) if n.get("stage") in track else -1)
    pools = [sorted((n for n in nodes if n["kind"] == "idea" and n.get("area") == a["id"].split("/", 1)[1] and n.get("url") and n["id"] not in used),
                    key=lambda n: (rank(n), n["id"])) for a in areas]
    pick = [n for n in (next((n for n in nodes if n["id"] == i and n.get("url")), None) for i in s.get("ideas") or []) if n and n["id"] not in used][:3]
    pools = [[n for n in pl if n not in pick] for pl in pools]
    while len(pick) < 3 and any(pools):
        for pl in pools:
            if pl and len(pick) < 3:
                pick.append(pl.pop(0))
    if not pick or not who:
        return ""
    used.update(n["id"] for n in pick)
    L = (lambda x: '<span lang="en" dir="ltr">%s</span>' % E(x)) if t["dir"] == "rtl" else E
    li = "".join('<li><a href="%s">%s</a></li>' % (E(n["url"]), L(n["title"])) for n in pick)
    more = " ".join('<a class="v3-link" href="/explore/#/people/%s/area/%s">%s</a>' % (E(who["id"].split("/", 1)[1]), E(a["id"].split("/", 1)[1]), L(a["title"])) for a in areas)
    return '<div class="v3-ideas"><h4>%s</h4><ul>%s</ul><p class="v3-row"><span class="v3-all">%s</span> %s</p></div>' % (E(t["ideas_h"]), li, E(t["ideas_all"]), more)


def card(s, t, times, G, used):
    """one part: its drawing, what open science asks, what is done here, where to see it, its part of the video, the ideas in it"""
    row = links(s) + watch(s, t, times)
    return ('<div class="v3-card"><div class="v3-plate">%s</div><div class="v3-ctext"><h3 class="v3-ct">%s</h3><p class="v3-school xd">%s</p>'
            '<p class="v3-ask"><b>%s:</b> %s</p><p class="v3-here"><b>%s:</b> %s</p>%s%s</div></div>') % (
        art(s["key"], "open", E(s["alt_open"])), E(s["title"]), E(s["school"]), E(t["ask"]), E(s["asks"]), E(t["here"]), E(s["here"]),
        '<p class="v3-row">%s</p>' % row if row else "", ideas(s, G, t, used))


def tabs(items, name, label, cls):
    """a tab list (WAI-ARIA tabs pattern) and its panels. items: (key, tab inner html, panel html). Without scripts every panel shows."""
    tl = "".join('<button type="button" role="tab" class="%s-tab %s-%s" id="%s-t-%s" aria-controls="%s-p-%s" aria-selected="%s"%s>%s</button>' % (
        cls, cls, k, name, k, name, k, "true" if i == 0 else "false", "" if i == 0 else ' tabindex="-1"', tab) for i, (k, tab, _) in enumerate(items))
    pn = "".join('<div role="tabpanel" class="%s-panel" id="%s-p-%s" aria-labelledby="%s-t-%s" tabindex="0">%s</div>' % (cls, name, k, name, k, p) for k, _, p in items)
    return '<div class="%s-tabs" role="tablist" aria-label="%s">%s</div>' % (cls, E(label), tl), '<div class="%s-panels">%s</div>' % (cls, pn)


# where the six parts stand around the middle (per cent of the picture; the page mirrors x in right-to-left)
SPOTS = ((50, 15), (82, 31), (82, 69), (50, 85), (18, 69), (18, 31))


def body(t, video, times, G):
    S = t["schools"]; used = set()
    areas = {s["key"]: s.get("areas") for s in t.get("_areas") or []}
    for s in S:
        s.setdefault("areas", areas.get(s["key"])); s.setdefault("ideas", next((x.get("ideas") for x in t.get("_areas") or [] if x["key"] == s["key"]), None))
    tab = lambda s: '%s<span class="wh-n">%s</span><span class="wh-s">%s</span>' % (art(s["key"], "open", ""), E(s["name"]), E(s["sub"]))
    tl, pn = tabs([(s["key"], tab(s), card(s, t, times, G, used)) for s in S], "wh", t["x_label"], "wh")
    lines = "".join('<line class="ln-%s" x1="50" y1="50" x2="%s" y2="%s"/>' % (s["key"], x, y) for s, (x, y) in zip(S, SPOTS))
    pic = ('<div class="wh-pic"><svg class="wh-lines" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">%s</svg>'
           '<p class="wh-hub">%s</p>%s</div>') % (lines, E(t["hub"]), tl)
    ai = '<p class="v3-ai">%s</p>' % E(t["ai"]) if t.get("ai") else ""
    foot = ('<div class="v3-foot"><label class="v3-depth"><input type="checkbox" class="v3-detail"> <span>%s</span></label>'
            '<p class="v3-source">%s <a href="%s" lang="en" dir="ltr">%s</a></p></div>') % (E(t["expert"]), E(t["source"]), E(t["source_href"]), E(t["source_link"]))
    return ('<section class="v3-top"><div class="v3-text"><h1>%s</h1><p class="v3-lead">%s</p>%s<p class="v3-why"><a href="%s">%s <span aria-hidden="true">%s</span></a></p></div>'
            '<div class="v3-video" id="video"><!-- landing-video %s -->%s<!-- /landing-video --></div></section>'
            '<section class="v3-x" id="open-science" aria-labelledby="x-h"><h2 id="x-h">%s</h2><p class="v3-hint">%s</p>'
            '<div class="wh">%s%s</div>%s</section>') % (
        t["h1"], t["lead"], ai, E(t["why"]["href"]), E(t["why"]["text"]), "&lsaquo;" if t["dir"] == "rtl" else "&rsaquo;",
        t["_lang"], video, E(t["x_h"]), E(t["x_hint"]), pic, pn, foot)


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


def render(root, dist, cfg, lang, video="", stem=None, vid_dir=None, G=None):
    t = dict(cfg["v3"][lang]); t["_lang"] = lang; t["_areas"] = cfg["v3"]["en"]["schools"]
    t["schools"] = [dict(s) for s in t["schools"]]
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
