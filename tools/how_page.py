#!/usr/bin/env python3
"""The page "How OSOS works", in English and Farsi: /en/how-it-works/ and /fa/how-it-works/ (docs/PAGE-MAP.md).

Usage:
  how_page.py DIST      write DIST/<lang>/how-it-works/index.html for every language of site/how-it-works.yml whose folder exists in
                        DIST (over the MyST page of the base build) and copy shell/how.css to DIST/en/_app/
                        (build hook tools/build_hooks/how-page.sh)
  how_page.py --text    write the text copy site/how-it-works.md (search, the MyST tree, text readers) and its Farsi PO file
                        locales/fa/LC_MESSAGES/how-it-works.po from the same words

The page, plain first and deeper on request: what open science means, in the author's definition; how OSOS is built to do it today, as
one diagram with its text equivalent and an honest list of what works, what is by invitation and what is only planned; the system part
by part (`system`: the seven kinds of infrastructure and the technical layer, each part with what it does for a person, what it runs
on today and what is missing, and the links to the design documents; this is the system design page for readers); the design is
open too (where to read the design, the decisions and the code, and how to raise an issue or propose a change today); make it better
together. All words come from site/how-it-works.yml.

The diagram is an inline SVG drawn here from the words of the yaml, in two layouts (wide, and narrow for phones; CSS shows one). For a
right-to-left language every x position is mirrored in the drawing itself, so arrows point the way the text reads and no text is
flipped. `diagram(words, rtl, small=True)` is an older small version (the four steps and the record); the landing now draws its own
diagram in HTML from the same words (tools/landing_home.py `system`). `gloss()` marks the first use of "open source" and "Git" for the
shared glossary of the shell.
AI draft (claude-fable-5-2, 2026-12-17), not reviewed by a person."""
import html, json, os, shutil, sys
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E = lambda s: html.escape(str(s), quote=True)


def config():
    cfg = yaml.safe_load(open(os.path.join(ROOT, "site", "how-it-works.yml"), encoding="utf-8"))
    cfg["_langs"] = [k for k, v in cfg.items() if isinstance(v, dict) and v.get("dir")]
    return cfg


# ---- the diagram -------------------------------------------------------------------------------------------------------------

class Draw:
    """A small SVG pen on a field W wide. Positions are given for left-to-right; with rtl every x is mirrored."""

    def __init__(self, w, h, rtl):
        self.W, self.H, self.rtl, self.o = w, h, rtl, []

    def x(self, x):
        return self.W - x if self.rtl else x

    def rect(self, x, y, w, h, cls, r=10):
        self.o.append('<rect class="%s" x="%s" y="%s" width="%s" height="%s" rx="%s"/>' % (cls, self.W - x - w if self.rtl else x, y, w, h, r))

    def text(self, x, y, s, cls, anchor="middle"):
        """anchor 'start' is the side where reading starts: left in English, right in Farsi (the SVG follows the page's direction)"""
        self.o.append('<text class="%s" x="%s" y="%s" text-anchor="%s">%s</text>' % (cls, self.x(x), y, anchor, E(s)))

    def arrow(self, x1, y1, x2, y2, cls="hw-arrow", head=7):
        """a line with a head at (x2, y2); horizontal or vertical only"""
        a, b = self.x(x1), self.x(x2)
        if y1 == y2:
            d = 1 if b > a else -1
            tip = "%s,%s %s,%s %s,%s" % (b, y2, b - d * head, y2 - head * .62, b - d * head, y2 + head * .62)
            line = (a, y1, b - d * (head - 1), y2)
        else:
            d = 1 if y2 > y1 else -1
            tip = "%s,%s %s,%s %s,%s" % (b, y2, b - head * .62, y2 - d * head, b + head * .62, y2 - d * head)
            line = (a, y1, b, y2 - d * (head - 1))
        self.o.append('<line class="%s" x1="%s" y1="%s" x2="%s" y2="%s"/><polygon class="%s-head" points="%s"/>' % ((cls,) + line + (cls, tip)))

    def svg(self, cls, label):
        return ('<svg class="hw-svg %s" viewBox="0 0 %s %s" role="img" aria-label="%s" focusable="false">%s</svg>'
                % (cls, self.W, self.H, E(label), "".join(self.o)))


