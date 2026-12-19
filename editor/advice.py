"""Private, round-specific advice. Requests live on the proposal, never on a copy."""
from html import escape
import secrets

import features
import mentions
import review


def enabled(store, fid):
    return (features.enabled(store.cfg, "proposal_pages") and mentions.enabled(store, fid, "review_requests")
            and store.review_papers[fid.partition("/")[0]].get("kind") == "paper")


def choices(store, user, fid, change):
    directory = mentions.directory(store, user, fid, flag="review_requests")
    asked = {r["recipient"] for r in change.get("requests", [])}
    return {name: (uid, ai) for name, uid, ai in directory.values()
            if uid != change["uid"] and uid not in asked}


def pending(change, uid):
    if change["status"] == "open":
        return next((r for r in change.get("requests", []) if r["recipient"] == uid and not r.get("answer")), None)


def act(store, user, fid, change, role, data, error, require_decider):
    if not enabled(store, fid) or not mentions.allowed(store, fid, user):
        raise error(404, "Not found")
    if change["status"] != "open":
        raise error(409, "Refresh the proposal.")
    pen = store.nm(user, fid)
    if data["action"] == "ask":
        require_decider(user, fid)
        name = data.get("pen")
        if role != "author" or name not in (options := choices(store, user, fid, change)):
            raise error(409, "Refresh the list of reviewers.")
        uid, ai = options[name]
        entry = dict(recipient=uid, ai=ai, name=name, by=pen, at=review.now(), event=secrets.token_hex(16))

        def update(threads):
            threads[change["id"]].setdefault("requests", []).append(entry)
    else:
        request = pending(change, user["id"])
        if role != "reviewer" or not request or request["ai"]:
            raise error(403, "Unavailable")

        def update(threads):
            pending(threads[change["id"]], user["id"]).update(name=pen, answer=data["action"], answered=review.now())

    store.threads.update(fid, update, pen, f"Proposal {change['number']} review")


def agent_requests(store, fid, agent, *, answer=None, event=None):
    """Operator-only local adapter. No agent session, manuscript access or decision authority."""
    label = fid.partition("/")[0]
    with store.lock:
        if not enabled(store, fid) or agent not in dict(mentions.agents(store, label)).values():
            return []
        rows = []
        for change in store.threads.load(fid).values():
            if change["kind"] != "change" or not change.get("number"):
                continue
            request = pending(change, agent)
            if not request or not request["ai"]:
                continue
            if answer is None:
                rows.append(dict(event=request["event"], at=request["at"], number=change["number"]))
            elif event == request["event"] and answer in ("right", "needs"):
                def update(threads):
                    pending(threads[change["id"]], agent).update(answer=answer, answered=review.now())
                store.threads.update(fid, update, "AI", "AI proposal advice")
                return True
        return rows if answer is None else False


def panel(store, user, fid, change, role, stamp, t):
    if role == "public" or not enabled(store, fid):
        return ""
    html = ""
    for ai in (False, True):
        lines = []
        for r in change.get("requests", []):
            if r["ai"] != ai:
                continue
            if r.get("answer"):
                status = (t("Looks right") if r["answer"] == "right"
                          else t("Needs changes"))
            elif role == "author" and change["status"] == "open":
                status = t("Waiting")
            else:
                continue
            lines.append(f'<li><bdi>{escape(r["name"])}</bdi> · {status}</li>')
        if lines:
            heading = t("AI advice") if ai else t("Looked at by")
            html += f'<h2>{heading}</h2><ul>{"".join(lines)}</ul>'
    if change["status"] != "open" or not mentions.allowed(store, fid, user):
        return html
    form = f'<form method="post"><input type="hidden" name="revision" value="{stamp}">'
    if role == "author":
        options = choices(store, user, fid, change)
        if options:
            html += form + '<label>' + t("Reviewer") + ' <select name="pen" required>'
            for name, (_, ai) in sorted(options.items()):
                html += f'<option value="{escape(name)}">{"AI · " if ai else ""}{escape(name)}</option>'
            html += '</select></label> <button name="action" value="ask">' + t("Ask someone to look") + '</button></form>'
    elif role == "reviewer" and pending(change, user["id"]):
        html += form + '<p>' + t("Your advice does not decide the change.") + '</p>'
        html += '<button name="action" value="right">' + t("Looks right") + '</button> '
        html += '<button name="action" value="needs">' + t("Needs changes") + '</button></form>'
    return html
