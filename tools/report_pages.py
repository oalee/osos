"""Static rendering from a reviewed public snapshot, never the private ledger."""
from datetime import date
from html import escape
from urllib.parse import urlencode

import credit_labels
from contribution_door import live_kinds
from say import paper_reports as reports
from say.reproduction_form import instructions


def text(value):
    return escape(reports.safe_text(value))


def reviews(slug, version):
    if not reports.public_paper(slug):
        return ""
    rows = reports.load("OSOS_APPROVED_REPORTS").get(slug, {}).get("versions", {}).get(str(version), [])
    if not rows:
        return ""
    claims = reports.claims_for(slug, version)
    t = reports.words()
    html = []
    for row in rows:
        if credit_labels.test_credit(row):
            continue
        credit = row["credit"]
        if credit == "count":
            html.append(f'<p>{t["count"]}</p>')
            continue
        if credit not in ("named", "unnamed"):
            raise ValueError
        label = t["unnamed"] if credit == "unnamed" else t["by"] + " <bdi>" + text(row["pen"]) + "</bdi>"
        points = row["points"]
        if ([p["claim"] for p in points if p["kind"] == "claim"] != claims
                or points[0]["kind"] != "summary" or points[-1]["kind"] != "mind"):
            raise ValueError
        html.append(f'<details lang="en" dir="ltr"><summary>{label}</summary><ol>')
        for point in points:
            kind = point["kind"]
            heading = t[kind]
            if kind == "paragraph":
                heading = heading.format(n=int(point["number"]))
            elif kind == "claim":
                heading = text(point["claim"]) + " · " + t["marks"][point["mark"]]
            elif kind not in ("summary", "mind"):
                raise ValueError
            answer = point["answer"]
            value = answer["value"]
            if answer["action"] == "changed":
                reports.checked_answer(slug, "changed", value)
                reply = f'<a href="{escape(value)}">{t["changed"]}</a>'
            elif answer["action"] == "unchanged":
                reply = t["unchanged"] + " · " + text(value)
            else:
                raise ValueError
            html.append(f'<li><strong>{heading}</strong><p dir="auto">{text(point["text"])}</p>'
                        f'<p>{t["answer"]} · {reply}</p></li>')
        html.append("</ol></details>")
    return "".join(html)


def result(slug, statement):
    if not reports.public_paper(slug):
        return ""
    recipes = reports.catalog().get(slug, {}).get("results", {})
    matched = [k for k, item in recipes.items() if item["statement"] == statement]
    if not matched:
        return ""
    key, = matched
    recipe = reports.recipe(slug, key)
    group = reports.load("OSOS_APPROVED_REPORTS").get(slug, {}).get("results", {}).get(key)
    if group and group["statement"] != statement:
        raise ValueError("Reproduction target changed")
    rows = group["reports"] if group else []
    t = reports.words()
    body = []
    if "reproduce" in live_kinds():
        place = f"/en/papers/{slug}/results/#p-{key}"
        query = urlencode(dict(do="reproduce", on=place))
        body.append(f'<details><summary>{t["reproduce"]}</summary>{instructions(recipe, t)}'
                    f'<a href="/say?note&amp;{escape(query)}">{t["submit"]}</a></details>')
    count = 0
    for row in rows:
        if credit_labels.test_credit(row):
            continue
        if "error" in row:
            body.append(f'<aside><strong>{t["error"]}</strong><p dir="auto">{text(row["error"])}</p></aside>')
        else:
            count += 1
            name = text(row["pen"]) if row["pen"] else t["reader"]
            day = date.fromisoformat(row["day"]).isoformat()
            body.append('<p>' + t["credit_line"].format(name=f'<bdi>{name}</bdi>', day=day) + '</p>')
    if count:
        body.append('<p>' + t["total"].format(n=count) + '</p>')
    return f'<section lang="en" dir="ltr" id="p-{key}">{"".join(body)}</section>' if body else ""
