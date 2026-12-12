#!/usr/bin/env python3
"""Landing V3: three PREVIEW variants of the home page (docs/DESIGN-2026-12-12-LANDING-V3.md). They are not the home page:
the author chooses from them. Called by tools/landing.py at the end of the landing hook.

  /<lang>/landing-a/  the picture: the study in the middle, the five schools around it; choose one
  /<lang>/landing-b/  the same study done two ways: a Closed / Open switch changes every step
  /<lang>/landing-c/  the video with its parts: choose a part, or press play and the parts follow

All words come from site/landing.yml (v3), the drawings from tools/landing_art.py, the video from the same rule as the landing
(first allowed stem of the language). Styles and behaviour: shell/landing-v3.css and shell/landing-v3.js."""
import html, os, re, shutil
from landing_art import art

E = lambda s: html.escape(str(s), quote=True)
VARIANTS = ("a", "b", "c")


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


def card(s, t, times, h="h3", pic=True):
    """one school: its drawing, what open science asks, what is done here, where to see it, its part of the video"""
    row = links(s) + watch(s, t, times)
    return ('<div class="v3-card">%s<div class="v3-ctext"><%s class="v3-ct">%s</%s><p class="v3-school xd">%s</p>'
            '<p class="v3-ask"><b>%s:</b> %s</p><p class="v3-here"><b>%s:</b> %s</p>%s</div></div>') % (
        '<div class="v3-plate">%s</div>' % art(s["key"], "open", E(s["alt_open"])) if pic else "",
        h, E(s["title"]), h, E(s["school"]), E(t["ask"]), E(s["asks"]), E(t["here"]), E(s["here"]),
        '<p class="v3-row">%s</p>' % row if row else "")


def depth(t, v):
    """plain words or more detail: one checkbox, read by CSS (:has), so it works without scripts"""
    return ('<label class="v3-depth"><input type="checkbox" id="v3-detail-%s" class="v3-detail"> <span>%s</span></label>' % (v, E(t["expert"])))


def source(t, v):
    return '<div class="v3-foot">%s<p class="v3-source">%s <a href="%s" lang="en" dir="ltr">%s</a></p></div>' % (depth(t, v), E(t["source"]), E(t["source_href"]), E(t["source_link"]))


def tabs(items, name, label, cls):
    """a tab list (WAI-ARIA tabs pattern) and its panels. items: (key, tab inner html, panel html). Without scripts every panel shows."""
    tl = "".join('<button type="button" role="tab" class="%s-tab %s-%s" id="%s-t-%s" aria-controls="%s-p-%s" aria-selected="%s"%s>%s</button>' % (
        cls, cls, k, name, k, name, k, "true" if i == 0 else "false", "" if i == 0 else ' tabindex="-1"', tab) for i, (k, tab, _) in enumerate(items))
    pn = "".join('<div role="tabpanel" class="%s-panel" id="%s-p-%s" aria-labelledby="%s-t-%s" tabindex="0">%s</div>' % (cls, name, k, name, k, p) for k, _, p in items)
    return '<div class="%s-tabs" role="tablist" aria-label="%s">%s</div>' % (cls, E(label), tl), '<div class="%s-panels">%s</div>' % (cls, pn)


def top(t, video, extra=""):
    ai = '<p class="v3-ai">%s</p>' % E(t["ai"]) if t.get("ai") else ""
    return ('<div class="v3-text"><h1>%s</h1><p class="v3-lead">%s</p>%s<p class="v3-why"><a href="%s">%s <span aria-hidden="true">%s</span></a></p>%s</div>%s') % (
        t["h1"], t["lead"], ai, E(t["why"]["href"]), E(t["why"]["text"]), "&lsaquo;" if t["dir"] == "rtl" else "&rsaquo;", extra,
        '<div class="v3-video" id="video">%s</div>' % video if video else "")


def variant_a(t, video, times):
    S = t["schools"]
    tab = lambda s: '%s<span class="wh-l">%s</span>' % (art(s["key"], "open", ""), E(s["label"]))
    tl, pn = tabs([(s["key"], tab(s), card(s, t, times)) for s in S], "wh", t["a_h"], "wh")
    lines = "".join('<line x1="50" y1="50" x2="%.1f" y2="%.1f"/>' % p for p in ((50, 14), (84.2, 38.9), (71.2, 79.1), (28.8, 79.1), (15.8, 38.9)))
    tl = tl.replace('role="tablist"', 'role="tablist" aria-orientation="horizontal"').replace("</div>", '<svg class="wh-lines" viewBox="0 0 100 100" aria-hidden="true">%s</svg></div>' % lines)
    return ('<section class="v3-top">%s</section>'
            '<section class="v3-x" id="open-science" aria-labelledby="x-h"><h2 id="x-h">%s</h2><p class="v3-hint">%s</p>'
            '<div class="wh">%s%s</div>%s</section>') % (top(t, video), E(t["a_h"]), E(t["a_hint"]), tl, pn, source(t, "a"))


