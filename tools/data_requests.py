#!/usr/bin/env python3
"""Ask the data (R5): the public page of answered requests.

  tools/data_requests.py list REQUESTS_DIR                       one line per request: id, status, publish
  tools/data_requests.py publish REQUESTS_DIR OUT.md [--check]   write the public page from answered or declined requests marked
                                                                 publish: yes (--check: only print what would be written)

A request is one Markdown file made by the editor (editor/server.py, Store.ask) in a private folder: front matter (id, status
asked|answered|declined, asked, by, uid, claim, publish yes|no, reason, answered) and the sections "The claim", "The table asked
for", "Program (optional)", "Answer". The public page shows only the claim, the table asked for, the state, the answer or the
reason, and the day. Never the pseudonym, the internal id of the person, the program, or the day-time. Before writing, the text is
scanned for the private word list (tools/privacy_scan.py, R9); a hit stops the page and prints the file and the count, not the word.
"""
import re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def front(text):
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    out = {}
    import json
    for line in (m.group(1) if m else "").splitlines():
        k, _, v = line.partition(":")
        v = v.strip()
        try: v = json.loads(v)
        except Exception: pass
        out[k.strip()] = v
    return out


def section(text, name):
    m = re.search(r"^## " + re.escape(name) + r"[^\n]*\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    return m.group(1).strip() if m else ""


def load(d):
    out = []
    for f in sorted(Path(d, "requests").glob("D-*.md")) if Path(d, "requests").is_dir() else sorted(Path(d).glob("D-*.md")):
        t = f.read_text("utf-8")
        fm = front(t)
        ans = section(t, "Answer")
        if ans.startswith("(The author writes"):
            ans = ""
        out.append({"file": f, "fm": fm, "table": section(t, "The table asked for"), "answer": ans})
    return out


def page(reqs):
    n = {"asked": 0, "answered": 0, "declined": 0}
    for r in reqs:
        n[r["fm"].get("status", "asked")] = n.get(r["fm"].get("status", "asked"), 0) + 1
    shown = [r for r in reqs if r["fm"].get("status") in ("answered", "declined") and str(r["fm"].get("publish")).lower() == "yes"]
    L = ["---", "options:", "  provenance:", '    made_by: "AI: claude-sonnet-5-5, from the requests folder by tools/data_requests.py"',
         "    human_reviewed: false", "---", "", "# Questions asked of the data", "",
         "The data of this study stays with the author. A reviewer who wants to check a claim asks a question here (the form is in the "
         "writing space, \"Ask the data\"); the author runs it and answers with totals, never below 10 accounts. Each answer is "
         "published below, without the name of the person who asked.", "",
         f"**So far:** {n.get('asked', 0)} waiting, {n.get('answered', 0)} answered, {n.get('declined', 0)} declined."
         + (f" {len(shown)} of them {'is' if len(shown) == 1 else 'are'} shown below; the others will be shown once the author has read them and agrees." if len(shown) < n.get('answered', 0) + n.get('declined', 0) else ""), ""]
    if not shown:
        L += ["No question has been answered in public yet.", ""]
    for r in shown:
        fm = r["fm"]
        L += [f"## {fm.get('claim', 'A question')}", "", f"*{'Answered' if fm['status'] == 'answered' else 'Declined'}" + (f", {fm['answered']}" if fm.get("answered") else "") + "*", "",
              "**The table asked for.** " + " ".join(r["table"].split()), ""]
        if fm["status"] == "declined":
            L += ["**Why it was declined.** " + (fm.get("reason") or "No reason given."), ""]
        if r["answer"]:
            L += ["**The answer.**", "", r["answer"], ""]
    return "\n".join(L), shown


def main():
    a = sys.argv[1:]
    if len(a) < 2 or a[0] not in ("list", "publish"):
        sys.exit(__doc__)
    reqs = load(a[1])
    if a[0] == "list":
        for r in reqs:
            print(r["fm"].get("id"), r["fm"].get("status"), "publish=" + str(r["fm"].get("publish")))
        return
    text, shown = page(reqs)
    try:
        import privacy_scan
    except ImportError:
        sys.exit("tools/privacy_scan.py is missing: not publishing without the scan")
    hits = privacy_scan.scan(text)
    if hits:
        sys.exit(f"STOPPED: the page contains {hits} entries of the private word list. Fix the requests first (words are not printed).")
    if "--check" in a:
        print(text); return
    Path(a[2]).write_text(text, "utf-8")
    print(f"wrote {a[2]}: {len(shown)} answered or declined requests shown, of {len(reqs)}")


if __name__ == "__main__":
    main()
