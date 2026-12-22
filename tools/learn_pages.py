#!/usr/bin/env python3
"""Education, first version (docs/DESIGN-2026-12-16-PLATFORMS.md section 4). AI draft, not reviewed by a person.

    python3 tools/learn_pages.py --check        validate site/learn/paths.yml and site/learn/checks/*.yml against the sources (exit 1 on a fault)
    python3 tools/learn_pages.py DIST            write DIST/en/learn/, DIST/fa/learn/ and one ladder page per path, copy shell/learn.js and learn.css
                                                 to DIST/assets/, and add the path strip, the questions and the outside-video card to the step pages

Copy comes from site/learn/paths.yml and topics.yml (`words`, en and fa); the steps name pages and videos that exist. Titles come from the built
pages, reading time from the source text. Nothing the reader does is sent anywhere: ticks and answers are in localStorage (shell/learn.js).
"""
import html, json, math, os, re, shutil, sys
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import history_timeline
import people_of_science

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


def check_courses(d, checks, errs):
    """L5: a course names a field and levels that exist, is not called level or subject, has objectives in en and fa whose check file exists, and types no state."""
    _, levels, fdata = parts()
    fids = {f["id"] for f in fdata.get("fields", [])}
    lids = {x["id"] for x in levels}
    for p in d["paths"]:
        w = "path %s" % p["id"]
        if p["id"] in ("level", "subject", "index"):
            errs.append("%s: a course cannot be called %s (the address is taken)" % (w, p["id"]))
        if p.get("field") not in fids:
            errs.append("%s: field %r is not in fields.yml" % (w, p.get("field")))
        if not p.get("levels") or any(x not in lids for x in p["levels"]):
            errs.append("%s: levels %r are not all in levels.yml" % (w, p.get("levels")))
        if not p.get("objectives"):
            errs.append("%s has no objectives" % w)
        bilingual({k: p.get(k) for k in ("title", "about", "objectives")}, w, errs)
        for k in TYPED_STATE:
            if k in p:
                errs.append("%s: %r is computed by the build, never typed" % (w, k))
    for name, items in [("level " + x["id"], x.get("objectives", [])) for x in levels] + [("field " + f["id"], f.get("objectives", [])) for f in fdata.get("fields", [])] + [("path " + p["id"], p.get("objectives", [])) for p in d["paths"]]:
        for o in items:
            if o.get("check") and o["check"] not in checks:
                errs.append("%s: objective check %s has no file in checks/" % (name, o["check"]))
    for f in fdata.get("fields", []):
        if f.get("isced_f") not in fdata.get("broad", {}):
            errs.append("field %s: isced_f %r is not a broad code of fields.yml" % (f["id"], f.get("isced_f")))
        for slug in f.get("wiki", []):
            if not source_md(slug):
                errs.append("field %s: wiki page %s has no source" % (f["id"], slug))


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
        lids = {y.get("id") for y in levels}
        for o in x.get("objectives") or []:
            if o.get("level") and o["level"] not in lids:
                errs.append("%s: an objective names level %r, which is not in levels.yml" % (name, o["level"]))
        for k in TYPED_STATE:
            if k in x:
                errs.append("%s: %r is computed by the build, never typed" % (name, k))


def videos():
    out = {}
    for v in load(VIDEOS).get("videos", []):
        st = [x.get("state") for x in v.get("versions", [])]
        out[v["id"]] = "current" in st
    return out


def video_lengths(dist):
    """Length (m:ss) of each video, read from the built video index (video_pages.py measures it); empty when that page is not built."""
    f = os.path.join(dist, "en", "video", "index.html") if dist else ""
    if not f or not os.path.exists(f):
        return {}
    h = open(f, encoding="utf-8").read()
    out = {}
    for m in re.finditer(r'/en/video/([a-z0-9-]+)/">', h):
        t = re.search(r"(\d+:\d\d) min", re.sub(r"<[^>]+>", "|", h[m.end():m.end() + 900]).split("||||")[0])
        if t and m.group(1) not in out:
            out[m.group(1)] = t.group(1)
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
        return step["project"].split("/")[-1]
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
    guide_data = load(os.path.join(LDIR, "topics.yml"))
    if set(guide_data["topics"]) != seen:
        errs.append("topics.yml must cover exactly the courses in paths.yml")
    for level, order in guide_data["orders"].items():
        if sorted(order) != ["lesson", "paper", "plain", "video", "wiki"]:
            errs.append("incomplete learning order for " + level)
    check_parts(errs)
    check_courses(d, checks, errs)
    errs.extend(history_timeline.check())   # H1: site/learn/history-of-science.yml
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
    return html.unescape(re.sub(r"\s*·\s*(?:Open Science|علم باز|OSOS)\s*$", "", m.group(1))).strip() if m else None


