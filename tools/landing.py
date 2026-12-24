#!/usr/bin/env python3
"""The home page in two languages (docs/DESIGN-2026-12-12-LANDING-V3.md; the video rule is from docs/PLAN-2026-12-11-LANDING-V2.md).
Usage: landing.py DIST
  - writes DIST/en/index.html and DIST/fa/index.html with tools/landing_home.py (words: site/landing.yml, `home`);
    the reader's old Farsi home is kept at DIST/fa/about-osos/index.html;
  - the video of a language is the first video of site/landing.yml (`video`) that is allowed on the site (video/publish.txt) and is in this
    build (variants/video/); when there is none, one 'not ready yet' line stands in its place (never an empty player);
  - copies the landing's styles to DIST/en/_app/.
No text is typed here: labels come from site/landing.yml."""
import brand
import html, json, os, re, shutil, sys
import yaml
from perf_web import poster_url

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = sys.argv[1]
CFG = brand.expand(yaml.safe_load(open(os.path.join(ROOT, "site/landing.yml"), encoding="utf-8")))
VID = os.path.join(os.path.dirname(os.path.abspath(DIST)), "variants", "video")
MARK = re.compile(r"<!-- landing-video (?P<l>[a-z]+) -->.*?<!-- /landing-video -->", re.S)
FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
E = lambda s: html.escape(s, quote=True)


def published():
    p = os.path.join(ROOT, "video/publish.txt")
    return [l.strip() for l in open(p, encoding="utf-8") if l.strip() and not l.lstrip().startswith("#")] if os.path.exists(p) else []


def mp4_seconds(path):
    """Length of an MP4 file, read from the file itself (the `mvhd` box inside `moov`: duration / timescale). None if it cannot be read."""
    import struct
    try:
        with open(path, "rb") as f:
            end = os.path.getsize(path); pos = 0
            while pos + 8 <= end:                                   # top-level boxes, until `moov`
                f.seek(pos); size, kind = struct.unpack(">I4s", f.read(8)); head = 8
                if size == 1:
                    size = struct.unpack(">Q", f.read(8))[0]; head = 16
                elif size == 0:
                    size = end - pos
                if size < head:
                    return None
                if kind == b"moov":
                    box = f.read(min(size - head, 1 << 20)); i = box.find(b"mvhd")
                    if i < 0:
                        return None
                    v = box[i + 4]
                    scale, dur = struct.unpack(">IQ", box[i + 24:i + 36]) if v == 1 else struct.unpack(">II", box[i + 16:i + 24])
                    return dur / scale if scale else None
                pos += size
    except Exception:
        return None
    return None


def seconds(stem):
    """Length of a video: read from the video file itself (2026-12-18: the label must say what the film really runs); only when the
    file cannot be read, the end of the last caption."""
    sec = mp4_seconds(os.path.join(VID, stem + ".mp4"))
    if sec:
        return sec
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
    poster = ''
    if os.path.isfile(os.path.join(VID, stem + ".jpg")):
        poster = ' poster="%s"' % E(poster_url(VID, stem, DIST if lang == "en" else None, 960))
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


# The home page of every language is written by tools/landing_home.py from site/landing.yml (`home`; the page of the landing draft, approved
# by the author on 2026-12-17). The old Landing V3 is history (site/landing-2026-12-16.yml).
# The reader's old Farsi home moves aside once per base build. If the generator fails, the copies in shell/ (index.html,
# index.fa.html) are used with their video filled, so the site never loses its home page.
fa_dir = os.path.join(DIST, "fa"); fa = os.path.join(fa_dir, "index.html")
if os.path.isdir(fa_dir) and os.path.exists(fa) and "data-landing=" not in open(fa, encoding="utf-8", errors="replace").read():
    os.makedirs(os.path.join(fa_dir, "about-osos"), exist_ok=True)
    shutil.move(fa, os.path.join(fa_dir, "about-osos", "index.html"))
os.makedirs(os.path.join(DIST, "en/_app"), exist_ok=True)
shutil.copy(os.path.join(ROOT, "shell/landing.css"), os.path.join(DIST, "en/_app/landing.css"))
try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import landing_home
    try:
        G = json.load(open(os.path.join(DIST, "api", "graph-views.json"), encoding="utf-8"))
    except (OSError, ValueError):
        G = None
    print("landing:", " ".join(landing_home.build(ROOT, DIST, CFG, block, G)))
except Exception as e:   # noqa: BLE001
    # a failed generator fails the build, so live keeps the last good landing (the old fallback put the 2026-12-12 landing live on 2026-12-17)
    print("landing: generator failed (%r); the build stops and live keeps the last good landing" % (e,))
    sys.exit(1)
