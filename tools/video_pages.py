#!/usr/bin/env python3
"""One page per video (docs/DESIGN-2026-12-12-VIDEO-PAGE.md): /en/video/<id>/, /fa/video/<id>/ where a Farsi text exists, and the
lists /en/video/ and /fa/video/. Each page: the video with captions and its versions, the pipeline as a picture (six steps, only the script is
written by people), the text scene by scene with "Suggest a change" (say/ door, kind edit), what it is connected to, more detail.

  video_pages.py DIST [OUT]   DIST is the built html folder (site/_build/staging/html); the videos are in DIST/../variants/video/.
                              OUT (default DIST) is where the pages are written: a scratch folder while the page is being designed.

Everything shown comes from data: site/projects/<project>/videos.yml (videos, versions, pipelines, every word of the page), the
script files (scripts_dir of site/ladder.yml), video/out/<stem>.check.json, video/fa-voice.yml, video/publish.txt, the captions,
the Git log of the script and DIST/api/graph-views.json. A video whose data cannot be read is left out and named; the build goes on.
"""
if __package__:
    from . import brand
else:
    import brand
import glob, html, json, os, re, subprocess, sys
import yaml
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from perf_web import poster_url
from check_translations_sync import state as translation_state

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from say import meter

E = lambda s: html.escape(str(s), quote=True)
FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
ICONS = {   # 24 px line drawings of the six steps
    "script": '<path d="M6 3h9l4 4v14H6z"/><path d="M15 3v4h4M9 12h7M9 16h7M9 8h3"/>',
    "voice": '<path d="M4 10v4M8 6v12M12 9v6M16 4v16M20 10v4"/>',
    "pictures": '<rect x="3" y="5" width="18" height="14" rx="2"/><circle cx="9" cy="11" r="2"/><path d="M13 15l3-4 5 6"/>',
    "render": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M10 9v6l5-3z"/>',
    "check": '<circle cx="12" cy="12" r="9"/><path d="M8 12.5l3 3 5-6"/>',
    "published": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/>',
}


def icon(k):
    return '<svg class="vp-ic" viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">%s</svg>' % ICONS[k]


