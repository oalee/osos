#!/usr/bin/env python3
"""The home page, /en/ and /fa/: the landing draft the author approved on 2026-12-17, with "Vision:" linked to the vision page.

Usage (called by tools/landing.py, which owns the video rule):
  landing_home.build(ROOT, DIST, CFG, block, graph) -> list of the pages written

All words come from site/landing.yml (`home`), except the vision: the head and the parts of the vision sentence are read from the
objective record (the goal in api/graph-views.json), so it is one sentence everywhere. The word "Vision" links to the vision page; the
head of the sentence is the headline; the parts follow as one line each, linked to where they happen. The video is the one of the
landing's own rule. Design: docs/SYSTEM-REDESIGN-2026-12-17.md. The old landing is history in site/landing-2026-12-16.yml.
AI draft, approved by the author on 2026-12-17, not otherwise reviewed by a person."""
import html, json, os, re, shutil, sys
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E = lambda s: html.escape(str(s), quote=True)
FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def vision(G, t, lang):
    """(label html, headline, parts html): the vision sentence of the objective record, never typed here. In Farsi the translation of
    site/landing.yml is used while it is still the translation of that sentence; otherwise the sentence, marked English."""
    g = next((n for n in (G or {}).get("nodes", []) if n["kind"] == "goal" and n.get("sentence")), None)
    word = '<a href="/%s/vision/">%s</a>:' % (lang, E(t["vision_word"]))
    if not g:
        return word, E(t["h1"]), ""
    tr = t.get("vision") or {}
    own = lang == "en" or (tr.get("of") == g["sentence"] and tr.get("text"))
    text = g["sentence"] if lang == "en" else (tr["text"] if own else g["sentence"])
    mark = "" if own else ' lang="en" dir="ltr"'
    head, _, rest = text.partition(":")
    parts = [re.sub(r"^(and|\u0648)\s+", "", x.strip().rstrip(".")) for x in re.split(r"[;\u061b]", rest) if x.strip()]
    h1 = '<span%s>%s</span>' % (mark, E(head.strip())) if mark else E(head.strip())
    if len(parts) < 2:
        return word, h1, ""
    L = t.get("_vision_links") or []
    fix = lambda u: u.replace("/en/", "/fa/", 1) if lang == "fa" and u.startswith("/en/") else u
    item = lambda i, x: '<li><a href="%s">%s</a></li>' % (E(fix(L[i])), E(x)) if len(L) == len(parts) else "<li>%s</li>" % E(x)
    return word, h1, '<ul class="ld-parts"%s>%s</ul>' % (mark, "".join(item(i, x) for i, x in enumerate(parts)))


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


def open_block(lang):
    """What open science means, in the author's words: the same text as the "open" part of /<lang>/how-it-works/
    (site/how-it-works.yml), so the definition is kept in one place. It replaced the three-step story on 2026-12-18 at the author's request."""
    o = yaml.safe_load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site", "how-it-works.yml"), encoding="utf-8"))[lang]["open"]
    pts = "".join('<li><strong>%s</strong> %s</li>' % (E(p["name"]), E(p["text"])) for p in o["points"])
    more = {"en": "How OSOS works", "fa": "اوسوس چطور کار می‌کند"}[lang]
    return ('<section class="ld-open" aria-labelledby="h-open"><h2 id="h-open" class="ld-h">%s</h2><p>%s</p><ul>%s</ul>'
            '<p>%s</p><p>%s</p><p class="ld-open-links"><a href="/%s/how-it-works/#open">%s</a> · <a href="%s">%s</a></p></section>'
            % (E(o["h"]), E(o["intro"]), pts, E(o["tools"]), E(o["some"]), lang, more, E(o["credit_link"]["href"]), E(o["credit_link"]["text"])))


def how_block(how, rtl):
    """How it works, in short, after the four actions: a few sentences, the small diagram (drawn by tools/how_page.py from the words of
    site/how-it-works.yml, the same as on the page /<lang>/how-it-works/) and two links."""
    import how_page
    words = how_page.config()["fa" if rtl else "en"]["design"]["diagram"]
    links = "".join('<a href="%s">%s</a>' % (E(l["href"]), E(l["text"])) for l in how["links"])
    return ('<section class="hw-how" aria-labelledby="h-how"><h2 id="h-how">%s</h2><p>%s</p><figure class="hw-fig">%s</figure>'
            '<p class="hw-links">%s</p></section>' % (E(how["h"]), E(how["text"]), how_page.diagram(words, rtl, small=True), links))


