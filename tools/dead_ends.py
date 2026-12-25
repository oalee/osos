"""Public project records and bilingual index. AI draft, not reviewed by a person."""
from datetime import date
from html import escape as esc
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

import yaml

from say import record_pages
from tools import board_sync, brand, topbar_nav

ROOT = Path(__file__).resolve().parents[1]
FIELDS = dict(tried=160, why=600, happened=900, rules_out=600, who=100)
LABELS = {
    "en": dict(title="Tried, didn’t work", projects="Projects", search="Search records",
               project="Project", all="All projects", reset="Clear", evidence="Evidence",
               why="Why try it?", happened="What happened", rules_out="What this rules out",
               reason="Why it was declined", proposal="Declined proposal", draft="AI draft",
               intro="See what people tried, what happened and what you can rule out before trying again.",
               previous="Previous", next="Next", empty="No matching records.", add="Propose a record",
               hint="Choose a project to propose a record."),
    "fa": dict(title="آزمودیم و جواب نداد", projects="پروژه‌ها", search="جست‌وجو در گزارش‌ها",
               project="پروژه", all="همهٔ پروژه‌ها", reset="پاک کردن", evidence="شواهد",
               why="چرا آزمودیم؟", happened="چه اتفاقی افتاد؟", rules_out="چه چیزی رد می‌شود؟",
               reason="دلیل رد پیشنهاد", proposal="پیشنهاد ردشده", draft="پیش‌نویس هوش مصنوعی",
               intro="پیش از تلاش دوباره ببینید دیگران چه راهی را آزمودند، نتیجه چه بود و چه چیزی را می‌توان کنار گذاشت.",
               previous="قبلی", next="بعدی", empty="گزارشی پیدا نشد.", add="پیشنهاد گزارش",
               hint="برای پیشنهاد گزارش یک پروژه انتخاب کنید.")
}


def evidence(link):
    """Public pages or plain HTTPS citations. No credentials, private routes or query data."""
    if (not isinstance(link, str) or len(link) > 500 or
            re.search(r'[\s\\<>@"%?\x00-\x1f]|\.\.|wlf|/(?:account|edit|api|home|tmp|private)/', link, re.I)):
        return False
    if link.startswith("/"):
        return bool(re.fullmatch(r"/(?:en|fa)/(?:[a-z0-9-]+/)+(?:#[a-zA-Z0-9-]+)?", link))
    url = urlsplit(link)
    return (url.scheme == "https" and bool(re.fullmatch(r"(?:[a-z0-9-]+\.)+[a-z]{2,}", url.netloc, re.I))
            and not url.netloc.lower().endswith((".local", ".localhost", ".internal")))


def validate(row):
    if (not isinstance(row, dict) or set(row) - {"fa"} != {*FIELDS, "date", "evidence", "ai_draft"}
            or type(row["ai_draft"]) is not bool or not isinstance(row["date"], str)
            or date.fromisoformat(row["date"]).isoformat() != row["date"]
            or not isinstance(row["evidence"], list) or not 1 <= len(row["evidence"]) <= 5
            or not all(evidence(link) for link in row["evidence"])):
        raise ValueError("Check date, evidence and record fields.")
    for values in [row] + ([row["fa"]] if "fa" in row else []):
        if values is not row and (not isinstance(values, dict) or values.keys() != FIELDS.keys()):
            raise ValueError("Incomplete translation.")
        for key, size in FIELDS.items():
            value = values[key]
            if (not record_pages.safe(value) or not 0 < len(value) <= size or value != value.strip()
                    or re.search(r"[<>\n]", value)):
                raise ValueError("Check record wording.")
    return row


def load(slug):
    path = board_sync.project_file(slug, "dead-ends.yml")
    rows = yaml.safe_load(path.read_text()) if path.exists() else []
    if not isinstance(rows, list):
        raise ValueError("Expected a list of dead ends.")
    return [validate(row) for row in rows]


def number(value, lang):
    return str(value).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")) if lang == "fa" else str(value)


def tab(slug, count, lang, live):
    attrs = f' data-count-project="{slug}"' if live else ""
    return (f'<a href="/{lang}/dead-ends/?project={slug}">{LABELS[lang]["title"]} '
            f'(<span{attrs}>{number(count, lang)}</span>)</a>')