def resolve(d, checks, dist):
    """Per language, the steps with their titles, kinds, minutes, addresses, questions and outside video."""
    out, vlen = {}, video_lengths(dist)
    for lg in ("en", "fa"):
        paths = []
        for p in d["paths"]:
            steps = []
            for s in p["steps"]:
                sub = sub_of(s)
                t_lg = page_title(dist, lg, sub)
                eng = lg == "fa" and not t_lg
                title = t_lg or page_title(dist, "en", sub)
                if not title:
                    raise ValueError(f"Missing lesson page or title: {sub}")
                url = "/%s/%s/" % ("en" if eng else lg, sub)
                st = {"key": key_of(s), "url": url, "title": title, "kind": "watch" if "video" in s else "read", "english": eng}
                if "page" in s or "project" in s:
                    st["min"] = minutes(s.get("page") or s["project"])
                if s.get("reviewed_by") or p.get("reviewed_by"):
                    st["reviewed"] = True
                if s.get("fa_read_by") or p.get("fa_read_by"):
                    st["fa_read"] = True
                if "video" in s:
                    st["video"] = s["video"]
                    if vlen.get(s["video"]):
                        st["length"] = num(lg, vlen[s["video"]])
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
<title>%s · %s</title>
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
""" % (lg, "rtl" if rtl else "ltr", e(title), "علم باز" if lg == "fa" else "Open Science", e(desc), SITE_URL, lg, tail, alt(lg, tail), mode, body, data_json)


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


FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def num(lg, x):
    return str(x).translate(FA_DIGITS) if lg == "fa" else str(x)


def F(lg, tpl, **k):
    """Fill {name} in a word; whole numbers are written in the digits of the language (Persian in fa)."""
    for a, b in k.items():
        tpl = tpl.replace("{" + a + "}", num(lg, b) if isinstance(b, int) else str(b))
    return tpl


def N(lg, W, key, n):
    """A count with its word: key_1 for one, key otherwise."""
    return F(lg, W[key + "_1"] if n == 1 and (key + "_1") in W else W[key], n=n)


def stats(paths, fa_keys):
    """State and counts of a part, computed from its courses: never typed."""
    keys, seen = [], {}
    for p in paths:
        for s in p["steps"]:
            seen.setdefault(s["key"], s)
    steps = list(seen.values())
    outside = [s for s in steps if s["kind"] in ("link", "embed")]
    return {"courses": len(paths), "lessons": len(steps), "ours": len(steps) - len(outside), "elsewhere": len(outside),
            "videos": sum(1 for s in steps if s["kind"] == "watch"), "fa": sum(1 for s in steps if s["key"] in fa_keys),
            "reviewed": sum(1 for s in steps if s.get("reviewed")), "checks": sum(1 for s in steps if s.get("checks")),
            "named": sum(1 for s in outside if s.get("picked_by")), "fa_read": sum(1 for s in steps if s.get("fa_read") and s["kind"] not in ("link", "embed"))}


def counts_line(lg, W, st):
    own = W["all_ours"] if not st["elsewhere"] else F(lg, W["ours_else"], a=st["ours"], b=st["elsewhere"])
    return " · ".join([N(lg, W, "cnt_courses", st["courses"]), N(lg, W, "cnt_lessons", st["lessons"]) + ", " + own, N(lg, W, "cnt_videos", st["videos"]),
                       F(lg, W["cnt_fa"], n=st["fa"]), F(lg, W["cnt_rev"], n=st["reviewed"]), F(lg, W["cnt_chk"], n=st["checks"])])


def chk_tag(lg, W, n):
    """L1: only an objective that has a check shows a tag; "no check yet" is said once per block (see block)."""
    return '<span class="lchk">[%s]</span>' % e(F(lg, W["chk_n"], n=n)) if n else ""


def block(lg, W, idea, objs, st, nxt=None, extra=(), with_idea=True, empty_text=None, more_links=True, parts=("idea", "obj", "impl"), lead=None):
    """The three-part block (design 2): idea and objectives are typed, the implementation is counted. objs: list of (text, n_questions, today, measure)."""
    out = []
    if "idea" in parts and with_idea:
        out.append('<div class="lb lb-idea"><h2>%s</h2><p>%s</p></div>' % (e(W["idea_h"]), e(idea)))
    if "obj" in parts:
        li = []
        for t, n, today, meas, lab in objs:
            x = ('<span class="llab">%s</span> ' % e(lab) if lab else "") + e(t) + ("" if n is None else (" " + chk_tag(lg, W, n)).rstrip())
            if meas:
                x += '<span class="lmeta">%s: %s</span>' % (e(W["measured"]), e(meas))
            if today:
                x += '<span class="lmeta ltoday">%s: %s</span>' % (e(W["today"]), e(today))
            li.append("<li>%s</li>" % x)
        nochk = sum(1 for o in objs if o[1] == 0)
        note = ""
        if nochk:
            note = '<p class="lmeta lchknote">%s</p>' % e(W["chk_all_none"] if nochk == len(objs) else F(lg, W["chk_some_none"], n=num(lg, nochk), m=num(lg, len(objs))))
        out.append('<div class="lb lb-obj"><h2>%s</h2><p class="lmeta">%s</p><ol>%s</ol>%s</div>' % (e(W["obj_h"]), e(lead or W["obj_lead"]), "".join(li), note))
    if "impl" in parts:
        on = st["courses"] > 0
        h = ['<p class="lstate"><span class="lmark" aria-hidden="true">%s</span> <strong>%s</strong></p>' % ("◐" if on else "○", e(W["st_on"] if on else W["st_not"]))]
        if on:
            h.append("<p>%s</p>" % e(counts_line(lg, W, st)))
            for x in extra:
                h.append("<p>%s</p>" % e(x))
            h.append('<p class="lmeta">%s</p>' % e(W["fa_note"]))
        else:
            h.append("<p>%s</p>" % e(empty_text or W["none_part"]))
            for x in extra:
                h.append("<p>%s</p>" % e(x))
        if nxt:
            h.append('<p><span class="lmeta">%s</span> %s</p>' % (e(W["next_h"]), e(nxt)))
        if not on and more_links:
            h.append('<p class="lacts"><span class="lmeta">%s</span> <a href="/%s/learn/level/everyone/">%s &rsaquo;</a> <a href="/explore/#/add">%s &rsaquo;</a></p>' % (e(W["until"]), lg, e(W["for_everyone_courses"]), e(W["suggest_course"])))
        elif on and more_links:
            h.append('<p class="lacts"><a href="/explore/#/add">%s &rsaquo;</a></p>' % e(W["suggest_course"]))
        out.append('<div class="lb lb-impl"><h2>%s</h2>%s</div>' % (e(W["impl_h"]), "".join(h)))
    return "".join(out)


def objs_of(lg, W, items, checks, calc=None, lvl=None):
    """Objectives of a part: text, number of questions of its check (0 = no check yet), today's typed value or computed one."""
    out = []
    for o in items:
        n = (len(checks.get(o.get("check"), [])) if o.get("check") else 0) if "check" in o else None
        today = None
        if o.get("today"):
            today = o["today"][lg]
        elif o.get("today_calc"):
            today = calc[o["today_calc"]]
        out.append((o["text"][lg], n, today, (o.get("measure") or {}).get(lg), lvl[o["level"]] if lvl and o.get("level") else None))
    return out


def review_count(lg, W, steps):
    return F(lg, W["browse"]["review_count"], reviewed=sum(bool(s.get("reviewed")) for s in steps), total=len(steps))


def begin(lg, W, p):
    step = p["steps"][0]
    return ('<a class="lbtn lprimary lbegin" href="%s?path=%s">%s</a>'
            % (e(step["url"]), e(p["id"]), e(W["browse"]["start"])))


def course_card(lg, W, p, fa_keys, show_levels=True):
    ks = [s["key"] for s in p["steps"]]
    meta = [N(lg, W, "steps_n", len(p["steps"])), kinds(p["steps"], W)]
    if lg == "fa":
        meta.append(F(lg, W["fa_of"], f=sum(1 for k in ks if k in fa_keys), n=len(ks)))
    if "browse" in W and any(step.get("reviewed") for step in p["steps"]):
        meta.append(review_count(lg, W, p["steps"]))
    if show_levels:
        meta.append(" / ".join(p["level_titles"]))
    return ('<li><a class="lcard" href="/%s/learn/%s/"><strong>%s</strong><span class="lab">%s</span><span class="lmeta">%s</span></a></li>'
            % (lg, p["id"], e(p["title"]), e(p["about"]), e(" · ".join(meta))))


