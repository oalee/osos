"""Public platform Overview with audited reader actions and aggregate counts."""
from datetime import date
from html import escape
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
PAPER = "open-science-civic-tech"


def number(value, lang):
    text = str(value)
    return text.translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")) if lang == "fa" else text


def gate_result(item, lang):
    result = item.get("result") or {}
    count, goal = result.get("count"), result.get("goal")
    if (type(count) is int and count >= 0 and type(goal) is int and goal > 0
            and result.get(lang)):
        return f'{number(count, lang)} {"از" if lang == "fa" else "of"} {number(goal, lang)} {result[lang]}'
    return None


def views(rows, lang):
    """Sum the reported period, with no visitor identity or per-page detail."""
    if not rows or not isinstance(rows, list):
        return None
    days = []
    total = 0
    for row in rows:
        if not isinstance(row, dict) or type(row.get("count")) is not int or row["count"] < 0:
            return None
        try:
            days.append(date.fromisoformat(str(row.get("day"))))
        except ValueError:
            return None
        total += row["count"]
    start, end = min(days), max(days)
    span = str(start) if start == end else f"{start} – {end}"
    return f'{number(total, lang)} · <bdi dir="ltr">{number(span, lang)}</bdi>'


def blocks(lang, words, config, items, visits):
    from tools.paper_workspace import allowed_papers

    # Limit claims to reader actions and the specific English paper tested in
    # docs/design/access-audit.md. A newly enabled switch adds no public copy.
    flags = config.get("features") or {}
    available = [words["read"]]
    if config.get("signup") == "open":
        available.append(words["join"])
    copy = allowed_papers(copies=True, cfg=config).get(PAPER)
    if copy:
        version = config["proposals"]["papers"][copy[0]]["released_version"]
        available.append(words["copy"].format(version=number(version, lang)))
    if flags.get("error_pilot") is True and PAPER in allowed_papers(cfg=config):
        available.append(words["report" if copy else "report_only"])
    catalogue = config.get("follow_release_api")
    if flags.get("following") is True and isinstance(catalogue, str) and Path(catalogue).is_absolute():
        available.append(words["follow"])

    gate = next((i for i in items if i.get("gate") is True and i.get("state") != "done"), {})
    question = (gate.get("test") or {}).get(lang)
    result = gate_result(gate, lang) or words["unknown"]
    words = {key: escape(value) for key, value in words.items()}
    action = words["correct" if copy and config.get("signup") == "open" else "check"]
    return f"""<div class="platform-status">
<section><h2>{words['works']}</h2><p>{escape(' '.join(available))}</p>
<p class="status-note"><a href="/{lang}/finances/">{words['visits']}</a> · {views(visits, lang) or words['unknown']}</p></section>
<section><h2>{words['testing']}</h2>
{f'<p>{escape(question)}</p>' if question else ''}
<p><strong>{escape(result)}</strong></p><a href="/{lang}/roadmap/">{words['plan']}</a></section>
<section id="ways-to-help"><h2>{words['needed']}</h2><ul>
<li><strong>{words['readers']}</strong> <a href="/{lang}/">{words['start']}</a> {words['try']}</li>
<li><strong>{words['outsiders']}</strong> <a href="/en/papers/{PAPER}/">{words['paper']}</a> {action}</li>
<li><strong>{words['backup']}</strong> {words['restore']}</li>
<li><strong>{words['farsi']}</strong> <a href="/fa/how-it-works/">{words['review']}</a> {words['reword']}</li>
</ul><p class="status-note">{words['reply']}</p></section></div>"""


def render():
    words = yaml.safe_load((ROOT / "site/projects/osos/status.yml").read_text())
    config = json.loads((ROOT / "editor/config.json").read_text())
    plan = yaml.safe_load((ROOT / "docs/board/roadmap.yml").read_text())
    path = ROOT / "site/finances/visits.yml"
    visits = yaml.safe_load(path.read_text()) if path.is_file() else None
    return {lang: blocks(lang, words[lang], config, plan.get("items", []), visits) for lang in ("en", "fa")}
