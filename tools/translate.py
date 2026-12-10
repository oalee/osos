#!/usr/bin/env python3
"""OSOS AI translation pipeline, step 2 of DESIGN section 11 (stdlib only).

English pages -> locales/<lang>/LC_MESSAGES/<page>.po (i18n/i18n.py update) -> THIS tool -> PO with AI drafts.

  tools/translate.py export  [--lang fa] [--out batch.json] PAGE...   untranslated PO entries -> JSON batch
  tools/translate.py import  [--lang fa] [--dry-run] batch.json       translated batch -> PO (validated)
  tools/translate.py report  [--lang fa] [--json FILE]                translated and AI-draft share per page

PAGE is a path without .md, e.g. vision or proposals/wlf-labelling.

Rules (docs/DESIGN.md section 11): English is the source; a non-empty msgstr is NEVER overwritten (fuzzy entries are
left alone too); every imported entry gets the translator comment
    # AI draft: model=<model>, prompt=tools/translate.py v1, date=<date>
so it counts as an unreviewed AI draft (i18n.py stats, check-translations.py, the reader line).

Not exported (kept in English by construction): entries with no translatable words (code, URLs, IDs, math, MyST
roles, labels such as "(name)=", HTML comments). Inside exported entries the following must come back EXACTLY:
inline code, link targets, URLs, roles, math, citations, **bold** and | table | structure, line breaks at the end.
The glossary i18n/glossary/<lang>.tsv (English TAB translation) is shipped inside each batch and checked on import
(a missing glossary term is a warning, not an error).
"""
import argparse, collections, datetime, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOC = os.path.join(ROOT, "locales")
MODEL = "claude-sonnet-5-5"
PROMPT = "tools/translate.py v1"


# ---------------------------------------------------------------- PO files (minimal, lossless text edits)
def unq(lines):
    out = []
    for l in lines:
        l = l.strip()
        out.append(bytes(l[1:-1], "utf-8").decode("unicode_escape").encode("latin-1").decode("utf-8") if "\\" in l
                   else l[1:-1])
    return "".join(out)


