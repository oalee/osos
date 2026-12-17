#!/usr/bin/env python3
"""The vision page, "The open knowledge base of humanity", in English and Farsi: /en/vision/ and /fa/vision/.

Usage:
  vision_page.py DIST      write DIST/<lang>/vision/index.html for every language of site/vision.yml whose folder exists in DIST,
                           and copy shell/vision.css and shell/vision.js to DIST/en/_app/ (build hook tools/build_hooks/vision-page.sh)
                           also, while site/vision-draft.yml exists, a draft for comparison at DIST/<lang>/vision-draft/ (noindex,
                           not linked from anywhere; function draft_page)
  vision_page.py --text    write the text copy site/vision.md (search, the MyST tree, text readers) and its Farsi PO file
                           locales/fa/LC_MESSAGES/vision.po from the same words

The page in one screen: the name of the vision and its points, each the end state we want (the same sentence the landing shows).
Then one part per point: the world today, the world we want, a picture where it helps, and two quiet lines: how we get there
(implementation ideas, one line) and what exists on OSOS today. Then open science in its five meanings (the five schools of the
landing), and how a person takes part.

All words come from site/vision.yml, except the vision itself: the objective record of site/map/graph.yml (its Farsi from
site/landing.yml while that is still its translation). The MyST page of the base build is replaced by this one. AI draft, not reviewed by a person."""
import html, json, os, re, shutil, sys
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E = lambda s: html.escape(str(s), quote=True)
FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def load(rel):
    return yaml.safe_load(open(os.path.join(ROOT, rel), encoding="utf-8")) or {}


def vision(lang):
    """the vision itself, read from the objective record ("head: point; point; point"), the same sentence the landing shows:
    (head, points, whether it is in the page's language). In another language the translation of site/landing.yml is used while
    it is still the translation of that sentence; otherwise the English sentence, marked English."""
    goal = next((g for g in load("site/map/graph.yml").get("goals") or [] if g.get("statement")), None)
    text, own = (goal or {}).get("statement", ""), True
    if lang != "en":
        tr = ((load("site/landing.yml").get("v3") or {}).get(lang) or {}).get("vision") or {}
        own = bool(tr.get("of") == text and tr.get("text"))
        text = tr["text"] if own else text
    head, _, rest = text.partition(":")
    pts = []
    for x in re.split(r"[;\u061b]", rest):
        x = re.sub(r"^(and|\u0648)\s+", "", x.strip().rstrip("."))
        if x:
            pts.append(x[0].upper() + x[1:])
    return head.strip(), pts, own


def num(n, t):
    return str(n).translate(FA_DIGITS) if t["dir"] == "rtl" else str(n)


def points(t, pts, own):
    """the points of the vision, each a link to its part of this page (the parts stand in the same order)"""
    keys = [i["key"] for i in t["ideas"]]
    if len(pts) != len(keys):       # the record was changed and this page not yet: the page's own headings stand in
        pts, own = [i["h"] for i in t["ideas"]], True
    mark = "" if own else ' lang="en" dir="ltr"'
    li = "".join('<li class="vz-k-%s"><a href="#%s"><span class="vz-num" aria-hidden="true">%s</span><span%s>%s</span></a></li>' % (
        E(k), E(k), num(n, t), mark, E(x)) for n, (k, x) in enumerate(zip(keys, pts), 1))
    return '<nav class="vz-points" aria-labelledby="h-points"><h2 id="h-points">%s</h2><ol>%s</ol></nav>' % (E(t["points_h"]), li)


# the branches of the tree picture (a 100 x 100 field, y grows downwards): class, path
BRANCHES = (
    ("far", "M19,80 Q9,50 11,6"), ("far", "M81,71 Q92,44 90,6"), ("far", "M27,27 L25,6"), ("far", "M77,23 L78,6"),
    ("", "M50,97 L50,62"), ("", "M50,89 Q33,88 19,80"), ("", "M50,81 Q67,80 81,71"),
    ("", "M50,62 Q46,56 40,53"), ("", "M40,53 Q31,42 27,27"), ("", "M50,62 Q62,57 71,47"), ("dash", "M71,47 Q77,36 77,23"),
)