def crumb(lg, W, *trail):
    t = ['<a href="/%s/learn/">%s</a>' % (lg, e(W["title"]))] + list(trail)
    return '<p class="crumb">%s</p>' % " &rsaquo; ".join(t)


def first_sentence(t):
    m = re.match(r"(.+?[.؟!])(\s|$)", t)
    return m.group(1) if m else t


def level_objs(lg, f, x):
    return [o["text"][lg] for o in f.get("objectives", []) if o.get("level") == x["id"]]


def mark_state(lg, W, n):
    """The mark, the state word and the count of courses of one cell (a subject at a level, a level, a subject)."""
    return "◐" if n else "○", (N(lg, W, "cnt_courses", n) if n else W["st_not"])


def video_row(lg, W, ctx):
    """Our current videos, each linked to the lesson in the first course that holds it (R3)."""
    seen, li = set(), []
    for p in ctx["paths"]:
        for s in p["steps"]:
            if s["kind"] == "watch" and s.get("video") and s["video"] not in seen:
                if "browse" in W and (lg, s["video"]) not in ctx["films"]:
                    continue
                seen.add(s["video"])
                meta = " · ".join(([s["length"]] if s.get("length") else []) + [F(lg, W["video_in"], course=p["title"])])
                li.append('<li><a class="lcard lvid" href="%s?path=%s"><strong><span class="lplay" aria-hidden="true">&#9654;</span> %s</strong><span class="lmeta">%s</span></a></li>'
                          % (e(s["url"]), e(p["id"]), e(s["title"]) + (" (به انگلیسی)" if s["english"] else ""), e(meta)))
    return seen, ('<section class="lvideos"><h2>%s (%s)</h2><p class="lmeta">%s</p><ul class="lcards">%s</ul></section>'
                  % (e(W["videos_h"]), num(lg, len(seen)), e(W["videos_note"]), "".join(li))) if li else ""


def load_problems():
    """C1 (Education side): the Problems, read-only from site/problems/*.yml: id, titles and the Knowledge topics each one rests on."""
    out = []
    pdir = os.path.join(ROOT, "site", "problems")
    for fn in sorted(os.listdir(pdir)) if os.path.isdir(pdir) else []:
        if fn.endswith(".yml"):
            y = load(os.path.join(pdir, fn)) or {}
            if y.get("id") and y.get("title"):
                out.append({"id": y["id"], "title": {"en": y["title"], "fa": y.get("title_fa") or y["title"]}, "fa_ok": bool(y.get("title_fa")),
                            "topics": [str(k) for k in y.get("knowledge") or []]})
    return out


def topics_of(steps):
    """The Knowledge topics a list of lessons covers: a lesson that is a wiki page `wiki-<topic>` covers <topic>."""
    return {s["key"][5:] for s in steps if s["key"].startswith("wiki-")}


def problems_row(lg, W, ctx, topics, title_key="prob_h", small=False):
    """The Problems whose Knowledge topics overlap `topics`, most overlap first; an honest line when none do. Computed, never typed."""
    hits = []
    for pr in ctx["problems"]:
        n = len(topics & set(pr["topics"]))
        if n:
            hits.append((-n, pr["id"], pr, n))
    hits.sort(key=lambda h: h[:2])
    if not hits:
        return '<section class="lprobs"><h2>%s</h2><p class="lmeta">%s</p></section>' % (e(W[title_key]), e(W["prob_none"]))
    li = "".join('<li><a class="lcard" href="/%s/problems/%s/"><strong>%s</strong><span class="lmeta">%s</span></a></li>'
                 % (lg, pr["id"], e(pr["title"][lg]), e(N(lg, W, "prob_topics", n))) for _, _, pr, n in hits)
    return '<section class="lprobs" id="open-problems"><h2>%s</h2><p class="lmeta">%s</p><ul class="lcards">%s</ul></section>' % (e(W[title_key]), e(W["prob_note"]), li)


def wiki_topics(lg, ctx):
    """Use the reader's existing editions. A course can supply richer links."""
    topics = ctx["guide"]["topics"]
    names = {p["id"]: p["title"] for p in ctx["paths"]}
    mapped = {t["wiki"]: key for key, t in topics.items() if t.get("wiki")}
    wiki = {}
    ctx["wiki_titles"] = {}
    for filename in sorted(os.listdir(os.path.join(ROOT, "site", "wiki"))):
        sub, ext = os.path.splitext(filename)
        if ext != ".md" or not sub.startswith("wiki-") or not SLUG.fullmatch(sub):
            continue
        title = page_title(ctx["dist"], lg, sub)
        if not title:
            continue
        ctx["wiki_titles"][sub] = title
        wiki[sub] = mapped.get(sub, sub)
        with open(os.path.join(ctx["dist"], lg, sub, "index.html"), encoding="utf-8") as f:
            html = f.read()
        if sub in mapped:
            if 'data-diff="standard"' in html:
                topics[mapped[sub]]["wiki_suffix"] = "?reading=standard#reading"
            continue
        topic = {"wiki": sub}
        plain = re.search(r'<h2 id="([^"]+)">به زبان ساده</h2>', html)
        if plain or 'data-diff="plain"' in html:
            topic.update(plain=sub, plain_suffix="#" + plain[1] if plain else "?reading=plain&length=short#reading")
        if 'data-diff="standard"' in html:
            topic["wiki_suffix"] = "?reading=standard#reading"
        for course in ctx["paths"]:
            if any(s["key"] == sub for s in course["steps"]):
                topic["lesson"] = "learn/" + course["id"]
                topic["lesson_title"] = course["title"]
                break
        names[sub] = title
        topics[sub] = topic
    ctx.update(wiki=wiki, names=names)


def section_links(lg, W, current):
    b = W["browse"]
    links = [("learn/", W["title"]), ("learn/#courses", W["paths"]), ("wiki/", b["wiki"]),
             ("people/#science", b["people"]), ("video/", W["videos_h"])]
    items = "".join(f'<a href="/{lg}/{url}">{e(label)}</a>' for url, label in links if url != current)
    return f'<nav class="lsections" aria-label="{e(b["nav"])}">{items}</nav>'


