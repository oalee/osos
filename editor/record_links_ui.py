"""Public counts, private reviews and no-script target selection."""
from datetime import datetime, timezone
from html import escape as esc
from itertools import islice
import re
from urllib.parse import parse_qs, urlencode

import decision as decisions_ui
import accounts
import features
import record_links as links
from record_edit import hidden, navigation
from say.record_links import address, RELATIONS, ROUTE


def anchor(url, title):
    return f'<a href="{esc(url)}"><bdi>{esc(title)}</bdi></a>'


def evidence(row, t):
    def line(word, value):
        return f'<p><strong>{word}</strong> <bdi>{esc(value)}</bdi></p>'

    def stamp(word, field, who):
        day = datetime.fromtimestamp(row[field], timezone.utc).date().isoformat()
        return line(word, row[who] + " · " + day)

    text = stamp(t("Proposed by"), "sent", "proposer")
    text += line(t("Why"), row["why"]) + line(t("Where to look"), row["location"])
    if row["decided"]:
        label = t("Accepted by") if row["accepted"] else t("Not accepted by")
        if row["accepted"] and row["self_review"]:
            label = t("Accepted by the proposer")
        if row["state"] == "returned":
            label = decisions_ui.statuses(t)["returned"]
        text += stamp(label, "decided", "reviewer")
        text += line(t("Reason"), row["reason"])
    if row["withdrawn"]:
        text += stamp(t("Withdrawn by"), "withdrawn", "withdrawn_by") + line(t("Reason"), row["withdrawal"])
    return text


def movement(db, row, t):
    for side in ("source", "target"):
        old = row["origin_" + side]
        if old != row[side]:
            # RECORD-MERGE preserves the original public slug in both operations.
            import record_merge
            merged = record_merge.canonical(db, old) == row[side]
            label = t("From the merged record") if merged else t("Reassigned after a split")
            return "<p>" + label + "</p>"
    return ""


def review(db, row, a, b, allowed, t, wrap):
    state = decisions_ui.statuses(t)[row["state"]]
    body = (f'<p><strong>{state}</strong></p><article>' + anchor(a.url, a.title) + ' · ' +
            t(RELATIONS[row["relation"]][2]) + ' · ' + anchor(b.url, b.title) + evidence(row, t) + '</article>')
    body += movement(db, row, t)

    def action(op, label):
        fields = hidden(number=row["number"], revision=row["revision"], op=op)
        if op != "admit":
            fields += decisions_ui.reason(t)
        return wrap("links", fields, label)

    if "admit" in allowed:
        body += '<p>' + t("First look lets the source show its claim. Acceptance is a separate decision.") + '</p>'
        body += action("admit", t("Pass first look"))
    if "accept" in allowed:
        body += '<p>' + t("Acceptance shows this evidence and your reason on both records.") + '</p>'
        body += decisions_ui.form(t, lambda fields, save: wrap("links", fields, save),
                                  hidden(number=row["number"], revision=row["revision"]), values=allowed)
    elif "decline" in allowed:
        body += action("decline", decisions_ui.statuses(t)["declined"])
    if "withdraw" in allowed:
        body += action("withdraw", t("Withdraw link"))
    return t("Link proposal"), body + anchor(address(a.key), t("Links and history"))


def compose(db, catalog, item, params, t, wrap, error):
    key = item.key
    query = params.get("q", "").strip()
    if len(query) > 250 or item.kind == "problem":
        raise error(404, links.MISSING)
    # Search terms stay in the request. Results and submitted addresses always
    # come from the release, never from an echoed query.
    search = ('<form method="get" action="' + ROUTE + '">' + hidden(record=key, new="") +
              '<label>' + t("Search by title or paste an OSOS address") +
              '<input type="search" name="q" maxlength="250" required dir="auto"></label>'
              '<button>' + t("Find a record") + '</button></form>')
    if query:
        matches = list(islice((r for r in catalog.find(item, query) if links.linkable(db, r)), 21))
        if not matches:
            search += '<p role="status">' + t("No matching records. Try another title.") + '</p>'
        else:
            search += '<ul>'
            for result in matches[:20]:
                label = t(result.kind.capitalize()) + " · " + result.title
                search += '<li>' + anchor(address(key) + "&new&target=" + result.key, label) + '</li>'
            search += '</ul>'
            if len(matches) > 20:
                search += '<p>' + t("First 20 matches. Use more of the title to narrow the results.") + '</p>'
    title = t("Propose a link")
    start = '<p>' + t("From") + ' ' + anchor(item.url, item.title) + '</p>'
    if not params.get("target"):
        return title, start + search
    target = catalog.get(params["target"])
    options = [(r, t(rule[2])) for r, rule in RELATIONS.items()
               if target and rule[0] == item.kind and target.kind in rule[1]]
    if not options or not links.linkable(db, target):
        raise error(404, links.MISSING)
    fields = hidden(op="send", source=key, target=target.key)
    fields += '<fieldset><legend>' + t("Relation") + '</legend>'
    for r, label in options:
        checked = " checked" if len(options) == 1 else ""
        fields += f'<label><input type="radio" name="relation" value="{r}"{checked} required>{label}</label>'
    fields += ('</fieldset><p>' + t("To") + ' ' + anchor(target.url, target.title) + '</p>'
               '<label>' + t("Why does this link matter? Write at least one sentence.") +
               '<textarea name="why" maxlength="600" dir="auto" required></textarea></label>'
               '<label>' + t("Where to look · paragraph, result or version") +
               '<input name="location" maxlength="240" dir="auto" required></label>'
               '<p>' + t("A person checks your first link. You can have five undecided links at once.") +
               '</p><p>' + t("Your pen name, evidence and the decision may appear in public history.") + '</p>')
    return title, start + wrap("links", fields, t("Send to maintainer")) + anchor(address(key)+"&new", t("Choose another record"))


