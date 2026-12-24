#!/usr/bin/env python3
"""The vision page, "Science that everyone can learn, check and carry further", in English and Farsi: /en/vision/ and /fa/vision/.

Usage:
  vision_page.py DIST      write DIST/<lang>/vision/index.html for every language of site/vision.yml whose folder exists in DIST, copy
                           shell/vision.css, shell/vision-draft.css and shell/vision.js to DIST/en/_app/, and write the redirects from the old preview
                           address /<lang>/vision-draft/ to /<lang>/vision/ (build hook tools/build_hooks/vision-page.sh)
  vision_page.py --text    write the text copy site/vision.md (search, the MyST tree, text readers) and its Farsi PO file
                           locales/fa/LC_MESSAGES/vision.po from the same words

The page in one screen: the vision in one line and two sentences, with its four parts as one row; what exists today, said once;
then one short part per point (the world today in one quiet line, the end state, a picture where it helps, what exists on OSOS
today; how we get there opens on request). The part about learning carries the tree of science through time, six real moments;
the part about carrying an idea further carries a chain, one branch of that tree told as who brought it, who doubted it, who
carried it on. Then open science in its five meanings (the five schools), the questions people ask, and how a person takes part.

All words come from site/vision.yml, including the vision sentence (the objective record of site/map/graph.yml and the landing are
the author's to change; see docs/VISION-REEVALUATION-2026-12-17.md). The five schools are read from site/landing.yml.
The wording before 2026-12-17 is history in site/vision-2026-12-16.yml (not rendered).
AI draft, the wording direction approved by the author, the exact text not reviewed by a person."""
if __package__:
    from . import brand
else:
    import brand
import html, json, os, re, shutil, sys
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E = lambda s: html.escape(str(s), quote=True)
FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def load(rel):
    return yaml.safe_load(open(os.path.join(ROOT, rel), encoding="utf-8")) or {}


def num(n, t):
    return str(n).translate(FA_DIGITS) if t["dir"] == "rtl" else str(n)


def part(p):
    li = "".join('<li><a href="%s"><span class="vz-have"><span class="vz-lbl">%s</span>%s</span><span class="vz-do">%s</span></a></li>' % (
        E(x["href"]), E(p["have"]), E(x["have"]), E(x["text"])) for x in p["items"])
    return '<section class="vz-part" id="take-part" aria-labelledby="h-part"><h2 id="h-part">%s</h2><p class="vz-sub">%s</p><ul class="vz-doors">%s</ul></section>' % (
        E(p["h"]), E(p["sub"]), li)


# the branches of the tree picture (a 100 x 100 field, y grows downwards): class, path
BRANCHES = (
    ("far", "M19,80 Q9,50 11,6"), ("far", "M81,71 Q92,44 90,6"), ("far", "M27,27 L25,6"), ("far", "M77,23 L78,6"),
    ("", "M50,97 L50,62"), ("", "M50,89 Q33,88 19,80"), ("", "M50,81 Q67,80 81,71"),
    ("", "M50,62 Q46,56 40,53"), ("", "M40,53 Q31,42 27,27"), ("", "M50,62 Q62,57 71,47"), ("dash", "M71,47 Q77,36 77,23"),
)


def tree(tr, spots):
    """the tree of science through time (kept from the page of 2026-12-16): six real moments as buttons on a drawn tree; their
    texts are a list under it (all shown without scripts; with shell/vision.js the chosen one)"""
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
    S = ((load("site/landing.yml").get("schools") or {}).get(lang) or [])
    li = "".join("<li><b>%s</b><span>%s</span></li>" % (E(x["name"]), E(x["sub"])) for x in S)
    return ('<section class="vz-schools vd-sch" id="open-science" aria-labelledby="h-schools"><h2 id="h-schools">%s</h2><p class="vz-sub">%s</p><ol>%s</ol>'
            '<p class="vz-slink"><a href="%s">%s</a> <span>%s</span></p></section>') % (E(sc["h"]), E(sc["sub"]), li, E(sc["link"]["href"]), E(sc["link"]["text"]), E(sc["source"]))


