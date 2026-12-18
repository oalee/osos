#!/usr/bin/env python3
"""Put the one shared OSOS top bar (assets/osos-topbar.css and .js, source shell/topbar.*) on every English and Farsi page of a
built site: the shell, the reader pages, the history pages, the print page, the Explorer, the 404 page and the Farsi mirror
under /fa/ (H5). On the Farsi pages the project strip (assets/osos-doors.js/.css) is added too, to the same pages that get it in
English (the addresses in api/doors.json "index", with the same exceptions as tools/inject_doors.py), when the Farsi page exists.
Idempotent. Usage: inject_topbar.py DIST"""
import json, os, re, sys
import yaml
DIST = sys.argv[1]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAG = '<link rel="stylesheet" href="/assets/osos-topbar.css"><script src="/assets/osos-topbar.js" defer></script>'
DOORS_TAG = '<link rel="stylesheet" href="/assets/osos-doors.css"><script src="/assets/osos-doors.js" defer></script>'


def pages(sub):
    out = []
    for d, dirs, fs in os.walk(os.path.join(DIST, sub)):
        dirs[:] = [x for x in dirs if x not in ("_app", "_reader")]
        out += [os.path.join(d, f) for f in fs if f.endswith(".html")]
    return out


def nav(lang):
    """The doors, Add and the Status link from site/map/views.yml, as the page-level script tag shell/topbar.js reads (T4).
    On a Farsi page a door goes to /fa/... where that page exists."""
    v = yaml.safe_load(open(os.path.join(ROOT, "site", "map", "views.yml"), encoding="utf-8")) or {}
    def one(e):
        t = e["target"]
        if lang == "fa" and t.startswith("/en/") and os.path.exists(os.path.join(DIST, "fa", t[4:].split("#")[0], "index.html")):
            t = "/fa/" + t[4:]
        r = {"id": e.get("id"), "label": e.get("label_fa") if lang == "fa" and e.get("label_fa") else e["label"], "target": t, "match": e.get("match", [])}
        if e.get("label_fa"):
            r["label_fa"] = e["label_fa"]               # the Explorer shows it when its address says ?lang=fa
        note = (e.get("note_fa") if lang == "fa" else None) or e.get("note")   # the small honest label under the word (state: partial, invite)
        if note:
            r["note"] = note
        if e.get("state"):
            r["state"] = e["state"]
        return r
    data = {"doors": [one(d) for d in v.get("doors") or []], "add": one(v["add"]) if v.get("add") and v.get("show_add") else None,
            "contribute": one(v["contribute"]) if v.get("contribute") else None,
            "status": one(v["status_link"]) if v.get("status_link") else None}
    return '<script>window.OSOS_NAV=%s</script>' % json.dumps(data, ensure_ascii=False).replace("</", "<\\/")


def author_id():
    """The public id of the author's profile in the Explorer, and the people file each profile came from."""
    f = os.path.join(DIST, "api", "graph-views.json")
    out = {}
    if os.path.exists(f):
        for n in json.load(open(f, encoding="utf-8")).get("nodes", []):
            if n.get("kind") == "person" and n.get("file"):
                out[os.path.splitext(os.path.basename(n["file"]))[0]] = (n["id"].split("/", 1)[1], bool(n.get("author")))
    return out


def put(p, tag):
    """Insert tag (a nav script plus the bar's own tag) at the start of the body. Idempotent; a nav script from an earlier build is replaced."""
    s = open(p, encoding="utf-8", errors="surrogateescape").read()
    if 'http-equiv="refresh"' in s or 'id="lookup" method="post" action="/say?status"' in s:
        return False
    original = s
    # Some templates already load the bar. Keep learn after it for #ob-lang.
    for name in ("topbar", "doors", "learn"):
        src = f'<script src="/assets/osos-{name}.js"'
        s = s.replace(src + '>', src + ' defer>')
    nav_s = tag[:tag.index("</script>") + 9] if tag.startswith("<script>window.OSOS_NAV=") else ""
    old = re.search(r"<script>window\.OSOS_NAV=.*?</script>", s)
    bar = tag[len(nav_s):]
    if nav_s and old:
        s = s[:old.start()] + nav_s + s[old.end():]
    elif nav_s and bar in s:
        s = s.replace(bar, nav_s + bar, 1)
    elif tag not in s:
        m = re.search(r"<body[^>]*>", s)
        if not m:
            return False
        s = s[:m.end()] + tag + s[m.end():]
    if s == original:
        return False
    open(p, "w", encoding="utf-8", errors="surrogateescape").write(s)
    return True