def finder(lg, W, label):
    b = W["browse"]
    return (f'<form class="lfind" role="search" aria-label="{e(label)}" action="/{lg}/search/">'
            f'<label for="lq">{e(label)}</label><div><input id="lq" type="search" dir="auto" '
            f'name="q" maxlength="120" placeholder="{e(W["find_ph"])}" autocomplete="off" aria-controls="lhits">'
            f'<button type="button" id="lclear" hidden>{e(b["clear"])}</button></div>'
            '<span role="status" id="lcount"></span></form><ul class="lhits" id="lhits" hidden></ul>')


def library(lg, ctx):
    """Only public wiki titles, science biographies and current, playable films.
    People pages build after Learn. Never import member records or gated profiles.
    """
    b = ctx["guide"]["words"][lg]["browse"]
    rows = [dict(title=name, url=f"/{lg}/{slug}/", kind=b["wiki"])
            for slug, name in ctx["wiki_titles"].items()]
    for person in people_of_science.load()["people"]:
        if (person.get("private") or person.get("draft") or person.get("visibility", "public") != "public"
                or person.get("status") in ("private", "draft", "withdrawn")
                or person.get("public") is False or person.get("listed") is False):
            continue
        rows.append(dict(title=person["name"][lg], url=f'/{lg}/people/{person["id"]}/',
                         kind=b["people"], info=" ".join(person.get("also") or [])))
    for (lang, slug), film in ctx["films"].items():
        if lang == lg:
            rows.append(dict(title=film["title"], url=f"/{lg}/video/{slug}/",
                             kind=ctx["guide"]["words"][lg]["video"], info=film.get("explains", "")))
    return rows


def lesson_link(lg, W, path, number):
    label = F(lg, W["browse"]["join"], n=number, total=len(path["steps"]), course=path["title"])
    step = path["steps"][number-1]
    return f'<a href="{e(step["url"])}?path={e(path["id"])}">{e(label)}</a>'


def related(lg, ctx, W):
    """Return paths on reading and video pages, including direct visits from Wiki."""
    config = ctx["guide"]
    w = config["words"][lg]
    links = {"wiki": {"/%s/learn/" % lg: w["steps"]}}
    entries = {}
    if "browse" in W:
        for path in ctx["paths"]:
            for number, step in enumerate(path["steps"], 1):
                sub = step["url"].split("/", 2)[2].rstrip("/")
                entries.setdefault(sub, []).append(lesson_link(lg, W, path, number))
    for course in ctx["paths"]:
        key = course["id"]
        topic = config["topics"][key]
        pages = {topic[k] for k in ("plain", "wiki", "lesson") if k in topic}
        pages.update(s["url"].split("/", 2)[2].rstrip("/") for s in course["steps"] if s["kind"] == "read")
        if topic.get("video"):
            pages.add("video/" + topic["video"])
        for sub in pages:
            group = links.setdefault(sub, {})
            group["/%s/learn/%s/" % (lg, key)] = course["title"]
            if topic.get("paper"):
                paper = w["paper"] + " · " + topic["paper_title"][lg]
                group["/%s/%s/" % (lg, topic["paper"])] = paper + (" (" + w["text"] + ")" if lg == "fa" else "")
    for sub in ctx["wiki"]:
        links.setdefault(sub, {})
    if "browse" in W:
        links["video"] = {}
        for sub in entries:
            links.setdefault(sub, {})
    for sub, group in links.items():
        path = os.path.join(ctx["dist"], lg, sub, "index.html")
        if not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8") as f:
            before = f.read()
        anchors = " · ".join('<a href="%s">%s</a>' % (e(url), e(title)) for url, title in group.items())
        block = '<!--learn-links--><nav class="ol-today" aria-label="%s">%s</nav><!--/learn-links-->' % (e(w["steps"]), anchors)
        if sub in ctx["wiki"]:
            content = guide(lg, ctx, ctx["wiki"][sub])
            if ctx["wiki"][sub] != sub:
                key = ctx["wiki"][sub]
                anchors = '<a href="/%s/learn/%s/">%s</a>' % (lg, key, e(ctx["names"][key]))
            block = ('<!--learn-links--><link rel="stylesheet" href="/assets/osos-learn.css">'
                     '<details class="lg-more"><summary>%s</summary>%s%s</details><!--/learn-links-->'
                     % (e(w["steps"]), anchors, content))
        clean = re.sub(r"<!--learn-links-->.*?<!--/learn-links-->", "", before, flags=re.S)
        if "browse" in W:
            b = W["browse"]
            style = '<link rel="stylesheet" href="/assets/osos-learn.css">'
            if sub == "video":
                inner = section_links(lg, W, "video/")
            elif sub == "wiki":
                payload = json.dumps(dict(mode="wiki", lang=lg, words=W, library=[
                    row for row in ctx["library"] if row["kind"] == b["wiki"]]), ensure_ascii=False).replace("</", "<\\/")
                inner = (section_links(lg, W, "wiki/") + finder(lg, W, b["find_wiki"])
                         + f'<script>window.OSOS_LEARN={payload}</script><script src="/assets/osos-learn.js" defer></script>')
            else:
                joins = "".join(entries.get(sub, ()))
                inner = f'<nav class="ljoins" aria-label="{e(b["related"])}">{joins}</nav>' if joins else ""
                if sub in ctx["wiki"]:
                    if 'id="connections"' in clean:
                        inner += f'<a class="lconnect" href="#connections">{e(b["connections"])}</a>'
                    if 'id="open-problems"' in clean:
                        inner += f'<a class="lconnect" href="#open-problems">{e(b["open"])}</a>'
                    inner += (f'<details class="lg-more"><summary>{e(b["see_also"])}</summary>'
                              f'{anchors}{content}</details>')
                elif anchors:
                    inner += f'<details class="lg-more"><summary>{e(b["related"])}</summary>{anchors}</details>'
            block = f'<!--learn-links-->{style}{inner}<!--/learn-links-->'
        # Keep the suggested order heading below the topic title.
        anchor = r"</h1>" if (sub in ctx["wiki"] or (sub == "wiki" and "browse" in W)) and "</h1>" in clean else r"<main\b[^>]*>"
        if sub.startswith("case/") and "browse" in W:
            after = re.sub(r'<div role="main" class="case"[^>]*>', lambda m: block + m.group(), clean, count=1)
        else:
            after = re.sub(anchor, lambda m: m.group() + block, clean, count=1)
        if before != after:
            with open(path, "w", encoding="utf-8") as f:
                f.write(after)


