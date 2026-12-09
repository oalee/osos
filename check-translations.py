#!/usr/bin/env python3
"""Translation statistics, derived-media freshness and provenance pages.

Translations are gettext PO files (locales/<lang>/LC_MESSAGES/<page>.po). For each
page this counts translated / fuzzy (outdated) / untranslated segments and how many
translated segments are still unreviewed AI drafts (translator comment "AI draft:").
Media freshness still uses the source hash recorded in media/manifest.yml.
Writes the public pages site/translations.md and site/provenance.md.
Needs polib, so it runs in the osos-i18n Docker image (build-sites.sh does this).

  python3 check-translations.py
"""
import glob, hashlib, os, re, sys
import polib
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "i18n"))
import i18n

ROOT = os.path.dirname(os.path.abspath(__file__))
HIST = i18n.FORGE_DEFAULT + "/osos/osos/commits/branch/main/"
MODEL = "claude-sonnet-5-5"
PROMPT09 = "provenance/prompts/09-restructure-site-language-as-setting.md"


def h(path):
    """Hash of the source CONTENT only: frontmatter and the provenance footer line
    are excluded, so metadata edits do not mark translations outdated."""
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        s = f.read()
    if path.endswith(".md"):
        s = re.sub(r"\A---\n.*?\n---\n", "", s, flags=re.S)
        s = "\n".join(l for l in s.splitlines() if not l.startswith("*Made with AI"))
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:12]


def unq(v):
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        v = v[1:-1]
    return v


def frontmatter(path):
    """Return {key: value or {subkey: value}} from a two-level YAML header."""
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        s = f.read()
    if not s.startswith("---\n"):
        return {}
    block = s[4:s.index("\n---\n", 4)]
    out, stack = {}, [(-1, {})]
    stack[0] = (-1, out)
    for line in block.split("\n"):
        m = re.match(r"^(\s*)(\w+):\s*(.*)$", line)
        if not m:
            continue
        ind = len(m.group(1))
        while stack[-1][0] >= ind:
            stack.pop()
        parent = stack[-1][1]
        if m.group(3) == "":
            parent[m.group(2)] = {}
            stack.append((ind, parent[m.group(2)]))
        else:
            parent[m.group(2)] = unq(m.group(3))
    return out.get("options", out)


def manifest(path):
    items, cur = [], None
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        for line in f:
            if line.startswith("#") or not line.strip():
                continue
            m = re.match(r"^- (\w+):\s*(.*)$", line)
            if m:
                cur = {m.group(1): unq(m.group(2))}
                items.append(cur)
                continue
            m = re.match(r"^\s+(\w+):\s*(.*)$", line)
            if m and cur is not None:
                cur[m.group(1)] = unq(m.group(2))
    return items


def prompt_link(prompt):
    if not prompt:
        return ""
    if not os.path.exists(os.path.join(ROOT, prompt)):
        return "record pending"
    n = re.match(r"provenance/prompts/(\d+)", prompt)
    return "[prompt %s](/%s)" % (n.group(1) if n else "?", prompt)


def fresh(recorded, src):
    if not os.path.exists(os.path.join(ROOT, src)):
        return "SOURCE MISSING"
    return "up to date" if recorded == h(src) else "OUTDATED"


