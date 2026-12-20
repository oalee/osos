"""Private, individual decisions. Recheck the live paper grant on every POST."""
from html import escape as esc
import json
import os

import auth
import contributions
import features
import inbox
import identity
from say import join_requests, journeys, paper_reports as reports


def enabled(store):
    return all(features.enabled(store.cfg, key) for key in ("journeys", "paper_reports", "inbox"))


def grants(store, user):
    if (not enabled(store) or os.getenv("OSOS_MADE_BY", "person") != "person"
            or not isinstance(user, auth.PersonSession)
            or not contributions.member(user) or features.identity(user).test):
        return {}
    allowed = dict(inbox.allowed(store, user))
    papers = reports.catalog()
    result = {}
    for label, paper in store.review_papers.items():
        slug = paper["slug"]
        role = allowed.get(label + "/" + paper["doc"])
        if (role and slug in papers and label not in user.get("blocked_papers", ())
                and user["roles"].get(label, user["roles"].get("*")) == role):
            result[slug] = role
    return result


def handle(store, user, form):
    slug = form["slug"]
    role = grants(store, user).get(slug)
    if not role:
        raise PermissionError
    with journeys.ledger(join_requests.DEFAULT_PENDING) as db:
        reports.schema(db)
        if role == "reviewer":
            profile = None
            if form.get("credit") == "linked":
                if not features.enabled(store.cfg, "profile_credits") or not identity.valid_handle(user["account"]):
                    raise PermissionError
                profile = user["account"]
                form = dict(form, credit="named")
            reports.review(db, slug, int(form["version"]), user["id"], user["name"], form, profile=profile)
        elif form["op"] == "result":
            reports.decide(db, slug, user["id"], form)
        else:
            reports.answer(db, slug, user["id"], form)


def hidden(**values):
    return "".join(f'<input type="hidden" name="{key}" value="{esc(str(value))}">'
                   for key, value in values.items())


def choices(key, labels, selected):
    return "".join(f'<label><input type="radio" name="{key}" value="{k}"'
                   + (" checked" if k == selected else "") + f'> {esc(label)}</label>'
                   for k, label in labels.items())


def text(key, label, value):
    return f'<label>{esc(label)}<textarea name="{key}" dir="auto">{esc(value)}</textarea></label>'


def credit(t, pen, selected, linked):
    labels = dict(t["credits"])
    labels["named"] += " · " + pen
    if t.get("offer_profile"):
        labels["linked"] = t["linked_credit"] + " · " + pen
        if linked:
            selected = "linked"
    return f'<fieldset><legend>{t["credit"]}</legend>{choices("credit", labels, selected)}</fieldset>'


def sheet(slug, version, row, user, t, form):
    body = json.loads(row["body"]) if row else []
    content = hidden(slug=slug, version=version, revision=row["revision"] if row else 0)
    content += text("summary", t["summary"], body[0]["text"] if body else "")
    for i, claim in enumerate(reports.claims_for(slug, version)):
        item = body[i+1] if body else {}
        if item and item["claim"] != claim:
            raise ValueError
        content += (f'<fieldset><legend>{esc(claim)}</legend>'
                    + choices(f"mark{i}", t["marks"], item.get("mark"))
                    + text(f"note{i}", t["note"], item.get("text", "")) + "</fieldset>")
    comments = "\n".join(f'{p["number"]} {p["text"]}' for p in body if p["kind"] == "paragraph")
    content += text("comments", t["comments"], comments)
    content += text("mind", t["mind"], body[-1]["text"] if body else "")
    content += f'<p>{t["notice"]}</p>' + credit(t, user["name"], row["credit"] if row else "count", body and body[0].get("profile"))
    return form("reports", content, t["save"], f'<button name="op" value="send">{t["send"]}</button>')


def point_html(point, t):
    kind = point["kind"]
    label = t[kind]
    if kind == "paragraph":
        label = label.format(n=point["number"])
    if kind == "claim":
        label = esc(point["claim"]) + " · " + t["marks"][point["mark"]]
    return f'<h4>{label}</h4><p dir="auto">{esc(point["text"])}</p>'


