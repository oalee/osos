#!/usr/bin/env python3
"""The page "How OSOS works", in English and Farsi: /en/how-it-works/ and /fa/how-it-works/ (docs/PAGE-MAP.md).

Usage:
  how_page.py DIST      write DIST/<lang>/how-it-works/index.html for every language of site/how-it-works.yml whose folder exists in
                        DIST (over the MyST page of the base build) and copy shell/how.css to DIST/en/_app/
                        (build hook tools/build_hooks/how-page.sh)
  how_page.py --text    write site/how-it-works.md for search and text readers. Only regenerate a language's
                        catalogue when it uses the same diagram as the source.

The page, plain first and deeper on request: what open science means, in the author's definition; how OSOS is built to do it today, as
one diagram with its text equivalent and an honest list of what works, what is by invitation and what is only planned; the system part
by part (`system`: the seven kinds of infrastructure and the technical layer, each part with what it does for a person, what it runs
on today and what is missing, and the links to the design documents; this is the system design page for readers); the design is
open too (where to read the design, the decisions and the code, and how to raise an issue or propose a change today); make it better
together. All words come from site/how-it-works.yml.

The diagram is one ordered list shared with the landing. The connectors
are drawn in shell/how-system.css. `gloss()` marks the first use of "open source" and "Git" for the
shared glossary of the shell.
AI draft (claude-fable-5-2, diagram by GPT-6), not reviewed by a person."""
if __package__:
    from . import brand
else:
    import brand
import html, json, os, re, shutil, sys
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E = lambda s: html.escape(str(s), quote=True)


def config():
    with open(os.path.join(ROOT, "site", "how-it-works.yml"), encoding="utf-8") as source:
        cfg = brand.expand(yaml.safe_load(source))
    cfg["_langs"] = [k for k, v in cfg.items() if isinstance(v, dict) and v.get("dir")]
    return cfg


# ---- the diagram -------------------------------------------------------------------------------------------------------------

CAPTION_LINK = re.compile(r"\[([^\[\]]+)\]\((/(?!/)[\w/#-]*)\)")


def diagram_css(design):
    return "how-system.css" if "flow" in design else "how-cycle.css"


def diagram(t, lang, *, landing=False):
    """One reading order. Only the optional layout comparison needs script."""
    design = t["design"]
    if "flow" not in design:
        return cycle(design["cycle"], t["dir"] == "rtl")
    flow = design["flow"]
    items = []
    for part in flow["parts"]:
        text = part.get("landing_text", part["text"]) if landing else part["text"]
        caption = CAPTION_LINK.sub(r'<a href="\2">\1</a>', E(text))
        items.append(
            f'<li class="hs-{E(part["key"])}">'
            f'<a class="hs-name" href="{E(part["href"])}">{E(part["name"])}</a>'
            f'<span class="hs-caption">{caption}</span></li>')
    return (
        f'<div class="hs" lang="{E(lang)}" dir="{E(t["dir"])}">'
        '<script>if(new URLSearchParams(location.search).get("how")==="b")'
        'document.currentScript.parentElement.dataset.how="b"</script>'
        f'<p class="hs-intro">{E(flow["intro"])}</p>'
        f'<p class="hs-access">{E(flow["access"])}</p>'
        f'<ol role="list">{"".join(items)}</ol>'
        f'<p class="hs-feedback"><span>{E(flow["feedback"])}</span></p>'
        '</div>')


def diagram_words(design):
    if "flow" not in design:
        yield from cycle_words(design["cycle"])
        return
    flow = design["flow"]
    yield flow["intro"]
    yield flow["access"]
    for part in flow["parts"]:
        yield part["name"] + ". " + CAPTION_LINK.sub(r"\1", part["text"])
    yield flow["feedback"] + "."


# Keep the previous diagram for locales awaiting translation.
FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")