def tree(tr, spots):
    """the tree of science through time: six real moments as buttons on a drawn tree; their texts are a list under it
    (all shown without scripts; with scripts the chosen one)"""
    lines = "".join('<path class="vz-br %s" d="%s"/>' % (c, d) for c, d in BRANCHES)
    btn = "".join('<button type="button" class="vz-node vz-nd-%s" style="left:%s%%;top:%s%%" aria-controls="vz-t-%s" aria-pressed="false">'
                  '<span class="vz-dot" aria-hidden="true"></span><strong>%s</strong><span>%s</span></button>' % (
                      E(n["key"]), spots[n["key"]][0], spots[n["key"]][1], E(n["key"]), E(n["name"]), E(n["when"])) for n in tr["nodes"])
    li = "".join('<li id="vz-t-%s"><span class="vz-tf">%s</span> <strong>%s, %s.</strong> %s</li>' % (
        E(n["key"]), E(n["field"]), E(n["name"]), E(n["when"]), E(n["text"])) for n in tr["nodes"])
    return ('<figure class="vz-tree" aria-label="%s"><p class="vz-ttop">%s</p><div class="vz-canvas">'
            '<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">%s</svg>%s</div><p class="vz-troot">%s</p>'
            '<p class="vz-thint">%s</p><ul class="vz-tlist" aria-live="polite">%s</ul><p class="vz-tleg"><span aria-hidden="true"></span>%s</p></figure>') % (
        E(tr["label"]), E(tr["top"]), lines, btn, E(tr["root"]), E(tr["hint"]), li, E(tr["legend"]))


def schools(t, lang):
    """open science in its five meanings: the five schools of the landing (their plain names and short lines are read from
    site/landing.yml, never typed here), as one row; one link to where each is shown in full"""
    sc = t["schools"]
    S = (((load("site/landing.yml").get("v3") or {}).get(lang) or {}).get("schools") or [])[1:]   # the first entry is the middle, not a school
    li = "".join("<li><b>%s</b><span>%s</span></li>" % (E(x["name"]), E(x["sub"])) for x in S)
    return ('<section class="vz-schools" id="open-science" aria-labelledby="h-schools"><h2 id="h-schools">%s</h2><p class="vz-sub">%s</p><ol>%s</ol>'
            '<p class="vz-slink"><a href="%s">%s</a> <span>%s</span></p></section>') % (E(sc["h"]), E(sc["sub"]), li, E(sc["link"]["href"]), E(sc["link"]["text"]), E(sc["source"]))


def idea(n, i, t, spots):
    """one point of the vision: the world today, the world we want, a picture where it helps, then two quiet lines:
    how we get there (implementation ideas, one line) and what exists today"""
    fig = tree(i["tree"], spots) if i.get("tree") else ""
    hl = ' <a href="%s">%s</a>' % (E(i["how_link"]["href"]), E(i["how_link"]["text"])) if i.get("how_link") else ""
    anchor = '<span id="living-knowledge"></span>' if i["key"] == "contribute" else ""   # older pages link to #living-knowledge
    eye = '<p class="vz-eyebrow">%s</p>' % E(i["eyebrow"]) if i.get("eyebrow") else ""
    return ('<section class="vz-idea vz-k-%s" id="%s" aria-labelledby="h-%s">%s<div class="vz-was"><span class="vz-num" aria-hidden="true">%s</span>'
            '<p><span class="vz-lbl">%s</span>%s</p></div><div class="vz-want">%s<h2 id="h-%s">%s</h2><p class="vz-text">%s</p>%s'
            '<p class="vz-how"><b>%s</b> %s%s</p><p class="vz-now"><b>%s</b> %s <a href="%s">%s</a></p></div></section>') % (
        E(i["key"]), E(i["key"]), E(i["key"]), anchor, num(n, t), E(t["was"]), E(i["was"]), eye, E(i["key"]), E(i["h"]), E(i["text"]), fig,
        E(t["how"]), E(i["how"]), hl, E(t["today"]), E(i["now"]), E(i["link"]["href"]), E(i["link"]["text"]))


def part(p):
    li = "".join('<li><a href="%s"><span class="vz-have"><span class="vz-lbl">%s</span>%s</span><span class="vz-do">%s</span></a></li>' % (
        E(x["href"]), E(p["have"]), E(x["have"]), E(x["text"])) for x in p["items"])
    return '<section class="vz-part" id="take-part" aria-labelledby="h-part"><h2 id="h-part">%s</h2><p class="vz-sub">%s</p><ul class="vz-doors">%s</ul></section>' % (
        E(p["h"]), E(p["sub"]), li)


