"""Private record review. All state changes run under the accounts write transaction."""
from datetime import datetime, timezone
from html import escape as esc
import json
import os
import re
import time

import decision as decisions_ui
import accounts
import auth
import contributions
import copy_publication
import features
import identity
import project_start
import proposal_page
from say import record_pages as pages

WEEK = 7 * contributions.DAY
STALE = "The wording or review changed. Open the latest version and try again."
MISSING = "Record unavailable."
QUERY = re.compile(fr"record=({pages.SLUG})(?:&(new|history|proposal=[1-9]\d{{0,8}}|compare=[1-9]\d{{0,8}}&to=[1-9]\d{{0,8}}))?")
OPEN = ("held", "open", "returned")


def enabled(store):
    return features.enabled(store.cfg, "record_proposals")


def destination(store, value):
    match = QUERY.fullmatch(value.removeprefix(pages.ROUTE + "?"))
    return (enabled(store) and value.startswith(pages.ROUTE + "?") and match
            and source(store, match[1]) is not None)


def address(key, number=0):
    return pages.ROUTE + "?record=" + key + (f"&proposal={number}" if number else "")


def navigation(store, public_url, t, key=None, count=None):
    """Match discussion by released URL. Never infer an edit route from a slug."""
    body = (f'<nav class="record-nav" aria-label="{t("Record")}">'
            f'<a href="{esc(public_url)}">{t("Published record")}</a>'
            f'<a href="/account/for-you/">{t("For you")}</a>')
    if enabled(store):
        if key is None:
            key = next((k for k, entry in pages.catalogue().items()
                        if entry["url"] == public_url and source(store, k)), None)
        pair = key and source(store, key)
        if pair and pair[0]["url"] == public_url and not any(side.get("private") for side in pair):
            url = address(key)
            versions = f" ({count})" if count is not None else ""
            body += (f'<a href="/account/record-merge/?record={key}">{t("Move, retype or relevel")}</a>'
                     f'<a href="{url}&amp;new">{t("Propose a change")}</a>'
                     f'<a href="{url}&amp;history">{t("History")}{versions}</a>')
    return body + '</nav>'


def source(store, key):
    entry = pages.catalogue().get(key)
    owner = store.cfg.get("record_owners", {}).get(key)
    if (entry and isinstance(owner, dict) and owner.get("author") and not owner.get("wlf_text")
            and not owner.get("blind") and pages.valid(key, entry)):
        return entry, owner


def maintainers(db, entry, owner):
    if entry["kind"] == "project":
        scope = "project:" + entry["url"].split("/")[-2]
        return {uid for uid, in db.execute(
            "SELECT uid FROM roles WHERE project=? AND role IN ('maintainer','author')", (scope,))}
    return {owner["author"], *owner.get("maintainers", [])}


def versions(db, key, entry, error, write=False):
    # A reviewed release can catch up with the private journal, never replace its base.
    public = entry["versions"]
    saved = [json.loads(v) for v, in db.execute(
        "SELECT snapshot FROM record_versions WHERE record=? ORDER BY number", (key,))]
    if saved and saved[:len(public)] != public:
        raise error(409, STALE)
    if write and not saved:
        db.executemany("INSERT INTO record_versions VALUES(?,?,?)",
                       ((key, i, json.dumps(v)) for i, v in enumerate(public, 1)))
    return saved or public


def checked(store, value, size, error, *, sentence=False):
    text = project_start.clean(value, size, error)
    if not store.privacy_ready():
        raise error(503, "Privacy checks are unavailable. Try again later.")
    if not pages.safe(text) or copy_publication.INTERNAL.search(text) or store.privacy_warn(text):
        raise error(422, project_start.INVALID)
    if sentence and len(re.findall(r"[^\W\d_]+", text)) < 2:
        raise error(400, "Give a reason in at least one sentence.")
    return text