def main():
    rows = []
    for lang in i18n.LANGS:
        for page in i18n.pages():
            if page in i18n.NO_PO:
                rows.append(dict(lang=lang, page=page, t=0, f=0, u=0, ai=0, rev=0, na=True, prompt=""))
                continue
            po = polib.pofile(i18n.po_path(lang, page))
            t, f, u, ai, rev = i18n.stats(po)
            rows.append(dict(lang=lang, page=page, t=t, f=f, u=u, ai=ai, rev=rev, na=False,
                             prompt=po.metadata.get("X-OSOS-AI-Prompt", "")))
    media = []
    for m in manifest("site/projects/osos/media/manifest.yml"):
        m["fresh"] = fresh(m.get("source_hash"), m.get("source", ""))
        media.append(m)
    eng = []
    for p in sorted(glob.glob(os.path.join(ROOT, "site", "**", "*.md"), recursive=True)):
        rel = os.path.relpath(p, ROOT)
        if "/media/" in rel or "/provenance/" in rel or "/_build/" in rel or rel.endswith("README.md"):
            continue
        pv = frontmatter(rel).get("provenance", {})
        eng.append((rel, pv))

    print("%-52s %5s %5s %5s %5s %5s" % ("page", "done", "fuzzy", "untr", "AI", "rev"))
    for r in rows:
        print("%-52s %5d %5d %5d %5d %5d" % (r["page"], r["t"], r["f"], r["u"], r["ai"], r["rev"]))
    bad = [m for m in media if m["fresh"] != "up to date"]
    print("\n%d media item(s) not up to date" % len(bad))

    foot = ("\n<!-- provenance-footer -->\n---\n\n*Made with AI (model %s) from [prompt 09](/%s) "
            "by the script check-translations.py · not yet reviewed by a person · "
            "[history](%s) · [AI provenance](provenance.md)*\n")
    fmt = ("---\ntitle: %s\noptions:\n  provenance:\n    made_by: \"AI: " + MODEL + ", coordinated by claude-opus-5-5\"\n"
           "    prompt: " + PROMPT09 + "\n    source: check-translations.py\n    human_reviewed: false\n---\n\n")

    out = [fmt % "Translation status"]
    out.append("# Translation status\n")
    out.append("Translations are gettext PO files stored in Git, one per page and language, in `locales/<language>/LC_MESSAGES/`. The English page is the source of truth. When an English sentence changes, its translation becomes **fuzzy** (outdated) automatically. Fuzzy and untranslated sentences are shown in English on the translated page, with a notice. **AI draft** means a translated sentence that was made by an AI model and has not yet been reviewed by a person. This page is generated by `check-translations.py` on every build. See [how it works](how-it-works.md) and the [AI provenance](provenance.md) page.\n")
    for lang in i18n.LANGS:
        rs = [r for r in rows if r["lang"] == lang and not r["na"]]
        tot = [sum(r[k] for r in rs) for k in ("t", "f", "u", "ai", "rev")]
        out.append("## Farsi (fa)\n" if lang == "fa" else "## %s\n" % lang)
        out.append("Whole language: %d sentences translated (%d of them AI drafts not yet reviewed by a person, %d reviewed), %d fuzzy, %d untranslated.\n" % (tot[0], tot[3], tot[4], tot[1], tot[2]))
        out.append("| Page | Translated / fuzzy / untranslated | AI draft | Reviewed |\n| --- | --- | --- | --- |")
        quiet = []
        for r in rows:
            if r["lang"] != lang:
                continue
            if r["na"] or (r["t"] + r["f"] == 0):
                quiet.append(r["page"])
                continue
            out.append("| [%s](%slocales/%s/LC_MESSAGES/%s) | %d / %d / %d | %d | %d |" % (
                r["page"], HIST, lang, r["page"][:-3] + ".po", r["t"], r["f"], r["u"], r["ai"], r["rev"]))
        if quiet:
            out.append("\nNot translated yet (shown in English, with a notice): %d pages, %d sentences. Pages: %s.\n" % (
                len(quiet), sum(r["u"] for r in rows if r["lang"] == lang and r["page"] in quiet),
                ", ".join("`%s`" % q for q in quiet)))
        out.append("\nThe interface words of the site theme (search, menu, buttons, table-of-contents labels) are produced by the theme and stay in English on every page; only the page content is translated.\n")
    out.append("\n## Diagrams, share cards and video\n")
    out.append("Derived from the design document. How they are made: see the media README (`projects/osos/media/README.md`, section Regenerate). Source of truth: `projects/osos/media/manifest.yml`.\n")
    out.append("| File | Kind | Language | Source | Status | Freshness | Made by | Provenance |\n| --- | --- | --- | --- | --- | --- | --- | --- |")
    for m in media:
        out.append("| `%s` | %s | %s | `%s` | %s | %s | %s | %s |" % (
            m["file"], m.get("kind", ""), m.get("language", ""), m.get("source", ""), m.get("status", ""),
            m["fresh"], m.get("made_by", ""), prompt_link(m.get("prompt", ""))))
    out.append("\n## English pages: provenance\n")
    out.append("| Page | Made by | Prompt | Reviewed by a person |\n| --- | --- | --- | --- |")
    for rel, pv in eng:
        out.append("| [%s](%s%s) | %s | %s | %s |" % (
            rel[len("site/"):], HIST, rel, pv.get("made_by", "(not recorded)"),
            prompt_link(pv.get("prompt", "")), "yes" if pv.get("human_reviewed") == "true" else "no"))
    open(os.path.join(ROOT, "site/translations.md"), "w", encoding="utf-8").write("\n".join(out) + (foot % (MODEL, PROMPT09, HIST + "site/translations.md")))

    idx = open(os.path.join(ROOT, "provenance/index.md"), encoding="utf-8").read()
    idx = re.sub(r"\]\(prompts/", "](/provenance/prompts/", idx)
    idx = idx.replace("# AI provenance log", "# AI provenance", 1)
    idx = idx.replace("](initial-plan.md)", "](/provenance/initial-plan.md)").replace("](direction.md)", "](/provenance/direction.md)")
    pv = fmt % "AI provenance" + idx.rstrip("\n") + "\n\nEach prompt file starts with a header giving its time, the worker model and the coordinator model. Every page on this site carries a footer naming the model and linking to the prompt that produced it. Pages and media also record this in their frontmatter or in `manifest.yml` (`made_by`, `prompt`, `human_reviewed`). See [translation status](translations.md) for the per-item list.\n"
    open(os.path.join(ROOT, "site/provenance.md"), "w", encoding="utf-8").write(pv + (foot % (MODEL, PROMPT09, HIST + "site/provenance.md")))


main()