def variant_b(t, video, times):
    S = t["schools"]; see = S[0]
    both = lambda s: '<div class="v3-plate"><span class="bo">%s</span><span class="bc">%s</span></div>' % (art(s["key"], "open", E(s["alt_open"])), art(s["key"], "closed", E(s["alt_closed"])))
    sw = ('<fieldset class="b-switch"><legend>%s</legend>'
          '<label><input type="radio" name="b-state" id="b-closed" value="closed"><span>%s</span></label>'
          '<label><input type="radio" name="b-state" id="b-open" value="open" checked><span>%s</span></label></fieldset>') % (E(t["b_switch"]), E(t["b_closed"]), E(t["b_open"]))
    hint = '<p class="b-hint" role="status"><span class="bo">%s</span><span class="bc">%s</span></p>' % (E(t["b_hint_open"]), E(t["b_hint_closed"]))
    def station(s, h, full):
        # the title already says what open science asks; on the five steps the longer sentence shows with More detail only
        row = links(s) + (watch(s, t, times) if full else "")
        title = E(s["title"]) if not full else '<span class="bo">%s</span><span class="bc">%s</span>' % (E(s["title"]), E(t["problem"]["title"]))
        return ('%s<div class="b-text"><%s class="v3-ct">%s</%s><p class="v3-school xd">%s</p><p class="bc b-closed">%s</p>'
                '<p class="bo v3-ask%s"><b>%s:</b> %s</p><p class="bo v3-here"><b>%s:</b> %s</p>%s</div>') % (
            both(s), h, title, h, E(s["school"]), E(s["closed"]), "" if full else " xd", E(t["ask"]), E(s["asks"]), E(t["here"]), E(s["here"]),
            '<p class="bo v3-row">%s</p>' % row if row else "")
    go = '<p class="v3-go"><a href="#video"><span aria-hidden="true">&#9654;</span> %s</a></p>' % E(t["watch_all"]) if video else ""
    vid = '<div class="v3-vband"><div class="v3-video" id="video">%s</div></div>' % video if video else ""
    return ('<div class="bx">%s<section class="b-stage" id="open-science" aria-labelledby="x-h"><h2 id="x-h">%s</h2>%s%s'
            '<div class="b-see">%s</div></section>%s'
            '<section class="v3-x b-x" aria-label="%s"><ol class="b-track">%s</ol>%s</section></div>') % (
        top(t, "", go), E(t["b_h"]), sw, hint, station(see, "h3", True), vid, E(t["a_h"]),
        "".join('<li class="b-st">%s</li>' % station(s, "h3", False) for s in S[1:]), source(t, "b"))


def variant_c(t, video, times):
    S = t["schools"]; p = t["problem"]
    prob = {"key": "problem", "scene": 2}
    pcard = ('<div class="v3-card"><div class="v3-plate">%s</div><div class="v3-ctext"><h3 class="v3-ct">%s</h3><p>%s</p>%s</div></div>') % (
        art("see", "closed", E(S[0]["alt_closed"])), E(p["title"]), E(p["text"]), '<p class="v3-row">%s</p>' % watch(prob, t, times) if watch(prob, t, times) else "")
    order = S[1:] + S[:1]   # the five in the order of the video, then the word that ties them together
    chip = lambda k, state, label, n: '%s<span class="cs-l">%s</span>' % (art(k, state, ""), E(label))
    items = [("problem", chip("see", "closed", p["label"], 2), pcard)] + [(s["key"], chip(s["key"], "open", s["label"], s["scene"]), card(s, t, times)) for s in order]
    tl, pn = tabs(items, "cs", t["c_parts"], "cs")
    # each tab knows the scene of the video it belongs to (the page follows the video while it plays)
    sc = {"problem": 2}; sc.update({s["key"]: s["scene"] for s in S})
    for k, n in sc.items():
        if times and n <= len(times):
            end = times[n] if n < len(times) else 99999
            tl = tl.replace('id="cs-t-%s"' % k, 'id="cs-t-%s" data-t="%s" data-end="%s"' % (k, times[n - 1], end))
    return ('<section class="v3-top c-top"><div class="v3-text"><h1>%s</h1><p class="v3-lead">%s</p>%s<p class="v3-why"><a href="%s">%s <span aria-hidden="true">%s</span></a></p></div></section>'
            '<section class="v3-x c-x" id="open-science" aria-labelledby="x-h"><h2 id="x-h">%s</h2><p class="v3-hint">%s</p>'
            '<div class="c-stage"><div class="v3-video" id="video">%s</div>%s%s</div>%s</section>') % (
        t["h1"], t["lead"], '<p class="v3-ai">%s</p>' % E(t["ai"]) if t.get("ai") else "", E(t["why"]["href"]), E(t["why"]["text"]), "&lsaquo;" if t["dir"] == "rtl" else "&rsaquo;",
        E(t["c_h"]), E(t["c_hint"]), video, tl, pn, source(t, "c"))