def page(cfg, lang):
    """the vision page of one language, all words from site/vision.yml: the vision in one line and two sentences with the four parts as one
    row, what exists today said once and early, then one short part per point (the world today as one quiet line, the end state, a
    picture where the point has one, what exists today; how we get there opens on request; a point may carry a `tree`, six moments of
    science through time, or a `chain`: one idea told as who brought it, who doubted it, who carried it on), open science in its five
    meanings, the questions people ask, and how to take part."""
    t = cfg[lang]; fa = t["dir"] == "rtl"
    chain = lambda c: "" if not c else '<ol class="vd-chain" aria-label="%s">%s</ol>' % (E(c["label"]), "".join(
        '<li><span class="vd-when">%s</span><b>%s</b> <i>%s</i><span class="vd-what">%s</span></li>' % (E(x["when"]), E(x["who"]), E(x["did"]), E(x["text"])) for x in c["steps"]))
    others = "".join('<link rel="alternate" hreflang="%s" href="/%s/vision/">' % (l, l) for l in cfg["_langs"])   # the language switch of the top bar
    jump = "".join('<li class="vz-k-%s"><a href="#%s"><span class="vz-num" aria-hidden="true">%s</span>%s</a></li>' % (
        E(p["key"]), E(p["key"]), num(n, t), E(p["short"])) for n, p in enumerate(t["points"], 1))
    parts = "".join(
        '<section class="vz-idea vd-point vz-k-%s" id="%s" aria-labelledby="h-%s">%s<span class="vz-num" aria-hidden="true">%s</span><div class="vz-want">'
        '<p class="vd-was"><b>%s</b> %s</p><h2 id="h-%s">%s</h2><p class="vz-text">%s</p>%s%s<p class="vz-now"><b>%s</b> %s <a href="%s">%s</a></p>'
        '<details class="vd-more"><summary>%s</summary><p>%s</p></details></div></section>' % (
            E(p["key"]), E(p["key"]), E(p["key"]), '<span id="living-knowledge"></span>' if p["key"] == "contribute" else "", num(n, t),
            E(t["was"]), E(p["was"]), E(p["key"]), E(p["h"]), E(p["text"]), tree(p["tree"], cfg["tree_spots"]) if p.get("tree") else "", chain(p.get("chain")),
            E(t["now"]), E(p["now"]), E(p["link"]["href"]), E(p["link"]["text"]), E(t["more"]), E(p["how"][0].upper() + p["how"][1:]))
        for n, p in enumerate(t["points"], 1))
    qs = "".join("<details><summary>%s</summary><p>%s</p></details>" % (E(q["q"]), E(q["a"])) for q in t["questions"]["items"])
    more = "".join('<li><a href="%s">%s</a></li>' % (E(l["href"]), E(l["text"])) for l in t["more_links"]["links"])
    body = ('<section class="vd-hero"><p class="vz-kicker">%s</p><h1>%s</h1><p class="vz-lead">%s</p>'
              '<nav class="vd-jump" aria-label="%s"><ol>%s</ol></nav></section>' % (E(t["kicker"]), E(t["h1"]), E(t["lead"]), E(t["jump_label"]), jump)
            + '<section class="vd-today" aria-labelledby="h-today"><h2 id="h-today">%s</h2><p>%s</p></section>' % (E(t["today"]["h"]), E(t["today"]["text"]))
            + '<h2 class="vd-h">%s</h2>' % E(t["points_h"]) + parts + schools(t, lang)
            + '<section class="vd-qs" id="questions" aria-labelledby="h-qs"><h2 id="h-qs">%s</h2>%s</section>' % (E(t["questions"]["h"]), qs)
            + part(t["part"])
            + '<section class="vz-quiet" aria-labelledby="h-more"><h2 id="h-more">%s</h2><ul>%s</ul></section>' % (E(t["more_links"]["h"]), more))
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
     The words before 2026-12-17 are kept in site/vision-2026-12-16.yml.
     %(prov)s -->