# The first four marks pair a person with the object of their work. Their text
# equivalents are the links and sentences, always in reading order.
CYCLE_ICONS = (
    # reader and question
    'M3 39q0-12 12-12t12 12M9 15a6 6 0 1 1 12 0v3a6 6 0 0 1-12 0zM9 15l7-3 5 3'
    'M25 5h19v16H33l-5 5v-5h-3zM31 11a3 3 0 1 1 5 2l-2 1m0 3v.2',
    # contributor and manuscript
    'M3 39q0-12 12-12t12 12M8 16a7 7 0 1 1 14 0v2a7 7 0 1 1-14 0zM8 16q5 1 9-5l5 5'
    'M26 7h15v14m-15-14v17m4-12h7m-7 5h5M30 39l1-5 10-10 4 4-10 10z',
    # reviewer checking a source
    'M2 39q0-12 12-12t12 12M8 16a6 7 0 1 0 12 0 6 7 0 1 0-12 0M5 24V15a9 9 0 0 1 18 0v9'
    'M8 15q5 0 7-4l5 4M26 19a8 8 0 1 0 16 0 8 8 0 1 0-16 0M39 25l6 8M31 17h6m-6 4h4',
    # author and public reply
    'M3 39q0-12 12-12t12 12M8 16a7 7 0 1 1 14 0v2a7 7 0 0 1-14 0zM8 16l5-3 9 3M10 28l5 6 5-6'
    'M25 5h19v16H33l-5 5v-5h-3zM29 13l4 4 7-8',
    # two changes in the history
    'M12 14v18m0 0q1-8 12-8t12-10M12 14a5 5 0 1 0 0-10 5 5 0 1 0 0 10'
    'M12 42a5 5 0 1 0 0-10 5 5 0 1 0 0 10M36 14a5 5 0 1 0 0-10 5 5 0 1 0 0 10',
    # published pages
    'M24 13Q16 6 4 9v27q12-3 20 4 8-7 20-4V9q-12-3-20 4v27'
    'M10 16l8 2m-8 5 8 2m12-7 8-2m-8 9 8-2',
)


def cycle(c, rtl):
    """The visible diagram is its own text alternative. The two pages share it."""
    items = []
    for i, (step, path) in enumerate(zip(c["steps"], CYCLE_ICONS, strict=True), 1):
        number = str(i).translate(FA_DIGITS) if rtl else str(i)
        mark = (
            '<span class="hc-mark" aria-hidden="true">'
            '<svg viewBox="0 0 48 48" width="40" height="40" focusable="false">'
            f'<path d="{path}"/></svg><span>{number}</span></span>')
        detail = E(step.get("text", ""))
        if "sample" in step:
            label = f'<span class="hc-label">{E(step["label"])}</span> ' if "label" in step else ""
            detail += f' <strong>{label}<span>{E(step["sample"])}</span></strong>'
        if "next" in step:
            detail += (
                ' <span class="hc-next"><svg aria-hidden="true" focusable="false" width="20" height="20" viewBox="0 0 20 20">'
                '<path d="M3 9a7 7 0 1 1 2 6M3 3v6h6" fill="none" stroke="currentColor" stroke-width="2"/></svg> '
                f'{E(step["next"])}</span>')
        items.append(
            f'<li><a href="{E(step["href"])}">{mark}{E(step["name"])}</a>'
            f'<span class="hc-text">{detail}</span></li>')
    return (
        f'<div class="hc"><p>{E(c["intro"])}</p><ol role="list">{"".join(items)}</ol>'
        f'<p class="hc-also">{E(c["other"])} <a href="{E(c["href"])}">{E(c["platform"])}</a></p></div>')


def cycle_words(c):
    yield c["intro"]
    for step in c["steps"]:
        words = [step["name"] + ".", step.get("text")]
        if "label" in step:
            words.append(step["label"] + ".")
        words.extend([step.get("sample"), step.get("next")])
        yield " ".join(filter(None, words)).replace("\u00a0", " ")
    yield c["other"] + " " + c["platform"]


# ---- the page ----------------------------------------------------------------------------------------------------------------

def links(items, cls):
    return '<p class="%s">%s</p>' % (cls, "".join('<a href="%s">%s</a>' % (E(l["href"]), E(l["text"])) for l in items))


GLOSS = {"en": (("open-source", r"\bopen[- ]source\b"), ("git", r"\bGit\b")), "fa": (("open-source", "متن‌باز"), ("git", "گیت"))}


def gloss(body, lang):
    """Wrap the first use of "open source" and of "Git" in the text of `body` (html) in <span class="gl" data-term="...">, the hook of the
    shared glossary of the shell. Only running text: not inside a tag, an SVG, a link, a heading, a summary or the page's own menu."""
    todo = dict(GLOSS.get(lang, ())); out = []; skip = 0
    for part in re.split(r"(<[^>]+>)", body):
        m = re.match(r"<(/?)(svg|a|h1|h2|h3|h4|summary|nav|script)\b", part)
        if m:
            skip += -1 if m.group(1) else 1
        elif todo and not skip and not part.startswith("<"):
            for term, rx in list(todo.items()):
                part, n = re.subn(rx, lambda x: '<span class="gl" data-term="%s">%s</span>' % (term, x.group(0)), part, count=1)
                if n:
                    del todo[term]
        out.append(part)
    return "".join(out)


