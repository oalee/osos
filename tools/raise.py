#!/usr/bin/env python3
"""Promote what a reviewer raised in the editor to the public store (ticket G4). AI draft, not reviewed by a person.

  python3 tools/raise.py list [--root LABEL]
  python3 tools/raise.py promote ROOT DOC THREAD [--title T] [--addresses ID] [--write] [--made-by ai[:model]]

ROOT is the editor's root label ("WLF paper"), DOC the file name in it, THREAD the id of the thread (see `list`). A DRY RUN by default: it prints
what would be written, the commit message and the result of the privacy scan, and writes nothing. With --write:
  question, idea   the record core (`core.new`; scope = the project of the root) creates the record in the OSOS folder (site/decisions.md,
                   site/map/graph.yml) and makes its one commit: Record:, Change: create, Made-by:, Suggested-by: a reviewer, and the day
                   (no hour) as author date;
  error, claim     one entry is appended to the root's checks file (editor/config.json "checks"), kind possible-error or proof-needed, with
                   paper: {file, anchor}. That file is in the paper's public repository; it is NOT committed here.
then `record:` or `check:` is written back to the thread, in the private review folder (one private commit, trailer Record:).
Before anything: the words that will become public (title, text, margin sentence, anchor) are scanned with tools/privacy_scan.py, and
a handle (@name) or a link to a social account stops it. A hit stops it, dry run or not; only the number of hits is printed.
Never used: the thread's other messages, the reviewer's name or pen name (only "a reviewer"). Nothing from the private folder is pushed.
"""
import argparse, json, os, re, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT / "editor"))
import privacy_scan                                    # noqa: E402
from osos_records import core                          # noqa: E402
import review                                          # noqa: E402

KINDS = {"question": "question", "idea": "idea", "error": "possible-error", "claim": "proof-needed"}
HANDLE = re.compile(r"(?<![\w.])@[\w.]{2,}|(?:twitter|x)\.com/|t\.co/|https?://\S*(?:twitter|x)\.com", re.I)


class Stop(Exception):
    pass


def config(path=None):
    return json.loads(Path(path or ROOT / "editor" / "config.json").read_text("utf-8"))


def load_threads(review_dir, root, doc):
    f = Path(review_dir) / "threads" / root / (doc + ".threads.jsonl")
    if not f.is_file():
        raise Stop(f"no threads for {root}/{doc}")
    return {t["id"]: t for t in (json.loads(l) for l in f.read_text("utf-8").splitlines() if l.strip())}


def cmd_list(a, cfg):
    base = Path(a.review_dir) / "threads"
    n = 0
    for f in sorted(base.rglob("*.threads.jsonl")) if base.is_dir() else []:
        rel = f.relative_to(base)
        if a.root and rel.parts[0] != a.root:
            continue
        doc = "/".join(rel.parts[1:])[: -len(".threads.jsonl")]
        for t in json.loads("[" + ",".join(l for l in f.read_text("utf-8").splitlines() if l.strip()) + "]"):
            ty = t.get("type") or ("suggestion" if t.get("kind") == "suggestion" else "comment")
            if ty in KINDS:
                n += 1
                first = ((t.get("messages") or [{}])[0].get("text") or "")[:70].replace("\n", " ")
                print(f"{rel.parts[0]} | {doc} | {t['id']} | {ty} | {t.get('status')} | {t.get('record') or t.get('check') or '-'} | {first}")
    print(f"{n} item(s) that can be promoted")


def first_words(text, n=12):
    t = re.sub(r"\s+", " ", review.strip(text)).strip()
    t = re.sub(r"^\s*(?:[#>*-]+\s*|\d+\.\s+)", "", t)
    w = t.split(" ")
    return " ".join(w[:n])


def paragraph_of(text, quote):
    """the paragraph (marks removed) that holds the quoted words, else None"""
    for para in re.split(r"\n\s*\n", text):
        clean = review.strip(para)
        if quote and quote.strip() and quote.strip() in clean:
            return clean
    return None


def title_of(t, override):
    if override:
        return override.strip()
    m = ((t.get("messages") or [{}])[0].get("text") or "").strip()
    m = re.split(r"(?<=[.?!])\s", m)[0] if m else ""
    return (m[:117] + "...") if len(m) > 120 else m


def public_words(t, title):
    """every word this promotion would make public"""
    msg = ((t.get("messages") or [{}])[0].get("text") or "").strip()
    return [title, msg, t.get("extra") or ""]


def scan_or_stop(parts):
    if not privacy_scan.words():
        raise Stop("no word list found: refusing to say the text is clean")
    text = "\n".join(p for p in parts if p)
    if HANDLE.search(text):
        raise Stop("stopped: a handle (@name) or a link to a social account is in the text that would become public")
    hits = privacy_scan.scan(text)
    if hits:
        raise Stop(f"stopped by the privacy scan: {hits} hit(s) from the word list in the text that would become public (not printed). Edit it and try again.")
    return len(privacy_scan.words())


def check_entry(cid, kind, doc, anchor, margin, text, settle):
    q = lambda s: json.dumps(s, ensure_ascii=False)
    return "\n".join([
        f"  - id: {cid}",
        f"    paper: {{file: {doc}, anchor: {q(anchor)}}}",
        f"    margin: {q(margin)}",
        f"    kind: {kind}",
        f"    text: {q(text)}",
        f"    appears: {q('the paper, in the paragraph that starts: ' + anchor)}",
        f"    settle: {q(settle or 'Not said yet. The reviewer who raised this can say what would settle it.')}",
        "    state: open",
        '    source: "a reviewer, raised in the private review and promoted by the author"',
        '    fixed_by: ""', ""])


