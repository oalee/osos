"""Localize legacy reader labels before indexing, without changing the source record.

The Astro shell, translated wiki boilerplate and older redirects come from
separate builds. Leave gettext keys, quoted material and archive files intact.
"""
from html import escape
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import brand

# These labels are also gettext message IDs. Keep the keys stable for translators.
OLD_TITLE = "OSOS: " + brand.TECHNICAL.removesuffix(" (OSOS)")
EN, FA = brand.PREVIOUS["en"], brand.PREVIOUS["fa"]


# Match UI copy, never replace arbitrary occurrences in articles or a record.
LABELS = (
    OLD_TITLE, "OSOS is open itself", "The OSOS author",
    "OSOS platform", "OSOS, the platform", "About OSOS", "Why both: OSOS",
    "The vision of OSOS", "How OSOS works", "OSOS on one page", "OSOS Explorer",
    "Back to OSOS", "What OSOS can learn from Taiwan", "OSOS ideas: a shared idea bank",
    "what OSOS tried", "what OSOS has asked", "history of OSOS itself",
    "counted for the project OSOS", "Counted for the project OSOS",
    "questions about OSOS", "ask most about OSOS", "why OSOS chose", "person runs OSOS",
    "اوسوس خودش هم باز است", "چشم‌اندازِ OSOS", "OSOS چگونه کار می‌کند",
    "درس‌های تایوان برای اوسوس", "چرا هر دو: اوسوس", "سامانهٔ اوسوس", "بستر اوسوس",
    "بانک ایده‌های اوسوس", "اوسوس، خودِ بستر", "پرتکرار درباره‌ی اوسوس",
    "درباره‌ی اوسوس می‌پرسند", "چرا اوسوس چیزی", "اوسوس را یک نفر",
    "آنچه اوسوس پرسیده", "تغییرات خود اوسوس", "OSOS چیست و چرا؟",
)
# Translated platform links. The movement has the same old Farsi name.
FA_LINKS = tuple(label.replace("اوسوس", FA).replace("OSOS", FA)
                 for label in LABELS if any(ord(c) > 127 for c in label)) + (
    "درباره‌ی " + FA, FA + "، بستر", "درس‌های تایوان برای " + FA,
)
LABEL = re.compile("|".join(map(re.escape, LABELS)))
# Skip code and quotes as whole blocks. Pass other markup through byte for byte.
PART = re.compile(r'<!--.*?-->|<(script|style|blockquote|q|pre|code|svg)\b[^>]*>.*?</\1>'
                  r'|<(?:"[^"]*"|[^">])*>|[^<]+', re.S | re.I)
DISPLAY = re.compile(r'((?:aria-label|placeholder|title|content)=")([^"]*)"')
OLD = re.compile(r'\bOSOS\b|اوسوس')


def display(text, lang):
    name = escape(brand.name(lang))
    text = text.replace(OLD_TITLE, name)
    text = text.replace("How OSOS works", "How it works")
    return OLD.sub(lambda m: name, text)


def render(source, route):
    lang = "fa" if route.startswith("fa/") else "en"
    # Wiki articles keep existing translation keys and attributed quotations.
    wiki = route.startswith(("fa/wiki-", "en/wiki-"))
    record = route.partition("/")[2].partition("/")[0] in {
        "record", "records", "item", "decisions", "history", "provenance", "explorations",
    }

    def translated(text):
        # MyST English copy is still used as a translation key. Never change
        # paper prose, quoted passages or bibliographic titles.
        if not record and not route.startswith(("en/papers/", "fa/papers/")):
            text = brand.reader_text(text, html=True)
        if lang == "fa":
            for label in FA_LINKS:
                text = text.replace(label, label.replace(FA, escape(brand.FA)))
        return text

    title = False
    in_main = False

    def change(m):
        nonlocal title, in_main
        s = m[0]
        if m[1] or s.startswith("<!--"):
            return s
        if s.startswith("<main"):
            in_main = True
        elif s.startswith("</main"):
            in_main = False
        if record and in_main:
            return s
        if s.startswith("<"):
            title = s.startswith("<title")
            if s.startswith("<meta ") and 'name="description"' not in s:
                return s
            if record and not s.startswith(('<a class="brand"', '<header', '<nav')):
                return s
            return DISPLAY.sub(lambda a: a[1] + display(translated(a[2]), lang) + '"', s)
        s = translated(s)
        if title:
            if lang == "fa" and s.strip() == FA:
                return escape(brand.FA)
            # A record title can itself be historical. Only its suffix belongs to the site.
            if record:
                return re.sub(r" · OSOS$", lambda a: display(a[0], lang), s)
            return display(s, lang)
        if wiki or s.strip() in ("OSOS", "اوسوس"):
            return display(s, lang)
        return LABEL.sub(lambda a: display(a[0], lang), s)

    return PART.sub(change, brand.markup(source))


def build(root):
    for asset in ("assets/osos-topbar.js", "assets/receipt.js", "en/_app/shell.js", "en/_app/papers.js"):
        path = root / asset
        if path.is_file() and not path.is_symlink():
            path.write_text(brand.script(path.read_text(encoding="utf-8")), encoding="utf-8")

    # Explorer creates its breadcrumb and title after the page loads. Limit
    # changes to its own literal labels, never graph data or script identifiers.
    for path in (root / "explore/assets").glob("index-*.js"):
        if path.is_symlink():
            continue
        source = path.read_text(encoding="utf-8")
        result = source
        for label in ('"OSOS"', '" · OSOS"', '"Status · OSOS"', '"A feature for OSOS"',
                      'What OSOS is for, and the ways'):
            result = result.replace(label, brand.script(label.replace("OSOS", "BrandNameEn")))
        if source != result:
            path.write_text(result, encoding="utf-8")

    for path in root.rglob("*.html"):
        route = path.relative_to(root).as_posix()
        if path.is_symlink() or route.startswith(("v/", "versions/", "provenance-files/", "variants/")):
            continue
        source = path.read_text(encoding="utf-8")
        if not any(key in source for key in ("OSOS", "اوسوس", EN, FA, "BrandName")):
            continue
        result = render(source, route)
        if source != result:
            path.write_text(result, encoding="utf-8")


if __name__ == "__main__":
    build(Path(sys.argv[1]))
