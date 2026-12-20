#!/usr/bin/env python3
"""Versions of one page at a time (docs/DESIGN-2026-12-12-VERSIONS.md sections 2 and 9, tickets V1 and V2). Python standard library and PyYAML.

  page_versions.py check [--no-build]
        site/pages.yml and site/versions.yml: required fields, known pages, states, every address exists in the staging build, every
        stored version exists on disk, every commit resolves. Exit 1 on any error.
  page_versions.py freeze [--from DIR] [--page KEY]
        store each page's own files from a built site folder (default: the staging build) as a new release, but only when their content
        differs from the newest stored release of that page. Called by tools/promote_staging.sh with the release that goes live.
  page_versions.py freeze --backfill [--keep N]
        the same for the stored whole-site snapshots (site/_build/snapshots), oldest first; the newest N different pages are stored.
  page_versions.py freeze --page KEY --id ID --from DIR [--rename a=b ...] [--assets DIR] --kind experiment
        store a folder as an experiment version (for example dev/landing-rejected-2026-12-12/ with --rename index.html=en/index.html).

A stored version is site/_build/pages/<page>/<version>/<lang>/... served at /v/<page>/<version>/ (deploy/versions.caddy). The page's
own files are copied and their addresses rewritten to the copy; the shell (top bar, version bar, shared styles and scripts) stays live.
Stored pages get a title prefix, noindex, a canonical link to the live page and the version bar. Nothing is ever deleted here."""
import argparse, json, os, re, shutil, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import versions_lib as L

BAR_TAG = '<script src="/osos-version-bar.js" defer></script>'
STATES = {"release": {"live", "previous"}, "experiment": {"open", "awaiting", "approved", "rejected"}}
ERR = []


def err(m):
    ERR.append(m)
    print("ERROR:", m, file=sys.stderr)


# ---------------------------------------------------------------- check
def check(no_build):
    pg = {p["key"]: p for p in L.pages()}
    for p in pg.values():
        for k in ("key", "title", "addresses", "kind"):
            if k not in p:
                err("pages.yml: page %s lacks %s" % (p.get("key"), k))
        for lang in L.LANGS:
            if not (p.get("title") or {}).get(lang):
                err("pages.yml: page %s has no %s title" % (p["key"], lang))
    if not os.path.exists(os.path.join(L.ROOT, "site/map/graph.yml")):
        err("site/map/graph.yml is missing")
    graph = {x["slug"] for x in L.load("site/map/graph.yml").get("projects") or []}
    for p in pg.values():
        if p.get("project") and p["project"] not in graph:
            err("pages.yml: page %s names project %s, which is not in site/map/graph.yml" % (p["key"], p["project"]))
    W = L.words()
    seen, lives = set(), {}
    for e in L.entries():
        who = "versions.yml %s/%s" % (e.get("page"), e.get("id"))
        for k in ("page", "id", "kind", "title", "state", "date", "by"):
            if not e.get(k):
                err("%s: missing %s" % (who, k))
        if e.get("page") not in pg:
            err("%s: page is not in pages.yml" % who)
        if (e.get("page"), e.get("id")) in seen:
            err("%s: duplicate" % who)
        seen.add((e.get("page"), e.get("id")))
        if e.get("kind") not in STATES:
            err("%s: kind %r" % (who, e.get("kind"))); continue
        if e.get("state") not in STATES[e["kind"]]:
            err("%s: state %r is not valid for kind %s" % (who, e.get("state"), e["kind"]))
        for k in ("title", "what", "changed"):
            if k in e and e[k] is not None and not (isinstance(e[k], dict) and e[k].get("en") and e[k].get("fa")):
                err("%s: %s needs words in en and fa" % (who, k))
        if e["kind"] == "experiment" or e.get("state") != "live":
            for k in ("what", "changed"):
                if not e.get(k):
                    err("%s: missing %s" % (who, k))
        if e.get("state") == "live":
            lives[e["page"]] = lives.get(e["page"], 0) + 1
        if e.get("state") == "rejected" and not (e.get("decided") or {}).get("reason"):
            err("%s: a rejected experiment shows its reason" % who)
        if e.get("decided") and not isinstance((e["decided"].get("reason") or {}), dict):
            err("%s: decided.reason needs words in en and fa" % who)
        for k, c in (e.get("commits") or {}).items():
            if c and not L.git_ok(c):
                err("%s: commit %s (%s) does not resolve" % (who, c, k))
        if not no_build and e.get("state") != "live" and e.get("stored", True):
            d = os.path.join(L.STORE, str(e.get("page")), str(e.get("id")))
            if not os.path.isdir(d):
                err("%s: not stored (%s); run freeze, or set stored: false" % (who, os.path.relpath(d, L.ROOT)))
    for k, n in lives.items():
        if n != 1:
            err("versions.yml: page %s has %d live entries (one is needed)" % (k, n))
    for k in {e["page"] for e in L.entries() if e.get("page") in pg} - set(lives):
        err("versions.yml: page %s has versions but no live entry" % k)
    for need in ("tags", "bar", "control", "page", "dashboard", "ladder", "compare", "history", "timeline"):
        if need not in W:
            err("versions-words.yml: %s is missing" % need)
    if not no_build:
        html = os.path.join(L.BUILD, "staging", "html")
        if os.path.isdir(html):
            for p in pg.values():
                for lang in L.LANGS:
                    for a in p["addresses"].get(lang) or []:
                        path = a.split("#")[0].lstrip("/")
                        if not os.path.exists(os.path.join(html, path, "index.html")):
                            err("pages.yml: %s address %s is not in the staging build" % (p["key"], a))
    print("page_versions check: %d pages, %d entries, %d errors" % (len(pg), len(L.entries()), len(ERR)))
    return 1 if ERR else 0