def page(v, lang, t, body):
    fa = lang == "fa"
    doors = "".join('<li><a class="v3-door" href="%s"><strong>%s</strong><span>%s</span></a></li>' % (E(d["href"]), E(d["title"]), E(d["text"])) for d in t["doors"])
    quiet = " &middot; ".join('<a href="%s">%s</a>' % (E(q["href"]), E(q["text"])) for q in t.get("quiet") or [])
    other = "en" if fa else "fa"
    return """<!DOCTYPE html>
<html lang="%(lang)s" dir="%(dir)s">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s</title>
<meta name="description" content="%(desc)s">
<meta name="robots" content="noindex">
<!-- Landing V3, preview variant %(V)s (docs/DESIGN-2026-12-12-LANDING-V3.md). Generated by tools/landing_v3.py from site/landing.yml; do not edit here.
     AI draft, not reviewed by a person. Not the home page: the author chooses from the variants. -->
%(font)s<link rel="stylesheet" href="/en/_app/shell.css">
<link rel="stylesheet" href="/en/_app/ladder.css">
<link rel="stylesheet" href="/en/_app/landing-v3.css">
<link rel="alternate" hreflang="%(lang)s" href="/%(lang)s/landing-%(v)s/"><link rel="alternate" hreflang="%(other)s" href="/%(other)s/landing-%(v)s/">
<script>(function(){try{var v=localStorage.getItem('osos.theme');if(v==='light'||v==='dark')document.documentElement.setAttribute('data-theme',v);}catch(e){}})();</script>
</head>
<body>
<link rel="stylesheet" href="/assets/osos-topbar.css"><script src="/assets/osos-topbar.js"></script>
<main class="v3 v3-%(v)s" data-landing="3%(v)s">
%(body)s
<section class="v3-next" aria-labelledby="next-h"><h2 id="next-h">%(next_h)s</h2><ul class="v3-doors">%(doors)s</ul>
<p class="v3-quiet">%(quiet)s</p>
<p class="v3-honest">%(honest)s</p></section>
</main>
<footer class="bar v3-bar"><span class="note">%(preview)s</span> <span class="note"%(notelang)s>%(foot)s</span></footer>
<script src="/en/_app/landing-v3.js" defer></script>
</body>
</html>
""" % dict(lang=lang, dir=t["dir"], title=E(t["title"]), desc=E(t["description"]), V=v.upper(), v=v, other=other,
           font='<link rel="stylesheet" href="/assets/vazirmatn.css">\n' if fa else "", body=body, next_h=E(t["next_h"]), doors=doors, quiet=quiet,
           honest=t["honest"], preview=E(t["preview"]), foot=E(t["foot_note"]), notelang=' lang="en" dir="ltr"' if fa else "")


def build(root, dist, cfg, block, vid_dir):
    """block(lang) -> (html of the landing's video or of its 'not ready' line, stem or None): the landing's own rule"""
    made = []
    for lang, t in cfg["v3"].items():
        if not os.path.isdir(os.path.join(dist, lang)):
            continue
        video, stem = block(lang)
        times = scene_times(vid_dir, stem) if stem else []
        for v, fn in zip(VARIANTS, (variant_a, variant_b, variant_c)):
            d = os.path.join(dist, lang, "landing-" + v); os.makedirs(d, exist_ok=True)
            open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(page(v, lang, t, fn(t, video, times)))
            made.append("/%s/landing-%s/" % (lang, v))
    for f in ("landing-v3.css", "landing-v3.js"):
        shutil.copy(os.path.join(root, "shell", f), os.path.join(dist, "en/_app", f))
    return made
