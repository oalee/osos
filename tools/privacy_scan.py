#!/usr/bin/env python3
"""Scan text against the private word list (R9). The words are never printed, logged or returned: only counts.

  tools/privacy_scan.py FILE_OR_DIR ...            count hits per file; exit 1 if any
  tools/privacy_scan.py --comments [REVIEW_DIR] [--root LABEL]   scan every reviewer comment, reply, quote and reason kept by the editor

The list is `.privacy-words.txt` in the OSOS folder (git-ignored), plus `privacy-words.txt` of each project repository named in
PROJECT_LISTS. One word or phrase per line, matched without regard to case and to the Persian/Arabic letter variants, ignoring
accents and the zero-width joiner. Used by tools/data_requests.py before a public page is written, and to be run before any reviewer
comment is made public.
"""
import json, os, re, sys, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LISTS = [Path(x) for x in os.environ["OSOS_PRIVACY_LISTS"].split(":")] if os.environ.get("OSOS_PRIVACY_LISTS") else [ROOT / ".privacy-words.txt", Path("/home/al/claude/osos-projects/wlf-propaganda/privacy-words.txt")]
REVIEW = Path("/home/al/claude/osos-review")


def norm(s):
    s = unicodedata.normalize("NFKD", s).casefold()
    s = s.replace("‌", "").replace("‍", "").replace("ي", "ی").replace("ك", "ک")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s)


def words():
    out = set()
    for f in LISTS:
        if f.is_file():
            out |= {norm(l.strip()) for l in f.read_text("utf-8").splitlines() if l.strip() and not l.startswith("#")}
    return sorted(out)


def scan(text):
    """Number of list entries that occur in the text."""
    t = norm(text)
    return sum(1 for w in words() if w and w in t)


def comment_texts(review_dir=REVIEW, root=None):
    """(label, text) for each message and quoted text of each thread the editor keeps (threads/<root>/<file>.threads.jsonl)."""
    base = Path(review_dir) / "threads"
    for f in sorted(base.rglob("*.threads.jsonl")):
        rel = f.relative_to(base)
        if root and rel.parts[0] != root:
            continue
        for n, line in enumerate(f.read_text("utf-8").splitlines()):
            try:
                t = json.loads(line)
            except Exception:
                continue
            tag = f"{rel}#{t.get('id', n)}"
            for i, m in enumerate(t.get("messages") or []):
                yield f"{tag}.m{i}", str(m.get("text", ""))
            for k in ("quote", "old", "new", "reason"):
                if t.get(k):
                    yield f"{tag}.{k}", str(t[k])


def main():
    a = sys.argv[1:]
    if not words():
        sys.exit("no word list found: refusing to say the text is clean")
    bad = 0
    if a and a[0] == "--comments":
        n = 0
        rd = [x for x in a[1:] if not x.startswith("--")]
        root = a[a.index("--root") + 1] if "--root" in a else None
        rd = [x for x in rd if x != root]
        for label, text in comment_texts(rd[0] if rd else REVIEW, root):
            n += 1
            h = scan(text)
            if h:
                bad += 1; print(f"{label}: {h} hit(s)")
        print(f"{n} comment parts scanned, {bad} with hits ({len(words())} words in the list)")
    else:
        for p in a:
            for f in ([p] if os.path.isfile(p) else [str(x) for x in Path(p).rglob("*") if x.is_file()]):
                try: h = scan(Path(f).read_text("utf-8"))
                except Exception: continue
                if h: bad += 1; print(f"{f}: {h} hit(s)")
        print(f"{'HITS in ' + str(bad) + ' file(s)' if bad else 'clean'} ({len(words())} words in the list)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
