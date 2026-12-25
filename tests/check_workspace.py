"""Workspace slice 2 checks on a build.   python3 tests/check_workspace.py DIST
 - activity.json (C1) has exactly the agreed fields, counts and links only, for every paper; propose/report links only for the allow-list; WLF paper only
 - no review marks (CriticMarkup) and no thread text of the editor's review folder in the built paper pages, the copied manuscript or the activity files
 - the paper bar is linked on the reading pages and carries no Git words
"""
import json, re, sys, os
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "editor")); import proposals
dist = Path(sys.argv[1]); bad = 0
def check(n, ok, x=""):
    global bad
    print(("PASS " if ok else "FAIL ") + n + (("  " + str(x)[:300]) if x and not ok else "")); bad += (not ok)
papers = json.loads((dist / "api/papers.json").read_text())["papers"]
KEYS = {"schema_version", "slug", "version", "counts", "life", "tab_urls", "propose_url", "report_url"}
TABS = {"errors", "questions", "changes", "results", "discussion", "versions"}
for slug in papers:
    f = dist / "api/papers" / slug / "activity.json"
    check(f"{slug}: activity.json exists", f.is_file())
    if not f.is_file(): continue
    a = json.loads(f.read_text())
    check(f"{slug}: exactly the agreed fields", set(a) == KEYS and set(a["version"]) == {"number", "day", "tag", "pdf_url"} and set(a["counts"]) == TABS and all(set(v) == {"open", "total"} and all(isinstance(x, int) for x in v.values()) for v in a["counts"].values()) and set(a["life"]) == {"brought", "evidence", "doubted", "carried"}, list(a))
    strings = re.findall(r'"([^"]{0,400})"', f.read_text())
    check(f"{slug}: no names, quotes or thread text (only keys, urls, tags, days)", all(re.fullmatch(r"[A-Za-z_]+|/[\w/%.#&=\-]*|paper/[\w\-]+/v\d+|\d{4}-\d\d-\d\d|[\w\-]+", s) for s in strings), [s for s in strings if not re.fullmatch(r"[A-Za-z_]+|/[\w/%.#&=\-]*|paper/[\w\-]+/v\d+|\d{4}-\d\d-\d\d|[\w\-]+", s)][:3])
    if slug in ("wlf-propaganda", "open-science-civic-tech"):
        check(f"{slug}: editor links use only the public slug", a["propose_url"] == "/edit/#paper=" + slug and not a["report_url"])
        check(f"{slug}: public issues", a["tab_urls"]["errors"] == papers[slug]["url"] + "issues/")
    elif proposals.forbidden(slug):
        check(f"{slug}: private materials have no write links", not a["propose_url"] and not a["report_url"])
# marks and thread text
MARK = re.compile(r"\{(\+\+|--|~~|==|>>)")
hits = []
for f in list((dist / "en/papers").rglob("*")) + list((dist / "fa/papers").rglob("*")) + list((dist / "api/papers").rglob("*")):
    if f.is_file() and f.suffix in (".html", ".md", ".json") and MARK.search(f.read_text("utf-8", "replace")):
        hits.append(str(f.relative_to(dist)))
check("no review marks in the built paper pages, manuscript copy or activity files", not hits, hits)
secrets_ = set()
rd = Path(json.loads((ROOT / "editor/config.json").read_text()).get("review_dir") or ROOT.parent / "osos-review")
for d in (rd / "threads", rd / "practice-threads"):
    if d.is_dir():
        import yaml
        for y in d.rglob("*.yml"):
            try: t = (yaml.safe_load(y.read_text()) or {}).get("extra", {}).get("thread") or {}
            except Exception: continue
            for m in t.get("messages") or []:
                x = " ".join(str(m.get("text") or "").split())
                if len(x) >= 25: secrets_.add(x)
            for k in ("summary", "quote"):
                x = " ".join(str(t.get(k) or "").split())
                if len(x) >= 25 and k == "summary": secrets_.add(x)
found = []
if secrets_:
    for f in dist.rglob("*"):
        if f.is_file() and f.suffix in (".html", ".json", ".md", ".js", ".txt") and f.stat().st_size < 8_000_000:
            t = " ".join(f.read_text("utf-8", "replace").split())
            found += [str(f.relative_to(dist)) for s in secrets_ if s in t]
check(f"none of the {len(secrets_)} private thread texts of the editor appears anywhere in the build", not found, found[:3])
p = dist / "en/papers/open-science-civic-tech/index.html"
check("the reading page links the paper bar script and style, and still has its slot", p.is_file() and "paper-bar.js" in p.read_text() and 'id="paper-bar"' in p.read_text())
js = (dist / "en/_app/paper-bar.js").read_text() if (dist / "en/_app/paper-bar.js").is_file() else ""
check("the bar script is in the build and has no Git words in what it shows", bool(js) and not re.search(r"(?i)\b(commit|branch|merge|pull request)\b", js))
print("FAILED %d" % bad if bad else "all passed"); sys.exit(1 if bad else 0)