# ---------------------------------------------------------------- the files of a page
def norm(b):
    return b.replace(BAR_TAG.encode(), b"")


def refs(html):
    return set(re.findall(r'(?:href|src|data-[\w-]+)="/([^"#?]+)"', html))


def collect(page, root, assets=None, rename=None):
    """{relative path: bytes} of the page's own files found in root (a built site folder): its HTML, then the own files the HTML names.
    A missing own file is looked for in `assets`. rename maps a file of root to its place in the built site."""
    own = set(page.get("own") or [])
    files = {}
    def read(rel):
        for base in (root, assets):
            if base and os.path.isfile(os.path.join(base, rel)):
                return open(os.path.join(base, rel), "rb").read()
    skip = tuple(page.get("own_exclude") or [])
    for o in own:   # an own entry ending in "/" is a whole folder (an app's bundle and its data), minus own_exclude
        if o.endswith("/"):
            base = os.path.join(root, o)
            for dp, _, fs in os.walk(base):
                for f in fs:
                    rel = os.path.relpath(os.path.join(dp, f), root)
                    if not rel.startswith(skip) and not os.path.islink(os.path.join(dp, f)):
                        files[rel] = open(os.path.join(dp, f), "rb").read()
    htmls = [o for o in own if o.endswith(".html")]
    for dest in htmls:
        src = next((k for k, v in (rename or {}).items() if v == dest), dest)
        b = read(src)
        if b is not None:
            files[dest] = b
    for dest in list(files):
        for r in refs(files[dest].decode("utf-8", "replace")):
            if r in own and r not in files and not r.endswith(".html"):
                b = read(r)
                if b is not None:
                    files[r] = b
    return files


def digest(files):
    return L.sha256(b"\0".join(k.encode() + b"\1" + norm(v) for k, v in sorted(files.items())))


# ---------------------------------------------------------------- writing a stored version
def lang_of(html):
    m = re.search(r'<html[^>]*\blang="(\w+)"', html)
    return m.group(1) if m else "en"