def article(slug, project, row, lang, *, decline=False):
    t = LABELS[lang]
    text = row.get(lang, row)
    cite = " · ".join(f'<a href="{esc(link)}">{t["evidence"]}'
                      + (f' {number(i, lang)}' if len(row["evidence"]) > 1 else "") + '</a>'
                      for i, link in enumerate(row["evidence"], 1))
    draft = f' · {t["draft"]}' if row["ai_draft"] else ""
    if decline:
        body = f'<p><b>{t["reason"]}</b> <bdi>{esc(text["reason"])}</bdi></p>'
        draft += " · " + t["proposal"]
    else:
        body = '<dl>' + "".join(f'<dt>{t[k]}</dt><dd dir="auto">{esc(text[k])}</dd>'
                                for k in ("why", "happened", "rules_out")) + '</dl>'
    return f'''<article data-project="{esc(slug)}" data-date="{esc(row["date"])}">
<div class="meta"><a href="/{lang}/projects/{esc(slug)}/"><bdi>{esc(project)}</bdi></a>
 · <time dir="ltr">{number(row["date"], lang)}</time>{draft}</div>
<h2 dir="auto">{esc(text["tried"])}</h2>{body}
<footer><bdi>{esc(text["who"])}</bdi> · {cite}</footer></article>'''


def title(slug, name, lang):
    if lang == "fa":
        return {"osos": "پلتفرم " + brand.FA, "video-explanations": "ویدیوهای توضیحی", "qa": "پرسش‌ها و پاسخ‌ها"}.get(slug, name)
    return name


def index(records, titles, lang, intake, live):
    t = LABELS[lang]
    fa = lang == "fa"
    font = '<link rel="stylesheet" href="/assets/vazirmatn.css">' if fa else ""
    rows = [(slug, row) for slug, group in records.items() for row in group]
    names = {slug: title(slug, titles[slug], lang) for slug in records}
    options = "".join(f'<option value="{s}" dir="auto">{esc(name)}</option>'
                      for s, name in sorted(names.items(), key=lambda p: p[1]))
    cards = "".join(article(slug, names[slug], row, lang)
                    for slug, row in sorted(rows, key=lambda x: x[1]["date"], reverse=True))
    add = (f'<span id="hint">{t["hint"]}</span><a id="propose" hidden>{t["add"]}</a>' if intake else "")
    return f'''<!doctype html>
<html lang="{lang}" dir="{"rtl" if fa else "ltr"}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t["title"]} · {esc(brand.name(lang))}</title>
{topbar_nav.THEME}{font}
<link rel="stylesheet" href="/en/_app/shell.css">
<link rel="stylesheet" href="/en/_app/ds.css">
<link rel="stylesheet" href="/en/_app/dead-ends.css">
<script defer src="/en/_app/dead-ends.js"></script>
</head><body>{topbar_nav.TAG}
<main class="items" id="dead-ends" data-live="{int(live)}">
<header><a href="/{lang}/projects/">{t["projects"]}</a> · {t["draft"]}
<h1>{t["title"]}</h1><p>{t["intro"]}</p></header>
<form hidden role="search"><label>{t["search"]}<input type="search" dir="auto" name="q"></label>
<label>{t["project"]}<select name="project"><option value="">{t["all"]}</option>{options}</select></label>
<button type="reset">{t["reset"]}</button></form>
<div class="barline"><output aria-live="polite"></output>{add}</div>
<p id="none" hidden>{t["empty"]}</p>
<div id="entries">{cards}</div>
<div class="pager" hidden><button id="prev">{t["previous"]}</button><button id="next">{t["next"]}</button></div>
</main></body></html>'''


def build(dist, entries, catalog, moved):
    flags = json.loads((ROOT / "editor/config.json").read_text())["features"]
    live = flags.get("public_copies") is True and flags.get("proposal_pages") is True
    records = {slug: load(slug) for slug, entry in entries.items()
               if slug in catalog and board_sync.visible(entry) and f"/en/projects/{slug}/" not in moved}
    for ext in ("css", "js"):
        file = "dead-ends." + ext
        (dist / "en/_app" / file).write_text((ROOT / "shell" / file).read_text())
    for lang in LABELS:
        folder = dist / lang / "dead-ends"
        folder.mkdir(parents=True, exist_ok=True)
        page = index(records, {s: entries[s]["title"] for s in records}, lang,
                     flags.get("dead_end_proposals") is True, live)
        (folder / "index.html").write_text(page)
    return {slug: len(rows) for slug, rows in records.items()}, live