def guide(lg, ctx, current=None):
    config = ctx["guide"]
    w = config["words"][lg]
    topics = config["topics"]
    ids = [current] if current else list(topics)
    options, panels = [], []
    for key in ids:
        name = ctx["names"][key]
        options.append('<option value="%s">%s</option>' % (key, e(name)))
        topic = topics[key]
        steps, missing = [], []
        for kind in config["orders"]["new"]:
            sub = topic.get(kind)
            label = w["intro" if kind == "video" and topic.get("intro") else kind]
            lang = lg
            title = None
            note = ""
            if kind == "video" and sub:
                row = ctx["films"].get((lg, sub)) or ctx["films"].get(("en", sub))
                if row:
                    title, lang, sub = row["title"], row["lang"], "video/" + sub
            elif kind == "paper" and sub:
                # The Papers hook runs after Learn.
                title = topic["paper_title"][lg]
                if lg == "fa":
                    note = w["text"]
            elif kind == "lesson" and topic.get("lesson_title"):
                title = topic["lesson_title"]
            elif sub:
                title = page_title(ctx["dist"], lg, sub)
                if not title:
                    lang = "en"
                    title = page_title(ctx["dist"], lang, sub)
            if not title:
                missing.append("<li>%s</li>" % e(label) if "browse" in w else "<li>%s · %s</li>" % (e(label), e(w["later"])))
                continue
            url = "/%s/%s/" % (lang, sub) + topic.get(kind + "_suffix", "")
            if "browse" in w:
                course = next((p for p in ctx["paths"] if p["id"] == key), None)
                if course and any(s["url"] == url.split("?")[0] for s in course["steps"]):
                    route, _, fragment = url.partition("#")
                    url = route + ("&" if "?" in route else "?") + "path=" + key + ("#" + fragment if fragment else "")
            if lang != lg:
                note = "به انگلیسی" if lg == "fa" else "English"
            steps.append('<li data-kind="%s"><a href="%s">%s · <bdi lang="%s">%s</bdi></a>%s</li>' %
                         (kind, e(url), e(label), lang, e(title), " (" + e(note) + ")" if note else ""))
        extra = key.startswith("wiki-")
        target = key if extra else "learn/" + key
        heading = '' if current else '<h3><a href="/%s/%s/">%s</a></h3>' % (lg, target, e(name))
        gaps = '<ul class="lg-missing">%s</ul>' % "".join(missing) if missing else ""
        if gaps and "browse" in w:
            gaps = '<div class="lg-gaps">%s%s</div>' % (e(w["browse"]["gaps"]), gaps)
        panels.append('<div data-topic="%s"%s>%s<ol aria-label="%s">%s</ol>%s</div>' %
                      (key, " hidden" if extra and not current else "", heading, e(w["steps"]), "".join(steps),
                       gaps))
    def select(name, label, items):
        return '<label>%s<select id="lg-%s">%s</select></label>' % (e(label), name, "".join(items))
    choose = "" if current else select("topic", w["topic"], options)
    levels = select("level", w["level"], ['<option value="%s">%s</option>' % (k, e(w[k])) for k in config["orders"]])
    prompts = "".join('<p data-prompt="%s"%s>%s</p>' % (k, "" if k == "new" else " hidden", e(w["prompts"][k]))
                      for k in config["orders"])
    return ('<section class="lg-guide ol-today" data-search-ignore data-orders="%s"><div class="lg-choices" hidden>%s%s</div>'
            '<h2>%s</h2><div aria-live="polite">%s</div><p class="lmeta">%s %s</p></section>' %
            (e(json.dumps(config["orders"])), choose, levels, e(w["steps"]), prompts + "".join(panels), e(w["local"]), e(w["draft"]))) + '<script src="/assets/osos-learn-guide.js" defer></script>'


def progress(lg, W, ctx):
    st_all, calc = ctx["stats_all"], ctx["calc"]
    about = block(lg, W, ctx["edu"]["idea"][lg], objs_of(lg, W, ctx["edu"]["objectives"], ctx["checks"], calc), st_all, ctx["edu"].get("next", {}).get(lg), extra=ctx["platform_extra"],
                  more_links=False, lead=W["obj_lead_platform"])
    back = crumb(lg, W) if "browse" in W else ""
    return back + '<h1>%s</h1><div class="labout lblock lcols">%s</div><p class="lhonest">%s</p>' % (e(W["progress"]), about, e(W["honest"]))


