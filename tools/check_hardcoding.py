#!/usr/bin/env python3
"""Hard-coding ratchet (PLAN-2026-12-11-DYNAMIC M0, DESIGN.md 2a).

Counts instance literals in code: registered project slugs, typed ids (O-/A-/S-/R-/F-/E-/V-/I-nnn),
/home/ paths, host:port, the site host. Compares per file and rule with tools/hardcoding-baseline.json.
Fails when a count rises or a new file gains literals; passes when counts fall.
  check_hardcoding.py            check (exit 1 on a rise)
  check_hardcoding.py --tighten  rewrite the baseline downward (never upward)
  check_hardcoding.py --init     write the baseline when none exists
  check_hardcoding.py --top N    show the N files with most literals
Allow-list: tools/hardcoding-allow.txt, lines `path  pattern  reason` (path is a prefix or glob; pattern a regex
matched against the matched literal or '*').
"""
import fnmatch, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, "tools", "hardcoding-baseline.json")
ALLOW = os.path.join(ROOT, "tools", "hardcoding-allow.txt")
CODE_EXT = {".py", ".sh", ".js", ".mjs", ".ts", ".astro", ".css"}
SKIP_DIRS = {"site", "projects", "locales", "docs", "node_modules", "_build", "dist", ".git", "__pycache__",
             "bakeoff", "fiduswriter-docker", "sources", "data", "assets", "i18n", "provenance", "dev", ".astro"}
SKIP_PREFIX = ("tests/fixtures/",)
SELF = {"tools/check_hardcoding.py"}


def slugs():
    out = set()
    try:
        txt = open(os.path.join(ROOT, "site/map/graph.yml"), encoding="utf-8").read()
    except OSError:
        return out
    for m in re.finditer(r"\{slug:\s*([A-Za-z0-9_-]+)", txt):
        if "-" in m.group(1):          # bare words (osos, qa) are too common to count
            out.add(m.group(1))
    return out


def rules():
    sl = sorted(slugs(), key=len, reverse=True)
    r = {"id": re.compile(r"(?<![A-Za-z0-9_])[OASRFEVI]-\d{2,4}(?![0-9])"),
         "home": re.compile(r"/home/[a-z]+"),
         "hostport": re.compile(r"(?:127\.0\.0\.1|localhost|\d{1,3}(?:\.\d{1,3}){3}):\d{2,5}"),
         "host": re.compile(r"ososcience\.duckdns\.org")}
    if sl:
        r["slug"] = re.compile(r"(?<![A-Za-z0-9_-])(?:" + "|".join(map(re.escape, sl)) + r")(?![A-Za-z0-9_-])")
    return r


def allowed():
    out = []
    if os.path.exists(ALLOW):
        for ln in open(ALLOW, encoding="utf-8"):
            ln = ln.strip()
            if ln and not ln.startswith("#"):
                p = re.split(r"\s{2,}|\t", ln, maxsplit=2)
                if len(p) >= 2:
                    out.append((p[0], p[1]))
    return out


def files():
    try:
        lst = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\n")
    except Exception:
        lst = [os.path.relpath(os.path.join(d, f), ROOT) for d, _, fs in os.walk(ROOT) for f in fs]
    for p in lst:
        if not p or p in SELF or p.startswith(SKIP_PREFIX) or p.startswith("tools/hardcoding-"):
            continue
        if set(p.split("/")[:-1]) & SKIP_DIRS or os.path.splitext(p)[1] not in CODE_EXT:
            continue
        if os.path.isfile(os.path.join(ROOT, p)):
            yield p


def scan():
    rs, al = rules(), allowed()
    counts, where = {}, {}
    for p in files():
        try:
            lines = open(os.path.join(ROOT, p), encoding="utf-8", errors="replace").read().split("\n")
        except OSError:
            continue
        for i, ln in enumerate(lines, 1):
            for name, rx in rs.items():
                for m in rx.finditer(ln):
                    if any(fnmatch.fnmatch(p, a) or p.startswith(a) for a, pat in al
                           if pat == "*" or re.search(pat, m.group(0))):
                        continue
                    counts.setdefault(p, {}).setdefault(name, 0)
                    counts[p][name] += 1
                    where.setdefault((p, name), []).append((i, m.group(0)))
    return counts, where


def main():
    a = sys.argv[1:]
    counts, where = scan()
    total = sum(sum(v.values()) for v in counts.values())
    if "--top" in a:
        n = int(a[a.index("--top") + 1])
    else:
        n = 8
    if "--init" in a and not os.path.exists(BASE) or "--tighten" in a:
        old = json.load(open(BASE)) if os.path.exists(BASE) else None
        new = counts
        if old:     # never raise
            new = {}
            for p, v in counts.items():
                for r, c in v.items():
                    o = old.get(p, {}).get(r)
                    if o is not None:
                        new.setdefault(p, {})[r] = min(o, c)
        json.dump(new, open(BASE, "w"), indent=1, sort_keys=True)
        open(BASE, "a").write("\n")
        print(f"hardcoding: baseline written ({sum(sum(v.values()) for v in new.values())} literals)")
        return 0
    base = json.load(open(BASE)) if os.path.exists(BASE) else {}
    bad = []
    for p, v in counts.items():
        for r, c in v.items():
            o = base.get(p, {}).get(r, 0)
            if c > o:
                new_file = p not in base
                ex = ", ".join(f"{ln}:{t}" for ln, t in where[(p, r)][-(c - o):][:5])
                bad.append(f"  {p} [{r}] {o} -> {c}{' (new file)' if new_file else ''}  lines {ex}")
    below = sum(1 for p, v in base.items() for r, c in v.items() if counts.get(p, {}).get(r, 0) < c)
    top = sorted(counts.items(), key=lambda kv: -sum(kv[1].values()))[:n]
    print(f"hardcoding: {total} literals in {len(counts)} files; top: " +
          ", ".join(f"{p} {sum(v.values())}" for p, v in top))
    if below:
        print(f"hardcoding: {below} counts fell below baseline; run --tighten to lock it in")
    if bad:
        print("hardcoding: FAIL, new instance literals in code (read them from the registry, graph or config):")
        print("\n".join(bad))
        return 1
    return 0


sys.exit(main())