def page(cfg, lang, vid, stem, G):
    t = cfg[lang]; t["_vision_links"] = cfg["en"].get("vision_links"); fa = t["dir"] == "rtl"
    num = lambda n: str(n).translate(FA_DIGITS) if fa else str(n)
    arrow = "&lsaquo;" if fa else "&rsaquo;"
    do = "".join(
        '<li class="ld-k-%s"><a href="%s"><span class="ld-num" aria-hidden="true">%s</span><strong>%s</strong>'
        '<span class="ld-text">%s</span><span class="ld-now"><b>%s</b> %s</span><span class="ld-go">%s <span aria-hidden="true">%s</span></span></a></li>' % (
            E(d["key"]), E(d["link"]["href"]), num(n), E(d["verb"]), E(d["text"]), E(t["today_label"]), E(d["today"]), E(d["link"]["text"]), arrow)
        for n, d in enumerate(t["do"], 1))
    L = t["life"]
    steps = "".join('<li><b>%s</b><span class="ld-what">%s</span><span class="ld-note">%s</span></li>' % (E(s["did"]), E(s["text"]), E(s["note"])) for s in L["steps"])
    llinks = "".join('<a href="%s">%s</a>' % (E(l["href"]), E(l["text"])) for l in L["links"])
    more = "".join('<li><a href="%s">%s</a></li>' % (E(l["href"]), E(l["text"])) for l in t["more"]["links"])
    vlabel, h1, parts = vision(G, t, lang)
    script = '<p class="ld-script"><a href="/%s/video/%s/">%s</a></p>' % (lang, E(re.sub(r"(?:-v[0-9]+)?-%s$" % lang, "", stem)), E(t["script_link"])) if stem and t.get("script_link") else ""
    body = (
        '<section class="ld-hero ld-hasvideo"><div class="ld-htext"><p class="ld-kicker">%s</p>'
          '<p class="ld-vlabel">%s</p><h1>%s</h1>%s<p class="ld-lead">%s</p></div>%s</section>' % (
              E(t["kicker"]), vlabel, h1, parts, E(t["lead"]),
              '<div class="ld-video" id="video"><!-- landing-video %s -->%s<!-- /landing-video -->%s</div>' % (lang, vid, script))
        + open_block(lang)
        + '<section class="ld-do" aria-labelledby="h-do"><h2 id="h-do" class="ld-h">%s</h2><ol>%s</ol></section>' % (E(t["do_h"]), do)
        + how_block(t["how"], fa)
        + '<section class="ld-life" aria-labelledby="h-life"><div class="ld-lhead"><h2 id="h-life">%s</h2><p>%s</p></div>'
          '<ol class="ld-chain">%s</ol>%s<p class="ld-llinks">%s</p></section>' % (E(L["h"]), E(L["sub"]), steps,
          ('<p class="ld-source"><a href="%s">%s</a></p>' % (E(L["source"]["href"]), E(L["source"]["text"]))) if L.get("source") else "", llinks)
        + '<section class="ld-today" aria-labelledby="h-today"><h2 id="h-today">%s</h2><p>%s</p></section>' % (E(t["today"]["h"]), E(t["today"]["text"]))
        + '<section class="ld-quiet" aria-labelledby="h-more"><h2 id="h-more">%s</h2><ul>%s</ul></section>' % (E(t["more"]["h"]), more))
    pv = cfg["provenance"]
    return PAGE % dict(
        lang=lang, dir=t["dir"], title=E(t["title"]), desc=E(t["description"]), body=body, foot=E(t["foot_note"]),
        others="".join('<link rel="alternate" hreflang="%s" href="/%s/">' % (l, l) for l in cfg["_langs"]),   # the language switch of the top bar
        prov=E("AI draft (%s, %s), approved by the author on 2026-12-17, not otherwise reviewed by a person.%s" % (pv["model"], pv["date"], " " + pv[lang] + "." if pv.get(lang) else "")),
        font='<link rel="stylesheet" href="/assets/vazirmatn.css">\n' if fa else "")


PAGE = """<!DOCTYPE html>
<html lang="%(lang)s" dir="%(dir)s">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s</title>
<meta name="description" content="%(desc)s">
<!-- The home page. GENERATED by tools/landing_home.py from site/landing.yml: change the words there, not here.
     %(prov)s The vision story and illustration are unreviewed Codex AI drafts. -->
%(font)s<link rel="stylesheet" href="/en/_app/shell.css">
<link rel="stylesheet" href="/en/_app/ladder.css">
<link rel="stylesheet" href="/en/_app/landing-home.css">
<link rel="stylesheet" href="/en/_app/landing-vision.css">
<link rel="stylesheet" href="/en/_app/how.css">
%(others)s
<script>(function(){try{var v=localStorage.getItem('osos.theme');if(v==='light'||v==='dark')document.documentElement.setAttribute('data-theme',v);}catch(e){}})();</script>
</head>
<body>
<link rel="stylesheet" href="/assets/osos-topbar.css"><script src="/assets/osos-topbar.js"></script>
<main class="ld" id="hero" data-landing="4">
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
    open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(
        '<!DOCTYPE html>\n<html lang="%s"><head><meta charset="utf-8"><title>OSOS</title><meta name="robots" content="noindex">'
        '<link rel="canonical" href="/%s/"><meta http-equiv="refresh" content="0; url=/%s/"></head>'
        '<body><p><a href="/%s/">/%s/</a></p></body></html>\n' % (lang, lang, lang, lang, lang))
