#!/usr/bin/env python3
"""OSOS translation pipeline (runs inside the osos-i18n Docker image).

  i18n.py update          create/refresh one PO per English page (new or changed segments -> fuzzy)
  i18n.py build [LANG]    write the translated MyST project to site/_build/work/LANG
  i18n.py lint            roundtrip check: English -> PO(identity) -> English must be unchanged

English pages in site/ are the source of truth. Layout of the catalogues:
  locales/<lang>/LC_MESSAGES/<page path without .md>.po      one PO per page
  locales/<lang>/LC_MESSAGES/_site.po                        myst.yml titles / navigation
Untranslated and fuzzy segments fall back to English (standard gettext behaviour).
"""
import os, re, shutil, subprocess, sys, tempfile
import polib, yaml
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from i18n_lib import pre, post, is_trivial, link_targets, split_frontmatter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
LOCALES = os.path.join(ROOT, "locales")
WORK = os.path.join(SITE, "_build", "work")
LANGS = ["fa"]
SOURCE_LANG = "en"
NO_PO = {"translations.md", "provenance.md"}   # generated English pages: shown as-is with the notice
PO4A_OPTS = ["-f", "text", "-o", "markdown", "-o", "yfm_keys=title"]
SITE_URL = os.environ.get("SITE_URL", "https://ososcience.duckdns.org").rstrip("/")
FORGE_DEFAULT = "https://ososcience.duckdns.org/git"   # default public record; override with FORGE_BASE

BANNER = {  # site-wide notice at the top of every page; Farsi comes from _site.po
    "title": "Testing phase",
    "body": "OSOS is in its testing phase. We are trying out tools and building in the open; ways to contribute will open soon.",
}
AI_SITE = "AI draft: claude-sonnet-5-5 (not yet reviewed by a person)"
NOTICE = {
    "fa": {
        "title": "وضعیت ترجمه",
        "partial": "این صفحه هنوز به‌طور کامل ترجمه نشده است. بخش‌های ترجمه‌نشده یا کهنه‌شده به انگلیسی نمایش داده می‌شوند.",
        "draft": "ترجمه‌ی این صفحه پیش‌نویس ماشینی است و هنوز آدمی آن را بازبینی نکرده است.",
        "en": "متن انگلیسی (منبع)",
        "status": "وضعیت همه‌ی ترجمه‌ها",
    }
}


def pages():
    """English pages in table-of-contents order, as paths relative to site/."""
    cfg = yaml.safe_load(open(os.path.join(SITE, "myst.yml"), encoding="utf-8"))
    out = []

    def walk(items):
        for it in items:
            if "file" in it:
                out.append(it["file"])
            walk(it.get("children", []))
    walk(cfg["project"]["toc"])
    return out


def po_path(lang, page):
    return os.path.join(LOCALES, lang, "LC_MESSAGES", page[:-3] + ".po")


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode:
        sys.exit("FAILED: %s\n%s%s" % (" ".join(cmd), r.stdout, r.stderr))
    return r


def read(p):
    return open(p, encoding="utf-8").read()


def fix_header(po, lang):
    po.metadata.update({
        "Project-Id-Version": "osos-site", "Language": lang, "Language-Team": lang,
        "Last-Translator": "see the comment on each entry", "MIME-Version": "1.0",
        "Content-Type": "text/plain; charset=UTF-8", "Content-Transfer-Encoding": "8bit",
        "Plural-Forms": "nplurals=1; plural=0;",
    })
    po.metadata.pop("PO-Revision-Date", None)
    po.header = "OSOS public site: %s translation.\nSource: the English MyST page of the same path." % lang
    po.metadata_is_fuzzy = []


def extract(page, lang, tmp):
    """Run po4a-updatepo on the pre-processed English page; returns the PO path."""
    src = read(os.path.join(SITE, page))
    pretext, stash, tables = pre(src)
    mp = os.path.join(tmp, page)
    os.makedirs(os.path.dirname(mp), exist_ok=True)
    open(mp, "w", encoding="utf-8").write(pretext)
    pp = po_path(lang, page)
    os.makedirs(os.path.dirname(pp), exist_ok=True)
    run(["po4a-updatepo", *PO4A_OPTS, "-m", page, "-p", pp, "--porefs", "file", "--wrap-po", "newlines", "--previous"],
        cwd=tmp)
    po = polib.pofile(pp)
    fix_header(po, lang)
    # segments with no words (directive markers, comments, bare links) are not translatable: keep them out of the PO
    for e in [e for e in po if is_trivial(e.msgid)]:
        po.remove(e)
    po.save(pp)
    return pp


