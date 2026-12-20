#!/usr/bin/env python3
"""Write <dist>/versions.json: Git history (older versions) of every page source.

Site pages live in /home/al/claude/osos (site/<path>); project #1 pages are synced from the separate repository
/home/al/claude/osos-projects/wlf-propaganda (paper/<file>), so their history comes from that repository.
Key = site-relative path of the page source ("roadmap.md", "projects/wlf-propaganda/wlf-paper.md").

  python3 tools/versions.py [DIST]      (default site/_build/staging/html)
"""
import json, os, subprocess, sys
import credit_labels
from study_words import public_subject

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE_URL = os.environ.get("SITE_URL", "https://ososcience.duckdns.org").rstrip("/")
FORGE = SITE_URL + "/git"
PROJECTS = {  # site subfolder -> (git dir, forge repo, path inside the repo)
    "projects/wlf-propaganda/": ("/home/al/claude/osos-projects/wlf-propaganda", "osos/wlf-propaganda", "paper/"),
}


def history(gitdir, path):
    r = subprocess.run(["git", "-C", gitdir, "log", "--follow", "--format=%H|%h|%cI|%s", "--", path],
                       capture_output=True, text=True)
    out = []
    for line in r.stdout.splitlines():
        parts = line.split("|", 3)
        if len(parts) == 4:
            parts[3] = credit_labels.public_subject(parts[3])
            out.append(parts)
    return out


def main(dist):
    site = os.path.join(ROOT, "site")
    result = {}
    for base, dirs, files in os.walk(site):
        dirs[:] = [d for d in dirs if d not in ("_build", "node_modules", "media") and not d.startswith(".")]
        for f in files:
            if not f.endswith(".md") or f == "README.md":
                continue
            rel = os.path.relpath(os.path.join(base, f), site)
            gitdir, repo, path = ROOT, "osos/osos", "site/" + rel
            for prefix, (gd, rp, inner) in PROJECTS.items():
                if rel.startswith(prefix):
                    gitdir, repo, path = gd, rp, inner + rel[len(prefix):]
            versions = []
            for sha, short, date, subject in history(gitdir, path):
                versions.append({
                    "sha": sha, "short": short, "date": date, "subject": public_subject(subject),
                    "view": "%s/%s/src/commit/%s/%s" % (FORGE, repo, sha, path),
                    "compare": "%s/%s/compare/%s...main" % (FORGE, repo, sha),
                })
            result[rel] = {"repo": repo, "path": path, "versions": versions}
    os.makedirs(dist, exist_ok=True)
    with open(os.path.join(dist, "versions.json"), "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=1, sort_keys=True)
    print("versions.json: %d pages, %d versions" % (len(result), sum(len(v["versions"]) for v in result.values())))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "site/_build/staging/html"))
