#!/usr/bin/env python3
"""Education, first version (docs/DESIGN-2026-12-16-PLATFORMS.md section 4). AI draft, not reviewed by a person.

    python3 tools/learn_pages.py --check        validate site/learn/paths.yml and site/learn/checks/*.yml against the sources (exit 1 on a fault)
    python3 tools/learn_pages.py DIST            write DIST/en/learn/, DIST/fa/learn/ and one ladder page per path, copy shell/learn.js and learn.css
                                                 to DIST/assets/, and add the path strip, the questions and the outside-video card to the step pages

Every word the pages say is in site/learn/paths.yml (`words`, en and fa); the steps name pages and videos that exist. Titles come from the built
pages, reading time from the source text. Nothing the reader does is sent anywhere: ticks and answers are in localStorage (shell/learn.js).
"""
import html, json, math, os, re, shutil, sys
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LDIR = os.path.join(ROOT, "site", "learn")
VIDEOS = os.path.join(ROOT, "site", "projects", "video-explanations", "videos.yml")
SITE_URL = os.environ.get("SITE_URL", "https://ososcience.duckdns.org")
e = html.escape
MARK = ("<!--osos-learn-->", "<!--/osos-learn-->")
SLUG = re.compile(r"^[a-z0-9][a-z0-9-]*$")