def home(lg, W, ctx):
    paths, fields, levels = ctx["paths"], ctx["fields"], ctx["levels"]
    fa_keys = ctx["fa_keys"]
    start = [p for p in paths if p["start"]]
    fst = {f["id"]: stats([p for p in paths if p["field"] == f["id"]], fa_keys) for f in fields}
    on = [f for f in fields if fst[f["id"]]["courses"]]
    off = [f for f in fields if not fst[f["id"]]["courses"]]
    if lg == "fa":
        on.sort(key=lambda f: -fst[f["id"]]["fa"])
    sub = "".join('<li><a class="lcard" href="/%s/learn/subject/%s/"><strong><span class="lmark" aria-hidden="true">◐</span> %s</strong><span class="lab">%s</span><span class="lmeta">%s</span></a></li>'
                  % (lg, f["id"], e(f["title"][lg]), e(f["idea"][lg]), e(N(lg, W, "cnt_courses", fst[f["id"]]["courses"]))) for f in on)
    chips = "".join('<li><a href="/%s/learn/subject/%s/"><span class="lmark" aria-hidden="true">○</span> %s</a></li>' % (lg, f["id"], e(f["title"][lg])) for f in off)
    lv = []
    for x in levels:
        n = len([p for p in paths if x["id"] in p["levels"]])
        lv.append('<li><a class="llevel" href="/%s/learn/level/%s/"><span class="lmark" aria-hidden="true">%s</span> <strong>%s</strong> <span class="lmeta">%s</span></a></li>'
                  % (lg, x["id"], "◐" if n else "○", e(x["title"][lg]), e(N(lg, W, "cnt_courses", n) if n else W["st_not"])))
    _, videos_h = video_row(lg, W, ctx)
    if "browse" in W:
        b = W["browse"]
        cards = "".join(course_card(lg, W, p, fa_keys) for p in paths if not p["start"])
        first = "".join(course_card(lg, W, p, fa_keys) for p in start)
        topics = topics_of([s for p in paths for s in p["steps"]])
        problems = problems_row(lg, W, ctx, topics)
        more = f'<a href="#reading-guide">{e(b["guide_title"])}</a>'
        if 'id="open-problems"' in problems:
            more += f'<a href="#open-problems">{e(b["open"])}</a>'
        starter = (f'<section class="lstart"><h2>{e(W["start_here"])}</h2>'
                   f'<ul class="lcards">{first}</ul>{begin(lg, W, start[0])}</section>') if start else ""
        notice = review_count(lg, W, [s for p in paths for s in p["steps"]]) if any(
            s.get("reviewed") for p in paths for s in p["steps"]) else b["review_none"]
        return (f'<h1>{e(W["title"])}</h1><p class="lead lidea">{e(W["lead"])}</p>'
                + section_links(lg, W, "learn/") + finder(lg, W, ctx["guide"]["words"][lg]["search"])
                + f'<p class="ol-ai lnotice">{e(notice)}</p>'
                + f'<div id="lbody"><div class="lchoices"><div id="courses">{starter}'
                + f'<nav class="lshortcuts" aria-label="{e(b["see_also"])}">{more}</nav>'
                + f'<section class="lothers"><h2>{e(b["course_list"])}</h2><ul class="lcards">{cards}</ul></section></div>'
                + f'<div id="reading-guide"><h2>{e(b["guide_title"])}</h2>{guide(lg, ctx)}</div></div>'
                f'<div class="lhomegrid"><section class="lsubj"><h2>{e(W["by_subject"])}</h2><ul class="lcards lsubjects">{sub}</ul>'
                f'<h3 class="lnoth">{e(F(lg, W["not_yet"], n=len(off)))}</h3><ul class="lchips">{chips}</ul></section>'
                f'<section class="llevels"><h2>{e(W["by_level"])}</h2><ul class="llist">{"".join(lv)}</ul></section></div>'
                + videos_h + problems
                + f'<p><a href="/{lg}/learn/progress/">{e(W["progress"])}</a></p></div>'
                f'<p class="lhonest">{e(b["saved"])}</p>')
    return """<h1>%s</h1>
<p class="lead lidea">%s</p>
<form class="lfind" role="search" onsubmit="return false"><label for="lq">%s</label><input id="lq" type="search" placeholder="%s" autocomplete="off"></form>
<ul class="lhits" id="lhits" hidden aria-live="polite"></ul>
<div id="lbody">
%s
<div class="lhomegrid">
<section class="lstart"><h2>%s</h2><ul class="lcards">%s</ul></section>
<section class="lsubj"><h2>%s</h2><ul class="lcards lsubjects">%s</ul>
<h3 class="lnoth">%s</h3><ul class="lchips">%s</ul></section>
<section class="llevels"><h2>%s</h2><ul class="llist">%s</ul></section>
</div>
%s
%s
<p class="lmeta"><a href="/%s/learn/progress/">%s</a></p>
<p class="lmore"><a href="/%s/wiki/">%s &rarr;</a></p>
</div>
<p class="lhonest">%s</p>""" % (
        e(W["title"]), e(first_sentence(ctx["edu"]["idea"][lg])), e(ctx["guide"]["words"][lg]["search"]), e(W["find_ph"]), guide(lg, ctx), e(W["paths"]), "".join(course_card(lg, W, p, fa_keys) for p in start),
        e(W["by_subject"]), sub, e(F(lg, W["not_yet"], n=len(off))), chips, e(W["by_level"]), "".join(lv), videos_h + '<p><a href="/%s/video/">%s</a></p>' % (lg, e(ctx["guide"]["words"][lg]["videos"])), problems_row(lg, W, ctx, topics_of([s for p in paths for s in p["steps"]])), lg, e(W["progress"]), lg, e(W["all_topics"]), e(W["honest"]))


def level_page(lg, W, ctx, x):
    paths, fields, checks, fa_keys = ctx["paths"], ctx["fields"], ctx["checks"], ctx["fa_keys"]
    mine = [p for p in paths if x["id"] in p["levels"]]
    st = stats(mine, fa_keys)
    objs = objs_of(lg, W, x["objectives"], checks)
    meta = []
    if x.get("isced"):
        meta.append(F(lg, W["isced_line"], l=num(lg, x["isced"]["level"]), name=x["isced"]["name"][lg]))
    if x.get("note"):
        meta.append(x["note"][lg])
    metah = "".join('<p class="lmeta">%s</p>' % e(m) for m in meta)
    head = crumb(lg, W, e(x["title"][lg])) + "<h1>%s</h1>" % e(x["title"][lg])
    # the cross: every subject at this level, started ones first (R1, R2)
    rows = sorted(fields, key=lambda f: 0 if any(p["field"] == f["id"] for p in mine) else 1)
    secs = []
    for f in rows:
        fp = [p for p in mine if p["field"] == f["id"]]
        mk, stt = mark_state(lg, W, len(fp))
        ob = "".join("<li>%s</li>" % e(t) for t in level_objs(lg, f, x))
        secs.append('<li class="lsubrow"><h3><a href="/%s/learn/subject/%s/#%s"><span class="lmark" aria-hidden="true">%s</span> %s</a> <span class="lmeta">%s</span></h3>%s%s</li>'
                    % (lg, f["id"], x["id"], mk, e(f["title"][lg]), e(stt), ('<ul class="lobj">%s</ul>' % ob) if ob else "",
                       ('<ul class="lcards">%s</ul>' % "".join(course_card(lg, W, p, fa_keys, False) for p in fp)) if fp else ""))
    main = '<section><h2>%s</h2><ul class="lsubrows">%s</ul></section>' % (e(W["in_each_subject"]), "".join(secs))
    if not mine:
        return head + metah + '<div class="lblock lcols">%s</div>' % block(lg, W, x["idea"][lg], objs, st, x.get("next", {}).get(lg)) + main
    return head + '<p class="lead">%s</p>' % e(x["idea"][lg]) + metah + '<div class="lsplit"><div class="lmain">%s</div><aside class="laside">%s</aside></div>' % (main, block(lg, W, "", objs, st, x.get("next", {}).get(lg), with_idea=False))


