"""One private, numbered page for a structural proposal. No client-side authority."""
from html import escape as esc
import re

import decision as decisions_ui
import accounts
import features
import record_merge as changes
import record_reshape as shape
from record_edit import hidden, navigation
import record_maintain as care
from say import record_pages as pages

ROUTE = "/account/record-merge/"
QUERY = re.compile(fr"record=({pages.SLUG})(?:&proposal=([1-9][0-9]{{0,8}})|&(split))?")


def enabled(cfg):
    return features.enabled(cfg, "record_merge") or features.enabled(cfg, "record_proposals")


def destination(store, url):
    match = QUERY.fullmatch(url.removeprefix(ROUTE + "?"))
    return bool(enabled(store.cfg) and url.startswith(ROUTE + "?")
                and match and changes.source(store, match[1]))


def address(key, number):
    return ROUTE + f"?record={key}&proposal={number}"


def proposal_reason(t):
    return (f'<label>{t(decisions_ui.SPEC["reason"])}'
            '<textarea dir="auto" required name="why" maxlength="600"></textarea></label>')


def propose(db, store, key, rec, t, wrap):
    common = hidden(record=key, version=rec["version"])
    entry = rec["entry"]
    kind = entry["kind"]
    choices = {k: [] for k in shape.KINDS}
    closed = {k for k, in db.execute("SELECT record FROM record_routes WHERE record NOT LIKE 'alias:%'")}
    for other in store.cfg["record_owners"]:
        pair = changes.source(store, other)
        if pair and other != key and other not in closed:
            released = pair[0]
            title = released["versions"][-1]["parts"]["title"]
            choices[released["kind"]].append((other, title + " · " + released["url"]))

    def select(name, label, options, required=True):
        values = ''.join(f'<option value="{esc(value)}">{esc(text)}</option>' for value, text in options)
        attr = " required" if required else ""
        return (f'<label>{t(label)}<select name="{name}"{attr}><option value="">{t("Choose")}</option>'
                + values + '</select></label>')

    def form(op, label, fields):
        return wrap("record-merge", common + hidden(op=op) + fields + proposal_reason(t), t(label))

    body = ""
    if features.enabled(store.cfg, "record_proposals") and not shape.fixed(entry):
        body += '<p>' + t("If accepted, the old address redirects permanently. Your name and reason appear in History.") + '</p>'
        body += '<h2>' + t("Move") + '</h2><p>' + t("The maintainers of this record and the new parent both decide.") + '</p>'
        parents = [row for row in choices[kind] if row[0] != entry.get("parent")]
        if parents:
            body += form("move", "Propose a move", select("parent", "New parent", parents))
        else:
            body += '<p>' + t("No other parent of this kind is available.") + '</p>'
        body += '<h2>' + t("Retype") + '</h2><p>' + t("The record’s maintainer decides. A steward can decide for an unmaintained record.") + '</p>'
        kinds = [(k, t(k.title())) for k in shape.KINDS if k != kind]
        fields = select("kind", "New kind", kinds)
        if kind != "idea":
            fields += select("addresses", "For an idea, which problem does it address?", choices["problem"], False)
        if kind == "problem":
            body += '<p>' + t("For an idea, facts become evidence. Narrower problems stay problems and link to the idea.") + '</p>'
        body += form("retype", "Propose a change of kind", fields)
        body += '<h2>' + t("Relevel") + '</h2><p>' + t("The maintainer and the lead of any project involved decide.") + '</p>'
        levels = [(k,t(v)) for k,v in shape.LEVELS.items() if k != entry.get("level", "world")
                  and not (k == "open-science" and kind == "problem")]
        fields = select("level", "New level", levels)
        if entry.get("level") != "project":
            fields += select("project", "For a project item, choose the project", choices["project"], False)
        body += form("relevel", "Propose a change of level", fields)
    if features.enabled(store.cfg, "record_merge"):
        body += '<h2>' + t("Merge duplicates") + '</h2><p>' + t(
            "Both sides must agree. This address will redirect permanently to the record you keep.") + '</p>'
        if choices[kind]:
            body += form("merge", "Propose a merge", select("keeper", "Record to keep", choices[kind]))
        else:
            body += '<p>' + t("No other record of this kind is available.") + '</p>'
        body += f'<a href="{ROUTE}?record={key}&amp;split">{t("Split this record")}</a>'
    return body or '<p>' + t("The four open science problems are fixed.") + '</p>'


