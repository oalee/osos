"""Match only the fixed public suggestions for the released open-science paper."""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import sqlite3

import yaml

import comments
import proposals
from say.reader_reports import PAPER as SLUG

LIST = Path(__file__).resolve().parents[1] / "site/first-contributions.yml"
LIMIT = 12


def candidates(text, listing):
    """The editor's paragraph key binds a public fragment to its original wording."""
    rows = comments.paragraphs(text)
    anchors = Counter(row["anchor"] for row in rows)
    texts = Counter(row["text"] for row in rows)
    unique = {row["id"]: row for row in rows
              if anchors[row["anchor"]] == texts[row["text"]] == 1}
    found = {}
    for item in listing["items"]:
        row = unique.get(item["paragraph"])
        if row:
            found.setdefault(row["anchor"], (row["text"], item))
        if len(found) == LIMIT:
            break
    return found


@lru_cache(maxsize=1)
def released(label, main, doc, version):
    """Only cache the fixed public tag. Admission can change availability."""
    return proposals.released_text(dict(label=label, main=main, doc=doc, slug=SLUG,
                                        released_version=version))


def available(store, error):
    """Return only remaining public fragments. No client-supplied lookup keys.

    Only proposals admitted to review can retire a suggestion. The public
    response must not change when a private first look is pending or declined.
    """
    import accounts
    import contributions
    import features
    import identity

    if (not features.enabled(store.cfg, "open_copies") or identity.signup_mode(store.cfg) != "open"
            or not accounts.enabled()):
        raise error(404, "Not found")
    eligible = [(label, sp) for label, sp in contributions.spaces(store) if sp["slug"] == SLUG]
    if len(eligible) != 1:
        raise error(404, "Not found")
    label, paper = eligible[0]
    try:
        listing = yaml.safe_load(LIST.read_text())
        if listing["version"] != paper["released_version"]:
            return []
        text = released(label, paper["main"], paper["doc"], paper["released_version"])
        rows = candidates(text, listing)
        if not rows:
            return []
        words = {anchor: store.plain(text) for anchor, (text, _) in rows.items()}
        # Project only matches from this small fixed set. Never return the
        # proposal, sender, status, queue size or even the replacement words.
        placeholders = ",".join("?" for _ in words)
        with accounts.connect() as db:
            if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='intake'").fetchone():
                # A store from before member intake has no admitted proposals yet.
                return list(words)
            touched = {r[0] for r in db.execute(f"""
                SELECT DISTINCT json_extract(part.value, '$.before')
                FROM intake AS i JOIN accounts AS a ON a.id=i.uid,
                     json_each(i.payload, '$.paragraphs') AS part
                WHERE i.project=? AND i.kind='proposal' AND i.state='accepted'
                  AND NOT (a.test OR a.disabled OR a.deleted OR a.pending OR a.ai)
                  AND json_extract(i.payload, '$.slug')=?
                  AND json_extract(i.payload, '$.doc')=?
                  AND json_extract(part.value, '$.before') IN ({placeholders})
                """, (label, SLUG, paper["doc"], *words.values()))}
        return [anchor for anchor, text in words.items() if text not in touched]
    except (OSError, ValueError, sqlite3.Error, yaml.YAMLError, proposals.Refused):
        raise error(503, "Paper unavailable") from None