def system(s):
    """the section "The system, part by part": two groups of parts (the seven kinds, the technical layer), then what comes first and
    the design documents"""
    L, S = s["labels"], s["states"]
    def part(p):
        role = '<span class="hw-role">%s</span>' % E(p["role"]) if p.get("role") else ""
        return ('<li class="hw-part hw-p-%s"><h4><span class="hw-pn">%s</span>%s<span class="hw-chip">%s</span></h4><dl>%s</dl></li>' % (
            E(p["state"]), E(p["name"]), role, E(S[p["state"]]),
            "".join('<div><dt>%s</dt><dd>%s</dd></div>' % (E(L[k]), E(p[k])) for k in ("for", "today", "missing"))))
    groups = "".join(
        '<h3 id="parts-%s">%s</h3><p>%s</p><ol class="hw-parts">%s</ol><p class="hw-doc"><a href="%s">%s</a></p>' % (
            E(g["key"]), E(g["h"]), E(g["text"]), "".join(part(p) for p in g["parts"]), E(g["doc"]["href"]), E(g["doc"]["text"]))
        for g in s["groups"])
    docs = "".join('<li><a href="%s"><strong>%s</strong><span>%s</span></a></li>' % (E(x["href"]), E(x["text"]), E(x["sub"])) for x in s["docs"])
    return ('<section class="hw-sec" id="parts" aria-labelledby="h-parts"><h2 id="h-parts">%s</h2><p>%s</p>'
            '<div class="ol-today hw-honest hw-honest-top"><p>%s</p></div>%s'
            '<h3>%s</h3><ol class="hw-next">%s</ol><h3>%s</h3><ul class="hw-cards">%s</ul><p class="hw-quiet">%s</p></section>' % (
                E(s["h"]), E(s["intro"]), E(s["honest"]), groups, E(s["next_h"]), "".join("<li>%s</li>" % E(x) for x in s["next"]),
                E(s["docs_h"]), docs, E(s["docs_note"])))


def page(cfg, lang):
    t = cfg[lang]; rtl = t["dir"] == "rtl"
    o, d, r, g = t["open"], t["design"], t["recursive"], t["together"]
    nav = "".join('<li><a href="%s">%s</a></li>' % (E(n["href"]), E(n["text"])) for n in t["nav"])
    points = "".join('<li><strong>%s</strong><span>%s</span></li>' % (E(p["name"]), E(p["text"])) for p in o["points"])
    state = "".join('<section class="hw-st hw-st-%s"><h4>%s</h4><ul>%s</ul></section>' % (
        E(s["key"]), E(s["h"]), "".join("<li>%s</li>" % E(i) for i in s["items"])) for s in d["state"]["groups"])
    dl = lambda items: "".join('<div><dt>%s</dt><dd>%s</dd></div>' % (E(i["name"]), E(i["text"]) +
        (' <a href="%s">%s</a>' % (E(i["href"]), E(i["link"])) if "link" in i else "")) for i in items)
    read = "".join('<li><a href="%s"><strong>%s</strong><span>%s</span></a></li>' % (E(x["href"]), E(x["text"]), E(x["sub"])) for x in r["read"])
    body = (
        '<p class="ol-kicker">%s</p><h1 class="ol-h1">%s</h1><p class="ol-lead">%s</p>' % (E(t["kicker"]), E(t["h1"]), E(t["lead"]))
        + '<nav class="hw-nav" aria-label="%s"><ol>%s</ol></nav>' % (E(t["nav_label"]), nav)
        + '<section class="hw-sec" id="open" aria-labelledby="h-open"><h2 id="h-open">%s</h2><p>%s</p><ol class="hw-points">%s</ol>'
          '<div id="method"><p>%s</p><p>%s</p><p><a href="/%s/papers/open-science-civic-tech/">%s</a></p></div>'
          '<p>%s</p><p class="hw-credit">%s <a href="%s">%s</a></p>'
          '<details class="hw-more"><summary>%s</summary>%s%s</details></section>' % (
              E(o["h"]), E(o["intro"]), points, E(o["tools"]), E(o["technical"]), lang, E(o["try"]), E(o["some"]), E(o["credit"]), E(o["credit_link"]["href"]), E(o["credit_link"]["text"]),
              E(o["deeper"]["summary"]), "".join("<p>%s</p>" % E(x) for x in o["deeper"]["text"]), links(o["deeper"]["links"], "hw-links"))
        + '<section class="hw-sec" id="design" aria-labelledby="h-design"><h2 id="h-design">%s</h2>%s'
          '<h3>%s</h3><div class="hw-state">%s</div></section>' % (
              E(d["h"]), gloss(diagram(t, lang), lang), E(d["state"]["h"]), state)
        + system(t["system"])
        + '<section class="hw-sec" id="recursive" aria-labelledby="h-rec"><h2 id="h-rec">%s</h2><p>%s</p>'
          '<h3>%s</h3><ul class="hw-cards">%s</ul><p class="hw-quiet">%s</p>'
          '<h3>%s</h3><dl class="hw-dl">%s</dl>'
          '<div class="ol-today hw-honest"><p>%s <a href="%s">%s</a></p></div></section>' % (
              E(r["h"]), E(r["text"]), E(r["read_h"]), read, E(r["read_note"]), E(r["change_h"]), dl(r["change"]),
              E(r["honest"]), E(r["honest_link"]["href"]), E(r["honest_link"]["text"]))
        + '<section class="hw-sec" id="together" aria-labelledby="h-tog"><h2 id="h-tog">%s</h2><p>%s</p>%s</section>' % (
              E(g["h"]), E(g["text"]), links(g["links"], "hw-links"))
        + '<p class="ol-ai hw-ai">%s</p>' % E(t["ai"]))
    return PAGE % dict(lang=lang, dir=t["dir"], title=E(t["title"]), desc=E(t["description"]), body=gloss(body, lang),
                       diagram_css=diagram_css(d),
                       others="".join('<link rel="alternate" hreflang="%s" href="/%s/how-it-works/">' % (l, l) for l in cfg["_langs"] if l != lang),
                       font='<link rel="stylesheet" href="/assets/vazirmatn.css">\n' if rtl else "")