def stored_html(page, vid, kind, text, W, present):
    base = "/v/%s/%s" % (page["key"], vid)
    lang = lang_of(text)
    # Archived directories show the saved rows. A live filter request would mix editions.
    directory = page.get("directory")
    if directory and directory == page["addresses"]["en"][0] and 'class="items' in text:
        text = re.sub(r'<script defer src="/en/_app/(?:items|item-browse)\.js"></script>', '', text)
        text = text.replace('href="' + directory + '#', 'href="#')
    # the page's own files now come from the copy
    for o in sorted(present):
        if not o.endswith(".html"):
            text = text.replace('"/%s"' % o, '"%s/%s"' % (base, o))
    # the other language of this page is the other copy, not the live page
    def alt(m):
        tag = m.group(0)
        for lg in L.LANGS:
            for a in page["addresses"].get(lg) or []:
                if 'hreflang="%s"' % lg in tag and 'href="%s"' % a in tag:
                    tag = tag.replace('href="%s"' % a, 'href="%s%s"' % (base, a))
        return tag
    text = re.sub(r'<link\b[^>]*rel="alternate"[^>]*>', alt, text)
    # title prefix, noindex, canonical to the live page, the marker the version bar reads
    pre = L.tr(W["title_prefix"]["experiment" if kind == "experiment" else "previous"], lang)
    text = re.sub(r"<title>(?!%s)" % re.escape(pre), "<title>" + pre.replace("\\", "\\\\"), text, count=1)
    text = re.sub(r'<meta name="robots"[^>]*>|<link rel="canonical"[^>]*>', "", text)
    live = L.SITE_URL + (page["addresses"].get(lang) or page["addresses"]["en"])[0].split("#")[0]
    head = '<meta name="robots" content="noindex"><link rel="canonical" href="%s"><meta name="osos-version" content="%s/%s">' % (live, page["key"], vid)
    if "</head>" in text:
        text = text.replace("</head>", head + "</head>", 1)
    else:
        text = head + text
    if BAR_TAG not in text:
        i = text.rfind("</body>")
        text = text[:i] + BAR_TAG + text[i:] if i >= 0 else text + BAR_TAG
    return text


POOL = {}


def pool():
    """sha256 -> path of the files in the newest stored version of every page: an unchanged file is a hard link to it, not a new copy"""
    if not POOL and os.path.isdir(L.STORE):
        for k in os.listdir(L.STORE):
            rs = L.releases(k)
            vs = [r["id"] for r in rs[-1:]] if rs else []
            vs += [x for x in os.listdir(os.path.join(L.STORE, k)) if os.path.isdir(os.path.join(L.STORE, k, x)) and x not in vs][:2]
            for v in vs:
                for dp, _, fs in os.walk(os.path.join(L.STORE, k, v)):
                    for f in fs:
                        fp = os.path.join(dp, f)
                        if os.path.getsize(fp) >= 1024 and not f.endswith(".html"):
                            POOL.setdefault(L.sha256(open(fp, "rb").read()), fp)
    return POOL


def data_dirs(page, files):
    """the folders of an app's data (no HTML inside): scripts that fetch "/api/..." must fetch from the copy"""
    out = []
    for o in page.get("own") or []:
        if o.endswith("/") and not any(f.endswith(".html") for f in files if f.startswith(o)):
            out.append(o.rstrip("/"))
    return out


