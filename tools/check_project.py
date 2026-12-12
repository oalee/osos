#!/usr/bin/env python3
"""Check the package of a project (docs/PLAN-2026-12-11-DELIVERABLES.md B3).

  check_project.py <slug> [--strict] [--json]
  check_project.py --all [--json | --markdown]
  check_project.py <slug> --chain [--check]     write (or verify) the block between <!-- package:chain --> and <!-- /package -->

Per part: ok, placeholder (front matter placeholder: true) or missing. Exit 1 when a required part is missing, the proposal's
`answers` is empty or names a record that does not exist (or is an issue), a deliverable's `meets` ref is in neither `answers`
nor `answers_indirectly`, deliverables.py check fails, or a part is not in the mirror paths (projects/repos.yml).
Placeholders are counted and fail only with --strict. Accepted refs: problem/<id> (site/problems/), requirement/<id>
(site/requirements/), <scope>/P-nnn of kind problem (site/map/graph.yml), story/<id> (dev/stories.yml), goal/<id or 1-9>.
`answers` are the direct links; `answers_indirectly` a distinct relation ("also helps against").
"""
import fnmatch, json, os, re, sys
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import deliverables as D  # noqa: E402

ROOT = D.ROOT
PROJECTS = D.PROJECTS
PARTS = [  # key, label, required
    ("home", "Home", True), ("proposal", "Proposal", True), ("idea", "Explanation, 30 seconds", True), ("1min", "Explanation, 1 minute", True),
    ("explanation", "Explanation, 5 minutes", True), ("details", "Details", True), ("records", "Records", True),
    ("references", "Citations", True), ("deliverables", "Deliverables", True), ("finances", "Finances", True), ("provenance", "Provenance", True)]


def part_path(slug, key):
    d = os.path.join("site", "projects", slug)
    if key == "home":
        return f"{d}/{slug}.md"
    if key == "proposal":
        return os.path.relpath(D.proposal_file(slug), ROOT)
    if key in ("idea", "1min", "explanation", "details", "records"):
        return f"{d}/{slug}-{key}.md"
    return {"references": f"{d}/references.bib", "deliverables": f"{d}/deliverables.yml", "finances": f"site/finances/{slug}.yml",
            "provenance": f"{d}/provenance.yml"}[key]


def graph():
    return yaml.load(open(os.path.join(ROOT, "site", "map", "graph.yml"), encoding="utf-8").read(), Loader=D._Loader) or {}


def resolve(ref, g):
    """None when fine, else a reason"""
    kind, _, rid = str(ref).partition("/")
    if kind == "problem":
        return None if os.path.exists(os.path.join(ROOT, "site", "problems", rid + ".yml")) else f"{ref}: no file site/problems/{rid}.yml"
    if kind == "requirement":
        return None if os.path.exists(os.path.join(ROOT, "site", "requirements", rid + ".yml")) else f"{ref}: no file site/requirements/{rid}.yml"
    if kind == "goal":
        if rid.isdigit():
            return None if 1 <= int(rid) <= 9 else f"{ref}: VISION section 3 has goals 1 to 9"
        return None if any(x.get("id") == rid for x in g.get("goals") or []) else f"{ref}: no such goal in the graph"
    if kind == "story":
        try:
            s = yaml.load(open(os.path.join(ROOT, "dev", "stories.yml"), encoding="utf-8").read(), Loader=D._Loader) or []
            s = s.get("stories", s) if isinstance(s, dict) else s
            return None if any(x.get("id") == rid for x in s) else f"{ref}: no such story"
        except OSError:
            return f"{ref}: dev/stories.yml not found"
    rec = next((r for r in g.get("records") or [] if f"{r.get('scope')}/{r.get('id')}" == ref), None)
    if rec is None:
        return f"{ref}: unknown record"
    if rec.get("kind") == "issue":
        return f"{ref}: is an issue (a platform or code problem), not a problem of the world"
    if rec.get("kind") != "problem":
        return f"{ref}: is a {rec.get('kind')}, not a problem"
    return None


def in_mirror(slug, rel, repos):
    cfg = repos.get(slug)
    if cfg is None:
        return True   # no mirror configured for this project
    for pat in cfg.get("paths") or []:
        if rel == pat.rstrip("/") or rel.startswith(pat.rstrip("/") + "/") or fnmatch.fnmatch(rel, pat):
            return not any(fnmatch.fnmatch(rel, x) for x in cfg.get("exclude") or [])
    return False


def is_placeholder(f):
    return bool(D.front_matter(f).get("placeholder")) if f.endswith(".md") else False


