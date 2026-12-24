#!/usr/bin/env python3
"""The depth ladder of a project, built from its package (DESIGN 11a, docs/PLAN-2026-12-11-HOME.md section 7).

  ladder.py <slug> [DIST]     print the ladder HTML of one project
  ladder.py build DIST        fill <!-- ladder [kinds] -->...<!-- /ladder --> on every project page (DIST/en/projects/<slug>/) and on
                              the landing (DIST/en/index.html, for the project named by platform_project), copy ladder.css/js
Rungs, labels, level files and links are data in site/ladder.yml; this code names kinds, never a project, video or page.
A level's videos: `videos: [stem, ...]` in the front matter of its file. A video shows only if its stem is in video/publish.txt and its
file exists; its length is read from the file. A rung that is a placeholder or missing is omitted; "Go deeper" points to the next one
that exists. The landing's school series comes from scripts with `series: <name>` in their front matter (rank, school, headline).
Stdlib + PyYAML; ffprobe for lengths."""
if __package__:
    from . import brand
else:
    import brand
import html, json, math, os, re, subprocess, sys
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E = html.escape
CFG = brand.expand(yaml.safe_load(open(os.path.join(ROOT, "site/ladder.yml"), encoding="utf-8")))
SCRIPTS = os.path.join(ROOT, CFG["scripts_dir"])   # where the video scripts live: data, not code
VOUT = os.path.join(ROOT, "video/out")


def front(path):
    """(front matter dict, body) of a markdown file; ({}, '') if it does not exist."""
    try:
        t = open(path, encoding="utf-8").read()
    except OSError:
        return {}, ""
    m = re.match(r"---\n(.*?)\n---\n?", t, re.S)
    if not m:
        return {}, t
    try:
        return (yaml.safe_load(m.group(1)) or {}), t[m.end():]
    except yaml.YAMLError:
        return {}, t[m.end():]


def published():
    out = set()
    for l in open(os.path.join(ROOT, "video/publish.txt"), encoding="utf-8"):
        l = l.strip()
        if l and not l.startswith("#"):
            out.add(l)
    return out


