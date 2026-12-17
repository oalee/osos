#!/usr/bin/env python3
"""Idea -> problem links (ticket I4 of docs/DESIGN-2026-12-16-KNOWLEDGE-IDEAS.md). AI draft, not reviewed by a person.

  idea_links.py list [--state proposed|accepted|rejected]   print the links of site/map/idea-problem-links.yml
  idea_links.py accept IDEA PROBLEM [--no-commit]           the author confirms a proposed link (state accepted)
  idea_links.py reject IDEA PROBLEM [--no-commit]           the author drops a proposed link (state rejected; the line stays, as a record)
  idea_links.py check                                       validate the file

An AI proposes (state proposed, made_by ai:<model>) and can never accept or reject: accept and reject refuse unless OSOS_MADE_BY=person
is set in the person's own shell (the same rule as tools/records.py). A change is one commit of that file, with trailers Record:, Change:, Made-by:.
"""
import os, re, subprocess, sys
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = "site/map/idea-problem-links.yml"
STATES = ("proposed", "accepted", "rejected")


def load():
    with open(os.path.join(ROOT, FILE), encoding="utf-8") as f:
        return (yaml.safe_load(f) or {}).get("links") or []


def declared_idea_ids():
    """the ideas that exist: records of kind idea and scope osos read by the record loader, never a bare mention in a link or a sentence"""
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    from osos_records import loader
    return {i.split("/", 1)[1] for i, r in loader.load_all(ROOT).records.items() if r.get("kind") == "idea" and r.get("scope") == "osos"}


def by_problem(lang_unused=None):
    """-> {problem id: [link, ...]} without the rejected ones."""
    out = {}
    for l in load():
        if l.get("state") != "rejected":
            out.setdefault(l["problem"], []).append(l)
    return out


def by_idea():
    out = {}
    for l in load():
        if l.get("state") != "rejected":
            out.setdefault(l["idea"], []).append(l)
    return out


def check(idea_ids=None, problem_ids=None, links=None):
    """links: the rows to check (default: the file); a candidate text is checked in memory before it is written"""
    errs, seen = [], set()
    if idea_ids is None:
        idea_ids = declared_idea_ids()
    if problem_ids is None:
        d = os.path.join(ROOT, "site/problems")
        problem_ids = {f[:-4] for f in os.listdir(d) if f.endswith(".yml")}
    for l in (load() if links is None else links):
        w = "%s: %s -> %s: " % (FILE, l.get("idea"), l.get("problem"))
        if l.get("idea") not in idea_ids:
            errs.append(w + "no such idea")
        if l.get("problem") not in problem_ids:
            errs.append(w + "no such problem")
        if (l.get("idea"), l.get("problem")) in seen:
            errs.append(w + "duplicate")
        seen.add((l.get("idea"), l.get("problem")))
        if l.get("state") not in STATES:
            errs.append(w + "state must be one of " + ", ".join(STATES))
        if not isinstance(l.get("why"), str) or len(l["why"].strip()) < 10 or len(l["why"]) > 220:
            errs.append(w + "why must be one plain sentence of 10 to 220 characters")
        if not re.fullmatch(r"ai:[A-Za-z0-9._-]+|person", str(l.get("made_by") or "")):
            errs.append(w + "made_by must be ai:<model> or person")
        if l.get("state") == "accepted" and not l.get("accepted_by") == "person":
            errs.append(w + "accepted needs accepted_by: person (an AI cannot accept)")
    return errs


def is_person():
    return os.environ.get("OSOS_MADE_BY", "").strip() == "person"


def set_state(idea, problem, state, commit=True):
    if not is_person():
        raise SystemExit("idea_links.py: only a person can %s a link: set OSOS_MADE_BY=person in your own shell" % {"accepted": "accept", "rejected": "reject"}[state])
    p = os.path.join(ROOT, FILE)
    if commit and _dirty():
        raise SystemExit("idea_links.py: %s has changes that are not committed, so a commit would carry them too; commit or stash them, or use --no-commit" % FILE)
    with open(p, encoding="utf-8") as f:
        lines = f.read().split("\n")
    hit = [i for i, ln in enumerate(lines) if re.search(r"\bidea: %s, problem: %s," % (re.escape(idea), re.escape(problem)), ln)]
    if len(hit) != 1:
        raise SystemExit("idea_links.py: no link %s -> %s" % (idea, problem))
    ln = lines[hit[0]]
    if "state: %s" % state in ln:
        raise SystemExit("idea_links.py: already %s" % state)
    ln = re.sub(r"state: \w+", "state: " + state, ln)
    if state == "accepted":
        ln = ln.rstrip().rstrip("}") + ", accepted_by: person}"
    lines[hit[0]] = ln
    new = "\n".join(lines)
    # validate the candidate in memory: the file on disk is not touched unless the result is good
    try:
        rows = (yaml.safe_load(new) or {}).get("links") or []
    except yaml.YAMLError as e:
        raise SystemExit("idea_links.py: not written, the file would not parse: %s" % e)
    errs = check(links=rows)
    if errs:
        raise SystemExit("idea_links.py: not written, the file would fail its check:\n  " + "\n  ".join(errs))
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(new)
    os.replace(tmp, p)
    print("%s: %s -> %s" % (state, idea, problem))
    if commit:
        msg = "Idea link %s -> %s %s by a person.\n\nRecord: %s\nChange: link %s answers %s %s\nMade-by: person\n" % (
            idea, problem, state, idea, idea, problem, state)
        subprocess.run(["git", "-C", ROOT, "add", "--", FILE], check=True)
        subprocess.run(["git", "-C", ROOT, "commit", "-m", msg, "--", FILE], check=True)


def _dirty():
    p = subprocess.run(["git", "-C", ROOT, "status", "--porcelain", "--", FILE], capture_output=True, text=True)
    return bool(p.stdout.strip())


def main(argv):
    cmd = argv[0] if argv else "list"
    flags = [a for a in argv[1:] if a.startswith("--")]
    rest = [a for a in argv[1:] if not a.startswith("--")]
    if cmd == "list":
        st = rest[0] if rest and "--state" in flags else None
        for l in load():
            if not st or l["state"] == st:
                print("%-9s %s -> %s  %s  [%s]" % (l["state"], l["idea"], l["problem"], l["why"], l["made_by"]))
        return 0
    if cmd in ("accept", "reject") and len(rest) == 2:
        set_state(rest[0], rest[1], "accepted" if cmd == "accept" else "rejected", commit="--no-commit" not in flags)
        return 0
    if cmd == "check":
        errs = check()
        for e in errs:
            print("idea_links: " + e, file=sys.stderr)
        print("idea_links --check: %d link(s), %d fault(s)" % (len(load()), len(errs)))
        return 1 if errs else 0
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
