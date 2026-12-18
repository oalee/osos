#!/usr/bin/env python3
"""OSOS public profiles: site/people/<id>.yml + the record -> DIST/api/people.json  (run after tools/api.py and tools/finances.py).

  people.py [DIST]     default DIST site/_build/staging/html. Reads DIST/api/finances.json and DIST/api/records.json.

Generated from the record, not invented: commits per project repository (Git), pages (files in site/projects/<slug>/),
records in the decision log by kind (graph), estimated hours (finances.json). Only `about` is written by the person.
Fields the person hides in `show` are left out of the JSON. Only display_name is published, never a real name.
"""
from collections import Counter, defaultdict
import datetime, json, os, subprocess, sys
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import finances as fin  # noqa: E402


def count_commits(repo):
    try:
        return int(subprocess.run(["git", "-C", repo, "rev-list", "--count", "HEAD"], capture_output=True, text=True, timeout=30).stdout.strip() or 0)
    except Exception:
        return None


def pages(slug):
    d = os.path.join(ROOT, "site", "projects", slug)
    return sum(1 for r, _, fs in os.walk(d) for f in fs if f.endswith(".md")) if os.path.isdir(d) else 0


def credit_trailers(paths):
    """Read the final Git trailer block, allowing the project's draft suffix."""
    if not os.path.exists(os.path.join(ROOT, ".git")):
        return
    history = subprocess.check_output(
        ["git", "-C", ROOT, "log", "--no-merges", "-z", "--format=%B", "--grep=^Change: ",
         "--", *paths, ":(exclude,icase)site/projects/*wlf*"], text=True, errors="replace")
    for message in history.split("\0"):
        body = message.rstrip().removesuffix("AI draft, not reviewed by a person.").rstrip()
        _, sep, block = body.rpartition("\n\n")
        if not sep:
            continue
        lines = block.splitlines()
        if not all(": " in line for line in lines):
            continue
        changes = [line[8:] for line in lines if line.startswith("Change: ")]
        if len(changes) == 1:
            yield changes[0], {tuple(line.split(": ", 1)) for line in lines}


def pen_credits(slug):
    """Legacy invitations have no account address. Scope exact public pens to this project."""
    counts = defaultdict(Counter)
    if "wlf" in slug.lower():
        return counts
    for change, trailers in credit_trailers([":(literal)site/projects/" + slug]):
        # A stable credit takes precedence even for a deleted or renamed account.
        if any(key == "Account-credit" for key, _ in trailers):
            continue
        if change == "accept":
            for key, pen in trailers:
                if key == "Suggested-by":
                    counts[pen]["accepted"] += 1
        if change in {"accept", "edit", "fix", "correct"}:
            for pen in {v for k, v in trailers if k in {"Commented-by", "Reported-by"}}:
                counts[pen]["comments"] += 1
    return counts


def contributions(records):
    """Platform accounts are linked only by explicit public credit, never by pen name."""
    counts = defaultdict(Counter)
    for change, trailers in credit_trailers(["site/projects"]):
        if change in {"accept", "comment"}:
            kind = "accepted" if change == "accept" else "comments"
            for key, handle in trailers:
                if key == "Account-credit":
                    counts[handle.strip()][kind] += 1
    for record in records:
        if "wlf" in (record.get("scope") or "").lower():
            continue
        handle = (record.get("fields") or {}).get("Contributor")
        if isinstance(handle, str):
            counts[handle]["comments" if record["kind"] == "comment" else "records"] += 1
    return counts


def main(argv):
    dist = argv[0] if argv else os.path.join(ROOT, "site", "_build", "staging", "html")
    api = os.path.join(dist, "api")
    fj = json.load(open(os.path.join(api, "finances.json"))) if os.path.exists(os.path.join(api, "finances.json")) else {"projects": [], "settings": {}}
    rj = json.load(open(os.path.join(api, "records.json"))) if os.path.exists(os.path.join(api, "records.json")) else {"records": []}
    fp = {p["slug"]: p for p in fj["projects"]}
    credits = contributions(rj["records"])
    people, legacy, profiles = [], {}, {}
    d = os.path.join(ROOT, "site", "people")
    for f in sorted(os.listdir(d)):
        if not f.endswith(".yml"): continue
        with open(os.path.join(d, f), encoding="utf-8") as source:
            profiles[f] = yaml.safe_load(source) or {}
    pens = Counter(y.get("display_name") for y in profiles.values())
    for f, y in profiles.items():
        sh = y.get("show") or {}
        on = lambda k: sh.get(k, True)
        if not y.get("display_name"): sys.exit("people: %s needs display_name" % f)
        projs = []
        for slug in y.get("projects") or []:
            repo = fin.repo_of(slug) if not y.get("platform_account") else None
            recs = [r for r in rj["records"] if r.get("scope") == slug]
            kinds = {}
            for r in recs: kinds[r["kind"]] = kinds.get(r["kind"], 0) + 1
            # language-free paths (the reader adds /en or /fa): the project home (K2) and that project's rows in the ledger (Costs door)
            p = {"slug": slug, "title": (fp.get(slug) or {}).get("title") or slug, "page": (fp.get(slug) or {}).get("page"),
                 "home": "/projects/%s/" % slug, "costs": "/finances/#fin-%s" % slug}
            if on("commits") and repo: p["commits"] = count_commits(repo)
            if on("pages"): p["pages"] = pages(slug)
            if on("records"): p["records"] = kinds
            if on("hours") and slug in fp: p["hours_estimate"] = fp[slug]["total"]["hours"]
            projs.append(p)
        out = {"id": y.get("id") or f[:-4], "display_name": y["display_name"], "pseudonym": bool(y.get("pseudonym")),
               "role": y.get("role") if on("role") else None, "about": (y.get("about") or None) if on("about") else None,
               "projects": projs if on("projects") else [], "finances": on("finances")}
        out["about_fa"] = y.get("about_fa") if on("about") else None
        out["test"] = bool(y.get("test") or "test account" in (y.get("role") or "").lower())
        out["former"] = bool(y.get("former"))
        out["listed"] = bool(y.get("listed", True))
        counts = credits[out["id"]].copy()
        pen = y["display_name"]
        if (not y.get("platform_account") and not out["former"] and pens[pen] == 1
                and on("commits") and on("projects")):
            for slug in set(y.get("projects") or []):
                if slug not in legacy:
                    legacy[slug] = pen_credits(slug)
                counts.update(legacy[slug][pen])
        out["contributions"] = {k: counts[k] for k in ("accepted", "comments", "records")}
        people.append(out)
    data = {"generated_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "note": "Public profiles generated from the record. Only display_name is published; people choose what is shown.", "people": people}
    os.makedirs(api, exist_ok=True)
    with open(os.path.join(api, "people.json"), "w", encoding="utf-8") as output:
        json.dump(data, output, indent=1, ensure_ascii=False)
    print("people: wrote %s/people.json (%d people)" % (api, len(people)))


if __name__ == "__main__":
    main(sys.argv[1:])