def load(p):
    with open(p, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def data():
    d = load(os.path.join(LDIR, "paths.yml"))
    checks = {}
    cd = os.path.join(LDIR, "checks")
    for f in sorted(os.listdir(cd)) if os.path.isdir(cd) else []:
        if f.endswith(".yml"):
            c = load(os.path.join(cd, f))
            checks[c["page"]] = c.get("questions") or []
    return d, checks


def parts():
    """The platform part, the four levels and the fifteen subjects (education.yml, levels.yml, fields.yml)."""
    return load(os.path.join(LDIR, "education.yml")), load(os.path.join(LDIR, "levels.yml")).get("levels", []), load(os.path.join(LDIR, "fields.yml"))


def bilingual(v, where, errs):
    """Every {en: ..} has a non-empty fa, and the other way round; walks dicts and lists."""
    if isinstance(v, dict):
        if "en" in v or "fa" in v:
            for lg in ("en", "fa"):
                if not str(v.get(lg) or "").strip():
                    errs.append("%s lacks %s" % (where, lg))
        else:
            for k, x in v.items():
                bilingual(x, "%s.%s" % (where, k), errs)
    elif isinstance(v, list):
        for i, x in enumerate(v):
            bilingual(x, "%s[%d]" % (where, i), errs)


TYPED_STATE = ("state", "started", "count", "counts", "courses", "lessons", "videos", "reviewed", "implementation")


def check_parts(errs):
    """L1: every part has an idea and 2 to 5 objectives in en and fa, and no typed state."""
    edu, levels, fields = parts()
    entries = [("education", edu)] + [("level " + str(x.get("id")), x) for x in levels] + [("field " + str(x.get("id")), x) for x in fields.get("fields", [])]
    if len(levels) != 4:
        errs.append("levels.yml has %d levels, not 4" % len(levels))
    if len(fields.get("fields", [])) != 15:
        errs.append("fields.yml has %d subjects, not 15" % len(fields.get("fields", [])))
    for name, x in entries:
        if not (2 <= len(x.get("objectives") or []) <= 5):
            errs.append("%s needs 2 to 5 objectives" % name)
        bilingual({k: v for k, v in x.items() if k in ("title", "idea", "objectives", "next", "note", "isced")}, name, errs)
        if not x.get("idea") and name != "education":
            errs.append("%s has no idea" % name)
        for k in TYPED_STATE:
            if k in x:
                errs.append("%s: %r is computed by the build, never typed" % (name, k))


def videos():
    out = {}
    for v in load(VIDEOS).get("videos", []):
        st = [x.get("state") for x in v.get("versions", [])]
        out[v["id"]] = "current" in st
    return out


def source_md(page):
    for p in (os.path.join(ROOT, "site", page + ".md"), os.path.join(ROOT, "site", "wiki", page + ".md"), os.path.join(ROOT, "site", "projects", page + ".md")):
        if os.path.exists(p):
            return p


def sub_of(step):
    """The address under /<lang>/ of a lesson: a page, a project page, a case page or a video."""
    if "page" in step:
        return step["page"]
    if "project" in step:
        return "projects/" + step["project"]
    if "case" in step:
        return "case/" + step["case"]
    return "video/" + step["video"]


def source_of(step):
    """The source file a lesson comes from (None for a video)."""
    if "page" in step:
        return source_md(step["page"])
    if "project" in step:
        return source_md(step["project"])
    if "case" in step:
        f = os.path.join(ROOT, "site", "projects", step["case"], "case.yml")
        return f if os.path.exists(f) else None


def minutes(page):
    p = source_md(page)
    if not p:
        return None
    t = open(p, encoding="utf-8").read()
    t = re.sub(r"\A---.*?---", "", t, flags=re.S)
    t = t.split("<!-- provenance-footer -->")[0]
    t = re.sub(r"```.*?```", "", t, flags=re.S)
    return max(1, math.ceil(len(re.findall(r"\w+", t)) / 200))


def key_of(step):
    return "video-" + step["video"] if "video" in step else sub_of(step)


def check(d=None, checks=None, dist=None):
    """The rules: every step resolves, no video that is not current, every question names a heading that exists, one right answer in range."""
    d, checks = (d, checks) if d else data()
    errs, vids = [], videos()
    seen = set()
    for p in d["paths"]:
        if not SLUG.match(p["id"]) or p["id"] in seen:
            errs.append("path id %r bad or repeated" % p["id"])
        seen.add(p["id"])
        for lg in ("en", "fa"):
            if not p["title"].get(lg):
                errs.append("path %s has no %s title" % (p["id"], lg))
        if not p.get("steps"):
            errs.append("path %s has no steps" % p["id"])
        for s in p.get("steps", []):
            if "page" in s or "project" in s or "case" in s:
                if not source_of(s):
                    errs.append("path %s: %s has no source" % (p["id"], sub_of(s)))
                if dist and not os.path.exists(os.path.join(dist, "en", sub_of(s), "index.html")):
                    errs.append("path %s: %s is not built" % (p["id"], sub_of(s)))
            elif "video" in s:
                if s["video"] not in vids:
                    errs.append("path %s: video %s is not in videos.yml" % (p["id"], s["video"]))
                elif not vids[s["video"]]:
                    errs.append("path %s: video %s is not current (withdrawn, rejected or draft)" % (p["id"], s["video"]))
            else:
                errs.append("path %s: a step names no page, project, case or video" % p["id"])
            o = s.get("outside")
            if o:
                for k in ("url", "by", "minutes", "lang", "captions", "covers", "licence"):
                    if not o.get(k):
                        errs.append("path %s: outside video of %s lacks %s" % (p["id"], key_of(s), k))
    check_parts(errs)
    for w in ("en", "fa"):
        for k in d["words"]["en"]:
            if k not in d["words"].get(w, {}):
                errs.append("words.%s lacks %s" % (w, k))
    for page, qs in checks.items():
        if not source_md(page):
            errs.append("checks for %s: no such page" % page)
        for i, q in enumerate(qs):
            for k in ("q", "reason"):
                if not (q.get(k, {}).get("en") and q[k].get("fa")):
                    errs.append("checks %s #%d: %s needs en and fa" % (page, i + 1, k))
            if not (2 <= len(q.get("options", [])) <= 4) or not isinstance(q.get("answer"), int) or not 0 <= q["answer"] < len(q.get("options", [])):
                errs.append("checks %s #%d: options or answer wrong" % (page, i + 1))
            if dist:
                h = os.path.join(dist, "en", page, "index.html")
                if os.path.exists(h) and 'id="%s"' % q["anchor"] not in open(h, encoding="utf-8").read():
                    errs.append("checks %s #%d: anchor %s is not on the page" % (page, i + 1, q["anchor"]))
    return errs


def page_title(dist, lang, url_path):
    f = os.path.join(dist, lang, url_path, "index.html")
    if not os.path.exists(f):
        return None
    m = re.search(r"<title>(.*?)</title>", open(f, encoding="utf-8").read(), re.S)
    return html.unescape(re.sub(r"\s*·\s*OSOS\s*$", "", m.group(1))).strip() if m else None


def resolve(d, checks, dist):
    """Per language, the steps with their titles, kinds, minutes, addresses, questions and outside video."""
    out = {}
    for lg in ("en", "fa"):
        paths = []
        for p in d["paths"]:
            steps = []
            for s in p["steps"]:
                sub = sub_of(s)
                t_lg = page_title(dist, lg, sub)
                eng = lg == "fa" and not t_lg
                title = t_lg or page_title(dist, "en", sub) or key_of(s)
                url = "/%s/%s/" % ("en" if eng else lg, sub)
                st = {"key": key_of(s), "url": url, "title": title, "kind": "watch" if "video" in s else "read", "english": eng}
                if "page" in s or "project" in s:
                    st["min"] = minutes(s.get("page") or s["project"])
                if s.get("reviewed_by") or p.get("reviewed_by"):
                    st["reviewed"] = True
                qs = []
                for q in checks.get(s.get("page"), []):
                    ok = os.path.exists(os.path.join(dist, lg, s["page"], "index.html")) and 'id="%s"' % q["anchor"] in open(os.path.join(dist, lg, s["page"], "index.html"), encoding="utf-8").read()
                    qs.append({"anchor": q["anchor"] if ok else "", "q": q["q"][lg], "options": [o[lg] for o in q["options"]], "answer": q["answer"], "reason": q["reason"][lg]})
                if qs:
                    st["checks"] = qs
                if s.get("outside"):
                    st["outside"] = s["outside"]
                if s.get("academic"):
                    st["academic"] = "/%s/%s/" % (lg, s["academic"])
                steps.append(st)
            paths.append({"id": p["id"], "title": p["title"][lg], "about": p["about"][lg], "start": bool(p.get("start")), "steps": steps})
        out[lg] = paths
    return out


def alt(lg, tail):
    return "".join('<link rel="alternate" hreflang="%s" href="%s/%s/%s">' % (x, SITE_URL, x, tail) for x in ("en", "fa")) + '<link rel="alternate" hreflang="x-default" href="%s/en/%s">' % (SITE_URL, tail)


def shell(lg, title, desc, tail, body, mode, data_json, words):
    rtl = lg == "fa"
    return """<!DOCTYPE html>
<html lang="%s" dir="%s">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s · OSOS</title>
<meta name="description" content="%s">
<link rel="canonical" href="%s/%s/%s">%s
<link rel="stylesheet" href="/assets/osos-learn.css">
<script>(function(){try{var v=localStorage.getItem('osos.theme');if(v==='light'||v==='dark')document.documentElement.setAttribute('data-theme',v);}catch(e){}})();</script>
</head>
<body class="learnpage">
<link rel="stylesheet" href="/assets/osos-topbar.css"><script src="/assets/osos-topbar.js"></script>
<main class="learn" id="main" data-mode="%s">
%s
</main>
<script>window.OSOS_LEARN=%s</script><script src="/assets/osos-learn.js"></script>
</body></html>
""" % (lg, "rtl" if rtl else "ltr", e(title), e(desc), SITE_URL, lg, tail, alt(lg, tail), mode, body, data_json)


def fmt(s, **k):
    for a, b in k.items():
        s = s.replace("{" + a + "}", str(b))
    return s


def kinds(steps, W):
    ks = []
    for s in steps:
        w = W["kind_" + s["kind"]]
        if w not in ks:
            ks.append(w)
    return ", ".join(ks)


def home(lg, paths, W):
    start = [p for p in paths if p["start"]]
    rest = [p for p in paths if not p["start"]]

    def card(p):
        return ('<li><a class="lcard" href="/%s/learn/%s/"><strong>%s</strong><span class="lab">%s</span><span class="lmeta">%s &middot; %s</span></a></li>'
                % (lg, p["id"], e(p["title"]), e(p["about"]), e(fmt(W["steps_n"], n=len(p["steps"]))), e(kinds(p["steps"], W))))
    return """<h1>%s</h1>
<p class="lead">%s</p>
<form class="lfind" role="search" onsubmit="return false"><label for="lq">%s</label><input id="lq" type="search" placeholder="%s" autocomplete="off"></form>
<ul class="lhits" id="lhits" hidden aria-live="polite"></ul>
<div id="lbody">
<h2>%s</h2>
<ul class="lcards">%s</ul>
<h2>%s</h2>
<ul class="lcards">%s</ul>
<p class="lmore"><a href="/%s/wiki/">%s &rarr;</a></p>
</div>
<p class="lhonest">%s</p>""" % (e(W["title"]), e(W["lead"]), e(W["find_label"]), e(W["find_ph"]), e(W["start_here"]), "".join(card(p) for p in start),
                              e(W["paths"]), "".join(card(p) for p in rest), lg, e(W["all_topics"]), e(W["honest"]))


def ladder(lg, p, W):
    li = []
    for i, s in enumerate(p["steps"], 1):
        meta = [W["kind_" + s["kind"]] + (" " + fmt(W["minutes"], n=s["min"]) if s.get("min") else "")]
        if s["english"]:
            meta.append(W["english"])
        li.append('<li data-key="%s"><span class="ln" aria-hidden="true">%d</span><a href="%s?path=%s" %s>%s</a><span class="lmeta">%s</span><span class="ltick" hidden>&#10003; %s</span></li>'
                  % (e(s["key"]), i, e(s["url"]), e(p["id"]), 'lang="en" dir="ltr"' if s["english"] else "", e(s["title"]), e(" · ".join(meta)), e(W["ticked"])))
    return """<p class="crumb"><a href="/%s/learn/">%s</a></p>
<h1>%s</h1>
<p class="lead">%s</p>
<ol class="ladder">%s</ol>
<p class="lhonest">%s</p>""" % (lg, e(W["title"]), e(p["title"]), e(p["about"]), "".join(li), e(W["honest"]))


def inject(dist, lg, steps_by_key, paths, W, words):
    """The strip, the questions and the outside video on a step page. Idempotent: the earlier block is replaced."""
    n = 0
    seen = set()
    for p in paths:
        for s in p["steps"]:
            if s["kind"] != "read" or s["key"] in seen:
                continue
            seen.add(s["key"])
            f = os.path.join(dist, lg, s["key"], "index.html")
            if not os.path.exists(f):
                continue
            mine = [{"id": q["id"], "title": q["title"], "steps": [{k: v for k, v in x.items() if k in ("key", "url", "title", "kind", "english", "academic")} for x in q["steps"]]}
                    for q in paths if any(x["key"] == s["key"] for x in q["steps"])]
            step = next(x for q in paths for x in q["steps"] if x["key"] == s["key"])
            payload = {"lang": lg, "mode": "step", "key": s["key"], "words": W, "paths": mine, "checks": step.get("checks", []), "outside": step.get("outside"), "home": "/%s/learn/" % lg}
            block = MARK[0] + '<link rel="stylesheet" href="/assets/osos-learn.css"><script>window.OSOS_LEARN=%s</script><script src="/assets/osos-learn.js"></script>' % json.dumps(payload, ensure_ascii=False).replace("</", "<\\/") + MARK[1]
            t = open(f, encoding="utf-8", errors="surrogateescape").read()
            t = re.sub(re.escape(MARK[0]) + ".*?" + re.escape(MARK[1]), "", t, flags=re.S)
            t = t.replace("</body>", block + "</body>", 1)
            open(f, "w", encoding="utf-8", errors="surrogateescape").write(t)
            n += 1
    return n


def build(dist):
    d, checks = data()
    errs = check(d, checks, dist)
    if errs:
        print("learn_pages: " + "\n  ".join(["FAULTS"] + errs), file=sys.stderr)
        sys.exit(1)
    res = resolve(d, checks, dist)
    for f in ("learn.js", "learn.css"):
        shutil.copy(os.path.join(ROOT, "shell", f), os.path.join(dist, "assets", "osos-" + f))
    total = 0
    for lg in ("en", "fa"):
        W = d["words"][lg]
        paths = res[lg]
        flat = [{"title": s["title"], "url": s["url"], "path": p["id"], "pathTitle": p["title"], "n": i, "english": s["english"]} for p in paths for i, s in enumerate(p["steps"], 1)]
        base = os.path.join(dist, lg, "learn")
        os.makedirs(base, exist_ok=True)
        pj = lambda extra: json.dumps(dict(extra, lang=lg, words=W), ensure_ascii=False).replace("</", "<\\/")
        open(os.path.join(base, "index.html"), "w", encoding="utf-8").write(
            shell(lg, W["title"], W["lead"], "learn/", home(lg, paths, W), "home", pj({"mode": "home", "steps": flat}), W))
        for p in paths:
            os.makedirs(os.path.join(base, p["id"]), exist_ok=True)
            open(os.path.join(base, p["id"], "index.html"), "w", encoding="utf-8").write(
                shell(lg, p["title"] + " · " + W["title"], p["about"], "learn/%s/" % p["id"], ladder(lg, p, W), "path", pj({"mode": "path"}), W))
        total += inject(dist, lg, None, paths, W, None)
    print("learn_pages: %d paths, step pages prepared %d" % (len(d["paths"]), total))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--check":
        errs = check()
        for x in errs:
            print("FAULT", x)
        print("learn_pages: %d fault(s)" % len(errs))
        sys.exit(1 if errs else 0)
    if len(sys.argv) > 1:
        build(sys.argv[1])
    else:
        print(__doc__)