def page(cfg, lang):
    t = cfg[lang]; fa = t["dir"] == "rtl"
    head, pts, own = vision(lang)
    others = "".join('<link rel="alternate" hreflang="%s" href="/%s/vision/">' % (l, l) for l in cfg["_langs"])
    more = "".join('<li><a href="%s">%s</a></li>' % (E(l["href"]), E(l["text"])) for l in t["more"]["links"])
    body = ('<section class="vz-hero"><div class="vz-htext"><p class="vz-kicker">%s</p><h1%s>%s</h1><p class="vz-lead">%s</p></div>%s</section>' % (
        E(t["kicker"]), "" if own else ' lang="en" dir="ltr"', E(head), E(t["lead"]), points(t, pts, own))
        + "".join(idea(n, i, t, cfg["tree_spots"]) for n, i in enumerate(t["ideas"], 1)) + schools(t, lang) + part(t["part"])
        + '<section class="vz-quiet" aria-labelledby="h-more"><h2 id="h-more">%s</h2><ul>%s</ul></section>' % (E(t["more"]["h"]), more))
    return PAGE % dict(lang=lang, dir=t["dir"], title=E(t["title"]), desc=E(t["description"]), others=others, body=body, foot=E(t["foot_note"]),
                       prov=E("AI draft (%s, %s), not reviewed by a person.%s" % (cfg["provenance"]["model"], cfg["provenance"]["date"],
                                                                                  " " + cfg["provenance"][lang] + "." if cfg["provenance"].get(lang) else "")),
                       font='<link rel="stylesheet" href="/assets/vazirmatn.css">\n' if fa else "")


PAGE = """<!DOCTYPE html>
<html lang="%(lang)s" dir="%(dir)s">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s</title>
<meta name="description" content="%(desc)s">
<!-- The vision page. GENERATED by tools/vision_page.py from site/vision.yml: change the words there, not here.
     %(prov)s -->
%(font)s<link rel="stylesheet" href="/en/_app/shell.css">
<link rel="stylesheet" href="/en/_app/vision.css">
%(others)s
<script>(function(){try{var v=localStorage.getItem('osos.theme');if(v==='light'||v==='dark')document.documentElement.setAttribute('data-theme',v);}catch(e){}})();</script>
</head>
<body>
<link rel="stylesheet" href="/assets/osos-topbar.css"><script src="/assets/osos-topbar.js"></script>
<main class="vz" id="vision">
%(body)s
</main>
<footer class="bar vz-bar"><span class="note">%(foot)s</span></footer>
<script src="/en/_app/vision.js" defer></script>
</body>
</html>
"""


def config():
    cfg = load("site/vision.yml")
    cfg["_langs"] = [k for k, v in cfg.items() if isinstance(v, dict) and v.get("dir")]
    return cfg


def build(dist):
    cfg = config(); made = []
    for lang in cfg["_langs"]:
        if not os.path.isdir(os.path.join(dist, lang)):
            continue
        d = os.path.join(dist, lang, "vision"); os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(page(cfg, lang))
        made.append("/%s/vision/" % lang)
    os.makedirs(os.path.join(dist, "en/_app"), exist_ok=True)
    for f in ("vision.css", "vision.js"):
        shutil.copy(os.path.join(ROOT, "shell", f), os.path.join(dist, "en/_app", f))
    return made + build_draft(dist)


# ---- the draft for comparison --------------------------------------------------------------------------------------------------

DRAFT = "site/vision-draft.yml"


