#!/usr/bin/env python3
"""Put the one shared OSOS top bar (assets/osos-topbar.css and .js, source shell/topbar.*) on every English and Farsi page of a
built site: the shell, the reader pages, the history pages, the print page, the Explorer, the 404 page and the Farsi mirror
under /fa/ (H5). On the Farsi pages the project strip (assets/osos-doors.js/.css) is added too, to the same pages that get it in
English (the addresses in api/doors.json "index", with the same exceptions as tools/inject_doors.py), when the Farsi page exists.
Idempotent. Usage: inject_topbar.py DIST"""
import json, os, re, sys
from functools import lru_cache
from urllib.parse import urlsplit
from topbar_nav import DOORS_TAG, SCRIPT, STYLE, TAG, fallback, nav_data, nav_tag, with_theme
from contribution_door import finding_footer
from founder import introduce_founder

DIST = sys.argv[1]
def pages(sub):
    out = []
    for d, dirs, fs in os.walk(os.path.join(DIST, sub)):
        dirs[:] = [x for x in dirs if x not in ("_app", "_reader")]
        out += [os.path.join(d, f) for f in fs if f.endswith(".html")]
    return out


def author_id():
    """The public id of the author's profile in the Explorer, and the people file each profile came from."""
    f = os.path.join(DIST, "api", "graph-views.json")
    out = {}
    if os.path.exists(f):
        for n in json.load(open(f, encoding="utf-8")).get("nodes", []):
            if n.get("kind") == "person" and n.get("file"):
                out[os.path.splitext(os.path.basename(n["file"]))[0]] = (n["id"].split("/", 1)[1], bool(n.get("author")))
    return out


@lru_cache(None)
def published(url):
    # A translated stub can send the reader straight back to the original.
    if not url.startswith(("/en/", "/fa/", "/versions/")) or ".." in url.split("/"):
        return False
    path = os.path.join(DIST, url[1:], "index.html")
    if not os.path.isfile(path):
        return False
    with open(path, encoding="utf-8") as page:
        return 'http-equiv="refresh"' not in page.read(8192)


def language_link(path, source, other):
    # Generated filters often inherit the index's hreflang, even when both
    # filtered pages exist. Prefer the actual mirror over that general link.
    relative = path.removesuffix("index.html")
    root = "/" + other + "/"
    if relative.startswith(("/en/", "/fa/")):
        mirror = root + relative[4:]
    else:
        mirror = root + relative.lstrip("/")
    if other == "en" and relative.startswith("/fa/versions/"):
        mirror = relative[3:]
    if published(mirror):
        return {"href": mirror}
    alternate = re.search(r'<link rel="alternate" hreflang="' + other + r'" href="([^"]+)"', source)
    if alternate:
        url = urlsplit(alternate[1]).path
        if published(url):
            return {"href": url}
    # Avoid a loop through translated project stubs. A real translation
    # automatically takes precedence on the next build.
    while mirror.startswith(root) and mirror != root:
        mirror = mirror.rstrip("/").rsplit("/", 1)[0] + "/"
        if published(mirror):
            return {"href": mirror, "fallback": True}
    return {"href": root, "fallback": True}


def put(p, lang=None):
    """Refresh the shared bar, or add the project strip on a Farsi mirror."""
    s = open(p, encoding="utf-8", errors="surrogateescape").read()
    if 'http-equiv="refresh"' in s or 'id="lookup" method="post" action="/say?status"' in s:
        return False
    original = s
    s = with_theme(s)
    # Some templates already load the bar. Keep learn after it for #ob-lang.
    for name in ("topbar", "doors", "learn"):
        src = f'<script src="/assets/osos-{name}.js"'
        s = s.replace(src + '>', src + ' defer>')
    if lang:
        path = "/" + os.path.relpath(p, DIST)
        language = language_link(path, s, "en" if lang == "fa" else "fa")
        tag = nav_tag(dict(NAV[lang], language=language)) + TAG
        # Some templates split the stylesheet and script between head and body.
        # Reuse the first script position, including on an already injected page.
        s = re.sub(r"<script>window\.OSOS_NAV=.*?</script>", "", s).replace(STYLE, "")
        if SCRIPT in s:
            before, after = s.split(SCRIPT, 1)
            s = before + tag + after.replace(SCRIPT, "")
        else:
            s = re.sub(r"(<body[^>]*>)", lambda m: m[1]+tag, s, count=1)
        if 'id="account-noscript"' not in s:
            s = re.sub(r"(<body[^>]*>)", lambda m: m[1]+fallback(lang), s, count=1)
        if lang == "en":
            s = introduce_founder(finding_footer(s, path), path)
    elif DOORS_TAG not in s:
        s = re.sub(r"(<body[^>]*>)", lambda m: m[1]+DOORS_TAG, s, count=1)
    if s == original:
        return False
    open(p, "w", encoding="utf-8", errors="surrogateescape").write(s)
    return True


NAV = {lang: nav_data(lang, DIST) for lang in ("en", "fa")}
PEOPLE = author_id()
AUTHOR = next((pid for pid, a in PEOPLE.values() if a), "")

# Member pages are rendered by people_pages.py. Preserve their no-script HTML.
# the home pages carry one link to the author's profile (the template link @author)
for lang in ("en", "fa"):
    hp = os.path.join(DIST, lang, "index.html")
    if AUTHOR and os.path.exists(hp):
        t = open(hp, encoding="utf-8", errors="surrogateescape").read()
        if "#/people/@author" in t:
            open(hp, "w", encoding="utf-8", errors="surrogateescape").write(t.replace("#/people/@author", "#/people/" + AUTHOR))

# English (and the shared pages)
files = [p for p in pages("") if os.path.relpath(p, DIST).split(os.sep)[0] not in ("fa", "assets", "api")]
n = 0
for p in files:
    if os.path.exists(p) and put(p, "en"):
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
    if put(p, "fa"):
        nf += 1
    rel = os.path.relpath(os.path.dirname(p), os.path.join(DIST, "fa")).replace(os.sep, "/")
    url = "/en/" + ("" if rel == "." else rel + "/")
    if url in fa_strip or url.startswith(fa_strip_prefix):
        if put(p):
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