def store(page, vid, kind, files, meta, W):
    d = os.path.join(L.STORE, page["key"], vid)
    tmp = d + ".tmp"
    shutil.rmtree(tmp, ignore_errors=True)
    pl = pool()
    dd = data_dirs(page, files)
    for rel, b in files.items():
        out = os.path.join(tmp, rel)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        if rel.endswith(".html"):
            b = stored_html(page, vid, kind, b.decode("utf-8", "surrogateescape"), W, set(files)).encode("utf-8", "surrogateescape")
        elif rel.endswith(".js") and dd:
            s = b.decode("utf-8", "surrogateescape")
            for x in dd:
                for q in ('"', "'", "`"):
                    s = s.replace("%s/%s/" % (q, x), "%s/v/%s/%s/%s/" % (q, page["key"], vid, x))
            b = s.encode("utf-8", "surrogateescape")
        h = L.sha256(b) if len(b) >= 1024 and not rel.endswith(".html") else None
        if h and h in pl and os.path.exists(pl[h]):
            os.link(pl[h], out)
            continue
        open(out, "wb").write(b)
        if h:
            pl[h] = out.replace(tmp, d, 1)
    # /v/<page>/<version>/ : a small page that sends the reader to the right language
    base = "/v/%s/%s" % (page["key"], vid)
    entry = next((f for f in sorted(files) if f.endswith(".html") and f.split("/")[0] not in L.LANGS), None)
    if entry:   # an app page: one address, its own language switch
        a0 = page["addresses"]["en"][0]
        app = base + "/" + entry.rsplit("index.html", 1)[0] + ("#" + a0.split("#", 1)[1] if "#" in a0 else "")
        if page.get("directory") == a0:
            app = base + (a0 if a0.lstrip("/") + "index.html" in files else page["addresses"]["en"][-1])
        chooser = ('<!DOCTYPE html><html lang="en" dir="ltr"><head><meta charset="utf-8"><meta name="robots" content="noindex"><title>%s</title>'
                   '<script>location.replace("%s")</script></head><body><main><p><a href="%s">%s</a></p></main><script src="/osos-version-bar.js" defer></script></body></html>') % (
            L.tr(page["title"], "en"), app, app, L.tr(page["title"], "en"))
    else:       # a page in one or two languages: the chooser sends the reader to the right one
        adr = {lg: base + (page["addresses"].get(lg) or [""])[0] for lg in L.LANGS
               if (page["addresses"].get(lg) or [""])[0].strip("/").split("/") and any(f.startswith(lg + "/") for f in files)}
        if page.get("directory") == a0:
            app = base + (a0 if a0.lstrip("/") + "index.html" in files else page["addresses"]["en"][-1])
        chooser = ('<!DOCTYPE html><html lang="en" dir="ltr"><head><meta charset="utf-8"><meta name="robots" content="noindex"><meta name="viewport" content="width=device-width,initial-scale=1">'
                   '<title>%s</title><script>(function(){var a=%s,l="en";try{l=localStorage.getItem("osos-lang")==="fa"?"fa":"en"}catch(e){}location.replace(a[l]||a.en||a.fa)})()</script></head>'
                   '<body><main>%s</main><script src="/osos-version-bar.js" defer></script></body></html>') % (
            L.tr(page["title"], "en"), json.dumps(adr),
            " ".join('<p><a href="%s" lang="%s">%s</a></p>' % (u, lg, L.tr(page["title"], lg)) for lg, u in adr.items()))
    open(os.path.join(tmp, "index.html"), "w", encoding="utf-8").write(chooser)
    json.dump(meta, open(os.path.join(tmp, "meta.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    shutil.rmtree(d, ignore_errors=True)
    os.rename(tmp, d)


def add_release(page, rel):
    f = os.path.join(L.STORE, page["key"], "releases.json")
    rs = L.releases(page["key"])
    rs = [r for r in rs if r["id"] != rel["id"]] + [rel]
    rs.sort(key=lambda r: (r["date"], r["created"]))
    json.dump(rs, open(f, "w", encoding="utf-8"), indent=1)


def missing_refs(page, vid):
    """own files named by a stored page that are not in the copy: they would be requested from the live site"""
    d = os.path.join(L.STORE, page["key"], vid)
    out = []
    for dp, _, fs in os.walk(d):
        for f in fs:
            if f.endswith(".html") and f != "index.html" or (f == "index.html" and dp != d):
                t = open(os.path.join(dp, f), encoding="utf-8", errors="replace").read()
                for r in refs(t):
                    if r.startswith("v/%s/%s/" % (page["key"], vid)) and not os.path.exists(os.path.join(L.STORE, r[2:])):
                        out.append(r)
    return out


def freeze_release(page, root, date, commit, created, snap, W, dry):
    files = collect(page, root)
    if not any(k.endswith(".html") for k in files):
        return None
    h = digest(files)
    have = L.releases(page["key"])
    if have and have[-1]["hash"] == h or any(r["hash"] == h for r in have):
        return "same"
    vid = "%s-%s" % (date, commit)
    if any(r["id"] == vid for r in have):
        vid += "-" + time.strftime("%H%M", time.localtime(created))
    print("  %s: new release %s (%d files)" % (page["key"], vid, len(files)))
    if dry:
        return vid
    store(page, vid, "release", files, {"page": page["key"], "id": vid, "kind": "release", "date": date, "commit": commit, "hash": h, "snapshot": snap}, W)
    add_release(page, {"id": vid, "date": date, "commit": commit, "hash": h, "created": created, "snapshot": snap})
    for m in missing_refs(page, vid):
        print("  WARNING: %s names %s, which is not stored" % (vid, m))
    return vid


MAX_AUTO = 5   # stored releases per page that nobody labelled; labelled (named in site/versions.yml) and experiments stay


def prune(page, dry=False, keep=MAX_AUTO):
    """free old unlabelled releases of a page automatically (the author, 2026-12-13: free old things, do not ask)"""
    named = {e["id"] for e in L.entries() if e["page"] == page["key"]}
    rs = L.releases(page["key"])
    auto = [r for r in rs if r["id"] not in named]
    drop = auto[:-keep] if len(auto) > keep else []
    for r in drop:
        print("  %s: %s %s" % (page["key"], "would remove" if dry else "removed old release", r["id"]))
        if not dry:
            shutil.rmtree(os.path.join(L.STORE, page["key"], r["id"]), ignore_errors=True)
    if drop and not dry:
        gone = {r["id"] for r in drop}
        json.dump([r for r in rs if r["id"] not in gone], open(os.path.join(L.STORE, page["key"], "releases.json"), "w", encoding="utf-8"), indent=1)
    return len(drop)


def freeze(a):
    W = L.words()
    pgs = [p for p in L.pages() if p.get("own") and (not a.page or p["key"] == a.page)]
    if not pgs:
        print("freeze: no page with own files"); return 0
    if a.id:   # an experiment from a folder
        p = pgs[0]
        rename = dict(x.split("=", 1) for x in a.rename or [])
        files = collect(p, a.src, a.assets, rename)
        if not files:
            err("freeze: nothing found in %s" % a.src); return 1
        meta = {"page": p["key"], "id": a.id, "kind": "experiment", "source": os.path.relpath(a.src, L.ROOT) if a.src.startswith(L.ROOT) else a.src, "hash": digest(files)}
        store(p, a.id, "experiment", files, meta, W)
        print("freeze: experiment %s/%s stored (%d files)" % (p["key"], a.id, len(files)))
        for m in missing_refs(p, a.id):
            print("  WARNING: names %s, which is not stored" % m)
        return 0
    if a.backfill:
        snaps = []
        for f in os.listdir(L.SNAPS):   # a stored snapshot, or a copy of its pages kept in a backup folder beside it (a.snaps)
            if f.endswith(".json"):
                v = json.load(open(os.path.join(L.SNAPS, f)))
                for base in [L.SNAPS] + (a.snaps or []):
                    if os.path.isdir(os.path.join(base, v["name"])):
                        v["dir"] = os.path.join(base, v["name"]); snaps.append(v); break
        snaps.sort(key=lambda v: (v["date"], v["created"]))
        for p in pgs:
            seq, last = [], None
            for v in snaps:
                h = digest(collect(p, v["dir"]))
                if h != last:
                    seq.append(v); last = h
            for v in seq[-a.keep:]:
                freeze_release(p, v["dir"], v["date"], v["commit"], v["created"], v["name"], W, a.dry_run)
            prune(p, a.dry_run)
        return 0
    root = a.src or os.path.join(L.BUILD, "staging", "html")
    date = os.environ.get("SNAP_DATE") or time.strftime("%Y-%m-%d")
    commit = os.environ.get("SNAP_COMMIT") or subprocess.run(["git", "-C", L.ROOT, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip() or "unknown"
    for p in pgs:
        r = freeze_release(p, root, date, commit, int(time.time()), None, W, a.dry_run)
        if r == "same":
            print("  %s: unchanged, nothing stored" % p["key"])
        prune(p, a.dry_run)
    return 0


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    c = sp.add_parser("check"); c.add_argument("--no-build", action="store_true")
    f = sp.add_parser("freeze")
    f.add_argument("--from", dest="src"); f.add_argument("--page"); f.add_argument("--id"); f.add_argument("--rename", action="append")
    f.add_argument("--assets"); f.add_argument("--kind", default="release"); f.add_argument("--backfill", action="store_true")
    f.add_argument("--keep", type=int, default=MAX_AUTO); f.add_argument("--snaps", action="append"); f.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if a.cmd == "check":
        return check(a.no_build or not os.path.isdir(L.BUILD))
    return freeze(a)


if __name__ == "__main__":
    sys.exit(main())
