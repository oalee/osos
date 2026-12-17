#!/usr/bin/env python3
"""A DRAFT of the landing page, for the author to compare with the live one: /en/landing-draft/ and /fa/landing-draft/.

Usage:
  landing_draft.py DIST    write DIST/<lang>/landing-draft/index.html for every language of site/landing-draft.yml whose folder
                           exists in DIST, and copy shell/landing-draft.css to DIST/en/_app/ (build hook
                           tools/build_hooks/zzzzzzzzzzz-landing-draft.sh, after the landing hook)

It does not touch the landing (/en/, /fa/), site/landing.yml or tools/landing_v3.py. The page is not linked from anywhere and is
marked noindex. All its words come from site/landing-draft.yml; the video is the one the built landing of the same language shows
(taken from DIST/<lang>/index.html, between its landing-video marks), so the draft never shows a video the landing does not.

The page in one screen: the vision's headline, what OSOS is in two sentences, the video. Then the four things a person can do
here today (learn, check, carry further, work together), one real question followed through its life, what exists today, and
the quiet links. Design: docs/SYSTEM-REDESIGN-2026-12-17.md. AI draft, not reviewed by a person."""
import html, os, re, shutil, sys
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = "site/landing-draft.yml"
E = lambda s: html.escape(str(s), quote=True)
FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
VIDEO = re.compile(r"<!-- landing-video [a-z]+ -->(.*?)<!-- /landing-video -->", re.S)


def video(dist, lang):
    """the landing's own video block of this language (player or its 'not ready' line), or nothing"""
    try:
        m = VIDEO.search(open(os.path.join(dist, lang, "index.html"), encoding="utf-8").read())
    except OSError:
        return ""
    return re.sub(r'<p class="v3-script">.*?</p>', "", m.group(1), flags=re.S) if m else ""


def page(cfg, lang, vid):
    t = cfg[lang]; fa = t["dir"] == "rtl"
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
    body = (
        '<p class="ld-draft">%s <a href="%s">%s</a></p>' % (E(t["draft_note"]), E(t["draft_link"]["href"]), E(t["draft_link"]["text"]))
        + '<section class="ld-hero%s"><div class="ld-htext"><p class="ld-kicker">%s</p><h1>%s</h1><p class="ld-lead">%s</p>'
          '<p class="ld-vlink"><a href="%s">%s <span aria-hidden="true">%s</span></a></p></div>%s</section>' % (
              " ld-hasvideo" if vid else "", E(t["kicker"]), E(t["h1"]), E(t["lead"]), E(t["vision_link"]["href"]), E(t["vision_link"]["text"]), arrow,
              '<div class="ld-video" id="video">%s</div>' % vid if vid else "")
        + '<section class="ld-do" aria-labelledby="h-do"><h2 id="h-do" class="ld-h">%s</h2><ol>%s</ol></section>' % (E(t["do_h"]), do)
        + '<section class="ld-life" aria-labelledby="h-life"><div class="ld-lhead"><h2 id="h-life">%s</h2><p>%s</p></div>'
          '<ol class="ld-chain">%s</ol><p class="ld-llinks">%s</p></section>' % (E(L["h"]), E(L["sub"]), steps, llinks)
        + '<section class="ld-today" aria-labelledby="h-today"><h2 id="h-today">%s</h2><p>%s</p></section>' % (E(t["today"]["h"]), E(t["today"]["text"]))
        + '<section class="ld-quiet" aria-labelledby="h-more"><h2 id="h-more">%s</h2><ul>%s</ul></section>' % (E(t["more"]["h"]), more))
    pv = cfg["provenance"]
    return PAGE % dict(
        lang=lang, dir=t["dir"], title=E(t["title"]), desc=E(t["description"]), body=body, foot=E(t["foot_note"]),
        others="".join('<link rel="alternate" hreflang="%s" href="/%s/landing-draft/">' % (l, l) for l in cfg["_langs"]),   # the language switch of the top bar
        prov=E("AI draft (%s, %s), not reviewed by a person.%s" % (pv["model"], pv["date"], " " + pv[lang] + "." if pv.get(lang) else "")),
        font='<link rel="stylesheet" href="/assets/vazirmatn.css">\n' if fa else "")


PAGE = """<!DOCTYPE html>
<html lang="%(lang)s" dir="%(dir)s">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s</title>
<meta name="robots" content="noindex">
<meta name="description" content="%(desc)s">
<!-- A DRAFT of the landing page, for comparison. GENERATED by tools/landing_draft.py from site/landing-draft.yml: change the words there, not here.
     %(prov)s -->
%(font)s<link rel="stylesheet" href="/en/_app/shell.css">
<link rel="stylesheet" href="/en/_app/ladder.css">
<link rel="stylesheet" href="/en/_app/landing-draft.css">
%(others)s
<script>(function(){try{var v=localStorage.getItem('osos.theme');if(v==='light'||v==='dark')document.documentElement.setAttribute('data-theme',v);}catch(e){}})();</script>
</head>
<body>
<link rel="stylesheet" href="/assets/osos-topbar.css"><script src="/assets/osos-topbar.js"></script>
<main class="ld" id="landing-draft">
%(body)s
</main>
<footer class="bar ld-bar"><span class="note">%(foot)s</span></footer>
<script>(function(){var v=document.querySelector('.ld-video video'),b=document.querySelector('.ld-video .lad-play');if(!v)return;
if(b)b.onclick=function(){v.controls=true;b.hidden=true;var p=v.play();if(p&&p.catch)p.catch(function(){});};
v.addEventListener('error',function(){var x=v.closest('.ld-video');if(x)x.hidden=true;},true);})();</script>
</body>
</html>
"""


def build(dist):
    cfg = yaml.safe_load(open(os.path.join(ROOT, DATA), encoding="utf-8")) or {}
    cfg["_langs"] = [k for k, v in cfg.items() if isinstance(v, dict) and v.get("dir")]
    made = []
    for lang in cfg["_langs"]:
        if not os.path.isdir(os.path.join(dist, lang)):
            continue
        d = os.path.join(dist, lang, "landing-draft"); os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(page(cfg, lang, video(dist, lang)))
        made.append("/%s/landing-draft/" % lang)
    os.makedirs(os.path.join(dist, "en/_app"), exist_ok=True)
    shutil.copy(os.path.join(ROOT, "shell", "landing-draft.css"), os.path.join(dist, "en/_app", "landing-draft.css"))
    return made


if __name__ == "__main__":
    if len(sys.argv) == 2 and os.path.isdir(sys.argv[1]):
        if not os.path.isfile(os.path.join(ROOT, DATA)):
            print("landing draft: no %s, nothing written" % DATA)
        else:
            print("landing draft:", " ".join(build(sys.argv[1])))
    else:
        sys.exit(__doc__)