%(font)s<link rel="stylesheet" href="/en/_app/shell.css">
<link rel="stylesheet" href="/en/_app/vision.css">
<link rel="stylesheet" href="/en/_app/vision-draft.css">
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
    cfg = brand.expand(load("site/vision.yml"))
    cfg["_langs"] = [k for k, v in cfg.items() if isinstance(v, dict) and v.get("dir")]
    return cfg


REDIRECT = """<!DOCTYPE html>
<html lang="%(lang)s" dir="%(dir)s">
<head>
<meta charset="utf-8">
<meta name="robots" content="noindex">
<title>%(title)s</title>
<link rel="canonical" href="%(to)s">
<meta http-equiv="refresh" content="0; url=%(to)s">
</head>
<body><main><p><a href="%(to)s">%(to)s</a></p></main></body>
</html>
"""


def build(dist):
    cfg = config(); made = []
    for lang in cfg["_langs"]:
        if not os.path.isdir(os.path.join(dist, lang)):
            continue
        d = os.path.join(dist, lang, "vision"); os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(page(cfg, lang))
        made.append("/%s/vision/" % lang)
        d = os.path.join(dist, lang, "vision-draft"); os.makedirs(d, exist_ok=True)   # the preview address of 2026-12-17 still works
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(REDIRECT % dict(
            lang=lang, dir=cfg[lang]["dir"], title=E(cfg[lang]["title"]), to="/%s/vision/" % lang))
    os.makedirs(os.path.join(dist, "en/_app"), exist_ok=True)
    for f in ("vision.css", "vision-draft.css", "vision.js"):
        shutil.copy(os.path.join(ROOT, "shell", f), os.path.join(dist, "en/_app", f))
    return made


# ---- the text copy -----------------------------------------------------------------------------------------------------------

def blocks(cfg, lang):
    """the page as plain text blocks, the same number and order in every language: (kind, text); kind is '#', '##', '###' or 'p'"""
    t = cfg[lang]
    out = [("#", t["title"]), ("p", "%s. %s" % (t["h1"], t["lead"])), ("##", t["today"]["h"]), ("p", t["today"]["text"]), ("##", t["points_h"])]
    for p in t["points"]:
        out.append(("p", "%s %s" % (t["was"], p["was"])))
        if p["key"] == "contribute":
            out.append(("label", "(living-knowledge)="))   # older pages link to vision.md#living-knowledge; a MyST label must stand right above its heading
        out += [("###", p["h"]), ("p", p["text"])]
        if p.get("tree"):
            out += [("p", "%s: %s" % (p["tree"]["label"], " ".join("%s, %s (%s): %s" % (x["name"], x["when"], x["field"], x["text"]) for x in p["tree"]["nodes"])))]
        if p.get("chain"):
            out += [("p", "%s: %s" % (p["chain"]["label"], " ".join("%s, %s %s: %s" % (x["when"], x["who"], x["did"], x["text"]) for x in p["chain"]["steps"])))]
        out += [("p", "%s %s" % (t["now"], p["now"])), ("p", "%s %s" % (t["how"], p["how"]))]
    out += [("##", t["schools"]["h"]), ("p", t["schools"]["sub"]), ("##", t["questions"]["h"])]
    for q in t["questions"]["items"]:
        out += [("###", q["q"]), ("p", q["a"])]
    out += [("##", t["part"]["h"]), ("p", t["part"]["sub"])]
    out += [("p", "%s: %s" % (x["have"], x["text"])) for x in t["part"]["items"]]
    return out


def text():
    cfg = config(); pv = cfg["provenance"]; en = blocks(cfg, "en")
    n = os.path.basename(pv["prompt"]).split("-")[0]
    md = ['---\ntitle: %s\noptions:\n  provenance:\n    made_by: "%s"\n    prompt: %s\n    human_reviewed: false\n---\n' % (cfg["en"]["title"], pv["made_by"], pv["prompt"]),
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
