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


def contributions(records):
    """Aggregate only explicit public credits. No matching on display names."""
    counts = defaultdict(Counter)
    if os.path.exists(os.path.join(ROOT, ".git")):
        history = subprocess.check_output(["git", "-C", ROOT, "log", "-z", "--format=%B",
                                           "--grep=^Account-credit: ", "--", "site/projects",
                                           ":(exclude,icase)site/projects/*wlf*"], text=True, errors="replace")
        for message in history.split("\0"):
            # A draft disclaimer following the trailers hides them from Git's
            # trailers formatter. Only consider the last attribution block.
            body = message.rstrip().removesuffix("AI draft, not reviewed by a person.").rstrip()
            lines = body.rpartition("\n\n")[2].splitlines()
            changes = [line for line in lines if line.startswith("Change: ")]
            if changes in (["Change: accept"], ["Change: comment"]):
                key = "accepted" if changes[0] == "Change: accept" else "comments"
                for line in set(lines):
                    if line.startswith("Account-credit: "):
                        counts[line.removeprefix("Account-credit: ").strip()][key] += 1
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
    people = []
    d = os.path.join(ROOT, "site", "people")
    for f in sorted(os.listdir(d)):
        if not f.endswith(".yml"): continue
        y = yaml.safe_load(open(os.path.join(d, f), encoding="utf-8")) or {}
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
        out["contributions"] = {k: credits[out["id"]][k] for k in ("accepted", "comments", "records")}
        people.append(out)
    data = {"generated_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "note": "Public profiles generated from the record. Only display_name is published; people choose what is shown.", "people": people}
    os.makedirs(api, exist_ok=True)
    json.dump(data, open(os.path.join(api, "people.json"), "w"), indent=1, ensure_ascii=False)
    print("people: wrote %s/people.json (%d people)" % (api, len(people)))


if __name__ == "__main__":
    main(sys.argv[1:])