def split(key, rec, t, wrap):
    body = f'<a href="{ROUTE}?record={key}">{t("Merge duplicates")}</a>'
    body += '<h2>' + t("Split this record") + '</h2>'
    lines = changes.sentences(rec["parts"])
    if len(lines) < 2:
        return body + '<p>' + t("A split needs at least two sentences.") + '</p>'
    body += '<p>' + t("Name two to five parts. Use each sentence number once, separated by commas.") + '</p>'
    body += '<ol>' + ''.join(f'<li dir="auto">{esc(line)}</li>' for line in lines) + '</ol>'
    fields = hidden(record=key, version=rec["version"], op="split")
    limit = min(5, len(lines))
    for i in range(1, limit + 1):
        if i > 2:
            fields += f'<details class="split-part"><summary>{t("Add part %d") % i}</summary>'
        required = " required" if i <= 2 else ""
        fields += (f'<fieldset><legend>{t("Part")} {i}</legend>'
                   f'<label>{t("Title")}<input dir="auto" name="title{i}" maxlength="90"{required}></label>'
                   f'<label>{t("Sentence numbers")}<input dir="ltr" name="lines{i}"{required}></label></fieldset>')
    fields += '</details>' * (limit - 2)
    return body + wrap("record-merge", fields + proposal_reason(t), t("Propose a split"))


def assignment(db, key, children, t):
    rows = changes.links(db, key)
    body = hidden(links=changes.link_version(rows))
    options = ''.join(f'<option value="{slug}">{esc(parts["title"])}</option>' for slug, parts in children.items())
    for i, (_, src, dst, relation, _) in enumerate(rows):
        other = dst if src == key else src
        entry = pages.catalogue().get(other)
        title = entry["versions"][-1]["parts"]["title"] if entry else t("Linked record")
        if not pages.safe(title) or not pages.safe(relation):
            raise ValueError("Invalid public link")
        label = (t("Outgoing link") if src == key else t("Incoming link")) + " · " + esc(t(relation.replace("-", " "))) + " · " + esc(title)
        body += (f'<label>{label}<select name="link{i}"><option value="">{t("Keep on parent")}</option>'
                 + options + '</select></label>')
    return body


def review(db, item, uid, t, wrap):
    key, n, plan = item["key"], item["number"], item["plan"]
    status = decisions_ui.statuses(t)[item["state"]]
    action = shape.ACTIONS.get(item["op"], "Merge duplicates" if item["keeper"] else "Split this record")
    title = f'{t("Proposal")} {n} · ' + t(action)
    body = f'<p role="status">{status}</p>'
    if item["state"] == "withdrawn":
        return title, body
    body += f'<p>{t("Proposed by")} <bdi>{esc(plan["by"])}</bdi></p><p dir="auto">{esc(plan["why"])}</p>'
    if item["op"] in shape.ACTIONS:
        after = plan["updates"][key]
        body += f'<h2>{esc(plan["summary"])}</h2><p>{esc(plan["urls"][key])} → {esc(after["url"])}</p>'
        if item["op"] == "retype":
            body += '<p>' + t("The wording, credit, followers and discussion stay with the record.") + '</p>'
            if after["kind"] == "idea":
                body += f'<p>{t("Evidence")} · {len(after.get("evidence", []))}</p>'
            for child in plan["updates"]:
                if child != key:
                    body += f'<p>{t("Linked child")} · {esc(plan["parts"][child]["title"])}</p>'
    elif item["keeper"]:
        body += '<p>' + t("Followers, links and discussion move to the kept record. Both histories stay readable.") + '</p>'
    else:
        body += '<p>' + t("The parent stays readable and closes to new links.") + '</p>'
        for parts in plan["children"].values():
            body += f'<h3>{esc(parts["title"])}</h3><p dir="auto">{esc(parts["body"])}</p>'
    common = hidden(record=key, number=n, revision=item["revision"])
    forms = ""
    for side in item["sides"]:
        rec = item["records"][side]
        label = t("Record to keep") if side == item["keeper"] else (
            t("Address to redirect") if item["keeper"] else t("Parent record"))
        if item["op"] in shape.ACTIONS:
            label = t("Record to change" if side == key else "New parent" if item["op"] == "move" else "Project")
        name = esc(plan["parts"][side]["title"])
        body += (f'<article><h2>{label}</h2><a href="{pages.catalogue()[side]["url"]}">{name}</a>'
                 f'<p>{t("Version")} {plan["bases"][side]}</p>')
        if item["keeper"] or item["op"] in shape.ACTIONS:
            body += "".join(f'<p dir="auto">{esc(value)}</p>' for part, value in plan["parts"][side].items()
                            if part != "title" and value)
        if side in plan["votes"]:
            vote = plan["votes"][side]
            body += f'<p>{t("Accepted by")} {esc(vote["name"])}</p><p>{esc(vote["reason"])}</p>'
        elif item["state"] == "open":
            body += '<p>' + (t("Waiting for a steward") if not rec["leads"] and item["op"] != "split"
                             else t("Waiting for a maintainer")) + '</p>'
            if side in item["allowed"]:
                fields = common + hidden(side=side)
                if item["op"] == "split":
                    fields += assignment(db, key, plan["children"], t)
                forms += decisions_ui.form(t, lambda content, save: wrap("record-merge", content, save),
                                           fields, context=plan["parts"][side]["title"])
        body += '</article>'
    if item["state"] == "open" and item["sender"] == uid:
        forms += wrap("record-merge", common + hidden(op="withdraw"), t("Take this proposal back"))
    if item["state"] in ("returned", "declined"):
        vote = plan["return" if item["state"] == "returned" else "decline"]
        body += '<p dir="auto">' + esc(vote["reason"]) + '</p>'
    if item["state"] == "accepted":
        body += '<p>' + t("Publication is a separate step.") + '</p>'
    return title, body + forms


