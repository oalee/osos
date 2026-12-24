"""Localize legacy reader labels before indexing, without changing the source record.

The Astro shell, translated wiki boilerplate and older redirects come from
separate builds. Leave gettext keys, quoted material and archive files intact.
"""
from html import escape
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import brand

# These labels are also gettext message IDs. Keep the keys stable for translators.
OLD_TITLE = "OSOS: " + brand.TECHNICAL.removesuffix(" (OSOS)")
EN, FA = brand.PREVIOUS["en"], brand.PREVIOUS["fa"]


# Translated platform links. The movement has the same old Farsi name.
FA_LINKS = tuple(label.replace("اوسوس", FA).replace("OSOS", FA) for label in (
    "اوسوس خودش هم باز است", "چشم‌اندازِ OSOS", "OSOS چگونه کار می‌کند",
    "درس‌های تایوان برای اوسوس", "چرا هر دو: اوسوس", "سامانهٔ اوسوس", "بستر اوسوس",
    "بانک ایده‌های اوسوس", "اوسوس، خودِ بستر", "پرتکرار درباره‌ی اوسوس",
    "درباره‌ی اوسوس می‌پرسند", "چرا اوسوس چیزی", "اوسوس را یک نفر",
    "آنچه اوسوس پرسیده", "تغییرات خود اوسوس", "OSOS چیست و چرا؟",
)) + (
    "درباره‌ی " + FA, FA + "، بستر", "درس‌های تایوان برای " + FA,
)
# Do not serialize the document. Existing scripts, quotes, code, identifiers,
# links and archived changes must survive byte for byte.
PART = re.compile(r'<!--.*?-->|<(script|style|blockquote|q|pre|code|svg|cite|ins|del|textarea)\b[^>]*>.*?</\1>'
                  r"""|<(?:"[^"]*"|'[^']*'|[^'">])*>|[^<]+|<""", re.S | re.I)
DISPLAY = re.compile(r'(\s(?:aria-label|placeholder|alt|title|content)=")([^"]*)"')
PERSIAN = re.compile("[آ-ی]")
DRAFT = '<p class="aidraft ds-note" lang="fa" dir="rtl" data-pagefind-ignore>ترجمهٔ فارسی پیش‌نویس هوش مصنوعی است و هنوز بازبینی نشده است.</p>'


def render(source, route):
    lang = "fa" if route.startswith("fa/") else "en"
    source = brand.markup(source)
    # Revision comparisons and commit logs are historical quotations.
    if re.match(r"^(?:en|fa)/(?:versions/|(?:papers/[^/]+|osos-paper)/(?:changes/|versions/v))", route):
        return source
    fa = lang == "fa"
    section = route.partition("/")[2].partition("/")[0]
    record = section in {"record", "records", "item", "decisions", "history", "provenance", "explorations", "papers"}
    if fa and section == "records":
        # Match the English record header. Keep the stable identifiers in links.
        kind = re.search(r'<p class="kind">([^<]+?) · <span dir="ltr">[a-z-]+/[A-Z]-\d+</span>', source)
        if kind:
            source = source.replace(kind[0], '<p class="kind">' + kind[1], 1)
            source = re.sub(r'(<span aria-current="page">)[A-Z]-\d+</span>',
                            lambda m: m[1] + kind[1] + "</span>", source, count=1)
        source = re.sub(r'(<h1[^>]*>)<span class="rid" dir="ltr">[A-Z]-\d+</span> ', r"\1", source)
        source = re.sub(r'(<title>)[A-Z]-\d+ ', r"\1", source)

    def display(text):
        text = text.replace(OLD_TITLE, escape(brand.name(lang)))
        if fa:
            if text.endswith(" · OSOS"):
                text = text.removesuffix("OSOS") + escape(brand.FA)
            text = brand.farsi_label(text)
            for label in FA_LINKS:
                if label in text:
                    text = text.replace(label, label.replace(FA, escape(brand.FA)))
        if not record:
            text = brand.reader_text(text, html=True)
        if not fa:
            text = text.replace("How OSOS works", "How it works")
        # A Farsi page may contain a full English source passage.
        return brand.public_text(text, "en" if fa and re.search("[a-z]", text) and not PERSIAN.search(text) else lang)

    output = []
    translated = False
    source_work = route.startswith("fa/item/work/")
    for match in PART.finditer(source):
        part = match[0]
        if match[1] or part.startswith("<!--"):
            output.append(part)
        elif part.startswith("<"):
            if not part.startswith("<meta ") or 'name="description"' in part:
                part = DISPLAY.sub(lambda a: a[1] + display(a[2]) + '"', part)
            output.append(part)
        else:
            tag = output[-1] if output else ""
            # Keep original bibliographic titles, including a book with a name
            # that also occurs as an ordinary topic in the translation catalogue.
            original = fa and (source_work and tag.startswith(("<title", "<h1"))
                               or "/item/work/" in tag or 'class="cite"' in tag
                               or 'href="http' in tag and "hreflang=" in tag
                               or 'class="srcl' in tag and 'href="http' in tag
                               or tag.startswith("<bdi") and route.startswith("fa/people/") and 'dir="ltr"' in tag)
            if fa and tag == "<title>" and part.strip() == FA:
                text = escape(brand.FA)
            else:
                text = part if original else display(part)
            if fa and tag.startswith("<") and not tag.startswith(("</", "<!")) and tag.count("<") == 1:
                if text != part and PERSIAN.search(text):
                    translated = True
                    output[-1] = tag.replace(' lang="en"', ' lang="fa"').replace(' dir="ltr"', ' dir="rtl"')
                elif (original or tag.startswith("<bdi")) and "lang=" not in tag and re.search("[A-Za-z]", text):
                    if not PERSIAN.search(text.split(" · ")[0]):
                        output[-1] = tag[:-1] + ' lang="en">'
            output.append(text)
    result = "".join(output)
    if translated and 'این بخش هنوز ترجمه نشده است' in result:
        result = result.replace('این بخش هنوز ترجمه نشده است',
                                'ترجمهٔ فارسی پیش‌نویس هوش مصنوعی است. بخش‌هایی از متن هنوز انگلیسی است.', 1)
    if translated and not re.search("پیش‌نویس (?:نوشته‌شده با )?هوش مصنوعی|ترجمه(?:ٔ| با) هوش مصنوعی|data-ai-draft", result):
        result = result.replace("</h1>", "</h1>" + DRAFT, 1)
    return result


