#!/usr/bin/env python3
"""The home page, /en/ and /fa/: one story, each thing said once (the author, 2026-12-18: "the landing page is not good, we are
repeating different things, and the style and everything is bad"). It replaced the page approved on 2026-12-17.

Usage (called by tools/landing.py, which owns the video rule):
  landing_home.build(ROOT, DIST, CFG, block, G) -> list of the pages written

Five blocks, in `page()`: the hero (the head of the vision sentence, one sentence of what OSOS is, the video); what open science means
(the author's four parts, each with what exists here today and one link); how an idea lives here (the four steps, once, on one real
idea); how OSOS works (the system in one look, as a diagram in HTML and CSS: the six places, the four steps, the record, and the loop
of OSOS's own design; the author, 2026-12-18: "where is the system explanation in the landing page (high level)?"); where this stands
today, with the links to the open record. The words are in site/landing.yml (`home`), except things that have their own single
source: the vision sentence (the objective record, the goal in api/graph-views.json), the definition of open science (`open` in
site/how-it-works.yml), and the names of the four steps and of the six places (`design.diagram` in the same file).
One column, one heading style, one accent colour, one link style: shell/landing-home.css.
AI draft, not reviewed by a person."""
import html, json, os, re, shutil, sys
import yaml
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import how_page

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E = lambda s: html.escape(str(s), quote=True)
FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def vision(G, t, lang):
    """(label html, headline): the word "Vision", linked to the vision page, and the head of the vision sentence of the objective
    record, never typed here. In Farsi the translation of site/landing.yml is used while it is still the translation of that sentence;
    otherwise the sentence, marked English. The parts of the sentence are on the vision page, not here."""
    g = next((n for n in (G or {}).get("nodes", []) if n["kind"] == "goal" and n.get("sentence")), None)
    word = '<a href="/%s/vision/">%s</a>' % (lang, E(t["vision_word"]))
    if not g:
        return word, E(t["h1"])
    tr = t.get("vision") or {}
    own = lang == "en" or (tr.get("of") == g["sentence"] and tr.get("text"))
    text = g["sentence"] if lang == "en" else (tr["text"] if own else g["sentence"])
    head = text.partition(":")[0].strip()
    return word, (E(head) if own else '<span lang="en" dir="ltr">%s</span>' % E(head))


def vision_story(story):
    """The author's three steps, between the hero and the four actions."""
    steps = "".join(
        '<li><h2>%s</h2><p>%s</p></li>' % (E(step["h"]), E(step["text"]))
        for step in story["steps"])
    links = "".join('<a href="%s">%s</a>' % (E(link["href"]), E(link["text"])) for link in story["links"])
    return (
        # The illustration was removed at the author's request (2026-12-18); the words stand alone.
        '<div class="ld-story"><ol>%s</ol><p>%s</p></div>'
        % (steps, links))


def how_words(lang):
    """the words that live in site/how-it-works.yml: the definition of open science, the names of the four steps and the six places"""
    h = yaml.safe_load(open(os.path.join(ROOT, "site", "how-it-works.yml"), encoding="utf-8"))[lang]
    return h["open"], h["design"]["diagram"]["steps"], h["design"]["diagram"]["places"]