def cmd_promote(a, cfg):
    ty_threads = load_threads(a.review_dir, a.root, a.doc)
    t = ty_threads.get(a.thread)
    if not t:
        raise Stop("no such thread")
    ty = t.get("type") or "comment"
    if ty not in KINDS:
        raise Stop(f"a {ty} is not promoted (only question, idea, error, claim)")
    if t.get("record") or t.get("check"):
        raise Stop("already promoted: " + (t.get("record") or t.get("check")))
    slug = (cfg.get("projects") or {}).get(a.root)
    if not slug:
        raise Stop(f"root {a.root!r} has no project in config.json")
    title = title_of(t, a.title)
    if not title:
        raise Stop("no title: give --title")
    msg = ((t.get("messages") or [{}])[0].get("text") or "").strip()
    day = time.strftime("%Y-%m-%d")
    out = {"thread": a.thread, "type": ty}
    if ty in ("question", "idea"):
        scan_n = scan_or_stop(public_words(t, title))
        c = core.Core(a.osos_root, core.made_by(a.made_by))
        links = [("asks-about", "project/" + slug)] if ty == "question" else ([("addresses", a.addresses)] if a.addresses else [])
        plan = c.new(ty if ty != "question" else "question", slug, title, "general", msg, None, [], links)
        plan.extra, plan.day = ["Suggested-by: a reviewer"], day
        print(plan.diff()); print("\n--- commit message (author and commit date: %s, no hour) ---\n%s" % (day, plan.message()))
        out["id"] = plan.rid
    else:
        scan_n = None
        path = (cfg.get("checks") or {}).get(a.root)
        if not path:
            raise Stop(f"root {a.root!r} has no checks file in config.json")
        rootp = next(Path(r["path"]) for r in cfg["roots"] if r["label"] == a.root)
        doc_text = (rootp / a.doc).read_text("utf-8")
        para = paragraph_of(doc_text, t.get("quote") or "")
        if not para:
            raise Stop("the words this was raised on are no longer in the text (it is listed under \"Lost its place\"): edit it in the editor first, or answer it there")
        anchor = first_words(para)
        cid = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:40] or "raised"
        cid = f"{cid}-{a.thread}"
        margin = (msg[:277] + "...") if len(msg) > 280 else msg
        body = check_entry(cid, KINDS[ty], a.doc, anchor, margin, msg, t.get("extra"))
        scan_n = scan_or_stop([title, margin, msg, t.get("extra") or "", anchor])
        cur = Path(path).read_text("utf-8")
        if f"id: {cid}\n" in cur:
            raise Stop("a check with this id exists already")
        new = cur if cur.endswith("\n") else cur + "\n"
        new += body
        import yaml, difflib
        try:
            if cid not in [x.get("id") for x in (yaml.safe_load(new).get("checks") or [])]:
                raise ValueError("the entry is not in the list of checks")
        except Exception as e:
            raise Stop("the checks file would not load after the edit: %s" % e)
        print("\n".join(difflib.unified_diff(cur.split("\n"), new.split("\n"), "a/" + Path(path).name, "b/" + Path(path).name, lineterm="", n=1)))
        print(f"\n(not committed: the file is in the paper's public repository; commit it yourself)")
        out["id"], out["path"], out["new"] = "study/checks.yml#" + cid, path, new
    print(f"\nprivacy scan: clean ({scan_n} words in the list)" if scan_n else "\nprivacy scan: clean")
    if not a.write:
        print("dry run: nothing written (add --write)")
        return 0
    if ty in ("question", "idea"):
        sha = core.apply(plan, commit=not a.no_commit)
        print("written: %s; commit %s" % (", ".join(plan.files), sha))
        key, val = "record", plan.rid
    else:
        tmp = out["path"] + ".tmp"
        Path(tmp).write_text(out["new"], "utf-8"); os.replace(tmp, out["path"])
        print("written:", out["path"])
        key, val = "check", out["id"]
    th = review.Threads(a.review_dir)
    fid = a.root + "/" + a.doc
    from server import trailers   # noqa: E402  (editor/server.py)
    def fn(d):
        d[a.thread][key] = val; d[a.thread]["promoted"] = day
    th.update(fid, fn, "OSOS editor", f"Promoted {a.thread} to {val}", trailers(a.doc, "raise", a.thread) + [f"Record: {val}"] if key == "record" else trailers(a.doc, "raise", a.thread))
    print(f"thread {a.thread}: {key}: {val}")
    return 0


def main(argv):
    ap = argparse.ArgumentParser(prog="raise.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config"); ap.add_argument("--review-dir"); ap.add_argument("--osos-root", default=str(ROOT))
    sub = ap.add_subparsers(dest="cmd", required=True)
    l = sub.add_parser("list"); l.add_argument("--root")
    p = sub.add_parser("promote"); p.add_argument("root"); p.add_argument("doc"); p.add_argument("thread")
    p.add_argument("--title"); p.add_argument("--addresses"); p.add_argument("--write", action="store_true"); p.add_argument("--no-commit", action="store_true"); p.add_argument("--made-by")
    a = ap.parse_args(argv)
    cfg = config(a.config)
    a.review_dir = a.review_dir or cfg.get("review_dir") or "/home/al/claude/osos-review"
    try:
        return cmd_list(a, cfg) if a.cmd == "list" else cmd_promote(a, cfg)
    except (Stop, core.RecordError) as e:
        print("raise.py: %s" % e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) or 0)
