#!/usr/bin/env python3
"""The landing in two languages (docs/PLAN-2026-12-11-LANDING-V2.md).
Usage: landing.py DIST
  - fills <!-- landing-video LANG -->…<!-- /landing-video --> in DIST/en/index.html (from shell/index.html) and in the Farsi
    landing (shell/index.fa.html) with the first video of site/landing.yml that is allowed on the site (video/publish.txt) and
    is in this build (variants/video/); when there is none, with one 'not ready yet' line (never an empty player);
  - writes the Farsi landing to DIST/fa/index.html; the reader's old Farsi home is kept at DIST/fa/about-osos/index.html;
  - copies shell/landing.css to DIST/en/_app/.
No text is typed here: labels come from site/landing.yml, the pages from shell/."""
import html, os, re, shutil, sys
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = sys.argv[1]
CFG = yaml.safe_load(open(os.path.join(ROOT, "site/landing.yml"), encoding="utf-8"))
VID = os.path.join(os.path.dirname(os.path.abspath(DIST)), "variants", "video")
MARK = re.compile(r"<!-- landing-video (?P<l>[a-z]+) -->.*?<!-- /landing-video -->", re.S)
FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
E = lambda s: html.escape(s, quote=True)


def published():
    p = os.path.join(ROOT, "video/publish.txt")
    return [l.strip() for l in open(p, encoding="utf-8") if l.strip() and not l.lstrip().startswith("#")] if os.path.exists(p) else []


def seconds(stem):
    """Length of a video = the end of the last caption (the captions are made with the sound)."""
    try:
        ends = re.findall(r"--> (\d+):(\d+):(\d+)\.\d+", open(os.path.join(VID, stem + ".vtt"), encoding="utf-8").read())
        h, m, s = map(int, ends[-1]); return h * 3600 + m * 60 + s
    except Exception:
        return None


def length(c, sec):
    if sec is None:
        return ""
    if sec < 50:
        out = c["seconds"].format(n=int(round(sec / 10.0) * 10))
    else:
        n = max(1, int(round(sec / 60.0))); out = c["minute"] if n == 1 else c["minutes"].format(n=n)
    return out.translate(FA_DIGITS) if c.get("persian_digits") else out


def block(lang):
    c = CFG["video"][lang]; pub = published()
    stem = next((s for s in c["stems"] if s in pub and os.path.exists(os.path.join(VID, s + ".mp4"))), None)
    if not stem:
        return '<p class="l2-coming"><span class="l2-coming-ic" aria-hidden="true"></span>%s</p>' % E(c["coming"]), None
    ln = length(c, seconds(stem)); f = lambda k: E(c[k].format(length=ln))
    poster = ' poster="/variants/video/%s.jpg"' % stem if os.path.exists(os.path.join(VID, stem + ".jpg")) else ""
    track = '<track kind="captions" src="/variants/video/%s.vtt" srclang="%s" label="%s">' % (stem, lang, E(c["captions"])) if os.path.exists(os.path.join(VID, stem + ".vtt")) else ""
    return ('<div class="lad-video"><p class="lad-vlabel">%s</p><div class="lad-player"><video preload="none" playsinline%s aria-label="%s">'
            '<source src="/variants/video/%s.mp4" type="video/mp4">%s</video>'
            '<button type="button" class="lad-play" aria-label="%s"><span aria-hidden="true"></span></button></div></div>'
            % (f("label"), poster, f("aria"), stem, track, f("play"))), stem


def fill(text):
    used = []
    def rep(m):
        b, stem = block(m.group("l")); used.append((m.group("l"), stem))
        return "<!-- landing-video %s -->%s<!-- /landing-video -->" % (m.group("l"), b)
    return MARK.sub(rep, text), used


# English: the page was copied from shell/index.html by the build
en = os.path.join(DIST, "en/index.html")
if os.path.exists(en):
    new, used = fill(open(en, encoding="utf-8").read())
    open(en, "w", encoding="utf-8").write(new)
    print("landing: en video", used)

# Farsi: the mirror; the reader's old home moves aside once per base build
fa_dir = os.path.join(DIST, "fa"); fa = os.path.join(fa_dir, "index.html")
if os.path.isdir(fa_dir):
    if os.path.exists(fa) and 'data-landing="2"' not in open(fa, encoding="utf-8", errors="replace").read():
        os.makedirs(os.path.join(fa_dir, "about-osos"), exist_ok=True)
        shutil.move(fa, os.path.join(fa_dir, "about-osos", "index.html"))
    new, used = fill(open(os.path.join(ROOT, "shell/index.fa.html"), encoding="utf-8").read())
    open(fa, "w", encoding="utf-8").write(new)
    print("landing: fa video", used)

os.makedirs(os.path.join(DIST, "en/_app"), exist_ok=True)
shutil.copy(os.path.join(ROOT, "shell/landing.css"), os.path.join(DIST, "en/_app/landing.css"))