PAGE = """<!DOCTYPE html>
<html lang="%(lang)s" dir="%(dir)s">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s</title>
<meta name="description" content="%(desc)s">
%(others)s
<!-- How OSOS works. GENERATED by tools/how_page.py from site/how-it-works.yml: change the words there. AI draft (claude-fable-5-2, diagram by GPT-6), not reviewed by a person. -->
%(font)s<link rel="stylesheet" href="/en/_app/shell.css">
<link rel="stylesheet" href="/en/_app/how.css">
<link rel="stylesheet" href="/en/_app/%(diagram_css)s">
<script>(function(){try{var v=localStorage.getItem('osos.theme');if(v==='light'||v==='dark')document.documentElement.setAttribute('data-theme',v);}catch(e){}})();</script>
</head>
<body>
<link rel="stylesheet" href="/assets/osos-topbar.css"><script src="/assets/osos-topbar.js"></script>
<main class="hw" id="how-it-works">
%(body)s
</main>
</body>
</html>
"""


def build(dist):
    cfg = config(); made = []
    os.makedirs(os.path.join(dist, "en", "_app"), exist_ok=True)
    for css in ("how.css", "how-cycle.css", "how-system.css"):
        shutil.copy(os.path.join(ROOT, "shell", css), os.path.join(dist, "en", "_app"))
    for lang in cfg["_langs"]:
        if not os.path.isdir(os.path.join(dist, lang)):
            continue
        d = os.path.join(dist, lang, "how-it-works"); os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as output:
            output.write(page(cfg, lang))
        made.append("/%s/how-it-works/" % lang)
    return made


# ---- the text copy -----------------------------------------------------------------------------------------------------------