def draft_page(cfg, lang):
    """a draft of the vision page for the author to compare (site/vision-draft.yml), at /<lang>/vision-draft/: not linked from
    anywhere and marked noindex. Its own shape: the vision in one line and two sentences with the four parts as one row, what
    exists today said once and early, then one short part per point (the end state, what exists today; the world today and how
    we get there open on request; one part may carry a `chain`, one idea told as who brought it, who doubted it, who carried
    it on), the questions people ask (the five schools among them), and how to take part."""
    t = cfg[lang]; fa = t["dir"] == "rtl"
    chain = lambda c: "" if not c else '<ol class="vd-chain" aria-label="%s">%s</ol>' % (E(c["label"]), "".join(
        '<li><span class="vd-when">%s</span><b>%s</b> <i>%s</i><span class="vd-what">%s</span></li>' % (E(x["when"]), E(x["who"]), E(x["did"]), E(x["text"])) for x in c["steps"]))
    others = "".join('<link rel="alternate" hreflang="%s" href="/%s/vision-draft/">' % (l, l) for l in cfg["_langs"])   # the language switch of the top bar
    jump = "".join('<li class="vz-k-%s"><a href="#%s"><span class="vz-num" aria-hidden="true">%s</span>%s</a></li>' % (
        E(p["key"]), E(p["key"]), num(n, t), E(p["short"])) for n, p in enumerate(t["points"], 1))
    parts = "".join(
        '<section class="vz-idea vd-point vz-k-%s" id="%s" aria-labelledby="h-%s"><span class="vz-num" aria-hidden="true">%s</span><div class="vz-want">'
        '<h2 id="h-%s">%s</h2><p class="vz-text">%s</p>%s<p class="vz-now"><b>%s</b> %s <a href="%s">%s</a></p>'
        '<details class="vd-more"><summary>%s</summary><p><b>%s</b> %s</p><p><b>%s</b> %s</p></details></div></section>' % (
            E(p["key"]), E(p["key"]), E(p["key"]), num(n, t), E(p["key"]), E(p["h"]), E(p["text"]), chain(p.get("chain")), E(t["now"]), E(p["now"]),
            E(p["link"]["href"]), E(p["link"]["text"]), E(t["more"]), E(t["was"]), E(p["was"]), E(t["how"]), E(p["how"]))
        for n, p in enumerate(t["points"], 1))
    S = (((load("site/landing.yml").get("v3") or {}).get(lang) or {}).get("schools") or [])[1:]   # the first entry is the middle, not a school
    qs = ""
    for q in t["questions"]["items"]:
        extra = ""
        if q.get("schools"):
            extra = '<ol class="vd-schools">%s</ol><p class="vz-slink"><a href="%s">%s</a> <span>%s</span></p>' % (
                "".join("<li><b>%s</b><span>%s</span></li>" % (E(x["name"]), E(x["sub"])) for x in S),
                E(q["link"]["href"]), E(q["link"]["text"]), E(q["source"]))
        qs += "<details><summary>%s</summary><p>%s</p>%s</details>" % (E(q["q"]), E(q["a"]), extra)
    more = "".join('<li><a href="%s">%s</a></li>' % (E(l["href"]), E(l["text"])) for l in t["more_links"]["links"])
    body = ('<p class="vd-draft">%s <a href="%s">%s</a></p>' % (E(t["draft_note"]), E(t["draft_link"]["href"]), E(t["draft_link"]["text"]))
            + '<section class="vd-hero"><p class="vz-kicker">%s</p><h1>%s</h1><p class="vz-lead">%s</p>'
              '<nav class="vd-jump" aria-label="%s"><ol>%s</ol></nav></section>' % (E(t["kicker"]), E(t["h1"]), E(t["lead"]), E(t["jump_label"]), jump)
            + '<section class="vd-today" aria-labelledby="h-today"><h2 id="h-today">%s</h2><p>%s</p></section>' % (E(t["today"]["h"]), E(t["today"]["text"]))
            + '<h2 class="vd-h">%s</h2>' % E(t["points_h"]) + parts
            + '<section class="vd-qs" id="questions" aria-labelledby="h-qs"><h2 id="h-qs">%s</h2>%s</section>' % (E(t["questions"]["h"]), qs)
            + part(t["part"])
            + '<section class="vz-quiet" aria-labelledby="h-more"><h2 id="h-more">%s</h2><ul>%s</ul></section>' % (E(t["more_links"]["h"]), more))
    head = PAGE.replace('<meta name="description"', '<meta name="robots" content="noindex">\n<meta name="description"').replace(
        '<link rel="stylesheet" href="/en/_app/vision.css">', '<link rel="stylesheet" href="/en/_app/vision.css">\n<link rel="stylesheet" href="/en/_app/vision-draft.css">').replace(
        "The vision page. GENERATED by tools/vision_page.py from site/vision.yml", "A DRAFT of the vision page, for comparison. GENERATED by tools/vision_page.py from site/vision-draft.yml").replace(
        '<script src="/en/_app/vision.js" defer></script>\n', "")
    return head % dict(lang=lang, dir=t["dir"], title=E(t["title"]), desc=E(t["description"]), others=others, body=body, foot=E(t["foot_note"]),
                       prov=E("AI draft (%s, %s), not reviewed by a person.%s" % (cfg["provenance"]["model"], cfg["provenance"]["date"],
                                                                                  " " + cfg["provenance"][lang] + "." if cfg["provenance"].get(lang) else "")),
                       font='<link rel="stylesheet" href="/assets/vazirmatn.css">\n' if fa else "")


def build_draft(dist):
    """the draft pages, when site/vision-draft.yml exists: /<lang>/vision-draft/ (no hreflang links, no text copy, no search entry)"""
    if not os.path.isfile(os.path.join(ROOT, DRAFT)):
        return []
    cfg = load(DRAFT); made = []
    cfg["_langs"] = [k for k, v in cfg.items() if isinstance(v, dict) and v.get("dir")]
    for lang in cfg["_langs"]:
        if not os.path.isdir(os.path.join(dist, lang)):
            continue
        d = os.path.join(dist, lang, "vision-draft"); os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(draft_page(cfg, lang))
        made.append("/%s/vision-draft/" % lang)
    shutil.copy(os.path.join(ROOT, "shell", "vision-draft.css"), os.path.join(dist, "en/_app", "vision-draft.css"))
    return made