def update():
    tmp = tempfile.mkdtemp()
    for lang in LANGS:
        for p in pages():
            if p in NO_PO:
                continue
            extract(p, lang, tmp)
        update_site_po(lang)
    shutil.rmtree(tmp)


def site_strings(cfg):
    s = []
    pr = cfg["project"]
    s += [pr["title"], pr.get("description", ""), cfg["site"]["title"]]

    def walk(items):
        for it in items:
            if "title" in it:
                s.append(it["title"])
            walk(it.get("children", []))
    walk(pr["toc"])
    s += [n["title"] for n in cfg["site"].get("nav", [])]
    return [x for x in dict.fromkeys(s) if x]


def update_site_po(lang):
    cfg = yaml.safe_load(open(os.path.join(SITE, "myst.yml"), encoding="utf-8"))
    pp = os.path.join(LOCALES, lang, "LC_MESSAGES", "_site.po")
    po = polib.pofile(pp) if os.path.exists(pp) else polib.POFile()
    have = {e.msgid: e for e in po}
    want = site_strings(cfg) + [BANNER["title"], BANNER["body"]]
    for w in want:
        if w not in have:
            po.append(polib.POEntry(msgid=w, msgstr="", comment="myst.yml"))
    for e in po:
        e.obsolete = e.msgid not in want
    fix_header(po, lang)
    po.save(pp)


def stats(po):
    """(translated, fuzzy, untranslated, ai_draft, reviewed) over translatable, non-obsolete entries."""
    t = f = u = ai = 0
    for e in po:
        if e.obsolete or not e.msgid or is_trivial(e.msgid):
            continue
        if "fuzzy" in e.flags:
            f += 1
        elif e.msgstr.strip():
            t += 1
            if "AI draft" in (e.tcomment or ""):
                ai += 1
        else:
            u += 1
    return t, f, u, ai, t - ai


def translate_page(page, lang, tmp):
    src = read(os.path.join(SITE, page))
    pretext, stash, tables = pre(src)
    mp = os.path.join(tmp, page)
    os.makedirs(os.path.dirname(mp), exist_ok=True)
    open(mp, "w", encoding="utf-8").write(pretext)
    pp = po_path(lang, page)
    lp = mp + ".out"
    run(["po4a-translate", *PO4A_OPTS, "-m", mp, "-p", pp, "-l", lp, "-k", "0", "-w", "100000"])
    return post(read(lp), stash, tables)


def structure(text):
    """What a translation may not change: links, citations, roles, math, URLs, directive lines, labels."""
    body = split_frontmatter(text)[1]
    body = re.sub(r"^(:{3,}|`{3,})\{([\w:-]+)\}.*$", r"\1{\2}", body, flags=re.M)   # titles are translatable
    body = re.sub(r"^:alt:.*$", ":alt:", body, flags=re.M)
    heads = re.findall(r"^(?:\([\w:.-]+\)=|:{3,}.*|`{3,}.*|:[\w-]+:.*)$", body, flags=re.M)
    return sorted(link_targets(body)), heads


def verify(page, en, out):
    a, b = structure(en), structure(out)
    probs = []
    if a[0] != b[0]:
        d = list((set(a[0]) ^ set(b[0])))[:4]
        probs.append("  %s: links/citations/math/URLs differ: %s" % (page, d))
    if a[1] != b[1]:
        probs.append("  %s: directive/label/option lines differ" % page)
    return probs


def localise_media(text, page):
    """media/x-en.png -> media/x-fa.png when the -fa file exists next to it."""
    d = os.path.dirname(os.path.join(SITE, page))

    def sub(m):
        cand = m.group(0).replace("-en.", "-fa.")
        return cand if os.path.exists(os.path.join(d, cand)) else m.group(0)
    return re.sub(r"(?<![\w/.-])(?:[\w.-]+/)*[\w.-]+-en\.(?:png|svg|jpg|jpeg|mp4|webm)", sub, text)