def browser_rows(root):
    """Match the visible HTML when a filter reloads a card from JSON."""
    for lang in ("en", "fa"):
        for path in (root / lang / "people").rglob("rows.json"):
            yield path, lang
    yield root / "api/doors.json", "en"
    yield root / "api/items.json", "en"
    yield root / "api/projects-rows.json", "en"
    for path in (root / "api/items").glob("*.json"):
        yield path, "en"


def update_rows(root):
    def label(value, lang):
        if not isinstance(value, str) or not any(key in value for key in ("BrandName", "OSOS", "اوسوس")):
            return value
        value = brand.expand(value)
        if lang == "fa":
            value = brand.farsi_label(value, html=False)
        return brand.public_text(value, lang, html=False)

    for path, lang in browser_rows(root):
        if path.is_symlink() or not path.is_file():
            continue
        raw = path.read_text(encoding="utf-8")
        if path.name != "doors.json" and not any(key in raw for key in ("BrandName", "OSOS", "اوسوس")):
            continue
        data = json.loads(raw)
        if path.name.endswith("-summaries.json"):
            for pair in data.values():
                pair[0], pair[1] = label(pair[0], "en"), label(pair[1], "fa")
        else:
            if path.name == "doors.json":
                for project in data["projects"].values():
                    title = label(project["title"], "en")
                    project["title"] = title
                    translated = brand.farsi_label(title, html=False)
                    if translated != title:
                        project["title_fa"] = translated
                    elif project.get("title_fa"):
                        project["title_fa"] = label(project["title_fa"], "fa")
                rows = data.get("search", [])
            else:
                rows = data["rows"] if path.name == "projects-rows.json" else data
            for row in rows:
                for key in ("title", "title_fa", "summary", "summary_fa", "meta", "t", "g", "q", "x"):
                    if key in row:
                        row[key] = label(row[key], "fa" if key.endswith("_fa") else lang)
                if isinstance(row.get("paper"), dict) and "title" in row["paper"]:
                    row["paper"]["title"] = label(row["paper"]["title"], lang)
        path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def build(root):
    update_rows(root)
    for asset in ("assets/osos-doors.js", "assets/osos-topbar.js", "assets/receipt.js", "en/_app/shell.js", "en/_app/papers.js"):
        path = root / asset
        if path.is_file() and not path.is_symlink():
            source = path.read_text(encoding="utf-8")
            if asset == "assets/osos-doors.js":
                source = source.replace("text: 'OSOS'", "text: FA ? 'BrandNameFa' : 'BrandNameEn'")
            path.write_text(brand.script(source), encoding="utf-8")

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
        if not route.startswith("fa/") and not any(key in source for key in ("OSOS", "اوسوس", EN, FA, "BrandName")):
            continue
        result = render(source, route)
        if source != result:
            path.write_text(result, encoding="utf-8")


if __name__ == "__main__":
    build(Path(sys.argv[1]))
