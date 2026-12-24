"""Shared reading of the versions data (docs/DESIGN-2026-12-12-VERSIONS.md): pages, entries, words, the store, the Git links.
Used by tools/page_versions.py, tools/versions_page.py and tools/dashboard_export.py. Python standard library and PyYAML only."""
if __package__:
    from . import brand
else:
    import brand
import hashlib, json, os, re, subprocess
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
BUILD = os.path.join(SITE, "_build")
STORE = os.path.join(BUILD, "pages")
SNAPS = os.path.join(BUILD, "snapshots")
SITE_URL = os.environ.get("SITE_URL", "https://ososcience.duckdns.org").rstrip("/")
LANGS = ("en", "fa")


def load(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def pages():
    registry = load("site/pages.yml")
    pages = registry.get("pages") or []
    if os.getenv("OSOS_STANDALONE_INDEXES") == "1":
        for page in pages:
            if "directory" in page:
                # Preserve the existing Explorer fallback for other languages.
                if not page["addresses"].get("fa"):
                    page["addresses"]["fa"] = page["addresses"]["en"].copy()
                page["addresses"]["en"].insert(0, page["directory"])
                page["own"].append(page["directory"].lstrip("/") + "index.html")
    return sorted(pages, key=lambda p: p.get("order", 50))


def entries():
    return load("site/versions.yml").get("versions") or []


def words():
    return brand.expand(load("site/versions-words.yml"))


def tr(node, lang, **fill):
    """a {en, fa} word with {x}, {d}, {who} filled; falls back to English"""
    s = (node or {}).get(lang) or (node or {}).get("en") or ""
    for k, v in fill.items():
        s = s.replace("{%s}" % k, str(v))
    return s


def slug(text):
    """the anchor of a dashboard item: from its English title, so no id is ever printed"""
    s = re.sub(r"[^a-z0-9]+", "-", re.sub(r"\b[A-Z]-\d{3}\b", "", str(text)).lower()).strip("-")
    return s[:60].strip("-") or "item"


def git_ok(commit):
    if not commit:
        return True
    return subprocess.run(["git", "-C", ROOT, "cat-file", "-e", str(commit) + "^{commit}"], capture_output=True).returncode == 0


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def releases(page):
    """the stored releases of a page, oldest first (written by page_versions.py freeze)"""
    f = os.path.join(STORE, page, "releases.json")
    if not os.path.exists(f):
        return []
    return json.load(open(f, encoding="utf-8"))
