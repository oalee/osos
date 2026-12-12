#!/usr/bin/env python3
"""The landing in two languages (docs/PLAN-2026-12-11-LANDING-V2.md).
Usage: landing.py DIST
  - fills <!-- landing-video LANG -->…<!-- /landing-video --> in DIST/en/index.html (from shell/index.html) and in the Farsi
    landing (shell/index.fa.html) with the first video of site/landing.yml that is allowed on the site (video/publish.txt) and
    is in this build (variants/video/); when there is none, with one 'not ready yet' line (never an empty player);
  - writes the Farsi landing to DIST/fa/index.html; the reader's old Farsi home is kept at DIST/fa/about-osos/index.html;
  - copies shell/landing.css to DIST/en/_app/.
No text is typed here: labels come from site/landing.yml, the pages from shell/."""
import html, json, os, re, shutil, sys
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


def graph():
    f = os.path.join(DIST, "api", "graph-views.json")
    try:
        return json.load(open(f, encoding="utf-8"))
    except Exception:
        return None


def vision_and_areas(text, lang="en"):
    """Blocks 1 and 4 of the landing: the sentence of the objective record (the one `serves` target of the ways, the only `goal`) and
    the areas of the ideas, each with two idea titles, from the graph of this build. Nothing here names an id or an area: the first
    record of kind `goal` and every record of kind `area` are read. Without a graph the fallback text in the page stays."""
    g = graph()
    if not g:
        return text
    nodes = g["nodes"]; by = {n["id"]: n for n in nodes}
    goal = next((n for n in nodes if n["kind"] == "goal"), None)
    fa = lang == "fa"   # the records are English only: the Farsi page keeps its own (AI-translated) vision sentence, and the titles it
    # draws from the records are marked English (lang="en") so no English sentence passes for Farsi
    L = (lambda t: '<span lang="en" dir="ltr">%s</span>' % E(t)) if fa else E
    c = CFG.get("areas", {}).get(lang, {})
    if goal and goal.get("sentence") and not fa:
        text = re.sub(r"(<!-- landing-vision -->).*?(<!-- /landing-vision -->)", lambda m: m.group(1) + E(goal["sentence"]) + m.group(2), text, flags=re.S)
    who = next((n for n in nodes if n["kind"] == "person" and n.get("author")), None) or next((n for n in nodes if n["kind"] == "person"), None)
    track = g.get("track") or []
    rank = lambda n: -(track.index(n["stage"]) if n.get("stage") in track else -1)
    tiles = []
    for a in (n for n in nodes if n["kind"] == "area"):
        key = a["id"].split("/", 1)[1]
        ideas = sorted((n for n in nodes if n["kind"] == "idea" and n.get("area") == key), key=lambda n: (rank(n), n["id"]))[:2]
        if not ideas or not who:
            continue
        tiles.append('<li><a href="/explore/#/people/%s/area/%s"><strong>%s</strong>%s</a></li>' % (
            E(who["id"].split("/", 1)[1]), E(key), L(a["title"]), "".join("<span>%s</span>" % L(i["title"]) for i in ideas)))
    if tiles and goal:
        hub = ('<div class="l2-hub"><svg viewBox="0 0 3 3" preserveAspectRatio="none" aria-hidden="true">%s</svg>'
               '<p class="l2-centre"><a href="/explore/#/r/%s"><strong>%s</strong></a></p><ul class="l2-areas">%s</ul></div>') % (
            "".join('<line x1="1.5" y1="1.5" x2="%s" y2="%s"/>' % c for c in [(.5, .5), (1.5, .5), (2.5, .5), (.5, 1.5), (2.5, 1.5), (.5, 2.5), (1.5, 2.5), (2.5, 2.5)][:len(tiles)]),
            E(goal["id"]), E(c.get("centre") or goal["title"]) if fa else E(goal["title"]), "".join(tiles))
        text = re.sub(r"(<!-- landing-areas -->).*?(<!-- /landing-areas -->)", lambda m: m.group(1) + hub + m.group(2), text, flags=re.S)
    return text


def case_card(text, lang):
    """the Why block's case card in Farsi: the study's question from its Farsi case file (site/projects/<lead>/case.<lang>.yml), the lead project
    from api/projects-lead.json; the card is left empty (and hidden by CSS) when either is missing"""
    try:
        slug = json.load(open(os.path.join(DIST, "api", "projects-lead.json"), encoding="utf-8"))["lead"]["slug"]
        q = (yaml.safe_load(open(os.path.join(ROOT, "site/projects", slug, "case.%s.yml" % lang), encoding="utf-8")) or {}).get("question")
    except (OSError, KeyError, TypeError):
        return text
    if not q:
        return text
    card = '<a class="casebtn" href="/%s/case/%s/"><strong>%s</strong><span>%s</span></a>' % (lang, E(slug), E(q), E(CFG["areas"][lang]["case_caption"]))
    return re.sub(r"(<!-- landing-case -->).*?(<!-- /landing-case -->)", lambda m: m.group(1) + card + m.group(2), text, flags=re.S)


# English: the page was copied from shell/index.html by the build
en = os.path.join(DIST, "en/index.html")
if os.path.exists(en):
    new, used = fill(open(en, encoding="utf-8").read())
    new = vision_and_areas(new)
    open(en, "w", encoding="utf-8").write(new)
    print("landing: en video", used)

# Farsi: the mirror; the reader's old home moves aside once per base build
fa_dir = os.path.join(DIST, "fa"); fa = os.path.join(fa_dir, "index.html")
if os.path.isdir(fa_dir):
    if os.path.exists(fa) and 'data-landing="2"' not in open(fa, encoding="utf-8", errors="replace").read():
        os.makedirs(os.path.join(fa_dir, "about-osos"), exist_ok=True)
        shutil.move(fa, os.path.join(fa_dir, "about-osos", "index.html"))
    new, used = fill(open(os.path.join(ROOT, "shell/index.fa.html"), encoding="utf-8").read())
    new = case_card(vision_and_areas(new, "fa"), "fa")
    open(fa, "w", encoding="utf-8").write(new)
    print("landing: fa video", used)

os.makedirs(os.path.join(DIST, "en/_app"), exist_ok=True)
shutil.copy(os.path.join(ROOT, "shell/landing.css"), os.path.join(DIST, "en/_app/landing.css"))

# Landing V3 preview variants (/en/landing-a/ … /fa/landing-c/; docs/DESIGN-2026-12-12-LANDING-V3.md). Not the home page. A fault here
# never fails the build of the real landing: it is reported and the variants are left out.
try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import landing_v3
    print("landing v3 previews:", " ".join(landing_v3.build(ROOT, DIST, CFG, block, VID)))
except Exception as e:   # noqa: BLE001
    print("landing v3 previews NOT built:", repr(e))
