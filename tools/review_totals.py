#!/usr/bin/env python3
"""Counts of the private review of each paper, for the project page (ticket G9). AI draft, not reviewed by a person.

  python3 tools/review_totals.py DIST [--config editor/config.json] [--review-dir DIR]

Writes DIST/api/review-totals.json: {"projects": {slug: {"open": n, "answered": n, "accepted": n, "declined": n, "closed": n}}}.
NUMBERS ONLY. No thread text, no quote, no name, no pen name, no document name, no date: the build output must not carry anything a reviewer wrote
(tools/review_totals.py --selftest and editor/test/totals_test.py check that). Discussions are not counted. The page reads this file at build time.
"""
import json, os, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "editor"))
import review  # noqa: E402

KEYS = ("open", "answered", "accepted", "declined", "closed")


def state(t):
    if t.get("kind") == "suggestion":
        return {"accepted": "accepted", "rejected": "declined"}.get(t.get("status"), "open")
    if t.get("status") == "resolved":
        return "closed"
    m = t.get("messages") or []
    return "answered" if m and m[-1].get("uid") != t.get("uid") else "open"


def totals(cfg, review_dir):
    th = review.Threads(review_dir, cfg.get("private_roots", []), cfg.get("projects"))
    out = {}
    for fid, ts in th.all_docs():
        slug = (cfg.get("projects") or {}).get(fid.partition("/")[0])
        if not slug:
            continue
        o = out.setdefault(slug, dict.fromkeys(KEYS, 0))
        for t in ts.values():
            if t.get("kind") == "discussion" or t.get("status") == "withdrawn":
                continue
            o[state(t)] += 1
    return out


def main(argv):
    a = [x for x in argv if not x.startswith("--")]
    opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
    cfg = json.loads(Path(opt("--config", str(ROOT / "editor" / "config.json"))).read_text("utf-8"))
    rd = opt("--review-dir", cfg.get("review_dir") or str(ROOT.parent / "osos-review"))
    if not a:
        sys.exit(__doc__)
    dist = Path([x for x in a if x not in (opt("--config"), opt("--review-dir"))][0])
    if not Path(rd).is_dir():
        out = {}
    else:
        out = totals(cfg, rd)
    f = dist / "api" / "review-totals.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"projects": out}, indent=1, sort_keys=True) + "\n")
    print("review totals: %s" % (", ".join(f"{k} {sum(v.values())} items" for k, v in out.items()) or "none"))


if __name__ == "__main__":
    main(sys.argv[1:])