def read_review(row, author, user, t, form):
    points, answers = json.loads(row["body"]), json.loads(row["answers"])
    base = hidden(slug=row["slug"], version=row["version"], owner=row["owner"], revision=row["revision"])
    changed = [i for i, a in answers.items() if a["action"] == "changed"]
    remaining = len(points) - len(answers)
    body = '<p>' + t["tally"].format(changed=len(changed), unchanged=len(answers)-len(changed),
                                    waiting=remaining) + '</p>'
    if author:
        body += "<p>" + (t["by"] + " " + esc(row["pen"]) if row["credit"] == "named"
                         else t[row["credit"]]) + "</p>"
    pending = row["state"] == "sent"
    if not author and changed:
        body += '<details><summary>' + t["again"] + '</summary>' + "".join(
            point_html(points[int(i)], t) + f'<a href="{esc(answers[i]["value"])}">{t["changed"]}</a>'
            for i in changed) + '</details>'
    for i, point in enumerate(points):
        answer = answers.get(str(i), {})
        content = point_html(point, t)
        if pending and author:
            options = {k: t[k] for k in ("changed", "unchanged")}
            body += form("reports", base + hidden(op="answer", index=i) + content
                         + choices("action", options, answer.get("action"))
                         + text("value", t["reason"], answer.get("value", "")), t["save_answer"])
        else:
            body += content
            if answer:
                value = esc(answer["value"])
                body += f'<p>{t["answer"]} · ' + (f'<a href="{value}">{t["changed"]}</a>'
                        if answer["action"] == "changed" else t["unchanged"] + " · " + value) + "</p>"
    if not pending:
        body += f'<p>{t["approved"]}</p>'
        if row["state"] == "approved":
            body += (f'<a href="/en/papers/{esc(row["slug"])}/versions/#v{int(row["version"])}">'
                     f'{t["view_credit"]}</a>')
    elif author and not remaining:
        body += form("reports", base + hidden(op="approve"), t["approve"])
    elif not author:
        body += form("reports", base + hidden(op="credit") + credit(t, user["name"], row["credit"], points[0].get("profile")),
                     t["change_credit"])
    return body


def panel(store, user, form):
    roles = grants(store, user)
    if not roles:
        return ""
    t = dict(reports.words(), offer_profile=features.enabled(store.cfg, "profile_credits"))
    reviews, results = [], []
    with journeys.ledger(join_requests.DEFAULT_PENDING) as db:
        reports.schema(db)
        for slug, role in roles.items():
            for n in reports.catalog()[slug].get("versions", {}):
                heading = (f'<h3><a href="/en/papers/{slug}/versions/#v{int(n)}">'
                           + esc(slug.replace("-", " ")) + " · " + t["version"].format(n=int(n)) + "</a></h3>")
                if role == "reviewer":
                    row = db.execute("SELECT * FROM sheets WHERE slug=? AND version=? AND owner=?",
                                     (slug, n, user["id"])).fetchone()
                    review = (read_review(row, False, user, t, form) if row and row["state"] != "draft"
                              else sheet(slug, int(n), row, user, t, form))
                    reviews.append(heading + review)
                else:
                    for row in db.execute("""SELECT * FROM sheets WHERE slug=? AND version=?
                                             AND state='sent' AND owner!=?""", (slug, n, user["id"])):
                        reviews.append(heading + read_review(row, True, user, t, form))
            if role == "author":
                for row in db.execute("SELECT * FROM reproductions WHERE slug=? AND actor IS NULL", (slug,)):
                    verdict = row["verdict"]
                    content = hidden(slug=slug, receipt=row["receipt"], op="result")
                    content += f'<h3>{t["verdicts"][verdict]}</h3>'
                    content += "".join(f'<p dir="auto">{esc(row[k])}</p>' for k in
                                       ("statement", "environment", "output", "difference", "credit") if row[k])
                    if verdict == "different":
                        content += text("summary", t["public"], "")
                    button = {"same": "confirm", "different": "error", "failed": "task"}[verdict]
                    results.append(form("reports", content, t[button]))
                for row in db.execute("SELECT statement FROM reproductions WHERE slug=? AND decision='task'", (slug,)):
                    results.append(f'<p>{t["task"]} · {esc(row[0])}</p>')
    return "".join(f'<section id="{key}" lang="en" dir="ltr"><h2>{t[key]}</h2>{"".join(items)}</section>'
                   for key, items in (("reviews", reviews), ("results", results)) if items)


def waiting(store, user):
    """Separate links keep these individual decisions out of the batch API."""
    slugs = [s for s, role in grants(store, user).items() if role == "author"]
    counts = dict(reviews=0, results=0)
    if slugs:
        with journeys.ledger(join_requests.DEFAULT_PENDING) as db:
            reports.schema(db)
            for slug in slugs:
                counts["reviews"] += db.execute("""SELECT count(*) FROM sheets
                    WHERE slug=? AND state='sent' AND owner!=?""", (slug, user["id"])).fetchone()[0]
                counts["results"] += db.execute("""SELECT count(*) FROM reproductions
                    WHERE slug=? AND actor IS NULL""", (slug,)).fetchone()[0]
    return counts