def subject_page(lg, W, ctx, f):
    paths, levels, checks, fa_keys = ctx["paths"], ctx["levels"], ctx["checks"], ctx["fa_keys"]
    mine = [p for p in paths if p["field"] == f["id"]]
    st = stats(mine, fa_keys)
    lvl = {x["id"]: x["title"][lg] for x in levels}
    objs = objs_of(lg, W, f["objectives"], checks, lvl=lvl)
    fld = F(lg, W["field_line"], name=ctx["broad"][f["isced_f"]][lg], code=num(lg, f["isced_f"]))
    head = crumb(lg, W, e(f["title"][lg])) + "<h1>%s</h1>" % e(f["title"][lg])
    foot = '<p class="lmeta lfield">%s</p>' % e(fld)
    # the four levels, always, in order (R2)
    secs = []
    for x in levels:
        lp = [p for p in mine if x["id"] in p["levels"]]
        mk, stt = mark_state(lg, W, len(lp))
        ob = ""   # L1: the objectives are listed once, in the Objectives block, each with its level label
        secs.append('<li class="lsubrow" id="%s"><h3><a href="/%s/learn/level/%s/"><span class="lmark" aria-hidden="true">%s</span> %s</a> <span class="lmeta">%s</span></h3>%s%s</li>'
                    % (x["id"], lg, x["id"], mk, e(x["title"][lg]), e(stt), ('<ul class="lobj">%s</ul>' % ob) if ob else "",
                       ('<ul class="lcards">%s</ul>' % "".join(course_card(lg, W, p, fa_keys, False) for p in lp)) if lp else ""))
    levels_sec = '<section><h2>%s</h2><ul class="lsubrows">%s</ul></section>' % (e(W["in_each_level"]), "".join(secs))
    topics = topics_of([s for p in mine for s in p["steps"]]) | {w[5:] for w in f.get("wiki", []) if w.startswith("wiki-")}
    levels_sec += problems_row(lg, W, ctx, topics)
    if not mine:
        reading = ""
        li = []
        for slug in f.get("wiki", []):
            t = page_title(ctx["dist"], lg, slug)
            eng = lg == "fa" and not t
            t = t or page_title(ctx["dist"], "en", slug)
            if t:
                li.append('<li><a href="/%s/%s/" %s>%s</a>%s</li>' % ("en" if eng else lg, slug, 'lang="en" dir="ltr"' if eng else "", e(t), (' <span class="lmeta">%s</span>' % e(W["english"])) if eng else ""))
        if li:
            reading = '<section class="lreading"><h2>%s</h2><p class="lmeta">%s</p><ul>%s</ul></section>' % (e(W["reading_h"]), e(W["reading_note"]), "".join(li))
        return head + '<div class="lblock lcols">%s</div>' % block(lg, W, f["idea"][lg], objs, st, f.get("next", {}).get(lg), empty_text=W["none_subject"]) + levels_sec + reading + foot
    return head + '<p class="lead">%s</p>' % e(f["idea"][lg]) + '<div class="lsplit"><div class="lmain">%s</div><aside class="laside">%s</aside></div>' % (levels_sec, block(lg, W, "", objs, st, f.get("next", {}).get(lg), with_idea=False)) + foot


def ladder(lg, p, W, ctx):
    li = []
    reviewed = sum(bool(s.get("reviewed")) for s in p["steps"])
    for i, s in enumerate(p["steps"], 1):
        meta = [("▶ " if s["kind"] == "watch" else "") + W["kind_" + s["kind"]] + (" " + F(lg, W["minutes"], n=s["min"]) if s.get("min") else "") + (" " + s["length"] if s.get("length") else "")]
        if "browse" in W:
            b = W["browse"]
            if s.get("video") and (lg, s["video"]) not in ctx["films"]:
                meta = [b["script"]]
            if s.get("checks"):
                meta.append(b["checks"])
            if 0 < reviewed < len(p["steps"]):
                meta.append(b["reviewed"] if s.get("reviewed") else b["unchecked"])
        if s["english"]:
            meta.append(W["english"])
        li.append('<li data-key="%s"><span class="ln" aria-hidden="true">%s</span><a href="%s?path=%s" %s>%s</a><span class="lmeta">%s</span><span class="ltick" hidden>&#10003; %s</span></li>'
                  % (e(s["key"]), num(lg, i), e(s["url"]), e(p["id"]), 'lang="en" dir="ltr"' if s["english"] else "", e(s["title"]), e(" · ".join(meta)), e(W["ticked"])))
    f = next(x for x in ctx["fields"] if x["id"] == p["field"])
    st = stats([p], ctx["fa_keys"])
    objs = objs_of(lg, W, p["objectives_raw"], ctx["checks"])
    meta = '<p class="lmeta">%s: <a href="/%s/learn/subject/%s/">%s</a> · %s: %s</p>' % (e(W["subject_l"]), lg, f["id"], e(f["title"][lg]), e(W["level_l"]), " / ".join(
        '<a href="/%s/learn/level/%s/">%s</a>' % (lg, x["id"], e(x["title"][lg])) for x in ctx["levels"] if x["id"] in p["levels"]))
    if "browse" in W:
        b = W["browse"]
        problems = problems_row(lg, W, ctx, topics_of(p["steps"]))
        crumb_links = f'<a href="/{lg}/learn/#courses">{e(W["paths"])}</a>'
        if 'id="open-problems"' in problems:
            crumb_links += f'<a href="#open-problems">{e(b["open"])}</a>'
        intro = (f'<nav class="lshortcuts" aria-label="{e(b["nav"])}">{crumb_links}</nav>'
                 f'<h1>{e(p["title"])}</h1><p class="lead">{e(p["about"])}</p>{meta}'
                 f'<p class="ol-ai">{e(review_count(lg, W, p["steps"]) if reviewed else b["review_none"])}</p>')
        steps = (f'<div class="lcourse-actions">{begin(lg, W, p)}<span class="lmeta" id="lprogress"></span></div>'
                 f'<h2>{e(ctx["guide"]["words"][lg]["all"])}</h2><ol class="ladder">{"".join(li)}</ol>')
        more = (f'<details class="lg-more"><summary>{e(b["course_guide"])}</summary>{guide(lg, ctx, p["id"])}</details>'
                + problems)
        about = block(lg, W, "", objs, st, None, with_idea=False, more_links=False)
        return intro + steps + more + f'<div class="lblock lcols">{about}</div>'
    return """%s
<h1>%s</h1>
<p class="lead">%s</p>%s
%s<h2>%s</h2>
<ol class="ladder">%s</ol>%s
<div class="lblock lcols">%s</div>
<p class="lhonest">%s</p>""" % (crumb(lg, W, '<a href="/%s/learn/subject/%s/">%s</a>' % (lg, f["id"], e(f["title"][lg])), e(p["title"])), e(p["title"]), e(p["about"]), meta, guide(lg, ctx, p["id"]), e(ctx["guide"]["words"][lg]["all"]), "".join(li), problems_row(lg, W, ctx, topics_of(p["steps"])),
                                block(lg, W, "", objs, st, None, with_idea=False, more_links=False), e(W["honest"]))


