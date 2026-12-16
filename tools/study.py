#!/usr/bin/env python3
"""A research project's study/ folder (docs/DESIGN-2026-12-12-PROJECTS.md sections 4 and 6; tickets P5 and P6).

  study.py check [slug-or-folder ...]   validate study/ of every project that has one (default: all), exit 1 on a problem
  study.py states [slug]                print the computed state of each finding and step

The folder holds journey.yml, dataset.yml, method.yml, findings.yml, runs/<id>.yml and CHANGELOG.md. This module loads them,
computes what the page shows (finding states, step states, stale marks, section 6.2: never typed) and checks them:
  - the schema, the release classes, the references between files;
  - every quote is word for word on the method page; every number sits in the paragraph (or page section) the entry names;
  - nothing private: no @, no Persian text, no path of a private output; no number about one account.
Paragraph numbers are those of /en/print/ (as in tools/check_case.py): the print page of the running build is the source.
Stdlib + PyYAML."""
import glob, html, json, os, re, sys
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RELEASES = ("private", "public_totals", "public")
CHECKS = ("unchecked", "accurate", "not_accurate")
JOURNEY = ("done", "now", "next")
CHECK_KINDS = ("context", "error", "possible-error", "proof-needed")
FILES = ("journey.yml", "dataset.yml", "method.yml", "findings.yml", "paper.yml", "help.yml", "checks.yml")
PERSIAN = re.compile("[؀-ۿ]")
NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")

STATE_WORDS = {   # the five states of a finding (design 4.3); the page shows these words
    "thesis": "From the thesis, not run again", "same": "Run again, same result", "changed": "Run again, changed",
    "recheck": "Needs re-checking", "withdrawn": "Withdrawn"}
AI_UNCHECKED = "AI summary, the author has not checked it"


def study_dir(slug):
    return os.path.join(ROOT, "site", "projects", slug, "study")