def proposal(db, key, number, uid, leads, error):
    row = db.execute("""SELECT p.uid,p.ticket,p.state,p.revision,p.content FROM record_proposals p
        JOIN intake i USING(ticket) WHERE record=? AND number=? AND i.state!='removed'""",
                     (key, number)).fetchone()
    if not row or (uid != row[0] and uid not in leads):
        raise error(404, MISSING)
    return dict(uid=row[0], ticket=row[1], state=row[2], revision=row[3],
                number=number, **json.loads(row[4]))


def can_edit(entry, owner, uid, leads):
    age = time.time() - datetime.fromisoformat(entry["created"]).timestamp()
    return uid == owner["author"] and uid in leads and 0 <= age < WEEK


def can_review(uid, leads, proposer):
    return uid in leads and (uid != proposer or len(leads) == 1)


def outcome(parts):
    states = [p["state"] for p in parts.values()]
    if "open" in states:
        return "open"
    if "returned" in states:
        return "returned"
    accepted = states.count("accepted")
    return "accepted" if accepted == len(states) else "partial" if accepted else "declined"


def change(db, store, key, entry, owner, leads, user, history, form, error):
    uid = user["id"]
    now = datetime.now(timezone.utc).date().isoformat()
    pen = checked(store, user["name"], 100, error)
    current = history[-1]["parts"]
    op = form.get("op")
    if form.get("version") != str(len(history)):
        raise error(409, STALE)
    if os.getenv("OSOS_MADE_BY", "person") != "person" or features.identity(user).ai:
        raise error(403, "A person must take this action.")

    def append(parts, **extra):
        snapshot = dict(parts=parts, day=now, **extra)
        db.execute("INSERT INTO record_versions VALUES(?,?,?)", (key, len(history)+1, json.dumps(snapshot)))

    number = form.get("number", "")
    if number and not re.fullmatch(r"[1-9]\d{0,8}", number):
        raise error(404, MISSING)
    item = proposal(db, key, number, uid, leads, error) if number else None
    if item and (str(item["revision"]) != form.get("revision") or item["state"] not in OPEN):
        raise error(409, STALE)
    if op in ("send", "edit"):
        if item and (op != "send" or uid != item["uid"] or item["state"] != "returned"):
            raise error(403, MISSING)
        fields = [k for k in pages.PARTS if not item or
                  item["parts"].get(k, {}).get("state") == "returned"]
        edits = {k: checked(store, form.get(k, current[k]), pages.LIMITS[k], error) for k in fields}
        edits = {k: v for k, v in edits.items() if v != current[k]}
        if not edits or not edits.get("title", current["title"]) or "\n" in edits.get("title", ""):
            raise error(400, "Keep a title on one line and change at least one part.")
        why = checked(store, form.get("why", ""), 600, error, sentence=op == "send")
        if op == "edit":
            if not can_edit(entry, owner, uid, leads):
                raise error(403, "Send a proposal for review.")
            append(current | edits, by=pen, why=why)
            return address(key) + "&history"
        if not item and db.execute("""SELECT 1 FROM record_proposals p JOIN intake i USING(ticket)
                WHERE p.record=? AND p.uid=? AND i.state!='removed'
                AND p.state IN ('held','open','returned')""", (key, uid)).fetchone():
            raise error(409, "Finish the open proposal on this record first.")
        ticket, held = contributions.admit(db, user, "record:" + key, "record", edits, error,
                                           parent=item["ticket"] if item else None)
        parts = {k: dict(before=current[k], after=v, state="open", why=why) for k, v in edits.items()}
        sent = dict(day=now, why=why, base=len(history), edits=edits)
        state = "held" if held else "open"
        if not item:
            number = db.execute("SELECT coalesce(max(number),0)+1 FROM record_proposals WHERE record=?",
                                (key,)).fetchone()[0]
            data = dict(by=pen, parts=parts, rounds=[sent])
            db.execute("INSERT INTO record_proposals VALUES(?,?,?,?,?,1,?)",
                       (key, number, uid, ticket, state, json.dumps(data)))
            return address(key, number)
        if set(edits) != set(fields) or any(
                edits[k] == item["parts"][k]["after"] and current[k] == item["parts"][k]["before"]
                for k in fields):
            raise error(400, "Revise each returned part before sending.")
        item["parts"].update(parts)
        item["rounds"].append(sent)
        item.update(ticket=ticket, state=state)
    elif not item:
        raise error(400, MISSING)
    elif op == "withdraw":
        if uid != item["uid"] or any(p["state"] in ("accepted", "declined") for p in item["parts"].values()):
            raise error(403, MISSING)
        item.update(state="withdrawn", parts={}, rounds=[])
        db.execute("UPDATE intake SET state='withdrawn',payload='{}' WHERE ticket=?", (item["ticket"],))
    else:
        if not can_review(uid, leads, item["uid"]):
            raise error(403, "Another maintainer must decide.")
        if item["state"] == "held" and op in ("admit", "dismiss"):
            reason = checked(store, form.get("reason", ""), 600, error, sentence=op == "dismiss")
            db.execute("UPDATE intake SET state=?,actor=?,reason=? WHERE ticket=?",
                       ("screened" if op == "admit" else "declined", uid, reason, item["ticket"]))
            item["state"] = "open" if op == "admit" else "declined"
            if op == "dismiss":
                for p in item["parts"].values():
                    p.update(state="declined", reason=reason, reviewer=pen)
        else:
            part = form.get("part")
            p = item["parts"].get(part)
            if (item["state"] != "open" or not p or p["state"] != "open"
                    or op not in ("accept", "decline", "return")):
                raise error(409, STALE)
            reason = checked(store, form.get("reason", ""), 600, error, sentence=True)
            if op == "accept":
                if current[part] != p["before"]:
                    raise error(409, STALE)
                if not contributions.member(identity.person(db, item["uid"])):
                    raise error(409, MISSING)
                for text in (item["by"], p["why"], p["after"]):
                    checked(store, text, 6000, error)
                append(current | {part: p["after"]}, by=item["by"], accepted=pen,
                       why=p["why"], reason=reason, self=uid == item["uid"])
                p["version"] = len(history) + 1
                db.execute("UPDATE intake SET state='credited' WHERE ticket=?", (item["ticket"],))
            p.update(state={"accept":"accepted", "decline":"declined", "return":"returned"}[op],
                     reason=reason, reviewer=pen)
            if op == "return":
                item["rounds"][-1].setdefault("requests", {})[part] = reason
            item["state"] = outcome(item["parts"])
    data = {k:item[k] for k in ("by", "parts", "rounds")}
    db.execute("""UPDATE record_proposals SET state=?,ticket=?,revision=revision+1,content=?
                  WHERE record=? AND number=?""", (item["state"], item["ticket"], json.dumps(data), key, number))
    return address(key, number)