EN_NAV, FA_NAV = nav("en"), nav("fa")
TAG_EN, TAG_FA = EN_NAV + TAG, FA_NAV + TAG
PEOPLE = author_id()
AUTHOR = next((pid for pid, a in PEOPLE.values() if a), "")

# /en/people/<id>/ and /fa/people/<id>/ are a redirect page to the one profile in the Explorer (T4): only one page shows a person
REDIRECT = """<!DOCTYPE html>
<html lang="%(lang)s" dir="%(dir)s"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex"><title>%(title)s</title>
<link rel="canonical" href="%(to)s"><meta http-equiv="refresh" content="0; url=%(to)s">
<script>location.replace(%(js)s + location.search)</script></head>
<body><main><p><a href="%(to)s">%(title)s</a></p></main></body></html>
"""
for lang, words in (("en", "Go to the profile"), ("fa", "\u0631\u0641\u062a\u0646 \u0628\u0647 \u0635\u0641\u062d\u0647\u0654 \u0646\u0645\u0627\u06cc\u0647")):
    for fid, (pid, _a) in PEOPLE.items():
        d = os.path.join(DIST, lang, "people", fid)
        if os.path.isdir(d):
            to = "/explore/#/people/" + pid
            open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(REDIRECT % {"lang": lang, "dir": "rtl" if lang == "fa" else "ltr", "title": words, "to": to, "js": json.dumps(to)})
# the home pages carry one link to the author's profile (the template link @author)
for lang in ("en", "fa"):
    hp = os.path.join(DIST, lang, "index.html")
    if AUTHOR and os.path.exists(hp):
        t = open(hp, encoding="utf-8", errors="surrogateescape").read()
        if "#/people/@author" in t:
            open(hp, "w", encoding="utf-8", errors="surrogateescape").write(t.replace("#/people/@author", "#/people/" + AUTHOR))

# English (and the shared pages)
files = pages("en") + [os.path.join(DIST, "explore", "index.html"), os.path.join(DIST, "404.html")]
n = 0
for p in files:
    if os.path.exists(p) and put(p, TAG_EN):
        n += 1
print(f"inject_topbar: {n} pages")

# Farsi: the same bar; the strip only where the English page has one
fa_strip = set()
DOORS_JSON = os.path.join(DIST, "api", "doors.json")
if os.path.exists(DOORS_JSON):
    d = json.load(open(DOORS_JSON, encoding="utf-8"))
    for q in d["index"]:
        if not q.startswith("/en/projects/"):
            fa_strip.add(q)
    fa_strip |= {"/en/finances/", "/en/print/"}
    fa_strip = {q for q in fa_strip if not q.startswith("/en/problems/")}   # no project strip on problem pages (Fable V3)
    fa_strip_prefix = ("/en/history/",)
else:
    fa_strip_prefix = ()
nf = ns = 0
for p in pages("fa"):
    if put(p, TAG_FA):
        nf += 1
    rel = os.path.relpath(os.path.dirname(p), os.path.join(DIST, "fa")).replace(os.sep, "/")
    url = "/en/" + ("" if rel == "." else rel + "/")
    if url in fa_strip or url.startswith(fa_strip_prefix):
        if put(p, DOORS_TAG):
            ns += 1
print(f"inject_topbar: {nf} Farsi pages, strip on {ns}")

# the printable paper: "Read online" goes to the Read door of the project (the paper's chapters in the case panel), not to the case top
PRINT = os.path.join(DIST, "en", "print", "index.html")
OLD_READ = 'href="/en/#/osos/wlf-propaganda">Read online'
NEW_READ = 'href="/en/case/wlf-propaganda/#doc:chapters">Read online'
if os.path.exists(PRINT):
    s = open(PRINT, encoding="utf-8", errors="surrogateescape").read()
    if OLD_READ in s:
        open(PRINT, "w", encoding="utf-8", errors="surrogateescape").write(s.replace(OLD_READ, NEW_READ))
        print("inject_topbar: print page Read online -> Read door")