def system(S, names, places, go):
    """Block 4, the system in one look: the places, what goes through them, the record underneath, and the dashed loop (the design of
    OSOS goes through the same steps; drawn by CSS on the far side, from the record back up to the places). Real text, no image."""
    down = '<span aria-hidden="true">&darr;</span> '
    return (
        '<section class="ld-sec" aria-labelledby="h-sys"><h2 id="h-sys">%s</h2><div class="ld-map">'
        '<div class="ld-map-box"><p class="ld-map-l" id="l-places">%s</p><ul class="ld-map-places" aria-labelledby="l-places">%s</ul></div>'
        '<p class="ld-map-flow" id="l-flow">%s%s</p><div class="ld-map-box"><ol class="ld-map-steps" aria-labelledby="l-flow">%s</ol></div>'
        '<p class="ld-map-flow">%s%s</p><div class="ld-map-box ld-map-rec"><p><b>%s</b>: %s</p><p>%s</p></div></div>'
        '<p class="ld-map-loop"><span class="ld-map-dash" aria-hidden="true"></span>%s</p><div class="ld-gos">%s</div></section>' % (
            E(S["h"]), E(S["places_label"]),
            "".join('<li><a class="ld-k-%s" href="%s">%s</a></li>' % (E(p["key"]), E(p["href"]), E(p["name"])) for p in places),
            down, E(S["flow"]), "".join("<li>%s</li>" % E(n["name"]) for n in names),
            down, E(S["kept"]), E(S["record"]), E(S["record_sub"]), E(S["rule"]), E(S["loop"]), "".join(go(l) for l in S["links"])))


def page(cfg, lang, vid, stem, G):
    t = cfg[lang]; fa = t["dir"] == "rtl"
    arrow = '<span aria-hidden="true">%s</span>' % ("&lsaquo;" if fa else "&rsaquo;")
    go = lambda l: '<p class="ld-go"><a href="%s">%s %s</a></p>' % (E(l["href"]), E(l["text"]), arrow)
    o, names, places = how_words(lang)
    O, I, S, C = t["open"], t["idea"], t["system"], t["close"]
    assert len(O["parts"]) == len(o["points"]) and len(I["steps"]) == len(names), "site/landing.yml and site/how-it-works.yml: parts or steps do not match"
    parts = "".join(
        '<li><h3>%s</h3><p>%s</p><p><b>%s</b> %s</p>%s</li>' % (E(p["name"]), E(p["text"]), E(O["today_label"]), E(x["today"]), go(x["link"]))
        for p, x in zip(o["points"], O["parts"]))
    steps = "".join(
        '<li><h3>%s <span>%s</span></h3><p><b>%s</b> %s</p></li>' % (E(n["name"]), E(n["sub"]), E(x["when"]), E(x["text"]))
        for n, x in zip(names, I["steps"]))
    links = "".join('<li><a href="%s">%s</a></li>' % (E(l["href"]), E(l["text"])) for l in C["links"])
    vlabel, h1 = vision(G, t, lang)
    script = '<p class="ld-script"><a href="/%s/video/%s/">%s</a></p>' % (lang, E(re.sub(r"(?:-v[0-9]+)?-%s$" % lang, "", stem)), E(t["script_link"])) if stem and t.get("script_link") else ""
    body = (
        '<section class="ld-hero"><div class="ld-htext"><p class="ld-kicker">%s</p><h1>%s</h1><p class="ld-lead">%s</p></div>'
          '<div class="ld-video" id="video"><!-- landing-video %s -->%s<!-- /landing-video -->%s</div></section>' % (vlabel, h1, E(t["lead"]), lang, vid, script)
        + '<section class="ld-sec" aria-labelledby="h-open"><h2 id="h-open">%s</h2><p>%s</p><ol class="ld-parts">%s</ol>'
          '<p class="ld-meta"><a href="%s">%s</a></p></section>' % (E(o["h"]), E(o["intro"]), parts, E(o["credit_link"]["href"]), E(o["credit_link"]["text"]))
        + '<section class="ld-sec" aria-labelledby="h-idea"><h2 id="h-idea">%s</h2><p>%s</p><ol class="ld-steps">%s</ol>'
          '<p class="ld-meta"><a href="%s">%s</a></p></section>' % (E(I["h"]), E(I["text"]), steps, E(I["source"]["href"]), E(I["source"]["text"]))
        + how_page.gloss(system(S, names, places, go), lang)   # first use of "Git" in this block: the hook of the shared glossary
        + '<section class="ld-sec ld-close" aria-labelledby="h-close"><h2 id="h-close">%s</h2><p>%s</p><p id="l-open">%s</p>'
          '<ul aria-labelledby="l-open">%s</ul></section>' % (E(C["h"]), E(C["text"]), E(C["open_label"]), links))
    pv = cfg["provenance"]
    return PAGE % dict(
        lang=lang, dir=t["dir"], title=E(t["title"]), desc=E(t["description"]), body=body, foot=E(t["foot_note"]),
        others="".join('<link rel="alternate" hreflang="%s" href="/%s/">' % (l, l) for l in cfg["_langs"]),   # the language switch of the top bar
        prov=E("AI draft (%s, %s), not reviewed by a person.%s" % (pv["model"], pv["date"], " " + pv[lang] + "." if pv.get(lang) else "")),
        font='<link rel="stylesheet" href="/assets/vazirmatn.css">\n' if fa else "")