def slug_url(lang, page):
    b = os.path.basename(page)[:-3]
    return "/%s/" % lang if b == "index" else "/%s/%s/" % (lang, b)


def add_notice(text, lang, page, partial, draft):
    n = NOTICE[lang]
    if not (partial or draft):
        return text
    body = " ".join(x for x, c in ((n["partial"], partial), (n["draft"], draft)) if c)
    # cross-language links are absolute: a root-relative URL would be routed inside the other language's app
    body += "\n\n[%s](%s%s) · [%s](%s/%s/translations/)" % (n["en"], SITE_URL, slug_url(SOURCE_LANG, page), n["status"], SITE_URL, lang)
    box = ":::{note} %s\n%s\n:::\n" % (n["title"], body)
    fm, rest = split_frontmatter(text)
    m = re.search(r"^# .*$", rest, flags=re.M)
    if not m:
        return fm + box + "\n" + rest
    return fm + rest[: m.end()] + "\n\n" + box + rest[m.end():]


def site_tr(lang):
    pp = os.path.join(LOCALES, lang, "LC_MESSAGES", "_site.po")
    if lang == SOURCE_LANG or not os.path.exists(pp):
        return {}
    return {e.msgid: e.msgstr for e in polib.pofile(pp) if e.msgstr and "fuzzy" not in e.flags and not e.obsolete}


def add_banner(text, lang, tr):
    box = ":::{important} %s\n%s\n:::\n" % (tr.get(BANNER["title"], BANNER["title"]), tr.get(BANNER["body"], BANNER["body"]))
    fm, rest = split_frontmatter(text)
    m = re.search(r"^# .*$", rest, flags=re.M)
    if not m:
        return fm + box + "\n" + rest
    return fm + rest[: m.end()] + "\n\n" + box + rest[m.end():]


def build(lang):
    dest = os.path.join(WORK, lang)
    if os.path.exists(dest):
        shutil.rmtree(dest)
    shutil.copytree(SITE, dest, ignore=shutil.ignore_patterns("_build", "README.md"))
    part = os.path.join(os.path.dirname(os.path.abspath(__file__)), "parts", "sidebar-footer.%s.md" % lang)
    if lang != SOURCE_LANG and os.path.exists(part):   # translated sidebar footer (a theme part, not a page)
        shutil.copy(part, os.path.join(dest, "_parts", "sidebar-footer.md"))
    tr = site_tr(lang)
    tmp = tempfile.mkdtemp()
    forge = os.environ.get("FORGE_BASE", FORGE_DEFAULT)
    problems = []
    for p in pages():
        if lang == SOURCE_LANG:
            text, partial, draft = read(os.path.join(SITE, p)), False, False
        elif p in NO_PO:
            text, partial, draft = read(os.path.join(SITE, p)), True, False
        else:
            pp = po_path(lang, p)
            if not os.path.exists(pp):
                extract(p, lang, tmp)
            text = translate_page(p, lang, tmp)
            problems += verify(p, read(os.path.join(SITE, p)), text)
            t, f, u, ai, rev = stats(polib.pofile(pp))
            partial, draft = (f + u) > 0, ai > 0
        if lang != SOURCE_LANG:
            text = localise_media(text, p)
            text = add_notice(text, lang, p, partial, draft)
        text = add_banner(text, lang, tr)
        text = text.replace(FORGE_DEFAULT, forge).replace("http://127.0.0.1:3001", forge)
        text = re.sub(r"\]\(/provenance/", "](%s/provenance-files/" % SITE_URL, text)   # verbatim AI-prompt files
        text = re.sub(r"\]\((?:\.\./)*provenance\.md\)", "](%s/%s/provenance/)" % (SITE_URL, lang), text)   # footer link, valid from any nesting depth
        text = re.sub(r"\]\((?:initial-plan|direction)\.md\)", lambda m: "](%s/provenance-files/%s)" % (SITE_URL, m.group(0)[2:-1]), text)
        open(os.path.join(dest, p), "w", encoding="utf-8").write(text)
    write_myst_yml(lang, dest)
    shutil.rmtree(tmp)
    if problems:
        sys.exit("TRANSLATION CHECK FAILED (fix the msgstr or mark it fuzzy):\n" + "\n".join(problems))


