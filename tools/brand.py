"""Public copy shared by the static builders and the editor, loaded once per process."""
from functools import lru_cache
from html import escape, unescape
from pathlib import Path
import json
import re

import yaml


def load():
    data = yaml.safe_load((Path(__file__).resolve().parents[1] / "site/brand.yml").read_text(encoding="utf-8"))
    for value in [data["technical"], *(data[key][lang] for key in ("name", "descriptor", "previous")
                                       for lang in ("en", "fa"))]:
        if not isinstance(value, str) or not value.strip() or not value.replace("\u200c", "").isprintable():
            raise ValueError("Brand labels must be nonempty single lines")
    return data


DATA = load()
EN, FA = DATA["name"]["en"], DATA["name"]["fa"]
TECHNICAL = DATA["technical"]
PREVIOUS = DATA["previous"]


def name(lang):
    return FA if lang == "fa" else EN


def title(text):
    """Remove only a site suffix, including old ones on translated reader pages."""
    prefix, sep, suffix = unescape(text).rpartition("·")
    if sep and suffix.strip() in (EN, FA, *PREVIOUS.values(), "OSOS"):
        return prefix.strip()
    return unescape(text).strip()


def expand(value):
    """Resolve explicit placeholders in UI copy after YAML parsing, before escaping."""
    if isinstance(value, dict):
        return {key: expand(item) for key, item in value.items()}
    if isinstance(value, list):
        return [expand(item) for item in value]
    if isinstance(value, str):
        return (value.replace("BrandNameEn", EN).replace("BrandNameFa", FA)
                .replace("BrandTechnical", TECHNICAL)
                .replace("BrandDescriptorEn", DATA["descriptor"]["en"])
                .replace("BrandDescriptorFa", DATA["descriptor"]["fa"]))
    return value


def script(source):
    """Shell labels occur in single-quoted JS strings, including after minification."""
    def literal(text):
        return json.dumps(text, ensure_ascii=False)[1:-1].replace("'", "\\u0027").replace("<", "\\u003c")
    return source.replace("BrandNameEn", literal(EN)).replace("BrandNameFa", literal(FA))


def markup(source):
    return source.replace("BrandNameEn", escape(EN)).replace("BrandNameFa", escape(FA))


# Old English MyST labels double as gettext keys. Exclude scholarly names,
# reference titles and the technical expansion in both languages.
def reader_text(text, *, html=False):
    return READER_LABEL.sub(lambda m: escape(EN) if html else EN, text)


READER_LABEL = re.compile(
    r"(?<!Open Source )(?<!Center for )(?<!Recommendation on )(?<!Royal Society )"
    r"(?<!aims of )\b" + re.escape(PREVIOUS["en"]) +
    r"\b(?! Collaboration| Framework| now[.:]|[.:] One Term)")


# Old gettext keys still use the short name. Only the displayed copy changes.
# File names, identifiers and the three ways the technical name is defined
# are not mentions of the product.
_EXPANSION = re.escape(TECHNICAL.removesuffix(" (OSOS)"))
MENTION = re.compile(
    rf"{_EXPANSION} \(OSOS\)|OSOS (?:stands for {_EXPANSION}|\({_EXPANSION}\))"
    r"|(?:[\w/.-]+-)?OSOS\.(?:md|yml|py|js)\b"
    r"|(?P<name>\bOSOS\b|اوسوس)"
)


def public_text(text, lang, *, html=True):
    """HTML text or a display attribute, never a URL, script or source record."""
    if "OSOS" not in text and "اوسوس" not in text:
        return text
    label = escape(name(lang)) if html else name(lang)
    if lang == "fa":
        text = text.replace(PREVIOUS["fa"] + " (OSOS)", label)
    return MENTION.sub(lambda m: label if m["name"] else m[0], text)


_LITERAL = re.compile(r"(`[^`\n]*`|https?://[^\s<>]+|(?:[\w.-]*/)+[\w./-]+)")


def prose(text, lang="en"):
    """Resolve legacy product names without changing inline code or link targets."""
    pieces = _LITERAL.split(text)
    pieces[::2] = [_prose_piece(part, lang) for part in pieces[::2]]
    return "".join(pieces)


def _prose_piece(text, lang):
    technical = TECHNICAL.removesuffix(" (OSOS)")
    for phrase in (TECHNICAL, f"OSOS ({technical})", f"OSOS stands for {technical}"):
        text = text.replace(phrase, name(lang))
    text = re.sub(re.escape(technical) + r"(?! Methodology)", lambda _: name(lang), text)
    return public_text(reader_text(expand(text)), lang, html=False)


def _key(text):
    return " ".join(text.replace("’", "'").split())


@lru_cache(maxsize=1)
def reader_catalog():
    """Share the translations of page headings with cards, breadcrumbs and links."""
    import translate

    root = Path(__file__).resolve().parents[1] / "locales/fa/LC_MESSAGES"
    labels = {}
    for path in [root / "items.po", root / "decisions.po", root / "_site.po",
                 *sorted((root / "projects").rglob("*.po")), root / "reader.po"]:
        for block in translate.parse_blocks(path.read_text(encoding="utf-8")):
            if not block["msgid"] or not block["msgstr"] or block["obsolete"] or "fuzzy" in block["flags"]:
                continue
            # Only take titles from prose catalogues, never Markdown or paragraphs.
            if path.parent != root and not any(line in block["lines"] for line in
                    ("#. type: Title #", "#. type: Yaml Front Matter Hash Value: title")):
                continue
            key = _key(block["msgid"].strip("*")).replace("$", "USD ")
            value = block["msgstr"].strip("*")
            if (path.name != "reader.po" and len(key) < 12 and key != "Appendices"
                    or "\n" in block["msgid"] or "[" in key):
                continue
            if PREVIOUS["en"] in key and READER_LABEL.search(key):
                value = value.replace(PREVIOUS["fa"], FA)
            if "OSOS" in key:
                value = value.replace("اوسوس", FA)
            labels[key] = value
            current = reader_text(key).replace("OSOS", EN)
            labels[current] = value
            if EN in current:
                labels[current.replace(EN, "OSOS")] = value
                labels[current.replace(EN, FA)] = value
    return labels


def farsi_label(text, *, html=True):
    """Translate a whole label, allowing reader suffixes and record prefixes."""
    if not re.search("[A-Za-z]", text) and "ترجمه نشده" not in text:
        return text
    labels = reader_catalog()

    def local(match):
        raw = match[0]
        label = raw.strip()
        # Reader titles may carry a record number or the name of a view.
        label = re.sub(r"^[A-Z]-[0-9]+ +|^پاسخ به: +|: نسخه‌ها$| +\(به انگلیسی\)$", "", label)
        source = _key(unescape(label) if html else label).replace("$", "USD ")
        value = labels.get(source)
        if value is None:
            return raw
        return raw.replace(label, escape(value) if html else value)

    # A title may also be the last part of a breadcrumb or a caption.
    return re.sub(r"[^·›]+", local, text)