def duration(stem):
    f = os.path.join(VOUT, stem + ".mp4")
    try:
        return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f],
                                    capture_output=True, text=True, timeout=30).stdout.strip())
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def clock(sec):
    sec = int(round(sec))
    return "%d:%02d" % (sec // 60, sec % 60)


def vtt_words(stem):
    try:
        t = open(os.path.join(VOUT, stem + ".vtt"), encoding="utf-8").read()
    except OSError:
        return ""
    lines = [l.strip() for l in t.split("\n") if l.strip() and "-->" not in l and not l.startswith("WEBVTT") and not l.strip().isdigit()]
    return " ".join(lines)


def video_info(stem, title, pub):
    """A video row, or None if it is not published or its file is missing."""
    if stem not in pub or not os.path.exists(os.path.join(VOUT, stem + ".mp4")):
        return None
    d = duration(stem)
    return {"stem": stem, "title": title, "len": clock(d) if d else "", "words": vtt_words(stem)}


def inline(s):
    s = E(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"\[([^\]]+)\]\((?:https?:|/)[^)]*\)", r"\1", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"\s*\((?:[A-Z]{1,2}-\d+(?:[,;] ?)?)+\)", "", s)     # record codes are for addresses, not for people
    return re.sub(r"`([^`]+)`", r"\1", s)


def excerpt(body, limit):
    """The first paragraphs of a page as plain text, up to about `limit` words (never cut inside a paragraph)."""
    paras = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
    paras = [p for p in paras if not p.startswith(("#", "|", "-", "*", ">", ":::", "```", "(")) and not re.match(r"\*\*AI draft", p)
             and not re.search(r"^\s*(\d+\.|[-*])\s", p, re.M)]
    out, n = [], 0
    for p in paras:
        w = len(p.split())
        if out and n + w > limit:
            break
        out.append(p)
        n += w
    return out


def minutes(words):
    return max(1, int(math.ceil(words / float(CFG["words_per_minute"]))))


def player(v, label):
    """One video with captions; no autoplay."""
    s = v["stem"]
    return ('<div class="lad-video"><p class="lad-vlabel">%s</p><div class="lad-player"><video preload="none" playsinline poster="/variants/video/%s.jpg" '
            'aria-label="%s">'
            '<source src="/variants/video/%s.mp4" type="video/mp4"><track kind="captions" src="/variants/video/%s.vtt" srclang="en" label="English"></video>'
            '<button type="button" class="lad-play" aria-label="Play %s%s"><span aria-hidden="true"></span></button></div></div>'
            % (E(label), s, E("Video: " + v["title"] + (", " + v["len"] if v["len"] else "") + ", with captions"), s, s, E(v["title"]), E(", " + v["len"] if v["len"] else "")))


def series(rows, reads, label):
    """One player and, beside it, a numbered list of the videos (title, length); then plain 'Read' rows for what has no video."""
    h = ['<div class="lad-series">']
    if rows:
        f = rows[0]
        h.append('<div class="lad-stage"><div class="lad-player"><video preload="none" playsinline poster="/variants/video/%s.jpg" aria-label="%s">'
                 '<source src="/variants/video/%s.mp4" type="video/mp4"><track kind="captions" src="/variants/video/%s.vtt" srclang="en" label="English"></video>'
                 '<button type="button" class="lad-play" aria-label="Play the video"><span aria-hidden="true"></span></button></div>'
                 % (f["stem"], E("Video: " + f["title"]), f["stem"], f["stem"]))
        h.append('<p class="lad-playing" aria-live="polite">%s</p><p class="lad-words">%s</p></div>' % (E(f["title"]), E(f["words"])))
        h.append('<ol class="lad-list" aria-label="%s">' % E(label))
        for i, v in enumerate(rows):
            h.append('<li><button type="button" class="lad-row%s" data-stem="%s" data-title="%s" data-words="%s"%s><span class="lad-t">%s</span><span class="lad-l">%s</span></button></li>'
                     % (" on" if i == 0 else "", v["stem"], E(v["title"]), E(v["words"]), ' aria-current="true"' if i == 0 else "", E(v["title"]), E(v["len"])))
        h.append("</ol>")
    if reads:
        h.append('<ul class="lad-reads">' + "".join('<li><a href="%s">%s</a></li>' % (E(u), E(t)) for t, u in reads) + "</ul>")
    h.append("</div>")
    return "".join(h)


def landing_series(pub):
    name = CFG["series_of_landing"]
    items = []
    for f in sorted(os.listdir(SCRIPTS)) if os.path.isdir(SCRIPTS) else []:
        if f.endswith(".md"):
            fm, _ = front(os.path.join(SCRIPTS, f))
            if fm.get("series") == name:
                items.append((fm.get("rank", 99), f[:-3], fm))
    items.sort(key=lambda x: (x[0], x[1]))
    rows, reads = [], []
    for _, stem, fm in items:
        title = fm.get("headline") or stem
        v = video_info(stem, title, pub)
        if v:
            rows.append(v)
        else:
            reads.append((CFG["series_read_prefix"] + title + " ›", CFG["series_link"].replace("{school}", str(fm.get("school", "")))))
    return rows, reads


def links_ul(links, dist, primary=None):
    """A list of links. With `primary` (a label) the first becomes one filled button and the rest go under a closed 'All documents'."""
    if primary and links:
        first = links[0]
        rest = links_ul(links[1:], dist) if len(links) > 1 else ""
        btn = '<p class="lad-open"><a class="lad-btn" href="%s">%s \u203a</a></p>' % (E(first["url"]), E(first.get("button") or primary))
        return btn + ('<details class="lad-all"><summary>All documents</summary>%s</details>' % links_ul(links, dist) if rest else "")
    li = []
    for l in links:
        u = l["url"]
        if u.startswith("/en/") and dist and not os.path.exists(os.path.join(dist, u.lstrip("/"), "index.html")):
            continue
        li.append('<li><a href="%s">%s</a>%s</li>' % (E(u), E(l["label"]), (" <span>" + E(l["line"]) + "</span>") if l.get("line") else ""))
    return '<ul class="lad-links">' + "".join(li) + "</ul>" if li else ""


def technical_links(slug, pdir, doors, dist):
    """The links of the technical rung ([] when it has nothing of the project itself). A door link carries the door's plain-words fact."""
    links = []
    dmap = {d["id"]: d for d in doors}
    for x in CFG["technical_links"]:
        if x.get("door"):
            d = dmap.get(x["door"])
            if d and d.get("state") == "ok":
                links.append({"label": x["label"], "url": d["url"], "line": d.get("fact") or x["line"], "door": x["door"], "own": True})
        elif x.get("suffix"):
            f = os.path.join(pdir, "%s-%s.md" % (slug, x["suffix"]))
            page = "/en/%s-%s/" % (slug, x["suffix"])
            if os.path.exists(f) and not front(f)[0].get("placeholder") and (not dist or os.path.exists(os.path.join(dist, page.lstrip("/"), "index.html"))):
                links.append({"label": x["label"], "url": page, "line": x["line"], "own": True})
        elif x.get("file") and os.path.exists(os.path.join(pdir, x["file"])):
            links.append({"label": x["label"], "url": x["url"].replace("{slug}", slug), "line": x["line"]})
    if not any(l.get("own") for l in links):
        return []     # only the provenance file: nothing of the project itself
    return links


def technical_door_ids(slug, doors, dist=None):
    """Ids of the doors the technical rung already shows, so the project page lists them once."""
    return {l["door"] for l in technical_links(slug, os.path.join(ROOT, "site/projects", slug), doors, dist) if l.get("door")}


def source_text(spec, key):
    """Text and video of a level of the platform project, read from the landing page the reader sees (one source, no copy)."""
    h = open(os.path.join(ROOT, spec["html"]), encoding="utf-8").read()
    m = re.search(r'<section[^>]*%s.*?</section>' % re.escape(spec["match"]), h, re.S)
    sec = m.group(0) if m else ""
    paras = [re.sub(r"<[^>]+>", "", p) for p in re.findall(r'<p class="%s">(.*?)</p>' % re.escape(spec.get("text_class", "x")), sec, re.S)]
    heads = [re.sub(r"<[^>]+>", "", t) for t in re.findall(r"<h3>(.*?)</h3>", sec, re.S)] if spec.get("items") else []
    vids = re.findall(r'<source src="/variants/video/([^"]+)\.mp4"', sec)
    return [html.unescape(p) for p in paras], [html.unescape(t) for t in heads], vids


def platform_rung(slug, rung, pub):
    """A level of the platform project: the landing's own text and videos, named in site/ladder.yml `platform_sources`."""
    srcs = CFG.get("platform_sources") or {}
    spec = srcs.get(rung["kind"])
    if rung["kind"] not in srcs or slug != CFG["platform_project"]:
        return None
    parts, vids = [], []
    if rung["kind"] == CFG.get("series_kind", "explanation"):
        rows, reads = landing_series(pub)
        if not (rows or reads):
            return None
        parts.append(series(rows, reads, "Videos, simplest first"))
    else:
        paras, heads, stems = source_text(spec, rung["kind"])
        stems = stems or (CFG.get("landing_videos") or {}).get(rung["kind"]) or []
        parts.append("".join("<p>%s</p>" % E(p) for p in paras))
        if heads:
            parts.append("<ul class=\"lad-links\">" + "".join("<li>%s</li>" % E(t) for t in heads) + "</ul>")
        vids = [r for r in (video_info(v, fm_title(None, slug, v), pub) for v in stems) if r]
        if not "".join(parts).strip() and not vids:
            return None
    return {"parts": parts, "videos": vids}


def package_rung(rung, slug, pdir, doors, dist, pub):
    """(html body parts) for a rung of a project's own package, or None when nothing is there."""
    kind = rung["kind"]
    parts, vids = [], []
    pr = platform_rung(slug, rung, pub)
    if pr:
        return pr
    if rung.get("file_suffix"):
        f = os.path.join(pdir, "%s-%s.md" % (slug, rung["file_suffix"]))
        fm, body = front(f)
        if not os.path.exists(f) or fm.get("placeholder"):
            return None
        ex = excerpt(body, 90 if kind == "explanation" else 140)
        parts.append("".join("<p>%s</p>" % inline(p) for p in ex))
        words = len(body.split())
        page = "/en/%s-%s/" % (slug, rung["file_suffix"])
        if dist and os.path.exists(os.path.join(dist, page.lstrip("/"), "index.html")):
            parts.append('<p class="lad-more"><a href="%s">Read the whole page ›</a> <span>about %d minutes</span></p>' % (page, minutes(words)))
        vids = fm.get("videos") or []
    elif rung.get("files"):
        links = []
        for x in rung["files"]:
            f = os.path.join(pdir, "%s-%s.md" % (slug, x["suffix"]))
            fm, body = front(f)
            if not os.path.exists(f) or fm.get("placeholder"):
                continue
            page = "/en/%s-%s/" % (slug, x["suffix"])
            if dist and not os.path.exists(os.path.join(dist, page.lstrip("/"), "index.html")):
                continue
            links.append({"label": x["label"], "url": page, "line": "about %d minutes" % minutes(len(body.split())), "button": x.get("button")})
        if not links:
            return None
        parts.append(links_ul(links, None, rung.get("primary")))
    elif kind == "technical":
        links = technical_links(slug, pdir, doors, dist)
        if not links:
            return None     # nothing of the project itself to show: no repository, no history, no records
        parts.append(links_ul(links, None))
    else:
        return None
    rows = [r for r in (video_info(s, fm_title(pdir, slug, s), pub) for s in vids) if r] if vids else []
    return {"parts": parts, "videos": rows}


def fm_title(pdir, slug, stem):
    f = os.path.join(SCRIPTS, stem + ".md")
    t = front(f)[0].get("headline") if os.path.exists(f) else None
    return t or stem


def landing_rung(rung, doors, dist, pub):
    L = rung["landing"]
    parts, rows = [], []
    if rung["kind"] == CFG.get("series_kind", "explanation"):
        rows, reads = landing_series(pub)
        parts.append(series(rows, reads, "Videos, simplest first") if (rows or reads) else "")
    if L.get("links"):
        parts.append(links_ul(L["links"], dist, L.get("primary")))
    return {"parts": parts, "videos": [], "series": bool(rows)}


def heading(label, anchor):
    """Real heading in text colour; the time after ' · ' becomes a quiet chip."""
    t, _, chip = label.partition(" \u00b7 ")
    return '<h2 class="lad-h" id="%s-h">%s%s</h2>' % (anchor, E(t), (' <span class="lad-chip">%s</span>' % E(chip)) if chip else "")


def go_html(made, i):
    r, L, _ = made[i]
    nxt = made[i + 1] if i + 1 < len(made) else None
    if nxt:
        nl, na = nxt[1].get("label", nxt[0]["label"]), nxt[1].get("anchor", nxt[0]["anchor"])
        g = L.get("godeep") or "Go deeper: " + nl.partition(" \u00b7 ")[0][0].lower() + nl.partition(" \u00b7 ")[0][1:]
        chip = nl.partition(" \u00b7 ")[2]
        return '<p class="lad-go"><a class="lad-next" href="#%s">%s%s \u2193</a></p>' % (na, E(g), (" \u00b7 " + E(chip)) if chip and not L.get("godeep") else "")
    return '<p class="lad-last">%s</p>' % E(L["last"]) if L.get("last") else ""


def go_fragment(slug, dist, landing, kind):
    pub = None
    made = build_rungs(slug, dist, landing, None, raw=True)
    for i, m in enumerate(made):
        if m[0]["kind"] == kind:
            return go_html(made, i)
    return ""


def build_rungs(slug, dist, landing=False, only=None, raw=False, nogo=False):
    pub = published()
    pdir = os.path.join(ROOT, "site/projects", slug)
    try:
        doors = json.load(open(os.path.join(dist, "api/doors.json")))["projects"][slug]["doors"] if dist else []
    except (OSError, KeyError, ValueError):
        doors = []
    made = []
    for r in CFG["rungs"]:
        L = r.get("landing") if landing else None
        if landing and not L:
            continue     # the landing's first rungs are written by hand in shell/index.html
        if landing and L:
            body = landing_rung(r, doors, dist, pub)
            if not "".join(body["parts"]).strip():
                continue
        else:
            body = package_rung(r, slug, pdir, doors, dist, pub)
            if landing and body is None:
                continue
        if body is None:
            continue
        made.append((r, L or {}, body))
    if raw:
        return made
    out = []
    drawn = [i for i, m in enumerate(made) if only is None or m[0]["kind"] in only]
    for i, (r, L, body) in enumerate(made):
        if only is not None and r["kind"] not in only:
            continue
        label, anchor = L.get("label", r["label"]), L.get("anchor", r["anchor"])
        h = ['<section class="lad-rung" id="%s" aria-labelledby="%s-h">%s' % (anchor, anchor, heading(label, anchor))]
        h += body["parts"]
        vids = body["videos"]
        if len(vids) == 1:
            h.insert(2, player(vids[0], "Watch · " + vids[0]["len"] if vids[0]["len"] else "Watch"))
        elif vids:
            h.insert(2, series(vids, [], "Videos"))
        g = "" if nogo and i == drawn[-1] else go_html(made, i)   # 'nogo': the page continues with its own content after this fragment
        if g and not L.get("go_separate"):
            h.append(g)
        h.append("</section>")
        out.append("".join(h))
    return out


def fragment(slug, dist, landing=False, kinds=None, nogo=False):
    rungs = build_rungs(slug, dist, landing, kinds, nogo=nogo)
    if not rungs:
        return ""
    miss = ""
    if not landing and kinds is None:
        pdir = os.path.join(ROOT, "site/projects", slug)
        gone = []
        for r in CFG["rungs"]:
            if r.get("file_suffix") and r.get("missing_label") and not platform_rung(slug, r, published()):
                fm = front(os.path.join(pdir, "%s-%s.md" % (slug, r["file_suffix"])))[0]
                if not os.path.exists(os.path.join(pdir, "%s-%s.md" % (slug, r["file_suffix"]))) or fm.get("placeholder"):
                    gone.append(r["missing_label"])
        if gone:
            miss = '<p class="lad-miss">Not written yet: %s.</p>' % E(", ".join(gone))
    return '<div class="ladder">' + "".join(rungs) + miss + "</div>"


ASSETS = '<link rel="stylesheet" href="/en/_app/ladder.css"><script src="/en/_app/ladder.js" defer></script>'
MARK = re.compile(r"<!-- ladder(?P<k>(?: [a-z0-9 ]*)?)-->.*?<!-- /ladder -->", re.S)
GMARK = re.compile(r"<!-- ladder-go (?P<k>[^>]*?)-->.*?<!-- /ladder-go -->", re.S)
VMARK = re.compile(r"<!-- ladder-video (?P<k>[^>]*?)-->.*?<!-- /ladder-video -->", re.S)


def fill(page, slug, dist, landing):
    src = open(page, encoding="utf-8").read()

    def rep(m):
        kinds = m.group("k").split() or None
        nogo = bool(kinds) and "nogo" in kinds      # <!-- ladder idea nogo -->: no 'Go deeper' after the last rung of this fragment
        kinds = [k for k in kinds if k != "nogo"] if kinds else None
        f = fragment(slug, dist, landing, kinds, nogo)
        return "<!-- ladder%s-->%s<!-- /ladder -->" % (m.group("k") if m.group("k").startswith(" ") else " ", f)
    new = MARK.sub(rep, src)

    def vrep(m):
        kind = m.group("k").strip(); pub = published()
        vids = (CFG.get("landing_videos") or {}).get(kind) or []
        rows = [x for x in (video_info(v, fm_title(None, slug, v), pub) for v in vids) if x] if landing else []
        return "<!-- ladder-video %s-->%s<!-- /ladder-video -->" % (m.group("k"), player(rows[0], "Watch \u00b7 " + rows[0]["len"]) if rows else "")
    new = VMARK.sub(vrep, new)
    new = GMARK.sub(lambda m: "<!-- ladder-go %s-->%s<!-- /ladder-go -->" % (m.group("k"), go_fragment(slug, dist, landing, m.group("k").strip())), new)
    if new != src:
        for tag, key in (('<link rel="stylesheet" href="/en/_app/ladder.css">', "ladder.css"), ('<script src="/en/_app/ladder.js" defer></script>', "ladder.js")):
            if key not in new:
                new = new.replace("</main>", tag + "</main>", 1) if "</main>" in new else new + tag
        open(page, "w", encoding="utf-8").write(new)
        return 1
    return 0


def build(dist):
    doors = json.load(open(os.path.join(dist, "api/doors.json"), encoding="utf-8"))
    n = 0
    for slug in doors["projects"]:
        p = os.path.join(dist, "en/projects", slug, "index.html")
        if os.path.exists(p):
            n += fill(p, slug, dist, False)
    land = os.path.join(dist, "en/index.html")
    if os.path.exists(land):
        n += fill(land, CFG["platform_project"], dist, True)
    app = os.path.join(dist, "en/_app")
    os.makedirs(app, exist_ok=True)
    for f in ("ladder.css", "ladder.js"):
        open(os.path.join(app, f), "wb").write(open(os.path.join(ROOT, "shell", f), "rb").read())
    print("ladder: filled %d pages" % n)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    if sys.argv[1] == "build":
        build(sys.argv[2])
    else:
        print(fragment(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None, False))
