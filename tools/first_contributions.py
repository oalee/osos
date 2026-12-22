"""Generate an editable shortlist from the copy release, or render it after paper_workspace."""
from html import escape
import json
import os
from pathlib import Path
import sys

import yaml

import paper_history
import paper_versions
import paper_workspace
import papers
import comments
import first_tasks
from first_tasks import SLUG, LIST, LIMIT

ROOT = Path(__file__).resolve().parents[1]
PAPER = f"/en/papers/{SLUG}/"

# AI-assisted reading of the paper. Match distinctive wording, never a fixed
# paragraph number. Skip rules that no longer have a single clear target.
RULES = (
    ("clarity", "a reader can do something to a claim",
     "Replace both uses of “do something” with an example of a reader’s question and an author’s reply."),
    ("source", "A rejected paper leaves no public trace",
     "Check whether source 12 covers rejected papers. If it doesn’t, add a source or narrow the claim."),
    ("terms", "tests of falsifiers 3 to 5",
     "Replace “falsifiers 3 to 5” with the wording from section 7 so readers can find the three tests."),
    ("typo", "how did it *seem* to shape the conversation.",
     "Check whether the question ending in “shape the conversation” needs a question mark."),
)


def release(cfg):
    allowed = paper_workspace.allowed_papers(copies=True, cfg=cfg)
    if SLUG not in allowed:
        return None
    label, doc = allowed[SLUG]
    if doc != paper_versions.record(SLUG)["source"]:
        return None
    return cfg["proposals"]["papers"][label]["released_version"]


def generate(version):
    tag = f"refs/tags/paper/{SLUG}/v{version}"
    rows = comments.paragraphs(paper_versions.manuscript_at(SLUG, tag))
    items = []
    for kind, phrase, hint in RULES:
        hits = [r for r in rows if phrase in r["text"]]
        if len(hits) == 1:
            items.append(dict(paragraph=hits[0]["id"], kind=kind, hint=hint))
    return dict(version=version, items=items[:LIMIT])


def touched(history):
    """Public paragraph history carries proposal attribution across moves and splits."""
    events = history.get("events", [])
    return {anchor for anchor, path in history.get("paragraphs", {}).items()
            if any(events[event].get("proposals") for event, _ in path)}


def render(rows, words, *, reader):
    items = []
    for anchor, (_, item) in rows.items():
        hint = item["hint"]
        if not hint.strip() or hint.splitlines() != [hint] or len(hint) > 160 or paper_history.PRIVATE.search(hint):
            raise ValueError("Use a short, single-line public hint without identifiers or paths")
        label = words["kinds"][item["kind"]]
        url = ("" if reader else PAPER) + "#" + anchor
        copy = paper_workspace.copy_url(SLUG, "en", anchor)
        action = words["action"]
        items.append(f'''<li><strong>{escape(label)}</strong>
<a href="{url}">{escape(hint)}</a>
<small>{escape(words["notice"])}</small>
<a data-copy="{anchor}" href="{escape(copy)}" aria-label="{escape(action)} · {escape(label)}">{escape(action)}</a></li>''')
    if not items:
        return ""
    title = words["title" if reader else "guide_title"]
    return f'''<details id="first-contributions" lang="en" dir="ltr" data-pagefind-ignore>
<summary>{escape(title)}</summary>
<p>{escape(words["intro"])}</p><ul>{"".join(items)}</ul></details>'''


def build(dist):
    cfg = json.loads((ROOT / "editor/config.json").read_text())
    version = release(cfg)
    if not version or os.getenv("OSOS_SIGNUP", cfg.get("signup")) != "open":
        return
    listing = yaml.safe_load(LIST.read_text())
    if listing["version"] != version:
        return
    reader = papers.path(dist, PAPER)
    guide = papers.path(dist, "/en/contribute/")
    html = reader.read_text()
    history = reader.parent / "history.json"
    done = touched(json.loads(history.read_text())) if history.is_file() else set()
    source = ROOT / paper_versions.source_path(SLUG)
    rows = first_tasks.candidates(source.read_text(), listing)
    rows = {a: row for a, row in rows.items() if a not in done and
            html.count(f'<p id="{a}">') == 1 and f'data-copy="{a}"' in html}
    if not rows:
        return
    for ext in ("css", "js"):
        name = f"first-contributions.{ext}"
        (dist / "en/_app" / name).write_text((ROOT / "shell" / name).read_text())
    assets = ('<link rel="stylesheet" href="/en/_app/first-contributions.css">'
              '<script defer src="/en/_app/first-contributions.js"></script>')
    words = papers.CONTRIBUTE["en"]["first_contributions"]
    for page, marker in ((reader, '<details class="rp-links" id="research-questions"'), (guide, '<!--first-contributions-->')):
        html = page.read_text()
        if 'id="first-contributions"' in html:
            continue
        if marker not in html:
            raise ValueError("Missing contribution list slot")
        block = render(rows, words, reader=page == reader)
        page.write_text(html.replace("</head>", assets + "</head>", 1).replace(marker, block + marker, 1))


if __name__ == "__main__":
    if sys.argv[1:] == ["generate"]:
        version = release(json.loads((ROOT / "editor/config.json").read_text()))
        if not version:
            sys.exit("No eligible released paper")
        print("# Each item is suggested by AI, not checked by a person.")
        print("# Reorder, remove or edit hints here. Keep the paragraph keys intact.")
        print("# Compare with python3 -B tools/first_contributions.py generate before replacing edits.")
        print(yaml.safe_dump(generate(version), allow_unicode=True, sort_keys=False, width=180), end="")
    elif len(sys.argv) == 3 and sys.argv[1] == "build":
        build(Path(sys.argv[2]))
    else:
        sys.exit("Usage: first_contributions.py generate | build DIST")
