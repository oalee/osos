#!/usr/bin/env python3
"""Check translations and derived media against their sources (stdlib only).

Recomputes the sha256 (first 12 hex chars) of each English source and compares
it with the source_hash recorded in the Farsi page or media manifest entry.
Prints a table and writes the public pages site/translations.md and
site/provenance.md.

  python3 check-translations.py          check and write the pages
  python3 check-translations.py --init   first fill in source_hash where it is TBD
"""
import glob, hashlib, os, re, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
HIST = "http://127.0.0.1:3001/osos/osos/commits/branch/main/"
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


def init_hashes():
    for p in glob.glob(os.path.join(ROOT, "site-fa", "*.md")):
        s = open(p, encoding="utf-8").read()
        if "source_hash: TBD" in s:
            src = re.search(r"translation:\n(?:[ \t].*\n)*?[ \t]+source: (\S+)", s).group(1)
            s = s.replace("source_hash: TBD", "source_hash: " + h(src))
            open(p, "w", encoding="utf-8").write(s)
    mp = os.path.join(ROOT, "site/projects/osos/media/manifest.yml")
    s = open(mp, encoding="utf-8").read()
    if "source_hash: TBD" in s:
        s = s.replace("source_hash: TBD", "source_hash: " + h("osos-project-0.md"))
        open(mp, "w", encoding="utf-8").write(s)


def prompt_link(prompt):
    if not prompt:
        return ""
    n = re.match(r"provenance/prompts/(\d+)", prompt)
    return "[prompt %s](/%s)" % (n.group(1) if n else "?", prompt)


def fresh(recorded, src):
    if not os.path.exists(os.path.join(ROOT, src)):
        return "SOURCE MISSING"
    return "up to date" if recorded == h(src) else "OUTDATED"


def main():
    if "--init" in sys.argv:
        init_hashes()
    rows = []
    for p in sorted(glob.glob(os.path.join(ROOT, "site-fa", "*.md"))):
        rel = os.path.relpath(p, ROOT)
        fm = frontmatter(rel)
        t, pv = fm.get("translation", {}), fm.get("provenance", {})
        rows.append(dict(
            page=rel, source=t.get("source", ""), status=t.get("status", "?"),
            by=t.get("translated_by", ""), rev=t.get("reviewed_by", "") or "(nobody yet)",
            fresh=fresh(t.get("source_hash"), t.get("source", "")),
            made=pv.get("made_by", ""), prompt=pv.get("prompt", "")))
    media = []
    for m in manifest("site/projects/osos/media/manifest.yml"):
        m["fresh"] = fresh(m.get("source_hash"), m.get("source", ""))
        media.append(m)
    eng = []
    for p in sorted(glob.glob(os.path.join(ROOT, "site", "**", "*.md"), recursive=True)):
        rel = os.path.relpath(p, ROOT)
        if "/media/" in rel or "/provenance/" in rel or rel.endswith("README.md"):
            continue
        pv = frontmatter(rel).get("provenance", {})
        eng.append((rel, pv))

    print("%-42s %-14s %s" % ("page", "status", "freshness"))
    for r in rows:
        print("%-42s %-14s %s" % (r["page"], r["status"], r["fresh"]))
    print("\n%-40s %-14s %s" % ("media", "status", "freshness"))
    for m in media:
        print("%-40s %-14s %s" % (m["file"], m.get("status", "?"), m["fresh"]))
    bad = [r for r in rows if r["fresh"] != "up to date"] + [m for m in media if m["fresh"] != "up to date"]
    print("\n%d item(s) not up to date" % len(bad))

    foot = ("\n<!-- provenance-footer -->\n---\n\n*Made with AI (model %s) from [prompt 09](/%s) "
            "by the script check-translations.py · not yet reviewed by a person · "
            "[history](%s) · [AI provenance](provenance.md)*\n")
    fmt = ("---\ntitle: %s\noptions:\n  provenance:\n    made_by: \"AI: " + MODEL + ", coordinated by claude-opus-5-5\"\n"
           "    prompt: " + PROMPT09 + "\n    source: check-translations.py\n    human_reviewed: false\n---\n\n")

    out = [fmt % "Translation status"]
    out.append("# Translation status\n")
    out.append("Every translation records which version of its English source it came from (a short hash of the source file), who made it and who reviewed it. When the English source changes, the translation is marked **OUTDATED**. This page is generated by `check-translations.py` on every build. Status values: `pending` (stub, not yet translated), `machine-draft`, `in-review`, `reviewed`. See also [how it works](how-it-works.md) and the [AI provenance](provenance.md) page.\n")
    out.append("## Farsi pages\n")
    out.append("| Farsi page | English source | Status | Made by | Reviewed by | Freshness | Provenance |\n| --- | --- | --- | --- | --- | --- | --- |")
    for r in rows:
        out.append("| [%s](%s%s) | `%s` | %s | %s | %s | %s | %s |" % (
            os.path.basename(r["page"]), HIST, r["page"], r["source"], r["status"], r["by"], r["rev"],
            r["fresh"], prompt_link(r["prompt"])))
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
    pv = fmt % "AI provenance" + idx.rstrip("\n") + "\n\nEach prompt file starts with a header giving its time, the worker model and the coordinator model. Every page on this site carries a footer naming the model and linking to the prompt that produced it. Pages and media also record this in their frontmatter or in `manifest.yml` (`made_by`, `prompt`, `human_reviewed`). See [translation status](translations.md) for the per-item list.\n"
    open(os.path.join(ROOT, "site/provenance.md"), "w", encoding="utf-8").write(pv + (foot % (MODEL, PROMPT09, HIST + "site/provenance.md")))


main()