def _yaml(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def load(path):
    """the study folder as one dict, or None when there is none. `path` is the folder or a project slug."""
    d = path if os.path.isdir(path) else study_dir(path)
    if not os.path.isdir(d):
        return None
    s = {"dir": d}
    for f in FILES:
        p = os.path.join(d, f)
        s[f[:-4]] = _yaml(p) if os.path.exists(p) else None
    s["runs"] = {}
    for p in sorted(glob.glob(os.path.join(d, "runs", "*.yml"))):
        r = _yaml(p) or {}
        s["runs"][r.get("id") or os.path.basename(p)[:-4]] = r
    cl = os.path.join(d, "CHANGELOG.md")
    s["changelog"] = ""
    if os.path.exists(cl):
        with open(cl, encoding="utf-8") as f:
            s["changelog"] = f.read()
    return s


# ---- computed states (design 6.2) --------------------------------------------------------------------------------------------

def version_order(s):
    return [v["id"] for v in (s.get("method") or {}).get("versions") or []]


def step_map(s):
    return {x["id"]: x for x in (s.get("method") or {}).get("steps") or []}


def thesis_run(s):
    """id of the run that stands for the thesis computations (`thesis: true` in its file), or None"""
    return next((i for i, r in s["runs"].items() if r.get("thesis")), None)


def finding_state(f, s):
    """(key, reason): one of thesis, same, changed, recheck, withdrawn. Rules in the order of design 6.2."""
    if f.get("withdrawn"):
        return "withdrawn", str(f["withdrawn"])
    order, steps = version_order(s), step_map(s)
    fm = order.index(f["method"]) if f.get("method") in order else -1
    for sid in f.get("rests_on") or []:
        st = steps.get(sid)
        if not st:
            continue
        if st.get("version") in order and order.index(st["version"]) > fm:
            return "recheck", f"step \"{st['title']}\" is at a newer method version ({st['version']})"
        if st.get("last_run") and st["last_run"] != f.get("run"):
            return "recheck", f"step \"{st['title']}\" has a newer run ({st['last_run']})"
    if f.get("run") == thesis_run(s):
        return "thesis", ""
    if f.get("previous_numbers") and f["previous_numbers"] != f.get("numbers"):
        return "changed", ""
    return "same", ""


def finding_states(s):
    return {f["id"]: finding_state(f, s) for f in s.get("findings") or []}


def part_marks(part, s):
    """what a summary block (a part of case.yml with `uses_findings`) says about itself: 'recheck' when any finding it uses is in
    state recheck; 'stale' when it lists no finding while it carries numbers is left to check_case. None when fine."""
    st = finding_states(s)
    used = part.get("uses_findings") or []
    if any(st.get(i, ("",))[0] == "recheck" for i in used):
        return "recheck"
    return None


def step_status(st, s):
    """(thesis words, revision key, revision words) of a pipeline step: unchanged | changing | changed | rerun"""
    m = s["method"]
    order = version_order(s)
    todo = [c["n"] for c in m.get("planned_changes") or [] if c["n"] in (st.get("planned") or []) and c.get("state") != "done"]
    ver = next((v for v in m["versions"] if v["id"] == st.get("version")), {})
    if st.get("version") != order[0]:
        return "done in 2023", "changed", f"changed in {ver.get('title') or st['version']}"
    run = s["runs"].get(st.get("last_run"))
    if run and not run.get("thesis"):
        return "done in 2023", "rerun", f"run again, {run.get('date')}"
    if todo:
        return "done in 2023", "changing", f"changing: {len(todo)} planned"
    return "done in 2023", "unchanged", "unchanged"


def planned_counts(s):
    ch = (s.get("method") or {}).get("planned_changes") or []
    return len(ch), sum(1 for c in ch if c.get("state") == "done")


def whose(block):
    """(key, words) of the author's check on one AI-written block; the three states of the design and no fourth"""
    c = (block or {}).get("author_check") or {}
    st = c.get("state", "unchecked")
    if st == "accurate":
        return "accurate", f"Checked by the author on {c.get('date')}" if c.get("date") else "Checked by the author"
    if st == "not_accurate":
        return "not_accurate", "The author says this summary is not accurate" + (f": {c['note']}" if c.get("note") else "")
    return "unchecked", AI_UNCHECKED


# ---- sources for the checks ---------------------------------------------------------------------------------------------------

def paragraphs(dist=None):
    """paragraph number -> text, from the print page of the running build (as tools/check_case.py reads it); {} when absent"""
    dist = dist or os.environ.get("OSOS_DIST") or os.path.join(ROOT, "site/_build/staging/html")
    p = os.environ.get("CHECK_PRINT") or os.path.join(dist, "en/print/index.html")
    out = {}
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            raw = f.read()
        for m in re.finditer(r'<p[^>]*data-pn="([A\d]+\.\d+)"[^>]*>(.*?)</p>', raw, re.S):
            out[m.group(1)] = html.unescape(re.sub(r"<[^>]+>", "", m.group(2)))
    return out


def _squash(t):
    return re.sub(r"\s+", " ", t).strip()


def md_sections(text):
    """heading id (as MyST makes it: lower case, words joined by hyphens) -> section text without markup"""
    out, cur, buf = {}, None, []
    for line in text.splitlines():
        m = re.match(r"#{1,6}\s+(.*)", line)
        if m:
            if cur:
                out[cur] = _squash(" ".join(buf))
            cur = re.sub(r"[^a-z0-9]+", "-", m.group(1).lower()).strip("-")
            buf = []
        elif cur:
            buf.append(line)
    if cur:
        out[cur] = _squash(" ".join(buf))
    return out


def page_text(d, name):
    for base in (os.path.dirname(d), os.path.join(os.path.dirname(d), "paper")):
        p = os.path.join(base, name + ".md")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                return f.read()
    return None


def numbers_in(text):
    return [n.rstrip(".,") for n in NUM.findall(text or "")]


def has_number(n, source):
    return re.search(r"(?<![\d.,])" + re.escape(n) + r"(?![\d]|[.,]\d)", source) is not None


# ---- the check --------------------------------------------------------------------------------------------------------------

def check(s, paras=None):
    """list of problems of one loaded study; empty when it passes. `paras` = paragraph map (default: the build's print page)"""
    errs = []
    e = errs.append
    d = s["dir"]
    for f in FILES:
        if s.get(f[:-4]) is None:
            e(f"{f}: missing")
    if errs:
        return errs
    paras = paragraphs() if paras is None else paras
    if not paras:
        print("  note: no print page found, paragraph numbers are not checked (build the site first)")
    m, ds, j = s["method"], s["dataset"], s["journey"]
    findings = s["findings"]

    def author_check(tag, b):
        c = (b or {}).get("author_check")
        if not isinstance(c, dict) or c.get("state") not in CHECKS:
            e(f"{tag}: author_check.state must be one of {CHECKS}")
        elif c["state"] != "unchecked" and not c.get("date"):
            e(f"{tag}: a checked entry needs the date of the check")

    def para_text(tag, ref):
        if not paras:
            return None
        if str(ref) not in paras:
            e(f"{tag}: paragraph {ref} is not in the paper")
            return None
        return paras[str(ref)]

    # versions, planned changes
    order = version_order(s)
    if not order:
        e("method.yml: no versions")
    thesis = thesis_run(s)
    if not thesis:
        e("runs: no run is marked thesis: true")
    pages = sorted({(x.get("quote") or {}).get("from") for x in m["steps"]} - {None})   # the page the steps quote (the method page)
    method_md = page_text(d, pages[0]) if len(pages) == 1 else None
    nums = [c.get("n") for c in m.get("planned_changes") or []]
    if nums != list(range(1, len(nums) + 1)):
        e("method.yml: planned_changes must be numbered 1..n")
    mapped = {n for st in m["steps"] for n in st.get("planned") or []}
    for n in nums:
        if n not in mapped:
            e(f"method.yml: planned change {n} is not mapped to any step")
    for c in m.get("planned_changes") or []:
        if c.get("state") not in ("planned", "done"):
            e(f"method.yml: planned change {c.get('n')}: state must be planned or done")
    if method_md is not None:
        listed = re.findall(r"^\d+\.\s+(.*)$", method_md.split("## Planned revisions")[-1], re.M)
        for c in m.get("planned_changes") or []:
            if c["n"] - 1 >= len(listed) or _squash(c["text"]) != _squash(listed[c["n"] - 1]):
                e(f"method.yml: planned change {c['n']} is not word for word the method page's item {c['n']}")
        if len(listed) != len(nums):
            e(f"method.yml: the method page lists {len(listed)} planned revisions, the file {len(nums)}")
        secs = md_sections(method_md)
    else:
        secs = {}
        e("the page the steps quote is not beside study/ (or the steps quote more than one page): quotes cannot be checked")

    # steps
    ids = [x["id"] for x in m["steps"]]
    if len(set(ids)) != len(ids):
        e("method.yml: step ids are not unique")
    for st in m["steps"]:
        tag = f"method.yml step {st.get('id')}"
        for k in ("id", "title", "quote", "version", "last_run", "produces"):
            if k not in st:
                e(f"{tag}: missing {k}")
        if st.get("version") not in order:
            e(f"{tag}: unknown version {st.get('version')}")
        if st.get("last_run") not in s["runs"]:
            e(f"{tag}: unknown run {st.get('last_run')}")
        for n in st.get("planned") or []:
            if n not in nums:
                e(f"{tag}: planned change {n} does not exist")
        for p in st.get("produces") or []:
            if p.get("release") not in RELEASES:
                e(f"{tag}: release class of \"{p.get('what')}\" must be one of {RELEASES}")
        q = st.get("quote") or {}
        if secs:
            sec = secs.get(q.get("anchor"))
            if sec is None:
                e(f"{tag}: anchor {q.get('anchor')} is not a heading of the method page")
            elif _squash(q.get("text", "")) not in sec:
                e(f"{tag}: the quote is not word for word in section {q.get('anchor')}")
        for r in st.get("paper") or []:
            para_text(tag, r)
        author_check(tag, st)

    if len(m.get("shelf") or []) != 6:
        e("method.yml: the shelf has six kinds (code, environment, intermediate outputs, models, figures, tables)")
    for x in m.get("shelf") or []:
        if not (x.get("id") and x.get("title") and x.get("there") and x.get("missing")):
            e(f"method.yml shelf {x.get('id')}: needs title, there, missing")
    if [x.get("id") for x in m.get("reproducibility") or []] != ["public", "runs", "redone"]:
        e("method.yml: reproducibility must list public, runs, redone, in that order")
    if "{ch}" not in str(m.get("paper_link", "")) or "{n}" not in str(m.get("paper_link", "")):
        e("method.yml: paper_link must hold {ch} and {n}")
    # runs
    for rid, r in s["runs"].items():
        tag = f"runs/{rid}"
        if r.get("method") not in order:
            e(f"{tag}: unknown method version {r.get('method')}")
        for sid in r.get("steps") or []:
            if sid not in ids:
                e(f"{tag}: unknown step {sid}")
        if "record_kept" not in r:
            e(f"{tag}: record_kept (true or false) is required")
        for o in r.get("outputs") or []:
            if o.get("release") not in RELEASES:
                e(f"{tag}: output release class must be one of {RELEASES}")
            if o.get("release") == "private" and o.get("path"):
                e(f"{tag}: a private output must not carry a path")
            if o.get("release") != "private":
                if not o.get("path") or not o.get("sha256"):
                    e(f"{tag}: a public output needs path and sha256")
                elif ".." in o["path"] or o["path"].startswith("/") or not o["path"].startswith("outputs/"):
                    e(f"{tag}: public outputs live under outputs/, not {o['path']}")
        author_check(tag, r)

    # findings
    fids = [f["id"] for f in findings]
    if len(set(fids)) != len(fids):
        e("findings.yml: ids are not unique")
    for f in findings:
        tag = f"findings.yml {f.get('id')}"
        if f.get("relates") not in ("what", "shape"):
            e(f"{tag}: relates must be what (what the propaganda was) or shape (how it seemed to shape the conversation)")
        for k in ("id", "statement", "numbers", "paper", "rests_on", "method", "run", "made_by"):
            if not f.get(k):
                e(f"{tag}: missing {k}")
        if f.get("method") not in order:
            e(f"{tag}: unknown method version")
        if f.get("run") not in s["runs"]:
            e(f"{tag}: unknown run")
        for sid in f.get("rests_on") or []:
            if sid not in ids:
                e(f"{tag}: rests on unknown step {sid}")
        pt = para_text(tag, f.get("paper"))
        for r in f.get("also_paper") or []:
            para_text(tag, r)
        if pt:
            for n in numbers_in(f.get("numbers", "")):
                if not has_number(n, pt):
                    e(f"{tag}: number {n} is not in paragraph {f['paper']}")
        author_check(tag, f)

    # paper chapters and help cards
    ch = s["paper"].get("chapters") or []
    if [c.get("n") for c in ch] != list(range(1, 9)):
        e("paper.yml: eight chapters, numbered 1 to 8")
    for c in ch:
        if c.get("state") not in ("as_converted", "being_revised", "revised_v1"):
            e(f"paper.yml chapter {c.get('n')}: state must be as_converted, being_revised or revised_v1")
        if not os.path.exists(os.path.join(os.path.dirname(d), c.get("page", "-") + ".md")) and not os.path.exists(os.path.join(os.path.dirname(d), "paper", c.get("page", "-") + ".md")):
            e(f"paper.yml chapter {c.get('n')}: no page {c.get('page')}")
    hc = s["help"].get("cards") or []
    if len(hc) != 6:
        e("help.yml: six cards")
    for c in hc:
        if c.get("kind") not in ("remark", "wrong", "build"):
            e(f"help.yml {c.get('id')}: kind must be remark, wrong or build")
        if not (c.get("who") and c.get("ask") and c.get("source")):
            e(f"help.yml {c.get('id')}: needs who, ask and source")
    for x in (s["paper"], s["help"]):
        author_check("paper.yml/help.yml", x)

    # checks.yml (optional): what must be corrected or proven before the paper
    ck = s.get("checks")
    if ck:
        author_check("checks.yml", ck)
        seen = set()
        for c in ck.get("checks") or []:
            i = c.get("id")
            if i in seen:
                e(f"checks.yml {i}: duplicate id")
            seen.add(i)
            if c.get("kind") not in CHECK_KINDS:
                e(f"checks.yml {i}: kind must be one of {CHECK_KINDS}")
            if c.get("state") not in ("open", "settled"):
                e(f"checks.yml {i}: state must be open or settled")
            for k in ("text", "appears", "settle", "source"):
                if not c.get(k):
                    e(f"checks.yml {i}: needs {k}")
            lt = c.get("latex") or {}
            if str(c.get("source", "")).startswith("a reviewer"):   # promoted from the editor (tools/raise.py): placed in the paper, not in the thesis source
                if not (c.get("paper") or {}).get("file"):
                    e(f"checks.yml {i}: a promoted check needs paper: file and anchor")
            elif not (lt.get("file") and lt.get("lines") and lt.get("commit")):
                e(f"checks.yml {i}: latex needs file, lines and commit")
            if "fixed_by" not in c:
                e(f"checks.yml {i}: fixed_by must be there (empty until a commit fixes it)")

    # journey
    js = j.get("steps") or []
    if sum(1 for x in js if x.get("state") == "now") != 1:
        e("journey.yml: exactly one step must be \"now\"")
    for x in js:
        if x.get("state") not in JOURNEY:
            e(f"journey.yml {x.get('id')}: state must be one of {JOURNEY}")
    seq = [x["state"] for x in js]
    if seq != sorted(seq, key=JOURNEY.index):
        e("journey.yml: steps must run done, now, next in order")
    author_check("journey.yml", j)

    # dataset
    for t in ds.get("tiles") or []:
        tag = f"dataset.yml tile {t.get('id')}"
        if not t.get("exact") or abs(t.get("round", 0) - t["exact"]) > 0.01 * t["exact"]:
            e(f"{tag}: round must be within 1% of exact")
        pt = para_text(tag, t.get("paper"))
        if pt and not has_number(f"{t['exact']:,}", pt):
            e(f"{tag}: {t['exact']:,} is not in paragraph {t['paper']}")
    for x in ds.get("timeline") or []:
        pt = para_text(f"dataset.yml timeline {x.get('id')}", x.get("paper"))
        if pt:
            for n in numbers_in(x.get("when", "")):
                if not has_number(n, pt):
                    e(f"dataset.yml timeline {x.get('id')}: number {n} is not in paragraph {x['paper']}")
    if len(ds.get("rows") or []) != 9:
        e(f"dataset.yml: the card has {len(ds.get('rows') or [])} rows, expected 9")
    mg = ds.get("min_group_size", "absent")
    if mg == "absent" or not (mg is None or (isinstance(mg, int) and mg > 0)):
        e("dataset.yml: min_group_size must be null (not set yet) or a whole number")
    for r in ds.get("rows") or []:
        tag = f"dataset.yml row {r.get('id')}"
        if not r.get("shows") and not r.get("simple"):
            e(f"{tag}: needs simple or shows")
        if r.get("shows") and r["shows"] not in ("not set yet", "not stated yet"):
            e(f"{tag}: shows must be \"not set yet\" or \"not stated yet\"")
        src = []
        for ref in r.get("paper") or []:
            t = para_text(tag, ref)
            if t:
                src.append(t)
        for pg in r.get("page") or []:
            raw = page_text(d, pg["from"])
            sec = md_sections(raw).get(pg["anchor"]) if raw else None
            if sec is None:
                e(f"{tag}: page {pg.get('from')}#{pg.get('anchor')} not found")
            else:
                src.append(sec)
        text = " ".join(str(r.get(k) or "") for k in ("simple", "detail"))
        if text.strip() and not src and r.get("paper") is None and r.get("page") is None:
            e(f"{tag}: names no paragraph or page it rests on")
        rounds = {f"{t['round']:,}" for t in ds.get("tiles") or []}   # a rounded figure is checked on the tile (within 1%)
        for n in numbers_in(text):
            if n not in rounds and src and not any(has_number(n, t) for t in src):
                e(f"{tag}: number {n} is not at the paragraph or page it names")
        author_check(tag, ds)
        if r.get("link") and not str(r["link"].get("href", "")).startswith("/"):
            e(f"{tag}: link must stay on this site")

    # release classes of the whole folder: nothing private in the files (design 4.4 "never on this card")
    for p in sorted(glob.glob(os.path.join(d, "**", "*"), recursive=True)):
        if not os.path.isfile(p):
            continue
        with open(p, encoding="utf-8") as fh:
            txt = fh.read()
        rel = os.path.relpath(p, d)
        if "@" in txt:
            e(f"{rel}: contains @ (a handle or an address)")
        if PERSIAN.search(txt):
            e(f"{rel}: contains Persian text (a post or a name); the files hold no post text")
        if re.search(r"https?://(twitter|x)\.com", txt):
            e(f"{rel}: links to an account or a post")
    return errs


def main(argv):
    if not argv or argv[0] not in ("check", "states"):
        print(__doc__)
        return 2
    cmd, targets = argv[0], argv[1:]
    if not targets:
        targets = [os.path.basename(os.path.dirname(p)) for p in sorted(glob.glob(os.path.join(ROOT, "site/projects/*/study")))]
    bad = 0
    for t in targets:
        s = load(t)
        if s is None:
            print(f"{t}: no study folder")
            continue
        if cmd == "check":
            errs = check(s)
            print(f"{t}: {'PASS' if not errs else 'FAIL'}")
            for x in errs:
                print(" -", x)
            bad += bool(errs)
        else:
            for fid, (k, why) in finding_states(s).items():
                print(f"{fid}: {STATE_WORDS[k]} {why}")
            for st in s["method"]["steps"]:
                print(f"step {st['id']}: {step_status(st, s)[2]}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