NAV_NAME = {"en": "English", "fa": "فارسی"}


def write_myst_yml(lang, dest):
    cfg = yaml.safe_load(open(os.path.join(SITE, "myst.yml"), encoding="utf-8"))
    tr = site_tr(lang)
    T = lambda s: tr.get(s, s)
    pr = cfg["project"]
    pr["title"] = T(pr["title"])
    if pr.get("description"):
        pr["description"] = T(pr["description"])
    cfg["site"]["title"] = T(cfg["site"]["title"])
    cfg["site"].setdefault("options", {})["logo_text"] = "OSOS"

    def walk(items):
        for it in items:
            if "title" in it:
                it["title"] = T(it["title"])
            walk(it.get("children", []))
    walk(pr["toc"])
    # language switch entry: points at the other language's home; i18n.js makes it same-page
    other = SOURCE_LANG if lang != SOURCE_LANG else LANGS[0]
    forge = os.environ.get("FORGE_BASE", FORGE_DEFAULT)
    # header: internal paths (/projects/) become absolute URLs of this language so the theme opens them as full
    # page loads; "Source code" stays last, the language switch comes just before it
    def nav_item(n):
        u = n["url"].replace(FORGE_DEFAULT, forge)
        if u.startswith("/"):
            u = "%s/%s%s" % (SITE_URL, lang, u)
        return {"title": T(n["title"]), "url": u}
    items = [nav_item(n) for n in cfg["site"].get("nav", [])]
    switch = {"title": NAV_NAME[other], "url": "%s/%s/" % (SITE_URL, other)}
    last = [i for i in items if i["url"].startswith(forge)]
    cfg["site"]["nav"] = [i for i in items if i not in last] + [switch] + last
    yaml.safe_dump(cfg, open(os.path.join(dest, "myst.yml"), "w", encoding="utf-8"), allow_unicode=True,
                   sort_keys=False, width=1000)


def lint():
    """English -> PO (msgstr = msgid) -> English must keep every paragraph, directive and link."""
    tmp = tempfile.mkdtemp()
    bad = 0
    for p in pages():
        if p in NO_PO:
            continue
        src = read(os.path.join(SITE, p))
        pretext, stash, tables = pre(src)
        mp = os.path.join(tmp, "m", p); os.makedirs(os.path.dirname(mp), exist_ok=True)
        open(mp, "w", encoding="utf-8").write(pretext)
        pp = os.path.join(tmp, "p", p + ".po"); os.makedirs(os.path.dirname(pp), exist_ok=True)
        run(["po4a-updatepo", *PO4A_OPTS, "-m", mp, "-p", pp, "--porefs", "none"])
        po = polib.pofile(pp)
        for e in po:
            e.msgstr = e.msgid
        po.metadata_is_fuzzy = []
        po.save(pp)
        lp = mp + ".out"
        run(["po4a-translate", *PO4A_OPTS, "-m", mp, "-p", pp, "-l", lp, "-k", "0", "-w", "100000"])
        out = post(read(lp), stash, tables)
        norm = lambda s: [x.rstrip() for x in split_frontmatter(s)[1].splitlines() if x.strip()]
        ok = norm(out) == norm(src)
        if not ok:
            bad += 1
            import difflib
            a, b = norm(src), norm(out)
            print("MISMATCH", p)
            for d in list(difflib.unified_diff(a, b, lineterm="", n=0))[:8]:
                print("   ", d[:200])
    print("lint: %d page(s) differ" % bad)
    shutil.rmtree(tmp)
    return bad


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "update":
        update()
    elif cmd == "build":
        for l in sys.argv[2:] or [SOURCE_LANG] + LANGS:
            build(l)
    elif cmd == "lint":
        sys.exit(1 if lint() else 0)
    else:
        sys.exit(__doc__)