def q(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t") + '"'


def parse_blocks(text):
    """Split a PO file into blocks (separated by blank lines). Yields dicts with line list and fields."""
    blocks = []
    for raw in re.split(r"\n\n+", text.rstrip("\n")):
        lines = raw.split("\n")
        b = dict(lines=lines, msgid=None, msgstr=None, flags="", obsolete=False)
        field, acc = None, {"msgid": [], "msgstr": []}
        for l in lines:
            if l.startswith("#~"):
                b["obsolete"] = True
            elif l.startswith("#,"):
                b["flags"] += l[2:]
            elif l.startswith("msgid_plural") or l.startswith("msgstr["):
                b["plural"] = True
            elif l.startswith("msgid "):
                field = "msgid"; acc[field].append(l[6:])
            elif l.startswith("msgstr "):
                field = "msgstr"; acc[field].append(l[7:])
            elif l.startswith('"') and field:
                acc[field].append(l)
            elif l.startswith("#|"):
                field = None
            elif l.startswith("#"):
                field = None if field else field
        if acc["msgid"]:
            b["msgid"], b["msgstr"] = unq(acc["msgid"]), unq(acc["msgstr"])
            b["tcomment"] = " ".join(l[1:].strip() for l in lines if re.match(r"# ", l) or l == "#")
        blocks.append(b)
    return blocks


def po_file(lang, page):
    return os.path.join(LOC, lang, "LC_MESSAGES", page + ".po")


def read(p):
    return open(p, encoding="utf-8").read()


def pagelist(lang):
    base = os.path.join(LOC, lang, "LC_MESSAGES")
    for d, _, fs in os.walk(base):
        for f in sorted(fs):
            if f.endswith(".po"):
                yield os.path.relpath(os.path.join(d, f), base)[:-3]


# ---------------------------------------------------------------- what is protected
CODE = re.compile(r"`[^`\n]+`")
LINK = re.compile(r"\]\(([^)\s]*)")
ROLE = re.compile(r"\{[\w:-]+\}`[^`]*`")
MATH = re.compile(r"(?<!\\)\$[^$\n]+(?<!\\)\$")
URL = re.compile(r"https?://[^\s)>\]]+")
CITE = re.compile(r"\[@[^\]]+\]")


def protected(s):
    """Multiset of everything that must survive translation unchanged."""
    c = collections.Counter()
    for rx in (CODE, ROLE, MATH, URL, CITE):
        c.update(rx.findall(s))
    c.update("](" + t for t in LINK.findall(s))
    c["**"] = s.count("**")
    c["|"] = s.count("|")
    c["]("] = s.count("](")
    c["<br>"] = len(re.findall(r"<br\s*/?>", s))
    return +c


def translatable(msgid):
    """False for code, URLs, ids, math, roles, labels, comments: nothing a translator should touch."""
    if re.fullmatch(r"\s*\([\w:.-]+\)=\s*", msgid):
        return False
    s = re.sub(r"<!--.*?-->", "", msgid, flags=re.S)
    s = ROLE.sub("", s)
    s = re.sub(r"\]\([^)]*\)", "]", s)
    s = URL.sub("", s)
    s = MATH.sub("", s)
    s = CODE.sub("", s)
    s = CITE.sub("", s)
    return bool(re.search(r"[^\W\d_]{2}", s))


def glossary(lang):
    p = os.path.join(ROOT, "i18n", "glossary", lang + ".tsv")
    g = {}
    if os.path.exists(p):
        for l in read(p).splitlines():
            if l.strip() and not l.startswith("#") and "\t" in l:
                a, b = l.split("\t", 1)
                g[a.strip()] = b.strip()
    return g


def validate(src, tr, gl=None):
    """(errors, warnings) for one translation."""
    err, warn = [], []
    if not tr.strip():
        return ["empty translation"], warn
    a, b = protected(src), protected(tr)
    if a != b:
        miss, extra = a - b, b - a
        err.append("markup/links/code differ: missing %s extra %s" % (list(miss.items())[:4], list(extra.items())[:4]))
    if src.endswith("\n") != tr.endswith("\n"):
        err.append("trailing newline differs")
    for ch in ("\n",):
        if src.count(ch) != tr.count(ch):
            err.append("line count differs")
    if re.match(r"\s*[-*+]\s", src) != re.match(r"\s*[-*+]\s", tr) or src.startswith("|") != tr.startswith("|") \
            or src.startswith(">") != tr.startswith(">"):
        err.append("leading list/table/quote marker differs")
    if "%s" in src and src.count("%s") != tr.count("%s"):
        err.append("placeholder %s differs")
    if re.search(r"\{[a-z_]+\}", src) and sorted(re.findall(r"\{[a-z_]+\}", src)) != sorted(re.findall(r"\{[a-z_]+\}", tr)):
        err.append("{placeholder} differs")
    if not re.search(r"[\u0600-\u06FF]", tr):
        err.append("no Farsi text")
    # an unmarked English island: a run of 4+ plain English words outside code/links/bold-of-names
    plain = CODE.sub("", re.sub(r"\]\([^)]*\)", "]", URL.sub("", ROLE.sub("", tr))))
    m = re.search(r"(?:\b[A-Za-z][a-z]{2,}\b[ ,]+){4,}", plain)
    if m:
        warn.append("English run: %r" % m.group(0)[:60])
    for term, fa in (gl or {}).items():
        if re.search(r"\b%s\b" % re.escape(term), src, re.I) and fa not in tr:
            warn.append("glossary: %r -> %r not used" % (term, fa))
    return err, warn


# ---------------------------------------------------------------- export
def copy_identity(copies):
    """Untranslatable entries (labels such as "(name)=", ids) get msgstr = msgid, as the existing PO files do. No AI comment:
    nothing was translated."""
    by = collections.defaultdict(list)
    for p, i in copies:
        by[p].append(i)
    for p, idx in by.items():
        parts = re.split(r"(\n\n+)", read(p).rstrip("\n"))
        blocks = parse_blocks("".join(parts))
        for i in idx:
            b = blocks[i]
            k = next(j for j, l in enumerate(b["lines"]) if l.startswith("msgstr "))
            b["lines"][k:] = ["msgstr " + q(b["msgid"])]
            parts[2 * i] = "\n".join(b["lines"])
        open(p, "w", encoding="utf-8").write("".join(parts) + "\n")


def cmd_export(a):
    gl = glossary(a.lang)
    entries, skipped, copies = [], 0, []
    for page in a.pages:
        page = page[:-3] if page.endswith(".md") else page
        p = po_file(a.lang, page)
        if not os.path.exists(p):
            sys.exit("no PO file: %s (run i18n.py update first)" % p)
        for i, b in enumerate(parse_blocks(read(p))):
            if b["msgid"] is None or not b["msgid"] or b["obsolete"] or b.get("plural"):
                continue
            if b["msgstr"].strip() or "fuzzy" in b["flags"]:
                continue
            if not translatable(b["msgid"]):
                skipped += 1
                copies.append((p, i))
                continue
            entries.append({"id": "%s#%d" % (page, i), "en": b["msgid"], "fa": ""})
    copy_identity(copies)
    used = {t: v for t, v in gl.items() if any(re.search(r"\b%s\b" % re.escape(t), e["en"], re.I) for e in entries)}
    batch = {"lang": a.lang, "model": MODEL, "prompt": PROMPT,
             "instructions": "Fill each entry's 'fa' (translation into plain, accurate %s). Keep every `code`, link target "
                             "(...), URL, {role}`..`, $math$, [@cite], ** and | and the final newline exactly. Translate link "
                             "text and bold text. Use the glossary." % a.lang,
             "glossary": used, "entries": entries}
    out = a.out or os.path.join(os.environ.get("TMPDIR", "/tmp"), "osos-batch-%s.json" % a.lang)
    json.dump(batch, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("exported %d entries (%d not translatable, skipped) -> %s" % (len(entries), skipped, out))


# ---------------------------------------------------------------- import
def put_msgstr(block, tr, note):
    lines = [l for l in block["lines"]]
    k = next(i for i, l in enumerate(lines) if l.startswith("msgstr "))
    end = k + 1
    while end < len(lines) and lines[end].startswith('"'):
        end += 1
    parts = tr.split("\n")
    if len(parts) > 1:
        body = ['msgstr ""'] + [q(x + "\n") for x in parts[:-1]] + ([q(parts[-1])] if parts[-1] else [])
    else:
        body = ["msgstr " + q(tr)]
    lines[k:end] = body
    first = next(i for i, l in enumerate(lines) if not l.startswith("# ") and l != "#")
    lines.insert(first, "# " + note)
    return "\n".join(lines)


def cmd_import(a):
    batch = json.load(open(a.batch, encoding="utf-8"))
    lang, gl = batch["lang"], batch.get("glossary", {})
    note = "AI draft: model=%s, prompt=%s, date=%s" % (batch.get("model", MODEL), batch.get("prompt", PROMPT),
                                                       datetime.date.today().isoformat())
    by_page = collections.defaultdict(list)
    for e in batch["entries"]:
        by_page[e["id"].rsplit("#", 1)[0]].append(e)
    bad, done, skipped, warns = 0, 0, 0, 0
    for page, es in by_page.items():
        p = po_file(lang, page)
        text = read(p)
        parts = re.split(r"(\n\n+)", text.rstrip("\n"))
        blocks = parse_blocks(text)
        sep_ok = len(parts) == 2 * len(blocks) - 1
        if not sep_ok:
            sys.exit("%s: block split mismatch" % p)
        for e in es:
            if not e["fa"].strip():
                skipped += 1
                continue
            i = int(e["id"].rsplit("#", 1)[1])
            b = blocks[i]
            if b["msgid"] != e["en"]:
                print("STALE %s: English changed since export" % e["id"]); bad += 1; continue
            if b["msgstr"].strip():
                print("KEEP  %s: msgstr already set, not overwritten" % e["id"]); skipped += 1; continue
            err, warn = validate(e["en"], e["fa"], gl)
            for w in warn:
                print("warn  %s: %s" % (e["id"], w)); warns += 1
            if err:
                print("ERROR %s: %s" % (e["id"], "; ".join(err))); bad += 1; continue
            parts[2 * i] = put_msgstr(b, e["fa"], note)
            blocks[i] = parse_blocks(parts[2 * i])[0]
            done += 1
        if not a.dry_run:
            open(p, "w", encoding="utf-8").write("".join(parts) + "\n")
    print("%s: %d written, %d skipped, %d errors, %d warnings" % ("dry run" if a.dry_run else "import", done, skipped, bad, warns))
    sys.exit(1 if bad else 0)


# ---------------------------------------------------------------- report
def page_stats(lang, page):
    t = f = u = ai = 0
    for b in parse_blocks(read(po_file(lang, page))):
        if b["msgid"] is None or not b["msgid"] or b["obsolete"]:
            continue
        # same counting rule as i18n.stats (is_trivial entries are not in the PO at all)
        if "fuzzy" in b["flags"]:
            f += 1
        elif b["msgstr"].strip():
            t += 1
            ai += "AI draft" in b.get("tcomment", "")
        else:
            u += 1
    return t, f, u, ai


def cmd_report(a):
    rows, tot = {}, [0, 0, 0, 0]
    print("%-52s %5s %5s %5s %5s %7s %7s" % ("page", "done", "fuzzy", "untr", "AI", "done%", "AI%"))
    for page in pagelist(a.lang):
        t, f, u, ai = page_stats(a.lang, page)
        n = t + f + u
        if not n:
            continue
        rows[page] = {"translated": t, "fuzzy": f, "untranslated": u, "ai_draft": ai, "total": n,
                      "translated_pct": round(100 * t / n), "ai_draft_pct": round(100 * ai / n)}
        print("%-52s %5d %5d %5d %5d %6d%% %6d%%" % (page, t, f, u, ai, round(100 * t / n), round(100 * ai / n)))
        tot = [x + y for x, y in zip(tot, (t, f, u, ai))]
    print("TOTAL translated=%d fuzzy=%d untranslated=%d ai_draft=%d (fuzzy+untranslated=%d)" % (tot[0], tot[1], tot[2], tot[3], tot[1] + tot[2]))
    if a.json:
        json.dump(rows, open(a.json, "w"), indent=1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    e = sp.add_parser("export"); e.add_argument("pages", nargs="+"); e.add_argument("--lang", default="fa"); e.add_argument("--out")
    i = sp.add_parser("import"); i.add_argument("batch"); i.add_argument("--dry-run", action="store_true")
    r = sp.add_parser("report"); r.add_argument("--lang", default="fa"); r.add_argument("--json")
    a = ap.parse_args()
    {"export": cmd_export, "import": cmd_import, "report": cmd_report}[a.cmd](a)


if __name__ == "__main__":
    main()