# ---- the text copy -----------------------------------------------------------------------------------------------------------

def blocks(cfg, lang):
    """the page as plain text blocks, the same number and order in every language: (kind, text); kind is '#', '##', 'p' or 'label'"""
    t = cfg[lang]; head, pts, own = vision(lang)
    out = [("#", t["md_title"]), ("p", "%s. %s" % (head, t["lead"]))]
    for i in t["ideas"]:
        if i["key"] == "contribute":
            out.append(("label", "(living-knowledge)="))
        out += [("##", i["h"]), ("p", "%s: %s" % (t["was"], i["was"])), ("p", i["text"]), ("p", "%s %s" % (t["how"], i["how"])), ("p", "%s %s" % (t["today"], i["now"]))]
    out += [("##", t["schools"]["h"]), ("p", t["schools"]["sub"]), ("##", t["part"]["h"])]
    out += [("p", "%s: %s" % (x["have"], x["text"])) for x in t["part"]["items"]]
    return out


def text():
    cfg = config(); pv = cfg["provenance"]; en = blocks(cfg, "en")
    n = os.path.basename(pv["prompt"]).split("-")[0]
    md = ['---\ntitle: %s\noptions:\n  provenance:\n    made_by: "%s"\n    prompt: %s\n    human_reviewed: false\n---\n' % (cfg["en"]["md_title"], pv["made_by"], pv["prompt"]),
          "<!-- GENERATED by `python3 tools/vision_page.py --text` from site/vision.yml: change the words there. This is the text copy of the vision page;\n"
          "     the page people see at /en/vision/ is drawn from the same words by tools/vision_page.py. -->\n"]
    for k, x in en:
        md.append(x + "\n" if k in ("p", "label") else "%s %s\n" % (k, x))
    md.append("<!-- provenance-footer -->\n---\n\n*Made with AI (model %s) from [prompt %s](https://ososcience.duckdns.org/provenance-files/prompts/%s) · not yet reviewed by a person · "
              "[history](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/site/vision.yml) · [AI provenance](provenance.md)*" % (pv["model"], n, os.path.basename(pv["prompt"])))
    out = "\n".join(md).replace("(living-knowledge)=\n\n", "(living-knowledge)=\n") + "\n"
    open(os.path.join(ROOT, "site/vision.md"), "w", encoding="utf-8").write(out)
    q = lambda s: json.dumps(s, ensure_ascii=False)
    for lang in cfg["_langs"]:
        if lang == "en":
            continue
        po = ['# OSOS public site: %s translation.\n# Source: the English MyST page of the same path.\n# Written from site/vision.yml by tools/vision_page.py --text.\nmsgid ""\nmsgstr ""\n'
              '"Project-Id-Version: osos-site\\n"\n"POT-Creation-Date: %s 00:00+0000\\n"\n"Last-Translator: see the comment on each entry\\n"\n"Language-Team: %s\\n"\n"Language: %s\\n"\n'
              '"MIME-Version: 1.0\\n"\n"Content-Type: text/plain; charset=UTF-8\\n"\n"Content-Transfer-Encoding: 8bit\\n"\n"Plural-Forms: nplurals=1; plural=0;\\n"\n' % (lang, pv["date"], lang, lang)]
        seen = set()
        for (k, a), (_, b) in zip(en, blocks(cfg, lang)):
            if k == "label" or a in seen:
                continue
            seen.add(a)
            kind = "Plain text" if k == "p" else "Title " + k
            po.append("# AI draft: model=%s, prompt=site/vision.yml (%s block),\n# date=%s\n#. type: %s\n#: vision.md\n%smsgid %s\nmsgstr %s\n" % (
                pv["model"], lang, pv["date"], kind, "" if k == "p" else "#, no-wrap\n", q(a), q(b)))
        open(os.path.join(ROOT, "locales", lang, "LC_MESSAGES", "vision.po"), "w", encoding="utf-8").write("\n".join(po))
    print("wrote site/vision.md and the PO file of", ", ".join(l for l in cfg["_langs"] if l != "en"))


if __name__ == "__main__":
    if sys.argv[1:] == ["--text"]:
        text()
    elif len(sys.argv) == 2 and os.path.isdir(sys.argv[1]):
        print("vision page:", " ".join(build(sys.argv[1])))
    else:
        sys.exit(__doc__)