def blocks(t):
    """Plain text blocks. Only locales using the same diagram can be paired for export."""
    o, d, r, g, y = t["open"], t["design"], t["recursive"], t["together"], t["system"]
    out = [("#", t["title"]), ("p", t["lead"]), ("##", o["h"]), ("p", o["intro"])]
    out += [("p", "%s: %s" % (p["name"], p["text"])) for p in o["points"]]
    out += [("p", o["tools"]), ("p", o["technical"]), ("p", o["some"]), ("p", o["credit"])] + [("p", x) for x in o["deeper"]["text"]]
    out += [("##", d["h"])] + [("p", x) for x in diagram_words(d)] + [("###", d["state"]["h"])]
    for s in d["state"]["groups"]:
        out += [("p", "%s: %s" % (s["h"], " ".join(s["items"])))]
    out += [("##", y["h"]), ("p", y["intro"]), ("p", y["honest"])]
    for grp in y["groups"]:
        out += [("###", grp["h"]), ("p", grp["text"])]
        for p in grp["parts"]:
            out += [("p", "%s (%s). %s %s: %s %s: %s" % (p["name"], y["states"][p["state"]], p["for"], y["labels"]["today"], p["today"], y["labels"]["missing"], p["missing"]))]
    out += [("###", y["next_h"])] + [("p", x) for x in y["next"]]
    out += [("###", y["docs_h"])] + [("p", "%s: %s" % (x["text"], x["sub"])) for x in y["docs"]] + [("p", y["docs_note"])]
    out += [("##", r["h"]), ("p", r["text"]), ("###", r["read_h"])]
    out += [("p", "%s: %s" % (x["text"], x["sub"])) for x in r["read"]]
    out += [("p", r["read_note"]), ("###", r["change_h"])] + [("p", "%s: %s" % (i["name"], i["text"])) for i in r["change"]]
    out += [("p", r["honest"]), ("##", g["h"]), ("p", g["text"])]
    return out


def text():
    cfg = config(); pv = cfg["provenance"]; en = blocks(cfg["en"])
    diagram = set(diagram_words(cfg["en"]["design"]))
    n = os.path.basename(pv["prompt"]).split("-")[0]
    md = ['---\ntitle: %s\noptions:\n  provenance:\n    made_by: "%s"\n    prompt: %s\n    human_reviewed: false\n---\n' % (cfg["en"]["title"], pv["made_by"], pv["prompt"]),
          "<!-- GENERATED by `python3 tools/how_page.py --text` from site/how-it-works.yml: change the words there. This is the text copy of the page;\n"
          "     the page people see at /en/how-it-works/ is drawn from the same words by tools/how_page.py. -->\n"]
    for k, x in en:
        md.append(x + "\n" if k == "p" else "%s %s\n" % (k, x))
    md.append("<!-- provenance-footer -->\n---\n\n*Made with AI (model %s) from [prompt %s](https://ososcience.duckdns.org/provenance-files/prompts/%s) · diagram by %s · not yet reviewed by a person · "
              "[history](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/site/how-it-works.yml) · [AI provenance](provenance.md)*" % (pv["model"], n, os.path.basename(pv["prompt"]), pv["cycle_model"]))
    open(os.path.join(ROOT, "site/how-it-works.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    q = lambda s: json.dumps(s, ensure_ascii=False)
    for lang in cfg["_langs"]:
        if lang == "en" or "flow" not in cfg[lang]["design"]:
            continue
        po = ['# OSOS public site: %s translation.\n# Source: the English MyST page of the same path.\n# Written from site/how-it-works.yml by tools/how_page.py --text.\nmsgid ""\nmsgstr ""\n'
              '"Project-Id-Version: osos-site\\n"\n"POT-Creation-Date: %s 00:00+0000\\n"\n"Last-Translator: see the comment on each entry\\n"\n"Language-Team: %s\\n"\n"Language: %s\\n"\n'
              '"MIME-Version: 1.0\\n"\n"Content-Type: text/plain; charset=UTF-8\\n"\n"Content-Transfer-Encoding: 8bit\\n"\n"Plural-Forms: nplurals=1; plural=0;\\n"\n' % (lang, pv["date"], lang, lang)]
        seen = set()
        for (k, a), (_, b) in zip(en, blocks(cfg[lang]), strict=True):
            if a in seen:
                continue
            seen.add(a)
            kind = "Plain text" if k == "p" else "Title " + k
            prefix = "cycle_" if a in diagram else ""
            po.append("# AI draft: model=%s, prompt=site/how-it-works.yml (%s block),\n# date=%s\n#. type: %s\n#: how-it-works.md\n%smsgid %s\nmsgstr %s\n" % (
                pv[prefix+"model"], lang, pv[prefix+"date"], kind, "" if k == "p" else "#, no-wrap\n", q(a), q(b)))
        open(os.path.join(ROOT, "locales", lang, "LC_MESSAGES", "how-it-works.po"), "w", encoding="utf-8").write("\n".join(po))
        print("wrote the PO file of", lang)
    print("wrote site/how-it-works.md")


if __name__ == "__main__":
    if sys.argv[1:] == ["--text"]:
        text()
    elif len(sys.argv) == 2 and os.path.isdir(sys.argv[1]):
        print("how page:", " ".join(build(sys.argv[1])))
    else:
        sys.exit(__doc__)