PAGE = """<!DOCTYPE html>
<html lang="%(lang)s" dir="%(dir)s">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s</title>
<meta name="description" content="%(desc)s">
<!-- The home page. GENERATED by tools/landing_home.py from site/landing.yml: change the words there, not here.
     %(prov)s -->
%(font)s<link rel="stylesheet" href="/en/_app/shell.css">
<link rel="stylesheet" href="/en/_app/ladder.css">
<link rel="stylesheet" href="/en/_app/landing-home.css">
%(others)s
<script>(function(){try{var v=localStorage.getItem('osos.theme');if(v==='light'||v==='dark')document.documentElement.setAttribute('data-theme',v);}catch(e){}})();</script>
</head>
<body>
<link rel="stylesheet" href="/assets/osos-topbar.css"><script src="/assets/osos-topbar.js"></script>
<main class="ld" id="hero" data-landing="5">
%(body)s
</main>
<footer class="bar ld-bar"><span class="note">%(foot)s</span></footer>
<script>(function(){var v=document.querySelector('.ld-video video'),b=document.querySelector('.ld-video .lad-play');if(!v)return;
if(b)b.onclick=function(){v.controls=true;b.hidden=true;var p=v.play();if(p&&p.catch)p.catch(function(){});};
v.addEventListener('error',function(){var x=v.closest('.ld-video');if(x)x.hidden=true;},true);})();</script>
</body>
</html>
"""


def build(root, dist, cfg, block, G):
    """block(lang) -> (html of the video or of its 'not ready' line, stem or None): the landing's own rule (tools/landing.py)"""
    h = dict(cfg["home"]); h["provenance"] = cfg["home_provenance"]
    h["_langs"] = [k for k, v in h.items() if isinstance(v, dict) and v.get("dir")]
    made = []
    for lang in h["_langs"]:
        if not os.path.isdir(os.path.join(dist, lang)):
            continue
        vid, stem = block(lang)
        open(os.path.join(dist, lang, "index.html"), "w", encoding="utf-8").write(page(h, lang, vid, stem, G))
        made.append("/%s/" % lang)
        redirect(dist, lang)
    app = os.path.join(dist, "en/_app")
    images = os.path.join(app, "img", "landing-vision")
    os.makedirs(images, exist_ok=True)
    for css in ("landing-home.css", "landing-vision.css", "how.css"):
        shutil.copy(os.path.join(root, "shell", css), app)
    shutil.copy(os.path.join(root, "shell", "img", "landing-vision", "notebook.webp"), images)
    return made


def redirect(dist, lang):
    """the draft's address now leads to the landing"""
    d = os.path.join(dist, lang, "landing-draft"); os.makedirs(d, exist_ok=True)
    direction = "rtl" if lang == "fa" else "ltr"
    with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as page:
        page.write(
            f'<!DOCTYPE html>\n<html lang="{lang}" dir="{direction}"><head><meta charset="utf-8"><title>OSOS</title>'
            f'<meta name="robots" content="noindex"><link rel="canonical" href="/{lang}/">'
            f'<meta http-equiv="refresh" content="0; url=/{lang}/"></head>'
            f'<body><p><a href="/{lang}/">/{lang}/</a></p></body></html>\n')