def inbox(store, user, *, only=None):
    """One current row per proposal. Recheck grants before projecting a private title."""
    if not enabled(store) or not contributions.member(user) or not isinstance(user, auth.PersonSession):
        return []
    uid = user["id"]
    result = []
    with accounts.connect() as db:
        person = identity.person(db, uid)
        if not person:
            return []
        for key in ([only] if only else store.cfg.get("record_owners", {})):
            record = source(store, key)
            if not record or "record:" + key in person["blocked_papers"]:
                continue
            entry, owner = record
            leads = maintainers(db, entry, owner)
            rows = db.execute("""SELECT p.number,p.uid,p.state FROM record_proposals p
                JOIN intake i USING(ticket) WHERE p.record=? AND i.state!='removed'
                AND (p.uid=? OR (? AND p.state IN ('held','open'))) ORDER BY p.number DESC""",
                              (key, uid, uid in leads))
            for n, sender, state in rows:
                waiting = (state == "returned" and sender == uid or
                           state in ("held", "open") and can_review(uid, leads, sender))
                result.append((waiting, address(key, n), entry["versions"][-1]["parts"]["title"], n, state))
    return sorted(result, key=lambda row: not row[0])


def reader_address(proposal_url):
    key = proposal_url.partition("?record=")[2].partition("&")[0]
    return pages.catalogue()[key]["url"]


def hidden(**values):
    return "".join(f'<input type="hidden" name="{key}" value="{esc(str(val))}">' for key, val in values.items())