def check(slug, strict=False):
    g = graph()
    repos = yaml.safe_load(open(os.path.join(ROOT, "projects", "repos.yml"), encoding="utf-8")) or {}
    res = {"slug": slug, "parts": {}, "errors": [], "placeholders": 0}
    for key, label, req in PARTS:
        rel = part_path(slug, key)
        f = os.path.join(ROOT, rel)
        st = "missing" if not os.path.exists(f) else ("placeholder" if is_placeholder(f) else "ok")
        res["parts"][key] = {"label": label, "file": rel, "status": st}
        if st == "placeholder":
            res["placeholders"] += 1
            if strict:
                res["errors"].append(f"{label}: placeholder")
        if st == "missing" and req:
            res["errors"].append(f"{label}: missing ({rel})")
        if st != "missing" and not in_mirror(slug, rel, repos):
            res["errors"].append(f"{label}: {rel} is not in the mirror paths of projects/repos.yml")
    direct, indirect = D.answers(slug), D.answers(slug, "answers_indirectly")
    if not direct:
        res["errors"].append("Proposal: `answers` is empty (which problem or requirement does it answer?)")
    for ref, _ in direct + indirect:
        why = resolve(ref, g)
        if why:
            res["errors"].append("Proposal answers " + why)
    allowed = {r for r, _ in direct + indirect}
    for it in D.load(slug):
        if not [m for m in it["meets"] if m.get("ref") in allowed]:
            res["errors"].append(f"Deliverable {it['id']}: no `meets` ref inside the proposal's answers")
    res["errors"] += D.check(slug)
    import study   # a research project's study/ folder (design 4.x, ticket P5): schema, release classes, quotes, numbers, nothing private
    st = study.load(slug)
    if st is not None:
        res["errors"] += ["study/: " + x for x in study.check(st)]
    res["answers"] = [r for r, _ in direct]
    res["answers_indirectly"] = [r for r, _ in indirect]
    res["deliverables"] = {"total": len(D.load(slug)), "approved": D.counts(D.load(slug))[0]}
    return res


def show(r):
    out = [f"{r['slug']}: " + ("FAIL" if r["errors"] else "ok") + f" ({r['placeholders']} placeholders)"]
    for k, p in r["parts"].items():
        out.append(f"  {p['label']:<26}{p['status']:<12}{p['file']}")
    out += ["  error: " + e for e in r["errors"]]
    return "\n".join(out)


def chain_text(slug):
    r = check(slug)
    d, ind = D.answers(slug), D.answers(slug, "answers_indirectly")
    n, k = r["deliverables"]["total"], r["deliverables"]["approved"]
    names = " · ".join(D.record_title(a, slug) for a, _ in d) or "not linked yet"
    L = ["## How this project is built", "",
         f"**Problem or requirement:** {names}" + (" → **Proposal** → " if True else "") + f"{n} deliverables, {k} approved by a person."]
    if ind:
        L += ["", "**Also helps against:** " + " · ".join(D.record_title(a, slug) for a, _ in ind) + " (an indirect link)."]
    L += [""]
    for key, p in r["parts"].items():
        if key in ("home",):
            continue
        base = os.path.join("site", "projects", slug)
        rel = os.path.relpath(os.path.join(ROOT, p["file"]), os.path.join(ROOT, base))
        if p["status"] == "ok" and p["file"].endswith(".md") and os.path.dirname(p["file"]) == base:
            L.append(f"- {p['label']}: [{os.path.basename(p['file'])[:-3]}]({rel})")
        elif p["status"] == "ok":
            L.append(f"- {p['label']}: `{p['file']}`")
        else:
            L.append(f"- {p['label']}: not written yet")
    return "\n".join(L) + "\n"


CHAIN = re.compile(r"(<!-- package:chain -->\n)(.*?)(<!-- /package -->)", re.S)


def do_chain(slug, check_only):
    f = os.path.join(PROJECTS, slug, slug + ".md")
    t = open(f, encoding="utf-8").read()
    if not CHAIN.search(t):
        print(f"{slug}: no package:chain markers"); return 1
    n = CHAIN.sub(lambda m: m.group(1) + chain_text(slug) + m.group(3), t)
    if n != t:
        if check_only:
            print(f"{slug}: chain differs"); return 1
        open(f, "w", encoding="utf-8").write(n)
        print(f"{slug}: chain rewritten")
    return 0


def main(argv):
    strict, js = "--strict" in argv, "--json" in argv
    args = [a for a in argv if not a.startswith("--")]
    if "--chain" in argv:
        return do_chain(args[0], "--check" in argv)
    slugs = sorted(d for d in os.listdir(PROJECTS) if os.path.isdir(os.path.join(PROJECTS, d)) and d != "wlf-propaganda") if "--all" in argv else args
    if not slugs:
        print(__doc__); return 2
    rs = [check(s, strict) for s in slugs]
    if "--markdown" in argv:
        print("# Package report 2026-12-11\n\nGenerated by `tools/check_project.py --all --markdown`. Nothing was changed in the other projects.\n")
        print("| Project | ok | placeholder | missing | other errors |\n|---|---|---|---|---|")
        for r in rs:
            c = lambda s: sum(1 for p in r["parts"].values() if p["status"] == s)
            other = [e for e in r["errors"] if "missing (" not in e]
            print(f"| {r['slug']} | {c('ok')} | {c('placeholder')} | {c('missing')} | {len(other)} |")
        return 0
    print(json.dumps(rs if "--all" in argv else rs[0], indent=1) if js else "\n".join(show(r) for r in rs))
    return 1 if any(r["errors"] for r in rs) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
