"""The public manuscript boundary. Each editable file has its own single-file copy."""
from pathlib import Path
import re

ROOT = Path("/home/al/claude/osos-projects/wlf-propaganda")
SLUG = "wlf-propaganda"
LABEL = "WLF paper"
URL = "/en/wlf-paper/"
FORGE = "/git/osos/" + SLUG
DOCS = (
    "wlf-paper.md",
    "wlf-paper-1-introduction.md",
    "wlf-paper-2-computational-propaganda.md",
    "wlf-paper-3-digital-dissidence.md",
    "wlf-paper-4-dataset.md",
    "wlf-paper-5-propaganda-analysis.md",
    "wlf-paper-6-explaining-persuasion.md",
    "wlf-paper-7-discussion.md",
    "wlf-paper-8-appendices.md",
    "references.bib",
)
SECTIONS = {LABEL if not n else f"{LABEL} {n}":
            (SLUG if not n else f"{SLUG}-{n}", doc) for n, doc in enumerate(DOCS)}
SLUGS = {slug: doc for slug, doc in SECTIONS.values()}


def figure(path):
    return bool(re.fullmatch(r"figures/[A-Za-z0-9_-]+\.(?:png|jpe?g)", path))


def reader(slug):
    if slug not in SLUGS:
        return f"/en/papers/{slug}/"
    if SLUGS[slug] == "references.bib":
        return URL + "source/"
    return "/en/" + Path(SLUGS[slug]).stem + "/"


def configured(label, root, meta):
    return (label == LABEL and root.get("path") == str(ROOT / "paper") and not root.get("bib")
            and (meta.get("slug"), meta.get("doc")) == SECTIONS[LABEL]
            and meta.get("sections") is True)


def author(user):
    roles = user.get("roles") or {}
    return (user.get("account") and roles.get(LABEL, roles.get("*")) == "author"
            and not any(user.get(k) for k in ("guest", "sandbox", "ai", "disabled", "revoked")))