def screen(store, actor, session, query, data, t, wrap, error):
    if not enabled(store.cfg):
        raise error(404, changes.MISSING)
    post = data is not None
    match = QUERY.fullmatch(("record=" + data.get("record", "")) if post else query)
    if not match or post and (query or match[2] or match[3]):
        raise error(404, changes.MISSING)
    key, number, splitting = match.groups()
    if splitting and not features.enabled(store.cfg, "record_merge"):
        raise error(404, changes.MISSING)
    with accounts.connect(write=True) as db:
        user = care.actor(db, actor, key, session, error)
        rec = changes.record(db, store, key, error)
        if post and data.get("op") in ("merge", "split", *shape.ACTIONS):
            return address(key, changes.send(db, store, user, key, data, error))
        if post:
            number = data.get("number", "")
            if not re.fullmatch("[1-9][0-9]{0,8}", number):
                raise error(400, changes.MISSING)
        if number:
            item = changes.read(db, store, user["id"], number, error)
            if item["key"] != key:
                raise error(404, changes.MISSING)
            if post:
                changes.decide(db, store, user, item, data, error)
                return address(key, number)
            title, body = review(db, item, user["id"], t, wrap)
            return title, navigation(store, pages.catalogue()[key]["url"], t, key) + body
        if not changes.linkable(db, key):
            raise error(409, changes.STALE)
        body = split(key, rec, t, wrap) if splitting else propose(db, store, key, rec, t, wrap)
        return esc(rec["parts"]["title"]), navigation(store, pages.catalogue()[key]["url"], t, key) + body


def inbox(store, user):
    rows = []
    with accounts.connect(write=True) as db:
        for n, key, state in db.execute("""SELECT number,source,c.state FROM record_changes c
                JOIN intake i USING(ticket) WHERE c.state='open' OR i.uid=? ORDER BY number DESC""", (user["id"],)):
            try:
                item = changes.read(db, store, user["id"], n, LookupError, inbox=True)
            except LookupError:
                continue
            if "notice" in item:
                url, title = item["notice"]
                rows.append((0, url, title, 0, "branch", item["op"].title()))
                continue
            waiting = state == "open" and any(k not in item["plan"]["votes"] for k in item["allowed"])
            if waiting or item["sender"] == user["id"]:
                title = item["records"][key]["parts"]["title"]
                rows.append((int(waiting), address(key, n), title, n, state, item["op"].title()))
    return rows