def inject(dist, lg, steps_by_key, paths, W, words):
    """The strip, the questions and the outside video on a step page. Idempotent: the earlier block is replaced."""
    n = 0
    seen = set()
    for p in paths:
        for s in p["steps"]:
            if (s["kind"] != "read" and "browse" not in W) or s["key"] in seen:
                continue
            seen.add(s["key"])
            sub = "video/" + s["video"] if s.get("video") else s["key"]
            f = os.path.join(dist, lg, sub, "index.html")
            if not os.path.exists(f):
                continue
            mine = [{"id": q["id"], "title": q["title"], "steps": [{k: v for k, v in x.items() if k in ("key", "url", "title", "kind", "english", "academic")} for x in q["steps"]]}
                    for q in paths if any(x["key"] == s["key"] for x in q["steps"])]
            step = next(x for q in paths for x in q["steps"] if x["key"] == s["key"])
            payload = {"lang": lg, "mode": "step", "key": s["key"], "words": W, "paths": mine, "checks": step.get("checks", []), "outside": step.get("outside"), "home": "/%s/learn/" % lg}
            t = open(f, encoding="utf-8", errors="surrogateescape").read()
            t = re.sub(re.escape(MARK[0]) + ".*?" + re.escape(MARK[1]), "", t, flags=re.S)
            css = '<link rel="stylesheet" href="/assets/osos-learn.css">'
            block = MARK[0] + ("" if css in t else css) + '<script>window.OSOS_LEARN=%s</script><script src="/assets/osos-learn.js"></script>' % json.dumps(payload, ensure_ascii=False).replace("</", "<\\/") + MARK[1]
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
    edu, levels, fdata = parts()
    fields, broad = fdata["fields"], fdata["broad"]
    for f in ("learn.js", "learn.css", "learn-guide.js"):
        shutil.copy(os.path.join(ROOT, "shell", f), os.path.join(dist, "assets", "osos-" + f))
    fa_keys = {s["key"] for p in res["fa"] for s in p["steps"] if not s["english"]}
    config = load(os.path.join(LDIR, "topics.yml"))
    film_file = os.path.join(dist, "api", "videos.json")
    rows = load(film_file).get("videos", []) if os.path.isfile(film_file) else []
    films = {(r["lang"], r["id"]): r for r in rows if r["shown"] and r["state"] == "current"}
    total, pages = 0, 0
    for lg in ("en", "fa"):
        W = d["words"][lg]
        if "browse" in config["words"][lg]:
            W = dict(W, browse=config["words"][lg]["browse"])
        paths = res[lg]
        lt = {x["id"]: x["title"][lg] for x in levels}
        for p, raw in zip(paths, d["paths"]):
            p["field"], p["levels"], p["objectives_raw"] = raw["field"], raw["levels"], raw["objectives"]
            p["level_titles"] = [lt[i] for i in raw["levels"]]
        st_all = stats(paths, fa_keys)
        cells = len(fields) * len(levels)
        rev_cells = sum(1 for f in fields for x in levels if any(p["field"] == f["id"] and x["id"] in p["levels"] and any(s.get("reviewed") for s in p["steps"]) for p in paths))
        outside_n = sum(1 for p in paths for s in p["steps"] if s["kind"] in ("link", "embed"))
        calc = {"cells_reviewed": F(lg, W["calc_cells"], a=rev_cells, b=cells),
                "own_checks": F(lg, W["calc_checks"], a=st_all["checks"], b=st_all["ours"]),
                "fa_read": F(lg, W["calc_fa_read"], a=st_all["fa_read"], b=st_all["ours"]),
                "outside_named": W["calc_none"] if not outside_n else F(lg, W["calc_named"], a=st_all["named"], b=outside_n)}
        started_f = len({p["field"] for p in paths})
        started_l = len([x for x in levels if any(x["id"] in p["levels"] for p in paths)])
        extra = [F(lg, W["fields_with"], a=started_f, b=len(fields)), F(lg, W["levels_with"], a=started_l, b=len(levels))]
        ctx = {"paths": paths, "fields": fields, "levels": levels, "edu": edu, "checks": checks, "fa_keys": fa_keys, "stats_all": st_all, "calc": calc,
               "platform_extra": extra, "broad": broad, "dist": dist, "problems": load_problems()}
        ctx.update(guide=dict(config, topics={k: dict(v) for k, v in config["topics"].items()}), films=films)
        wiki_topics(lg, ctx)
        if "browse" in W:
            ctx["library"] = library(lg, ctx)
        flat = [{"title": s["title"], "url": s["url"], "path": p["id"], "pathTitle": p["title"], "n": i, "total": len(p["steps"]), "english": s["english"]} for p in paths for i, s in enumerate(p["steps"], 1)]
        parts_idx = ([{"title": f["title"][lg], "info": f["idea"][lg], "url": "/%s/learn/subject/%s/" % (lg, f["id"]), "kind": "subject"} for f in fields]
                     + [{"title": p["title"], "info": p["about"], "url": "/%s/learn/%s/" % (lg, p["id"]), "kind": "course"} for p in paths]
                     + [{"title": x["title"][lg], "info": x["idea"][lg], "url": "/%s/learn/level/%s/" % (lg, x["id"]), "kind": "level"} for x in levels])
        base = os.path.join(dist, lg, "learn")
        os.makedirs(base, exist_ok=True)
        pj = lambda extra: json.dumps(dict(extra, lang=lg, words=W), ensure_ascii=False).replace("</", "<\\/")

        def put(rel, tail, title, desc, body, mode, extra_json=None):
            global_pages = os.path.join(base, rel)
            os.makedirs(global_pages, exist_ok=True)
            open(os.path.join(global_pages, "index.html"), "w", encoding="utf-8").write(shell(lg, title, desc, tail, body, mode, pj(extra_json or {"mode": mode}), W))
        put("progress", "learn/progress/", W["progress"], W["about_edu"], progress(lg, W, ctx), "part")
        put("", "learn/", W["title"], W["lead"], home(lg, W, ctx), "home", {"mode": "home", "steps": flat, "parts": parts_idx, "library": ctx.get("library", [])})
        for p in paths:
            put(p["id"], "learn/%s/" % p["id"], p["title"] + " · " + W["title"], p["about"], ladder(lg, p, W, ctx), "path")
        for x in levels:
            put("level/" + x["id"], "learn/level/%s/" % x["id"], x["title"][lg] + " · " + W["title"], x["idea"][lg], level_page(lg, W, ctx, x), "part")
            pages += 1
        for f in fields:
            put("subject/" + f["id"], "learn/subject/%s/" % f["id"], f["title"][lg] + " · " + W["title"], f["idea"][lg], subject_page(lg, W, ctx, f), "part")
            pages += 1
        related(lg, ctx, W)
        total += inject(dist, lg, None, paths, W, None)
    print("learn_pages: %d courses, %d level and subject pages, step pages prepared %d" % (len(d["paths"]), pages, total))
    print("learn_pages: history timeline on %d page(s)" % history_timeline.inject(dist))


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