def fields(current, t, item=None, direct=False):
    body = ""
    for k, label in pages.PARTS.items():
        value = current[k]
        if item:
            p = item["parts"].get(k)
            if not p or p["state"] != "returned":
                continue
            value = p["after"]
            body += '<p>' + t("Current wording") + ' · <bdi>' + esc(current[k]) + '</bdi></p>'
        attrs = f'name="{k}" dir="auto" maxlength="{pages.LIMITS[k]}"'
        control = (f'<input {attrs} required value="{esc(value)}">' if k == "title" else
                   f'<textarea {attrs} rows="{8 if k == "body" else 3}">{esc(value)}</textarea>')
        body += f'<label>{t(label)}{control}</label>'
    if not direct:
        body += ('<label>' + t("Why should this change? Write at least one sentence.") +
                 '<textarea name="why" maxlength="600" dir="auto" required></textarea></label>')
    return body


def review(item, uid, leads, current, t, form):
    words = proposal_page.status_words(t)
    state = item["state"]
    body = f'<h2>{t("Proposal")} {item["number"]} · <strong>{words[state]}</strong></h2>'
    if state == "withdrawn":
        return body
    if state == "partial":
        accepted = sum(p["state"] == "accepted" for p in item["parts"].values())
        body += f'<p>{accepted} {t("of")} {len(item["parts"])} {t("parts accepted")}</p>'
    body += (f'<p><bdi>{esc(item["by"])}</bdi> · {t("Round")} {len(item["rounds"])}</p>'
             f'<nav><a href="#changes">{words["changes"]}</a> <a href="#rounds">{words["rounds"]}</a></nav>'
             f'<h3 id="changes">{words["changes"]}</h3>')
    reviewer = can_review(uid, leads, item["uid"])
    for key, p in item["parts"].items():
        body += f'<article><h4>{t(pages.PARTS[key])}</h4>' + proposal_page.diff(p["before"], p["after"])
        body += '<p dir="auto">' + esc(p["why"]) + '</p>'
        if p.get("reason"):
            body += (f'<p><strong>{words[p["state"]]}</strong> · <bdi>{esc(p["reviewer"])}</bdi></p>'
                     f'<p dir="auto">{esc(p["reason"])}</p>')
        if p.get("version"):
            body += f'<p>{t("Version")} {p["version"]}</p>'
        if reviewer and state == "open" and p["state"] == "open":
            choices = {"return", "decline"}
            if p["before"] == current[key]:
                choices.add("accept")
            else:
                body += '<aside>' + t("This part changed. Ask for a revision before accepting.") + '</aside>'
                body += '<p dir="auto">' + esc(current[key]) + '</p>'
            body += decisions_ui.form(t, form, hidden(part=key), context=t(pages.PARTS[key]), values=choices)
        body += '</article>'
    if reviewer and state == "held":
        body += form(hidden(op="admit"), t("Send to review"))
        body += form(hidden(op="dismiss") + decisions_ui.reason(t), words["declined"])
    if uid == item["uid"]:
        if state == "returned":
            body += form(hidden(op="send") + fields(current, t, item), t("Send another round"))
        if state in OPEN and all(p["state"] in ("open", "returned") for p in item["parts"].values()):
            body += form(hidden(op="withdraw"), t("Take this proposal back"))
    body += f'<h3 id="rounds">{words["rounds"]}</h3>'
    previous = {}
    for i, row in enumerate(item["rounds"], 1):
        body += f'<p>{t("Round")} {i} · {row["day"]} · {t("Version")} {row["base"]}</p>'
        body += '<p dir="auto">' + esc(row["why"]) + '</p>'
        for k, value in row["edits"].items():
            if k in previous:
                body += '<h4>' + t(pages.PARTS[k]) + '</h4>' + proposal_page.diff(previous[k], value)
            if k in row.get("requests", {}):
                body += '<p>' + t(pages.PARTS[k]) + ' · ' + esc(row["requests"][k]) + '</p>'
        previous = row["edits"]
    return body