def _full_wide(d, rtl):
    g = Draw(760, 312, rtl)
    g.text(6, 14, d["places_label"], "hw-lbl", "start")
    for i, p in enumerate(d["places"]):                      # six places, 110 wide, 18 apart
        x = 5 + i * 128
        g.rect(x, 24, 110, 62, "hw-place hw-k-%s" % p["key"])
        g.rect(x, 24, 110, 6, "hw-top hw-k-%s" % p["key"], 3)
        g.text(x + 55, 54, p["name"], "hw-name"); g.text(x + 55, 74, p["sub"], "hw-sub")
    g.arrow(316, 88, 316, 120); g.text(328, 109, d["show"], "hw-note", "start")
    g.rect(5, 122, 622, 98, "hw-band", 12)                   # the life of an idea, under the five places that hold the science
    g.text(19, 143, d["life_label"], "hw-lbl", "start")
    for i, s in enumerate(d["steps"]):                       # four steps, 128 wide, 28 apart
        x = 17 + i * 156
        g.rect(x, 152, 128, 56, "hw-step")
        g.text(x + 64, 176, s["name"], "hw-name"); g.text(x + 64, 196, s["sub"], "hw-sub")
        if i:
            g.arrow(x - 25, 180, x - 3, 180)
    g.arrow(316, 222, 316, 250); g.text(328, 241, d["kept"], "hw-note", "start")
    g.rect(5, 252, 750, 56, "hw-record", 12)
    g.text(380, 276, d["record"], "hw-name"); g.text(380, 296, d["record_sub"], "hw-sub")
    g.arrow(700, 250, 700, 89, "hw-self")                    # the platform's own design: from the record up to About
    return g.svg("hw-wide", d["label"])


