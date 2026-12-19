"""One private working document. Only the Farsi fields cross into the room."""
from pathlib import Path
import re

import yaml

LABEL = "Farsi plain texts"
SLUG = "farsi-texts"
DOC = "farsi.md"
TITLE = "متن‌های سادهٔ فارسی"
QUESTIONS = ("do-bots-change-what-people-talk-about", "how-can-i-take-part",
             "how-did-vtaiwan-work", "how-is-ai-used", "how-is-osos-reviewed",
             "what-is-digital-democracy", "what-is-osos", "what-is-propaganda",
             "who-pays-for-osos")


def seed(site):
    """Produce a first draft for review. Never follow manuscript or source links."""
    def read(name):
        path = site / name
        if path.resolve() != path or not path.is_file():
            raise ValueError("Missing or redirected source")
        return yaml.safe_load(path.read_text(encoding="utf-8"))

    def prose(text):
        text = re.sub(r" *\[C\d+\]", "", text).strip()
        if not re.search("[آ-ی]", text):
            raise ValueError("Missing Farsi text")
        return text

    qa = {key: read(f"qa/qa/{key}.yml")["fa"] for key in QUESTIONS}
    parts = ["# " + TITLE, "پیش‌نویس هوش مصنوعی، هنوز کسی آن را بازبینی نکرده است.",
             "## 1. پرسش‌ها و پاسخ‌ها"]
    for entry in qa.values():
        parts.extend(["### " + prose(entry["title"]), prose(entry["full"])])
    parts.append("## 2. پرسش‌های رایج")
    for row in sorted(read("qa/faq/osos.yml")["entries"], key=lambda r: r["order"]):
        entry = qa[row["question"]]
        parts.extend(["### " + prose(entry["title"]), prose(entry["short"])])
    parts.append("## 3. خلاصه‌های ساده")
    for entry in (read("map/papers.yml")["osos"], read("projects/open-science-civic-tech/paper.yml")):
        parts.extend(["### " + prose(entry["title_fa"]), prose(entry["summary_fa"])])
    return "\n\n".join(parts) + "\n"


def canonical(root):
    path = root / DOC
    try:
        return path.resolve() == path and path.is_file() and path.stat().st_nlink == 1
    except (OSError, RuntimeError):
        return False


def room(cfg, review_dir, copies):
    # No configurable source path, glob, language, paper, or alternate document.
    root = Path(review_dir).parent / "osos-fa-plain"
    mirror = copies / "_mirror" / SLUG
    if (cfg.get("features", {}).get("farsi_texts") is not True
            or LABEL in cfg.get("proposals", {}).get("papers", {})
            or LABEL in cfg.get("projects", {}) or LABEL in cfg.get("publish_roots", [])
            or mirror.resolve() != mirror or (mirror / DOC).is_symlink()
            or any(r["label"] == LABEL or root.is_relative_to(Path(r["path"]).resolve())
                   or Path(r["path"]).resolve().is_relative_to(root) for r in cfg["roots"])
            or not canonical(root)):
        return None
    space = dict(label=LABEL, kind="plain", main=root, docs=[DOC], doc=DOC, slug=SLUG, path=mirror)
    version = cfg["proposals"].get("farsi_released_version")
    if type(version) is int and version > 0:
        space["released_version"] = version
    return space


if __name__ == "__main__":
    print(seed(Path(__file__).resolve().parents[1] / "site"), end="")
