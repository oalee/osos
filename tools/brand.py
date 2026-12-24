"""Public copy shared by the static builders and the editor, loaded once per process."""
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
    r"\b(?! Collaboration| Framework| now:|: One Term)")