def _full_narrow(d, rtl):
    g = Draw(340, 516, rtl)
    g.text(5, 14, d["places_label"], "hw-lbl", "start")
    for i, p in enumerate(d["places"]):                      # six places three by two; About is the last, above the dashed line
        x, y = 4 + (i % 3) * 113, 24 + (i // 3) * 58
        g.rect(x, y, 106, 50, "hw-place hw-k-%s" % p["key"])
        g.rect(x, y, 106, 5, "hw-top hw-k-%s" % p["key"], 2.5)
        g.text(x + 53, y + 25, p["name"], "hw-name"); g.text(x + 53, y + 42, p["sub"], "hw-sub")
    g.arrow(40, 134, 40, 156); g.text(52, 150, d["show"], "hw-note", "start")
    g.rect(4, 158, 248, 268, "hw-band", 12)
    g.text(16, 179, d["life_label"], "hw-lbl", "start")
    for i, s in enumerate(d["steps"]):                       # the four steps, one under the other
        y = 188 + i * 60
        g.rect(16, y, 224, 44, "hw-step")
        g.text(128, y + 19, s["name"], "hw-name"); g.text(128, y + 36, s["sub"], "hw-sub")
        if i:
            g.arrow(128, y - 15, 128, y - 2)
    g.arrow(40, 428, 40, 450); g.text(52, 444, d["kept"], "hw-note", "start")
    g.rect(4, 452, 332, 60, "hw-record", 12)
    g.text(170, 477, d["record"], "hw-name"); g.text(170, 497, d["record_sub"], "hw-sub")
    g.arrow(283, 450, 283, 135, "hw-self")
    return g.svg("hw-narrow", d["label"])


def _small_wide(d, rtl):
    g = Draw(760, 104, rtl)
    for i, s in enumerate(d["steps"]):                       # four steps, 158 wide, 40 apart, each standing on the record
        x = 4 + i * 198
        g.rect(x, 3, 158, 40, "hw-step")
        g.text(x + 79, 28, s["name"], "hw-name")
        if i:
            g.arrow(x - 34, 23, x - 5, 23)
        g.o.append('<line class="hw-tick" x1="%s" y1="44" x2="%s" y2="60"/>' % (g.x(x + 79), g.x(x + 79)))
    g.rect(4, 60, 752, 40, "hw-record", 10)
    g.text(380, 85, "%s · %s" % (d["record"], d["record_sub"]), "hw-rec1")
    return g.svg("hw-wide", d["small_label"])


def _small_narrow(d, rtl):
    g = Draw(340, 226, rtl)
    for i, s in enumerate(d["steps"]):                       # one under the other, as on the full diagram
        y = 3 + i * 44
        g.rect(40, y, 260, 32, "hw-step")
        g.text(170, y + 21, s["name"], "hw-name")
        if i:
            g.arrow(170, y - 11, 170, y - 2)
    g.rect(4, 176, 332, 46, "hw-record", 10)
    g.text(170, 195, d["record"], "hw-rec1"); g.text(170, 213, d["record_sub"], "hw-sub")
    return g.svg("hw-narrow", d["small_label"])


def diagram(d, rtl, small=False):
    """the two layouts of the diagram (CSS shows the one that fits); `d` is the `diagram` block of site/how-it-works.yml"""
    return (_small_wide(d, rtl) + _small_narrow(d, rtl)) if small else (_full_wide(d, rtl) + _full_narrow(d, rtl))


# ---- the page ----------------------------------------------------------------------------------------------------------------

def links(items, cls):
    return '<p class="%s">%s</p>' % (cls, "".join('<a href="%s">%s</a>' % (E(l["href"]), E(l["text"])) for l in items))


GLOSS = {"en": (("open-source", r"\bopen[- ]source\b"), ("git", r"\bGit\b")), "fa": (("open-source", "متن‌باز"), ("git", "گیت"))}


def gloss(body, lang):
    """Wrap the first use of "open source" and of "Git" in the text of `body` (html) in <span class="gl" data-term="...">, the hook of the
    shared glossary of the shell. Only running text: not inside a tag, an SVG, a link, a heading, a summary or the page's own menu."""
    import re
    todo = dict(GLOSS.get(lang, ())); out = []; skip = 0
    for part in re.split(r"(<[^>]+>)", body):
        m = re.match(r"<(/?)(svg|a|h1|h2|h3|h4|summary|nav)\b", part)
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
          '<p>%s</p><p>%s</p><p class="hw-credit">%s <a href="%s">%s</a></p>'
          '<details class="hw-more"><summary>%s</summary>%s%s</details></section>' % (
              E(o["h"]), E(o["intro"]), points, E(o["tools"]), E(o["some"]), E(o["credit"]), E(o["credit_link"]["href"]), E(o["credit_link"]["text"]),
              E(o["deeper"]["summary"]), "".join("<p>%s</p>" % E(x) for x in o["deeper"]["text"]), links(o["deeper"]["links"], "hw-links"))
        + '<section class="hw-sec" id="design" aria-labelledby="h-design"><h2 id="h-design">%s</h2><p>%s</p>'
          '<figure class="hw-fig">%s<figcaption><span class="hw-leg"><span class="hw-dash" aria-hidden="true"></span>%s</span>'
          '<span class="hw-leg">%s</span></figcaption></figure>'
          '<details class="hw-more hw-words"><summary>%s</summary><ol>%s</ol></details>'
          '<h3>%s</h3><div class="hw-state">%s</div></section>' % (
              E(d["h"]), E(d["sub"]), diagram(d["diagram"], rtl), E(d["diagram"]["legend_self"]), E(d["diagram"]["legend_rule"]),
              E(d["words_summary"]), "".join("<li>%s</li>" % E(x) for x in d["words"]),
              E(d["state"]["h"]), state)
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
<!-- How OSOS works. GENERATED by tools/how_page.py from site/how-it-works.yml: change the words there. AI draft (claude-fable-5-2, 2026-12-17), not reviewed by a person. -->
%(font)s<link rel="stylesheet" href="/en/_app/shell.css">
<link rel="stylesheet" href="/en/_app/how.css">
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
    shutil.copy(os.path.join(ROOT, "shell", "how.css"), os.path.join(dist, "en", "_app", "how.css"))
    for lang in cfg["_langs"]:
        if not os.path.isdir(os.path.join(dist, lang)):
            continue
        d = os.path.join(dist, lang, "how-it-works"); os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(page(cfg, lang))
        made.append("/%s/how-it-works/" % lang)
    return made


# ---- the text copy -----------------------------------------------------------------------------------------------------------

def blocks(t):
    """the page as plain text blocks, the same number and order in every language: (kind, text); kind is '#', '##', '###' or 'p'"""
    o, d, r, g, y = t["open"], t["design"], t["recursive"], t["together"], t["system"]
    out = [("#", t["title"]), ("p", t["lead"]), ("##", o["h"]), ("p", o["intro"])]
    out += [("p", "%s: %s" % (p["name"], p["text"])) for p in o["points"]]
    out += [("p", o["tools"]), ("p", o["some"]), ("p", o["credit"])] + [("p", x) for x in o["deeper"]["text"]]
    out += [("##", d["h"]), ("p", d["sub"])] + [("p", x) for x in d["words"]] + [("###", d["state"]["h"])]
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
    n = os.path.basename(pv["prompt"]).split("-")[0]
    md = ['---\ntitle: %s\noptions:\n  provenance:\n    made_by: "%s"\n    prompt: %s\n    human_reviewed: false\n---\n' % (cfg["en"]["title"], pv["made_by"], pv["prompt"]),
          "<!-- GENERATED by `python3 tools/how_page.py --text` from site/how-it-works.yml: change the words there. This is the text copy of the page;\n"
          "     the page people see at /en/how-it-works/ is drawn from the same words by tools/how_page.py. -->\n"]
    for k, x in en:
        md.append(x + "\n" if k == "p" else "%s %s\n" % (k, x))
    md.append("<!-- provenance-footer -->\n---\n\n*Made with AI (model %s) from [prompt %s](https://ososcience.duckdns.org/provenance-files/prompts/%s) · not yet reviewed by a person · "
              "[history](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/site/how-it-works.yml) · [AI provenance](provenance.md)*" % (pv["model"], n, os.path.basename(pv["prompt"])))
    open(os.path.join(ROOT, "site/how-it-works.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    q = lambda s: json.dumps(s, ensure_ascii=False)
    for lang in cfg["_langs"]:
        if lang == "en":
            continue
        po = ['# OSOS public site: %s translation.\n# Source: the English MyST page of the same path.\n# Written from site/how-it-works.yml by tools/how_page.py --text.\nmsgid ""\nmsgstr ""\n'
              '"Project-Id-Version: osos-site\\n"\n"POT-Creation-Date: %s 00:00+0000\\n"\n"Last-Translator: see the comment on each entry\\n"\n"Language-Team: %s\\n"\n"Language: %s\\n"\n'
              '"MIME-Version: 1.0\\n"\n"Content-Type: text/plain; charset=UTF-8\\n"\n"Content-Transfer-Encoding: 8bit\\n"\n"Plural-Forms: nplurals=1; plural=0;\\n"\n' % (lang, pv["date"], lang, lang)]
        seen = set()
        for (k, a), (_, b) in zip(en, blocks(cfg[lang])):
            if a in seen:
                continue
            seen.add(a)
            kind = "Plain text" if k == "p" else "Title " + k
            po.append("# AI draft: model=%s, prompt=site/how-it-works.yml (%s block),\n# date=%s\n#. type: %s\n#: how-it-works.md\n%smsgid %s\nmsgstr %s\n" % (
                pv["model"], lang, pv["date"], kind, "" if k == "p" else "#, no-wrap\n", q(a), q(b)))
        open(os.path.join(ROOT, "locales", lang, "LC_MESSAGES", "how-it-works.po"), "w", encoding="utf-8").write("\n".join(po))
    print("wrote site/how-it-works.md and the PO file of", ", ".join(l for l in cfg["_langs"] if l != "en"))


if __name__ == "__main__":
    if sys.argv[1:] == ["--text"]:
        text()
    elif len(sys.argv) == 2 and os.path.isdir(sys.argv[1]):
        print("how page:", " ".join(build(sys.argv[1])))
    else:
        sys.exit(__doc__)