def listing(db, catalog, item, group, page, user, t, error):
    counts, results = links.public_page(db, catalog, item, group, page, error)
    url = address(item.key)
    body = '<p>' + anchor(item.url, item.title) + '</p>'
    if group:
        body += anchor(url, t("All links")) + '<p>' + t("Sorted by newest proposal first") + '</p>'
    else:
        body += '<section data-link-summary>'
    for key, rows in results.items():
        if key == "history":
            title = t("History")
        else:
            direction, relation = key.split("-", 1)
            title = t(RELATIONS[relation][{"source": 2, "target": 3, "pending": 4}[direction]])
        base = url + "&group=" + key
        body += '<h2>' + anchor(base, f"{title} ({counts[key]})") + '</h2><ul>'
        for row in rows:
            a, b = catalog.get(row["source"]), catalog.get(row["target"])
            other = b if a == item else a
            body += '<li>' + (anchor(other.url, other.title) if key != 'history' else '')
            if group:
                if key == "history":
                    body += '<p>' + anchor(a.url, a.title) + ' · ' + t(RELATIONS[row["relation"]][2]) + ' · ' + anchor(b.url, b.title) + '</p>'
                body += movement(db, row, t)
                if row["state"] != "open":
                    body += evidence(row, t)
                if user:
                    try:
                        links.access(db, catalog, user, row["number"], error)
                    except error:
                        pass
                    else:
                        body += anchor(links.proposal(row["number"]), t("Open proposal"))
            body += '</li>'
        body += '</ul>'
        if page > 1:
            body += anchor(base + "&page=" + str(page-1), t("Previous page"))
        if group and page * links.PAGE < counts[key]:
            body += anchor(base + "&page=" + str(page+1), t("Next page"))
    if not group:
        if not results:
            body += '<p>' + t("No links yet.") + '</p>'
        body += anchor(url + "&group=history", t("History") + f' ({counts["history"]})') + '</section>'
        if item.kind != "problem" and links.linkable(db, item):
            body += anchor(url + "&new", t("Propose a link"))
    return t("Links and history"), body


def screen(store, actor, session, query, t, wrap, error):
    if not features.enabled(store.cfg, "record_links"):
        raise error(404, links.MISSING)

    def with_nav(item, result):
        title, body = result
        return title, navigation(store, item.url, t, item.key) + body

    catalog = links.Catalogue(store)
    params = parse_qs(query, keep_blank_values=True)
    if any(len(v) != 1 for v in params.values()):
        raise error(404, links.MISSING)
    params = {k:v[0] for k, v in params.items()}
    with accounts.connect(write=bool(actor and features.enabled(store.cfg, "record_adopt"))) as db:
        user = links.care.actor(db, actor, "", session, error) if actor else None
        if set(params) == {"proposal"} and user and re.fullmatch("[1-9][0-9]{0,14}", params["proposal"]):
            proposal = links.access(db, catalog, user, params["proposal"], error)
            return with_nav(proposal[1], review(db, *proposal, t, wrap))
        item = catalog.get(params.get("record", ""))
        if not item:
            raise error(404, links.MISSING)
        if "new" in params and set(params) <= {"record", "new", "q", "target"}:
            if not links.linkable(db, item) or item.kind == "problem":
                raise error(404, links.MISSING)
            if not user:
                url = "/account/login/?" + urlencode({"next": address(item.key) + "&new"})
                return with_nav(item, (t("Propose a link"), anchor(url, t("Sign in to propose a link"))))
            return with_nav(item, compose(db, catalog, item, params, t, wrap, error))
        page = params.get("page", "1")
        if (set(params) - {"record", "group", "page"} or not re.fullmatch("[1-9][0-9]{0,7}", page)
                or ("page" in params and not params.get("group"))):
            raise error(404, links.MISSING)
        return with_nav(item, listing(db, catalog, item, params.get("group"), int(page), user, t, error))