def git(*a):
    try:
        return subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True, timeout=20).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def md_inline(s):
    s = E(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", s)


def read_script(path):
    """front matter, the paragraphs of the header (between the title and the first scene) and the scenes of a script file."""
    t = open(path, encoding="utf-8").read()
    m = re.match(r"---\n(.*?)\n---\n", t, re.S)
    fm = yaml.safe_load(m.group(1)) if m else {}
    lang = str(fm.get("lang", "en"))
    zw = (lambda x: x.replace("_", "\u200c")) if lang == "fa" else (lambda x: x)   # Farsi scripts write the zero-width non-joiner as "_"
    body = t[m.end():] if m else t
    title = re.search(r"^# (.+)$", body, re.M)
    heading = zw(title.group(1)) if title else ""
    if os.path.basename(path).startswith("osos-pilot-layman-"):
        heading = heading.replace(brand.PREVIOUS[lang], brand.name(lang))
    parts = re.split(r"^## Scene ", body, flags=re.M)
    head = re.sub(r"^# .+$", "", parts[0], count=1, flags=re.M)
    paras = [p.strip().replace("\n", " ") for p in re.split(r"\n\s*\n", head) if p.strip()]
    scenes = []
    for blk in parts[1:]:
        h, _, rest = blk.partition("\n")
        n, _, name = h.partition(":")
        f = lambda key: (re.search(r"^- \*\*%s:\*\*\s*(.+)$" % key, rest, re.M) or [None, ""])[1].strip()
        scenes.append({"n": int(n), "name": name.strip(), "narration": zw(f("Narration")), "onscreen": zw(f("On-screen")),
                       "visual": f("Visual idea"), "source": f("Source")})
    return {"fm": fm, "lang": lang, "title": heading, "paras": paras, "scenes": scenes}


def vtt_cues(path):
    out = []
    if not os.path.exists(path):
        return out
    blocks = re.split(r"\n\s*\n", open(path, encoding="utf-8").read())
    for b in blocks:
        m = re.search(r"(\d+):(\d+):(\d+)\.(\d+)\s*-->\s*(\d+):(\d+):(\d+)\.(\d+)[^\n]*\n(.*)", b, re.S)
        if m:
            g = [int(x) for x in m.groups()[:8]]
            out.append((g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000, g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000, m.group(9)))
    return out


def scene_starts(cues, scenes):
    """When each scene starts in the video: the captions are the narration, so the caption where a scene's words begin gives its
    time. Returns {} when the captions and the text do not line up (a changed text, for example)."""
    norm = lambda s: re.sub(r"[\W_]+", "", s)
    total_c, total_s = sum(len(norm(c[2])) for c in cues), sum(len(norm(s["narration"])) for s in scenes)
    if not cues or not total_s or abs(total_c - total_s) > 0.03 * total_s:
        return {}
    out, i, done_c, done_s = {}, 0, 0, 0
    for s in scenes:
        if i >= len(cues):
            return {}
        out[s["n"]] = round(cues[i][0], 1)
        done_s += len(norm(s["narration"])) * total_c / total_s
        while i < len(cues) and done_c + len(norm(cues[i][2])) / 2 < done_s:
            done_c += len(norm(cues[i][2])); i += 1
    return out


class Site:
    def __init__(self, dist, out=None):
        self.dist, self.out = dist, out or dist     # read the built site from dist, write the pages to out
        self.vid = os.path.join(os.path.dirname(os.path.abspath(dist)), "variants", "video")
        ladder = yaml.safe_load(open(os.path.join(ROOT, "site/ladder.yml"), encoding="utf-8"))
        self.scripts_dir = ladder["scripts_dir"]
        self.data_path = os.path.join(os.path.dirname(self.scripts_dir), "videos.yml")
        self.d = brand.expand(yaml.safe_load(open(os.path.join(ROOT, self.data_path), encoding="utf-8")))
        self.forge = self.d["forge"].rstrip("/")
        gy = yaml.safe_load(open(os.path.join(ROOT, "site/map/graph.yml"), encoding="utf-8")) or {}
        self.graph_projects = [x for x in (gy.get("projects") or []) if isinstance(x, dict)]
        self.source_words = (yaml.safe_load(open(os.path.join(ROOT, "site/map/views.yml"), encoding="utf-8")) or {}).get("source_words") or {}
        self.site_url = os.environ.get("SITE_URL", "").rstrip("/")
        pub = os.path.join(ROOT, "video/publish.txt")
        self.published = {l.strip() for l in open(pub, encoding="utf-8") if l.strip() and not l.lstrip().startswith("#")} if os.path.exists(pub) else set()
        try:
            g = json.load(open(os.path.join(dist, "api", "graph-views.json"), encoding="utf-8"))
            self.nodes = {n["id"]: n for n in g.get("nodes", [])}
        except (OSError, ValueError):
            self.nodes = {}
        try:
            p = yaml.safe_load(open(os.path.join(ROOT, "site/map/principles.yml"), encoding="utf-8")) or {}
            self.principles = {x["id"]: x for x in p.get("principles", []) if isinstance(x, dict) and x.get("id")}
        except (OSError, yaml.YAMLError):
            self.principles = {}
        try:
            self.fa_voice = yaml.safe_load(open(os.path.join(ROOT, "video/fa-voice.yml"), encoding="utf-8")) or {}
        except (OSError, yaml.YAMLError):
            self.fa_voice = {}
        with open(os.path.join(ROOT, "site/chipin.yml"), encoding="utf-8") as settings:
            self.answer_days = meter.promise(meter.snapshot(yaml.safe_load(settings)))

    # ---- words
    def w(self, lang, key, **kw):
        s = self.d["words"].get(lang, {}).get(key) or self.d["words"]["en"].get(key, key)
        s = s.format(**kw) if kw else s
        return s

    def num(self, lang, x):
        return str(x).translate(FA_DIGITS) if lang == "fa" else str(x)

    def date(self, lang, d):
        """a date for the page; in Farsi with slashes, so the right-to-left line keeps year, month, day in order"""
        return self.num(lang, str(d).replace("-", "/")) if lang == "fa" else str(d)

    def tr(self, lang, o):
        """a {en:, fa:} pair from the data as text"""
        if isinstance(o, dict):
            return o.get(lang) or o.get("en", "")
        return o or ""

    def src(self, path, commit=None):
        return "%s/src/%s/%s" % (self.forge, ("commit/" + commit) if commit else "branch/main", path)

    def script_path(self, stem):
        return "%s/%s.md" % (self.scripts_dir, stem)

    def url(self, lang, vid=""):
        return "/%s/video/%s" % (lang, vid + "/" if vid else "")

    # ---- measured facts of one video in one language
    def facts(self, v, lang, sc):
        stem = (v.get("stems") or {}).get(lang)
        f = {"stem": stem or "", "script_path": self.script_path(v["scripts"][lang]), "scenes": len(sc["scenes"]),
             "words": sum(len(s["narration"].split()) for s in sc["scenes"]), "check": None, "shown": False, "starts": {}, "stale": False}
        log = [l.split("|", 2) for l in git("log", "--format=%h|%ad|%s", "--date=short", "--", f["script_path"]).splitlines() if l.count("|") >= 2]
        f["log"] = log
        f["base"] = log[0][0] if log else ""
        if not stem:
            return f
        cj = os.path.join(ROOT, "video/out", stem + ".check.json")
        if os.path.exists(cj):
            try:
                f["check"] = json.load(open(cj, encoding="utf-8"))
            except ValueError:
                pass
        c = f["check"] or {}
        f.update({k: c[k] for k in ("voice", "licence", "model", "gate", "date") if c.get(k)})
        if lang == "fa":
            o = ((self.fa_voice.get("videos") or {}).get(v["id"]) or {})
            pick = o.get("pick") or self.fa_voice.get("pick")
            vv = (self.fa_voice.get("voices") or {}).get(pick) or {}
            if vv:
                f["voice"] = "Piper %s" % vv.get("piper", pick)
                f["licence"] = vv.get("licence", f.get("licence", ""))
            if o.get("length_scale") or self.fa_voice.get("length_scale"):
                f["pace"] = o.get("length_scale") or self.fa_voice.get("length_scale")
        f["shown"] = stem in self.published and os.path.exists(os.path.join(self.vid, stem + ".mp4"))
        cues = vtt_cues(os.path.join(self.vid, stem + ".vtt")) if f["shown"] else []
        if cues:
            f["seconds"] = cues[-1][1]
            f["starts"] = scene_starts(cues, sc["scenes"])
        elif c.get("video_seconds"):
            f["seconds"] = c["video_seconds"]
        if f.get("seconds"):
            s = int(round(f["seconds"]))
            f["length"] = self.w(lang, "minutes", m=self.num(lang, s // 60), s=self.num(lang, "%02d" % (s % 60)))
        f["stale"] = bool(c.get("words")) and c["words"] != f["words"]
        return f

    def frames(self, stem, n_scenes, outdir):
        """the last frame of every scene, cut from the contact sheet the pipeline writes (640 x 360 tiles, four in a row)"""
        sheet = os.path.join(ROOT, "video/out", stem + "-sheet.jpg")
        if not os.path.exists(sheet):
            return set()
        try:
            from PIL import Image
            im = Image.open(sheet)
        except Exception:
            return set()
        tw, th, have = 640, 360, set()
        for i in range(n_scenes):
            x, y = tw * (i % 4), th * (i // 4)
            if x + tw > im.width or y + th > im.height:
                break
            im.crop((x, y, x + tw, y + th)).resize((480, 270)).save(os.path.join(outdir, "scene-%d.jpg" % (i + 1)), quality=78)
            have.add(i + 1)
        return have

    # ---- parts of the page
    def fill(self, lang, o, f):
        """a data text with {placeholders}; None when a placeholder has no value"""
        s = self.tr(lang, o)
        vals = dict(f)
        for k in ("scenes", "words"):
            vals[k] = self.num(lang, f[k])
        try:
            return s.format(**{k: v for k, v in vals.items() if v not in (None, "")})
        except (KeyError, IndexError):
            return None

    def pct(self, lang, x):
        return self.num(lang, ("%.1f" % (100 * x)).rstrip("0").rstrip(".")) + ("٪" if lang == "fa" else "%")

    def step_status(self, sid, lang, v, f, sc):
        """[(text, tone)] of a step: tone ok, warn or plain"""
        W = lambda k, **kw: self.w(lang, k, **kw)
        c, cur = f["check"], v["versions"][0]
        reviewed = str(sc["fm"].get("status", "")).lower().startswith("reviewed")
        gone = cur["state"] in ("withdrawn", "rejected")
        by = (c or {}).get("reviewed_by")
        by = by if by and str(by).strip().lower() not in ("none", "null", "no", "nobody") else None    # a person's name, or nothing
        if sid == "script":
            return [(W("reviewed"), "ok") if reviewed else (W("st_draft"), "warn")]
        if gone and sid != "published":
            return [(W("state_" + cur["state"], date=self.date(lang, cur["date"])), "plain")]
        if sid == "voice":
            return [(W("reviewed"), "ok")] if by else [(W("st_not_heard"), "warn")]
        if sid == "pictures":
            return [(W("reviewed"), "ok")] if by else [(W("st_not_seen"), "warn")]
        if sid == "render":
            out = [(W("st_made", date=self.date(lang, f.get("date") or cur["date"])), "plain")]
            return out + ([(W("stale"), "warn")] if f["stale"] else [])
        if sid == "check":
            if not c:
                return [(W("st_nocheck"), "plain")]
            if not c.get("pass"):
                return [(W("st_fail"), "warn")]
            if "cer" in c:
                return [(W("st_pass_cer", cer=self.pct(lang, c["cer"]), wer=self.pct(lang, c["wer"])), "ok")]
            return [(W("st_pass_wer", wer=self.pct(lang, c["wer"])), "ok")]
        return [(W("st_published"), "ok") if f["shown"] else (W("st_unpublished"), "plain")]

    def pipeline(self, lang, v, f, sc):
        W = lambda k, **kw: self.w(lang, k, **kw)
        p = self.d["pipelines"][v["pipeline"]]
        nodes = []
        for i, st in enumerate(p["steps"], 1):
            sid, people = st["id"], st.get("who") == "people"
            status = self.step_status(sid, lang, v, f, sc)
            chips = "".join('<span class="vp-chip vp-%s">%s</span>' % (tone, E(t)) for t, tone in status)
            tool = self.fill(lang, st["tool"], f) or ""
            settings = [x for x in (self.fill(lang, s, f) for s in st.get("settings") or []) if x]
            srcs = [x for x in (self.fill("en", s, f) for s in (st.get("sources_" + lang) or st.get("sources") or [])) if x]
            rows = '<div><dt>%s</dt><dd>%s</dd></div>' % (E(W("tool")), E(tool))
            if settings:
                rows += '<div><dt>%s</dt><dd><ul>%s</ul></dd></div>' % (E(W("settings")), "".join("<li>%s</li>" % E(s) for s in settings))
            rows += '<div><dt>%s</dt><dd>%s</dd></div>' % (E(W("status")), chips)
            if srcs:
                rows += '<div><dt>%s</dt><dd><ul class="vp-src">%s</ul></dd></div>' % (E(W("source")), "".join(
                    '<li><a href="%s" dir="ltr">%s</a></li>' % (E(self.src(s)), E(W("source_number", n=i) if lang == "en" else s)) for i, s in enumerate(srcs, 1)))
            acts = ""
            if people:
                acts = '<p class="vp-acts"><a class="vp-btn vp-primary" href="#script">%s</a> <a class="vp-quiet" href="%s/_edit/main/%s">%s</a></p>' % (
                    E(W("edit_here")), E(self.forge), E(f["script_path"]), E(W("edit_author")))
            nodes.append(
                '<li class="vp-step %s" style="--i:%d"><h3><button type="button" class="vp-node" id="vp-b%d" aria-controls="vp-p%d" aria-expanded="true">'
                '<span class="vp-who">%s</span><span class="vp-nhead">%s<span class="vp-num">%s</span> <span class="vp-name">%s</span></span>'
                '<span class="vp-tool">%s</span>%s<span class="vp-more" aria-hidden="true"></span></button></h3>'
                '<div class="vp-panel" id="vp-p%d" role="region" aria-labelledby="vp-b%d"><dl>%s</dl>%s</div></li>'
                % ("vp-people" if people else "vp-machine", i, i, i, E(W("pipe_people") if people else W("pipe_machine")), icon(sid),
                   self.num(lang, i), E(W("step_" + sid)), E(tool), chips, i, i, rows, acts))
        return ('<section class="vp-sec" id="pipeline" aria-labelledby="vp-pipe-h" style="--n:%d"><h2 id="vp-pipe-h">%s</h2><p class="vp-lead">%s</p>'
                '<ul class="vp-legend" aria-hidden="true"><li class="vp-lg-people">%s</li><li class="vp-lg-machine">%s</li></ul>'
                '<ol class="vp-flow">%s</ol><p class="vp-rule">%s</p></section>'
                % (len(nodes), E(W("pipe_h")), E(W("pipe_lead")), E(W("pipe_people")), E(W("pipe_machine")), "".join(nodes), E(W("pipe_rule"))))

    def versions(self, lang, v, f):
        W = lambda k, **kw: self.w(lang, k, **kw)
        items = []
        for ver in v["versions"]:
            st = ver["state"]
            state = W("state_" + st, date=self.date(lang, ver.get("date", "")))
            line = '<strong>%s</strong> <span class="vp-state vp-st-%s">%s</span>' % (E(W("version", n=self.num(lang, ver["n"]))), st, E(state))
            if st in ("current", "replaced") and ver.get("date"):
                line += ' <span class="vp-date">%s</span>' % E(self.date(lang, ver["date"]))
            body = '<span class="vp-what">%s</span>' % E(self.tr(lang, ver.get("what")))
            why = ver.get("why")
            if why:
                body += ' <span class="vp-why">%s</span>' % E(self.tr(lang, why))
            links = []
            if isinstance(why, dict) and why.get("link"):
                links.append('<a href="%s">%s</a>' % (E(why["link"]), E(W("v_see"))))
            if ver.get("commit"):
                path = f["script_path"]
                if not git("cat-file", "-t", "%s:%s" % (ver["commit"], path)).strip():     # the text of that version in this language did not exist yet
                    path = self.script_path(v["scripts"]["en"])
                links.append('<a href="%s">%s</a>' % (E(self.src(path, ver["commit"])), E(W("v_text"))))
            note = ""
            if st == "current" and f["shown"]:
                note = W("v_now")
            elif ver.get("render") == "not-kept":
                note = W("v_not_kept")
            elif ver.get("render") == "not-shown":
                note = W("v_not_shown")
            tail = " · ".join(links + ([E(note)] if note else []))
            items.append('<li class="vp-v-%s">%s<br>%s%s</li>' % (st, line, body, '<br><span class="vp-vlinks">%s</span>' % tail if tail else ""))
        stale = '<p class="vp-chip vp-warn vp-stale">%s</p>' % E(W("stale")) if f["stale"] else ""
        return ('<section class="vp-versions" aria-labelledby="vp-ver-h"><h2 id="vp-ver-h">%s</h2>%s<ol reversed>%s</ol><p class="vp-note">%s</p></section>'
                % (E(W("versions")), stale, "".join(items), E(W("v_next"))))

    def player(self, lang, v, f, sc):
        W = lambda k, **kw: self.w(lang, k, **kw)
        mins = max(1, round(f["words"] / 200))
        read = '<p class="vp-read"><a class="vp-btn" href="#script">%s</a> <span class="vp-note">%s</span></p>' % (
            E(W("read_instead")), E(W("read_meta", words=self.num(lang, f["words"]), minutes=self.num(lang, mins))))
        if not f["shown"]:
            gone = v["versions"][0]["state"] in ("withdrawn", "rejected")
            return '<div class="vp-novideo"><p>%s</p></div>%s' % (E(W("no_video_withdrawn" if gone else "no_video")), read)
        stem = f["stem"]
        poster = ' poster="/variants/video/%s.jpg"' % stem if os.path.exists(os.path.join(self.vid, stem + ".jpg")) else ""
        track = '<track kind="captions" src="/variants/video/%s.vtt" srclang="%s" label="%s" default>' % (stem, lang, E(W("captions"))) if os.path.exists(os.path.join(self.vid, stem + ".vtt")) else ""
        aria = "captions_missing" if lang == "en" and not track else "watch_aria"
        return ('<div class="vp-player"><video id="vp-video" controls preload="metadata" playsinline%s aria-label="%s">'
                '<source src="/variants/video/%s.mp4" type="video/mp4">%s</video></div>%s'
                % (poster, E(W(aria, title=sc["title"], length=f.get("length", ""))), stem, track, read))

    def scenes(self, lang, v, f, sc, en_sc, have):
        W = lambda k, **kw: self.w(lang, k, **kw)
        per = {r["scene"]: r for r in ((f["check"] or {}).get("scenes") or [])}
        out = []
        for s in sc["scenes"]:
            n = s["n"]; N = self.num(lang, n)
            fig = ""
            if n in have:
                img = '<img src="scene-%d.jpg" width="480" height="270" loading="lazy" alt="%s">' % (n, E(W("frame_alt", n=N)))
                if n in f["starts"]:
                    fig = '<button type="button" class="vp-frame vp-play" data-t="%s" aria-label="%s">%s<span class="vp-playic" aria-hidden="true"></span></button>' % (f["starts"][n], E(W("play_scene", n=N)), img)
                else:
                    fig = '<div class="vp-frame">%s</div>' % img
            visual, vis_lab, vis_attr = s["visual"], W("picture"), ""
            if lang != "en" and en_sc:   # the Visual idea lines are kept once, in the English script
                e = next((x for x in en_sc["scenes"] if x["n"] == n), None)
                if e and e["visual"]:
                    visual, vis_lab, vis_attr = e["visual"], W("picture_en"), ' lang="en" dir="ltr"'
            name_attr = ' lang="en" dir="ltr"' if lang != "en" else ""
            chk = ""
            if n in per:
                val = per[n].get("cer", per[n].get("wer"))
                chk = ' <span class="vp-note">%s</span>' % E(W("heard", v=self.pct(lang, val)))
            src_html = ('<p class="vp-ssrc"%s><span class="vp-lab">%s</span> %s</p>' % (name_attr, E(W("scene_source")), E(s["source"]))) if s["source"] else ""
            if lang == "en" and s["source"]:
                src_html = f'<p class="vp-ssrc"><a href="{E(self.src(f["script_path"]))}">{E(W("source_note"))}</a></p>'
            out.append(
                '<li class="vp-scene%s" id="scene-%d"><div class="vp-fig">%s</div><div class="vp-stext">'
                '<h3><span class="vp-sn">%s</span> <bdi class="vp-sname"%s>%s</bdi></h3>'
                '<p class="vp-narr" data-field="%s">%s</p>'
                '<p class="vp-sact"><a class="vp-btn vp-suggest" href="%s" data-n="%d" data-nn="%s">%s</a>%s</p>'
                '<details class="vp-smore"><summary>%s</summary><p class="vp-visual"%s>%s</p>%s</details></div></li>'
                % ("" if fig else " vp-nofig", n, fig, E(W("scene", n=N)), name_attr, E(s["name"]),
                   E(self.d["say"]["field"].format(n=n)), E(brand.prose(s["narration"], lang)),
                   E(self.src(f["script_path"])), n, N, E(W("suggest")), chk,
                   E(vis_lab), vis_attr, E(visual), src_html))
        return ('<section class="vp-sec" id="script" aria-labelledby="vp-script-h"><h2 id="vp-script-h">%s</h2><p class="vp-lead">%s</p>'
                '<ol class="vp-scenes">%s</ol></section>' % (E(W("script_h")), E(W("script_lead")), "".join(out)))

    def connected(self, lang, v, f, sc, others):
        W = lambda k, **kw: self.w(lang, k, **kw)
        en = ' lang="en" dir="ltr"' if lang != "en" else ""
        out = '<div class="vp-card"><h3>%s</h3><p>%s</p></div>' % (E(W("explains_h")), E(self.tr(lang, v.get("explains"))))
        parts = []
        for n, pid in sorted((v.get("scene_principles") or {}).items()):
            p = self.principles.get(pid)
            if not p:
                continue
            title = E(p.get("title", pid))
            if "principle/" + pid in self.nodes:
                title = '<a href="/explore/#/r/principle/%s">%s</a>' % (E(pid), title)
            parts.append('<li><a class="vp-scref" href="#scene-%d">%s</a> <span%s><strong>%s</strong>: %s</span></li>' % (
                n, E(W("scene", n=self.num(lang, n))), en, title, E(p.get("sentence", ""))))
        if parts:
            out += '<div class="vp-card"><h3>%s</h3><ul class="vp-list">%s</ul></div>' % (E(W("parts_h")), "".join(parts))
        recs = []
        for rid in v.get("records") or []:
            n = self.nodes.get(rid)
            if n and n.get("title") and n["title"] != rid:
                recs.append('<li%s><a href="%s">%s</a> <span class="vp-note">%s</span></li>' % (
                    en, E(n.get("url") or "/explore/#/r/" + rid), E(n["title"]), E(n.get("kind", ""))))
        if recs:
            out += '<div class="vp-card"><h3>%s</h3><ul class="vp-list">%s</ul></div>' % (E(W("records_h")), "".join(recs))
        pr = self.nodes.get(self.d["project"]) or {}
        links = "".join('<li%s><a href="%s">%s</a></li>' % (en, E(l["href"]), E(l["text"])) for l in v.get("links") or [])
        out += '<div class="vp-card"><h3>%s</h3><ul class="vp-list"><li%s><a href="%s">%s</a>%s</li>%s</ul></div>' % (
            E(W("project_h")), en, E(pr.get("url") or "/en/projects/%s/" % self.d["project"]), E(pr.get("title") or W("project")),
            (' <span class="vp-note">%s</span>' % E(pr["sentence"])) if pr.get("sentence") else "", links)
        srcs = "".join('<li><a href="%s"%s>%s</a>%s</li>' % (E(s["href"]), en, E(s["text"]), (' <span class="vp-note">%s</span>' % E(self.tr(lang, s["used"]))) if s.get("used") else "")
                       for s in v.get("sources") or [])
        built = sc["fm"].get("built_from") or ([sc["fm"]["source"]] if sc["fm"].get("source") else [])
        bl = ""
        for b in built:
            b = str(b); path = b.split(" ")[0].rstrip(",")
            rest = b[len(path):]
            ok = os.path.exists(os.path.join(ROOT, path)) and bool(git("ls-files", "--", path).strip())
            if lang == "en":
                if ok:
                    label = W("source_number", n=built.index(b)+1)
                    bl += f'<li><a href="{E(self.src(path))}">{E(label)}</a>{E(rest)}</li>'
                continue
            bl += '<li lang="en" dir="ltr">%s%s</li>' % ('<a href="%s">%s</a>' % (E(self.src(path)), E(path)) if ok else E(path), E(rest))
        if srcs or bl:
            out += '<div class="vp-card vp-wide"><h3>%s</h3>%s%s</div>' % (
                E(W("sources_h")), '<ul class="vp-list">%s</ul>' % srcs if srcs else "",
                '<details><summary>%s</summary><ul class="vp-list vp-files">%s</ul></details>' % (E(W("built_from")), bl) if bl else "")
        if others:
            out += '<div class="vp-card vp-wide"><h3>%s</h3><ul class="vp-list vp-others">%s</ul><p><a href="%s">%s</a></p></div>' % (
                E(W("other_h")), "".join(others), self.url(lang), E(W("all_videos")))
        return '<section class="vp-sec" id="connected" aria-labelledby="vp-con-h"><h2 id="vp-con-h">%s</h2><div class="vp-cards">%s</div></section>' % (E(W("connected_h")), out)

    def more(self, lang, v, f, sc):
        W = lambda k, **kw: self.w(lang, k, **kw)
        en = ' lang="en" dir="ltr"' if lang != "en" else ""
        out = ""
        for i, p in enumerate(sc["paras"]):
            if lang == "en":
                # Keep technical paths in the linked source. Preserve the surrounding notes.
                p = re.sub(r"\[[^]]+\]\(/git/[^)]+\)", W("source"), p)
                p = re.sub(r"`?[\w./-]+\.(?:md|py|sh|ya?ml|html|txt|json)\b`?", W("source"), p)
            m = re.match(r"\*\*(.+?)\*\*\s*(.*)$", p)
            if i == 0 or not m:
                title, body = W("more_about" if i == 0 else "more_pipeline"), p
            else:
                title, body = re.split(r"[:.]", m.group(1))[0].strip(), (m.group(1).partition(":")[2].strip() + " " + m.group(2)).strip() if ":" in m.group(1) else m.group(2)
            out += '<details><summary%s>%s</summary><p%s>%s</p></details>' % (en if (i and m) else "", E(title), en, md_inline(body))
        qs = sc["fm"].get("questions") or []
        if qs:
            out += '<details><summary>%s</summary><ul%s>%s</ul></details>' % (E(W("more_questions")), en, "".join("<li>%s</li>" % E(q) for q in qs))
        wrong = (f["check"] or {}).get("words_heard_wrongly") or []
        if wrong:
            rows = "".join('<tr><td>%s</td><td>%s</td><td>%s</td></tr>' % (E(self.num(lang, x.get("scene", ""))), E(x.get("script", "")), E(x.get("heard", ""))) for x in wrong)
            out += '<details><summary>%s (%s)</summary><div class="vp-tablewrap"><table><thead><tr><th>%s</th><th>%s</th><th>%s</th></tr></thead><tbody>%s</tbody></table></div></details>' % (
                E(W("more_wrong")), self.num(lang, len(wrong)), E(W("scene", n="")), E(W("wrong_script")), E(W("wrong_heard")), rows)
        if f["log"]:
            rows = "".join('<li lang="en" dir="ltr"><a href="%s/commit/%s"><code>%s</code></a> %s · %s</li>' % (E(self.forge), E(h), E(h), E(d), E(s[:160] + ("…" if len(s) > 160 else ""))) for h, d, s in f["log"][:20])
            if lang == "en":
                rows = "".join(f'<li><a href="{E(self.forge)}/commit/{E(h)}">{E(W("changes"))} · {E(d)}</a></li>'
                               for h, d, _ in f["log"][:20])
            out += '<details><summary>%s (%s)</summary><ul class="vp-list vp-log">%s</ul><p><a href="%s/commits/branch/main/%s">%s</a></p></details>' % (
                E(W("more_changes")), self.num(lang, len(f["log"])), rows, E(self.forge), E(f["script_path"]), E(W("more_changes_all")))
        return ('<section class="vp-sec vp-moresec" id="more" aria-labelledby="vp-more-h"><h2 id="vp-more-h">%s</h2><p class="vp-lead">%s</p>%s'
                '<p class="vp-foot">%s <a href="%s">%s</a></p></section>'
                % (E(W("more_h")), E(W("more_lead")), out, E(W("foot")), E(self.src(self.data_path)), E(W("foot_link"))))

    def switches(self, lang, v, langs):
        W = lambda k, **kw: self.w(lang, k, **kw)
        lv = []
        for l in self.d["levels"]:
            other = next((x for x in self.d["videos"] if x.get("topic") == v.get("topic") and x.get("level") == l["id"] and lang in x["scripts"]), None)
            name = E(l.get(lang) or l["en"])
            if l["id"] == v["level"]:
                lv.append('<a href="%s" aria-current="page">%s</a>' % (self.url(lang, v["id"]), name))
            elif other:
                lv.append('<a href="%s">%s</a>' % (self.url(lang, other["id"]), name))
            else:
                lv.append('<span class="vp-off" aria-disabled="true">%s <small>%s</small></span>' % (name, E(W("not_written"))))
        lg = []
        for l in ("en", "fa"):
            name = '<span lang="%s">%s</span>' % (l, E(self.d["words"]["en"]["lang_" + l]))
            if l == lang:
                lg.append('<a href="%s" aria-current="page">%s</a>' % (self.url(l, v["id"]), name))
            elif l in langs:
                lg.append('<a href="%s" hreflang="%s">%s</a>' % (self.url(l, v["id"]), l, name))
            else:
                lg.append('<span class="vp-off" aria-disabled="true">%s <small>%s</small></span>' % (name, E(W("not_written"))))
        return ('<div class="vp-switches"><div class="vp-switch" role="group" aria-label="%s"><span class="vp-swlab">%s</span>%s</div>'
                '<div class="vp-switch" role="group" aria-label="%s"><span class="vp-swlab">%s</span>%s</div></div>'
                % (E(W("level")), E(W("level")), "".join(lv), E(W("language")), E(W("language")), "".join(lg)))

    def head(self, lang, title, desc, path, alts):
        alt = "".join('<link rel="alternate" hreflang="%s" href="%s">' % (l, u) for l, u in alts)
        return ('<!DOCTYPE html>\n<html lang="%s" dir="%s">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n'
                '<title>%s · %s</title>\n<meta name="description" content="%s">\n<link rel="canonical" href="%s%s">\n'
                '<!-- GENERATED by tools/video_pages.py from %s and the script files: change the words there, not here. AI draft, not reviewed by a person. -->\n'
                '%s<link rel="stylesheet" href="/en/_app/video.css">\n%s\n'
                "<script>(function(){try{var v=localStorage.getItem('osos.theme');if(v==='light'||v==='dark')document.documentElement.setAttribute('data-theme',v);}catch(e){}})();</script>\n"
                '</head>\n<body class="vp">\n'
                % (lang, "rtl" if lang == "fa" else "ltr", E(title), E(brand.name(lang)), E(desc[:160]), self.site_url, path, self.data_path,
                   '<link rel="stylesheet" href="/assets/vazirmatn.css">\n' if lang == "fa" else "", alt))

    def translation_note(self, lang, sc, path):
        """For a translated script (header translates / from_commit): the date of the English text it was translated from, and a warning
        when the English scenes have changed since (tools/check_translations_sync.py). Words: videos.yml."""
        fm = sc["fm"]
        if lang == "en" or not fm.get("translates") or not fm.get("from_commit"):
            return ""
        s = translation_state(os.path.join(ROOT, path))
        if s["problem"] or not s["date"]:
            return ""
        note = self.w(lang, "translated_from", date=self.date(lang, s["date"]))
        return note + (" " + self.w(lang, "translated_behind") if s["behind"] else "")

    def page(self, v, lang, scripts):
        W = lambda k, **kw: self.w(lang, k, **kw)
        # A new language edition need not replace every translation.
        versions = [dict(row) for row in v["versions"] if lang in row.get("languages", [lang])]
        for row in versions[1:]:
            if row["state"] == "current":
                row["state"] = "replaced"
        v = dict(v, versions=versions, pipeline=v.get("pipeline_by_language", {}).get(lang, v["pipeline"]))
        sc = scripts[lang]
        f = self.facts(v, lang, sc)
        outdir = os.path.join(self.out, lang, "video", v["id"])
        os.makedirs(outdir, exist_ok=True)
        for old in glob.glob(os.path.join(outdir, "scene-*.jpg")):
            os.remove(old)
        have = self.frames(f["stem"], len(sc["scenes"]), outdir) if f["shown"] else set()
        langs = [l for l in ("en", "fa") if l in scripts]
        others = []
        for o in self.d["videos"]:
            if o["id"] == v["id"]:
                continue
            ol = lang if lang in o["scripts"] else "en"
            t = read_script(os.path.join(ROOT, self.script_path(o["scripts"][ol])))["title"]
            st = o["versions"][0]["state"]
            others.append('<li><a href="%s"%s>%s</a>%s</li>' % (self.url(ol, o["id"]), ' lang="en" dir="ltr"' if ol != lang else "", E(t),
                          (' <span class="vp-note">%s</span>' % E(W("state_" + st, date=self.date(lang, o["versions"][0].get("date", ""))))) if st != "current" else ""))
        pr = self.nodes.get(self.d["project"]) or {}
        repo = next((x.get("repo") for x in self.graph_projects if x.get("slug") == self.d["project"]), None)
        sw = self.source_words.get(lang) or self.source_words.get("en") or {}
        srcbtn = ('<p class="vp-acts vp-repo"><a class="vp-btn" href="%s/%s">%s</a></p>' % (E(self.forge.rsplit("/git/", 1)[0] + "/git"), E(repo), E(sw.get("button", "")))
                  if repo else '<p class="vp-note">%s</p>' % E(sw.get("none", "")))
        reviewed = str(sc["fm"].get("status", "")).lower().startswith("reviewed")
        draft = "draft_script" if lang == "en" and not f["shown"] else "draft_long"
        badge = '<p class="vp-badge%s">%s%s</p>' % (" vp-ok" if reviewed else "", E(W("reviewed") if reviewed else W(draft)),
                                                   (" " + E(W("fa_note"))) if lang == "fa" and not reviewed else "")
        tn = self.translation_note(lang, sc, self.script_path(v["scripts"][lang]))
        badge += ('<p class="vp-note vp-sync">%s</p>' % E(tn)) if tn else ""
        crumbs = '<nav class="vp-crumbs" aria-label="%s"><a href="%s"%s>%s</a> <span aria-hidden="true">›</span> <a href="%s">%s</a></nav>' % (
            E(W("project")), E(pr.get("url") or "/en/projects/%s/" % self.d["project"]), ' lang="en" dir="ltr"' if lang != "en" else "",
            E(pr.get("title") or W("project")), self.url(lang), E(W("videos")))
        if lang == "en":
            crumbs = (f'<nav class="vp-crumbs" aria-label="{E(W("course_home"))}">'
                      f'<a href="/{lang}/learn/">{E(W("course_home"))}</a> › '
                      f'<a href="{self.url(lang)}">{E(W("videos"))}</a></nav>')
            badge += f'<span class="vp-state">{E(W("state_" + versions[0]["state"], date=versions[0].get("date", "")))}</span>'
        data = {"lang": lang, "part": self.d["say"]["part"].format(script=v["scripts"][lang]), "kind": self.d["say"]["kind"], "max": self.d["say"]["max"],
                "base": f["base"], "mine": "/explore/#/me",
                "w": {k: W(k) for k in ("sg_label", "sg_why", "sg_diff", "sg_none", "sg_send", "sg_cancel", "sg_checking", "sg_closed", "sg_sent", "sg_mine", "sg_fail", "sg_same")}}
        data["w"]["sg_open"] = W("sg_open", days=self.num(lang, self.answer_days))
        if lang == "en":
            # Keep source access with the production notes, after the player.
            srcbtn, production = "", srcbtn
        else:
            production = ""
        main = ('<main class="vp-main" id="main">%s<header class="vp-head"><h1>%s</h1>%s%s%s</header>'
                '<div class="vp-top"><div class="vp-watch">%s</div>%s</div>%s%s%s%s</main>\n'
                '<script type="application/json" id="vp-data">%s</script>\n<script src="/en/_app/video.js" defer></script>\n</body>\n</html>\n'
                % (crumbs, E(sc["title"]), badge, srcbtn, self.switches(lang, v, langs), self.player(lang, v, f, sc), self.versions(lang, v, f),
                   production + self.pipeline(lang, v, f, sc), self.scenes(lang, v, f, sc, scripts.get("en"), have), self.connected(lang, v, f, sc, others),
                   self.more(lang, v, f, sc), json.dumps(data, ensure_ascii=False).replace("</", "<\\/")))
        alts = [(l, self.site_url + self.url(l, v["id"])) for l in langs]
        open(os.path.join(outdir, "index.html"), "w", encoding="utf-8").write(
            self.head(lang, sc["title"], self.tr(lang, v.get("explains")), self.url(lang, v["id"]), alts) + main)
        return {"id": v["id"], "lang": lang, "title": sc["title"], "url": self.url(lang, v["id"]), "state": v["versions"][0]["state"],
                "date": v["versions"][0].get("date", ""), "level": v["level"], "length": f.get("length", ""), "shown": f["shown"], "stem": f["stem"],
                "explains": self.tr(lang, v.get("explains"))}

    def index(self, rows, lang):
        W = lambda k, **kw: self.w(lang, k, **kw)
        lv = {l["id"]: l[lang] for l in self.d["levels"]}
        other = "fa" if lang == "en" else "en"
        groups = {"watch_now": [], "archive": [], "scripts": []}
        items = ""
        for r in [x for x in rows if x["lang"] == lang]:
            twin = next((x for x in rows if x["id"] == r["id"] and x["lang"] == other), None)
            poster = '<span class="vp-noposter" aria-hidden="true"></span>'
            if r["shown"] and os.path.isfile(os.path.join(self.vid, r["stem"] + ".jpg")):
                url = poster_url(self.vid, r["stem"], self.out if lang == "en" else None, 400)
                poster = '<img src="%s" alt="" width="320" height="180" loading="lazy">' % E(url)
            state = W("state_" + r["state"], date=r["date"])
            if not r["shown"]:
                state = W("script_only") + " · " + state
            switch = (' · <a href="%s" lang="%s" hreflang="%s">%s</a>' %
                      (twin["url"], other, other, E(W("lang_" + other)))) if twin else ""
            item = ('<li class="vp-item"><a class="vp-ithumb" href="%s" aria-label="%s">%s</a><div><h2><a href="%s">%s</a></h2><p>%s</p>'
                      '<p class="vp-note">%s · %s%s%s</p></div></li>'
                      % (r["url"], E(r["title"]), poster, r["url"], E(r["title"]), E(r["explains"]), E(lv.get(r["level"], r["level"])), E(state),
                         (" · " + E(r["length"])) if r["length"] else "", switch))
            if lang == "en":
                group = "scripts" if not r["shown"] else "watch_now" if r["state"] == "current" else "archive"
                groups[group].append(item)
            else:
                items += item
        listing = f'<ul class="vp-index">{items}</ul>'
        if lang == "en":
            listing = "".join(
                f'<section class="vp-group"><h2>{E(W(key))} ({len(group)})</h2>'
                f'<ul class="vp-index">{"".join(group)}</ul></section>'
                for key, group in groups.items() if group)
        main = ('<main class="vp-main" id="main"><header class="vp-head"><h1>%s</h1>'
                '<p class="vp-lead">%s</p><p class="vp-note">%s</p></header>'
                '%s<p><a href="/%s/learn/">%s</a></p></main></body></html>'
                % (E(W("videos")), E(W("index_lead")), E(W("index_draft")), listing, lang, E(W("learn"))))
        folder = os.path.join(self.out, lang, "video")
        os.makedirs(folder, exist_ok=True)
        alts = [(l, self.site_url + self.url(l)) for l in ("en", "fa")]
        with open(os.path.join(folder, "index.html"), "w", encoding="utf-8") as page:
            page.write(self.head(lang, W("videos"), W("index_lead"), self.url(lang), alts) + main)

    def build(self):
        rows, bad = [], []
        for v in self.d["videos"]:
            try:
                scripts = {l: read_script(os.path.join(ROOT, self.script_path(s))) for l, s in v["scripts"].items()}
                for lang in scripts:
                    rows.append(self.page(v, lang, scripts))
            except Exception as e:   # one unreadable video never stops the others
                bad.append("%s: %s: %s" % (v.get("id"), type(e).__name__, e))
        for lang in ("en", "fa"):
            self.index(rows, lang)
        os.makedirs(os.path.join(self.out, "api"), exist_ok=True)
        json.dump({"videos": rows}, open(os.path.join(self.out, "api", "videos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
        print("video pages: %d written (%s)%s" % (len(rows), ", ".join(sorted({r["id"] for r in rows})), "; LEFT OUT: " + "; ".join(bad) if bad else ""))
        return not bad


if __name__ == "__main__":
    sys.exit(0 if Site(*sys.argv[1:3]).build() else 1)
