"""Public wording for historical records. Keep Git and verbatim quotations intact."""
import re

OLD_LABEL = re.compile(r"\bthesis\b|پایان‌نامه", re.I)


def public_subject(subject):
    """Old commit summaries also reach version lists, the shell and discussion cards."""
    if not OLD_LABEL.search(subject):
        return subject
    subject = re.sub(r"paper dated as 2023 thesis revised 2026", "paper under revision", subject, flags=re.I)
    subject = re.sub(r"\b2023 (?:master['’]s )?thesis\b", "initial study", subject, flags=re.I)
    return OLD_LABEL.sub("study", subject)


def graph_history(nodes):
    """Use neutral labels for the WLF references in earlier graph snapshots."""
    for node in nodes:
        if node["id"] not in {"claim/wlf-slogan-spread", "osos/I-054", "osos/D-033"}:
            continue
        for field in ("title", "summary", "note"):
            value = node.get(field)
            if value and OLD_LABEL.search(value):
                node[field] = re.sub(r"\b(?:2023 (?:master['’]s )?)?thesis\b", "study", value, flags=re.I)
    return nodes