def timeline(key, history, tab, t):
    if tab.startswith("compare="):
        a, b = map(int, re.findall(r"\d+", tab))
        if not 1 <= a < b <= len(history):
            return '<p>' + t("Choose an earlier and a later version.") + '</p>'
        body = f'<h2>{t("Compare")} · {a} → {b}</h2>'
        for version in history[a:b]:
            if version.get("action"):
                body += pages.note(version, t)
        for k, label in pages.PARTS.items():
            left, right = (history[i-1]["parts"][k] for i in (a, b))
            if left != right:
                body += '<article><h3>' + t(label) + '</h3>' + proposal_page.diff(left, right) + '</article>'
        return body
    body = '<h2>' + t("History") + '</h2>'
    if len(history) > 1:
        body += '<form method="get">' + hidden(record=key)
        for k, label in (("compare", t("From version")), ("to", t("To version"))):
            selected = len(history) - (k == "compare")
            body += f'<label>{label}<select name="{k}">'
            for n in range(1, len(history)+1):
                body += f'<option{" selected" if n == selected else ""}>{n}</option>'
            body += '</select></label>'
        body += '<button>' + t("Compare") + '</button></form>'
    for i in reversed(range(len(history))):
        v = history[i]
        body += f'<article><h3>{t("Version")} {i+1}</h3>' + pages.note(v, t)
        if i:
            body += f'<a href="{address(key)}&amp;compare={i}&amp;to={i+1}">{t("Compare with version")} {i}</a>'
        body += '<details><summary>' + t("Read this version") + '</summary>'
        for k, text in v["parts"].items():
            body += '<h4>' + t(pages.PARTS[k]) + '</h4><p dir="auto">' + esc(text) + '</p>'
        body += '</details></article>'
    return body


def screen(store, actor, session, query, data, t, wrap, error):
    if not enabled(store):
        raise error(404, MISSING)
    if not isinstance(actor, auth.PersonSession) or not contributions.member(actor):
        raise error(403, "Sign in with an active member account.")
    post = data is not None
    match = QUERY.fullmatch("record=" + data.get("record", "") if post else query)
    if not match or post and (query or match[2]):
        raise error(404, MISSING)
    key, tab = match.groups()
    record = source(store, key)
    if not record:
        raise error(404, MISSING)
    entry, owner = record
    uid = actor["id"]
    with accounts.connect(write=post) as db:
        user = project_start.fresh(db, uid, error, session, scope="record:" + key)
        leads = maintainers(db, entry, owner)
        history = versions(db, key, entry, error, post)
        if post:
            import record_merge
            if record_merge.canonical(db, key) != key:
                raise error(409, STALE)
            return change(db, store, key, entry, owner, leads, user, history, data, error)
        current = history[-1]["parts"]
        title = esc(current["title"])
        body = navigation(store, entry["url"], t, key, len(history))
        body += pages.credit(entry, history, t)
        body += f'<p>{t("Version")} {len(history)} · {t("Publication is a separate step.")}</p>'
        item = None

        def form(content, submit):
            base = hidden(record=key, version=len(history))
            if item:
                base += hidden(number=item["number"], revision=item["revision"])
            return wrap("records", base + content, submit)

        if tab and tab.startswith("proposal="):
            item = proposal(db, key, int(tab.split("=")[1]), uid, leads, error)
            body += review(item, uid, leads, current, t, form)
        elif tab and tab != "new":
            body += timeline(key, history, tab, t)
        else:
            direct = can_edit(entry, owner, uid, leads)
            if direct:
                body += '<p>' + t("As the first author, you can edit directly during the first week.") + '</p>'
            else:
                body += '<p>' + t("Change only the parts you want to improve. A maintainer decides on each part.") + '</p>'
                body += '<p>' + t("A person checks your first proposal. In your first week you can send five proposals until one is accepted.") + '</p>'
                body += '<p>' + t("If accepted, your pen name, change and reason may appear in History.") + '</p>'
            body += form(hidden(op="edit" if direct else "send") + fields(current, t, direct=direct),
                         t("Save a new version") if direct else t("Send to maintainer"))
        return title, body
