#!/usr/bin/env python3
"""Write <dist>/nav.json: per page slug the breadcrumb, project tabs and related Q/P/I/D record IDs.

Sources: site/myst.yml (table of contents; the Farsi titles come from the Farsi work tree site/_build/work/fa/myst.yml
and site/_build/work/fa/decisions.md when present) and the "Pages affected" field of every entry in site/decisions.md.
  nav[slug] = {"path": "<site-relative source>", "project": "osos"|"wlf"|null,
               "crumbs": {"en": [{"title","slug"?}], "fa": [...]}, "tabs": {"en": [...], "fa": [...]},
               "records": [{"id","anchor","title":{"en","fa"}}]}
  python3 tools/nav_json.py [DIST]
"""
import json, os, re, sys
import yaml
import brand

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
WORK = os.path.join(SITE, "_build/work")
TAB_FILES = ["overview", "explainer", "paper", "method", "data", "process-log"]
TAB_NAMES = {"overview": "Overview", "explainer": "Explainer", "paper": "Paper", "method": "Method",
             "data": "Data & code", "process-log": "Process log"}


def slug_of(path):
    s = os.path.splitext(os.path.basename(path))[0]
    return s


def page_title(path, lang_dir):
    """First H1 or frontmatter title of a page source."""
    p = os.path.join(lang_dir, path)
    if not os.path.exists(p):
        p = os.path.join(SITE, path)
    try:
        t = open(p, encoding="utf-8").read()
    except OSError:
        return slug_of(path)
    m = re.search(r"^title:\s*\"?(.+?)\"?\s*$", t, re.M)
    if m and t.startswith("---"):
        return m.group(1)
    m = re.search(r"^# (.+)$", t, re.M)
    return m.group(1).strip() if m else slug_of(path)


def walk(items, trail, lang, lang_dir, out):
    """out[slug] = (path, [crumb dicts], project dir or None)"""
    for it in items:
        f = it.get("file")
        title = it.get("title") or (page_title(f, lang_dir) if f else "")
        crumb = {"title": brand.prose(title, lang)}
        if f:
            crumb["slug"] = "" if f == "index.md" else slug_of(f)
        here = trail + ([crumb] if f != "index.md" else [])
        if f:
            out[slug_of(f)] = (f, here)
        walk(it.get("children", []), here, lang, lang_dir, out)


def load_toc(lang):
    lang_dir = os.path.join(WORK, lang)
    cfg = os.path.join(lang_dir, "myst.yml")
    if not os.path.exists(cfg):
        cfg, lang_dir = os.path.join(SITE, "myst.yml"), SITE
    toc = yaml.safe_load(open(cfg, encoding="utf-8"))["project"]["toc"]
    out = {}
    walk(toc, [], lang, lang_dir, out)
    return toc, out, lang_dir


def records(lang_dir):
    p = os.path.join(lang_dir, "decisions.md")
    if not os.path.exists(p):
        p = os.path.join(SITE, "decisions.md")
    text = open(p, encoding="utf-8").read()
    recs = {}
    for block in re.split(r"(?m)^\((?=[qpid]-\d+\)=)", text)[1:]:
        m = re.match(r"([qpid]-\d+)\)=\n### ([QPID]-\d+)", block)
        if not m:
            continue
        t = re.search(r"\*\*(.+?)\*\*", block)
        pages = []
        for line in block.splitlines():
            if line.startswith("- Pages affected:") or line.startswith("- Seiten") or re.match(r"^- [^:]*(Pages affected)", line):
                pages = re.findall(r"\]\(([^)#]+\.md)", line)
        recs[m.group(2)] = {"anchor": m.group(1), "title": (t.group(1).strip() if t else m.group(2)), "pages": pages}
    return recs


def main(dist):
    toc, en, en_dir = load_toc("en")
    _, fa, fa_dir = load_toc("fa")
    en_recs, fa_recs = records(en_dir), records(fa_dir)
    text = open(os.path.join(SITE, "decisions.md"), encoding="utf-8").read()
    project_ids = re.findall(r"(?m)^\(project-([a-z0-9-]+)\)=", text)
    by_page = {}
    for rid, r in en_recs.items():
        for pg in r["pages"]:
            full = os.path.normpath(pg)
            by_page.setdefault(slug_of(full), []).append(rid)
    nav = {}
    for slug, (path, crumbs) in en.items():
        parts = path.split("/")
        project = None
        if len(parts) > 2 and parts[0] == "projects":
            project = next((i for i in project_ids if parts[1].startswith(i)), None)
        tabs = {"en": [], "fa": []}
        if project:
            for lang in ("en", "fa"):
                tr = {"en": en, "fa": fa}[lang]
                for k in TAB_FILES:
                    f = "projects/%s/%s-%s.md" % (parts[1], project if project == "osos" else "wlf", k)
                    s = slug_of(f)
                    if s in tr:
                        tabs[lang].append({"key": k, "slug": s, "title": tr[s][1][-1]["title"]})
        ents = []
        for rid in by_page.get(slug, []):
            r = en_recs[rid]
            ents.append({"id": rid, "anchor": r["anchor"], "url": "/en/records/osos/%s/" % rid,
                         "title": {"en": r["title"], "fa": fa_recs.get(rid, r)["title"]}})
        nav[slug] = {"path": path, "project": project,
                     "crumbs": {"en": en[slug][1], "fa": fa.get(slug, en[slug])[1]},
                     "tabs": tabs, "records": ents}
        if project:
            nav[slug]["decisions"] = "#project-" + project
    os.makedirs(dist, exist_ok=True)
    json.dump(nav, open(os.path.join(dist, "nav.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("nav.json: %d pages, %d with records" % (len(nav), sum(1 for v in nav.values() if v["records"])))


main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "site/_build/staging/html"))
