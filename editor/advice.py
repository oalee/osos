"""Private, round-specific advice. Requests live on the proposal, never on a copy."""
from html import escape
import re
import secrets

import comments
import features
import mentions
import proposals
import review

VERDICTS = {"right": "Looks right", "needs": "Needs changes", "comment-only": "Comment only"}


def enabled(store, fid):
    return (features.enabled(store.cfg, "proposal_pages") and mentions.enabled(store, fid, "review_requests")
            and store.review_papers[fid.partition("/")[0]].get("kind") == "paper")


def choices(store, user, fid, change):
    directory = mentions.directory(store, user, fid, flag="review_requests")
    asked = {r["recipient"] for r in change.get("requests", [])}
    return {name: (uid, ai) for name, uid, ai in directory.values()
            if uid != change["uid"] and uid not in asked
            and not (ai and features.enabled(store.cfg, "reviewers"))}


def pending(change, uid):
    if change["status"] == "open":
        return next((r for r in change.get("requests", []) if r["recipient"] == uid and not r.get("answer")), None)


def human_answers(change):
    """Private snapshot for this round. Keep the recipient to match later rounds across pen changes."""
    return [{key: r[key] for key in ("recipient", "name", "answer", "answered", "summary") if key in r}
            for r in change.get("requests", []) if r.get("ai") is False
            and r.get("answer") in VERDICTS and r.get("answered")]


def round_answers(change, sub):
    return human_answers(change) if sub["n"] == change["sent"] else sub.get("advice", [])


def answer_label(answer, t):
    return t(VERDICTS[answer])


def counts(answers):
    return (sum(r["answer"] == "right" for r in answers),
            sum(r["answer"] == "needs" for r in answers))


def can_review(change, role, uid):
    if change["status"] != "open" or change["uid"] == uid:
        return False
    if role == "author":
        return not any(r["recipient"] == uid for r in change.get("requests", []))
    request = pending(change, uid)
    return role == "reviewer" and request is not None and request.get("ai") is False


NOTE_ACTION = re.compile(r"(note|settle|use)-(\d{1,6})(?:-(\d{1,6}))?", re.ASCII)


def notes_enabled(store, fid, user, change, role):
    return (role in ("author", "reviewer", "sender", "contributor") and comments.invited(user)
            and store.paragraph_comments
            and change["status"] in ("open", "returned", "decided")
            and store.review_papers[fid.partition("/")[0]].get("kind") == "paper"
            and all(features.enabled(store.cfg, key)
                    for key in ("proposal_pages", "proposal_rounds", "paragraph_comments")))


def can_note(store, fid, user, change, role):
    # A reviewer may annotate before or after giving their verdict in this round.
    return (change["status"] == "open" and user["id"] != change["uid"]
            and (role == "author" or role == "reviewer" and enabled(store, fid)
                 and mentions.allowed(store, fid, user) and any(
                     r["recipient"] == user["id"] and r["ai"] is False for r in change.get("requests", []))))


def can_settle(role, user, note):
    return role in ("author", "sender", "contributor") or note["uid"] == user["id"]


def can_use(change, role, row, note, number):
    return (role in ("sender", "contributor") and number == change["sent"]
            and change["status"] in ("open", "returned") and row["status"] in ("open", "returned")
            and note.get("wording") and note["state"] == "open")


def note_action(store, user, fid, rows, change, role, match, data, error):
    action, first, second = match.groups()
    pen = store.nm(user, fid)
    post = dict(author=pen, uid=user["id"], time=review.now())
    stale = error(409, "Reload the proposal and check this paragraph.")
    if action == "note":
        if not can_note(store, fid, user, change, role):
            raise error(403, "Unavailable")
        if second is not None or int(first) >= len(rows):
            raise stale
        row = rows[int(first)]
        if row.get("change") != change["id"] or row["status"] != "open":
            raise stale
        text = data.get("text", "").strip()
        wording = data.get("wording", "").strip()
        if not 1 <= len(text) <= 1000 or len(wording) > 4000 or "\0" in text + wording:
            raise error(400, "Write a note of up to 1000 characters and at most 4000 characters of wording.")
        if not store.privacy_ready() or store.privacy_warn(text) or wording and store.privacy_warn(wording):
            raise error(422, "Check the note and suggested wording for private details.")
        if wording:
            if (not row["new_plain"] or len(wording.splitlines()) != 1 or not comments.paragraphs(wording)
                    or re.search(r"\{(?:>>|~~|==|\+\+|--)|(?:<<|~~|==|\+\+|--)\}|~>", wording)
                    or proposals.links_of(wording) != row.get("links_after", [])):
                raise error(400, "Suggest one paragraph. Keep its links and leave out review marks.")
            post["wording"] = wording
        # Paragraph comments on submitted wording travel with that submission.
        # They must never enter the manuscript's paragraph directory or inbox.
        post.update(id=secrets.token_hex(12), kind="comment", paragraph=row["id"],
                    quote=row["new_plain"] or row["old_plain"],
                    text=text, state="open", replies=[])
        if features.identity(user).test:
            post["test_account"] = True

        def update(threads):
            threads[change["id"]]["submissions"][-1].setdefault("paragraph_comments", []).append(post)
    else:
        if second is None or set(data) != {"action", "revision"}:
            raise error(400, "Check the form.")
        number, index = int(first), int(second)
        sub = next((s for s in change["submissions"] if s["n"] == number), None)
        if not sub or index >= len(sub.get("paragraph_comments", [])):
            raise stale
        note = sub["paragraph_comments"][index]
        if note["state"] != "open":
            raise stale
        if action == "use":
            if role not in ("sender", "contributor") or user["id"] != change["uid"]:
                raise error(403, "Unavailable")
            row = next((r for r in rows if r["id"] == note["paragraph"]), None)
            if not row or row.get("change") != change["id"] or not can_use(change, role, row, note, number):
                raise stale
            return store.use_wording(user, fid, change, row, note["wording"])
        if not can_settle(role, user, note):
            raise error(403, "Unavailable")

        def update(threads):
            current = next(s for s in threads[change["id"]]["submissions"] if s["n"] == number)
            current["paragraph_comments"][index].update(state="resolved", decision=post)

    store.threads.update(fid, update, pen, f"Proposal {change['number']} paragraph review")


def act(store, user, fid, change, role, data, error, require_decider, *, english):
    if not enabled(store, fid) or not mentions.allowed(store, fid, user):
        raise error(404, "Not found")
    if change["status"] != "open":
        raise error(409, "Refresh the proposal.")
    pen = store.nm(user, fid)
    if data["action"] == "ask":
        require_decider(user, fid)
        name = data.get("again", data.get("pen"))
        if role != "author" or name not in (options := choices(store, user, fid, change)):
            raise error(409, "Refresh the list of reviewers.")
        uid, ai = options[name]
        if "again" in data:
            # Resolve the current grant again and reject a reassigned pen or an AI namesake.
            history = latest_reviews(change, features.enabled(store.cfg, "proposal_rounds"))
            prior = history.get(uid) or history.get(("pen", name))
            if not english or ai or not prior or prior[0] == change["sent"] or prior[1]["name"] != name:
                raise error(409, "Refresh the list of reviewers.")
        entry = dict(recipient=uid, ai=ai, name=name, by=pen, at=review.now(), event=secrets.token_hex(16))

        def update(threads):
            threads[change["id"]].setdefault("requests", []).append(entry)
    else:
        if not can_review(change, role, user["id"]) or (not english and role != "reviewer"):
            raise error(403, "Unavailable")
        if role == "author":
            require_decider(user, fid)
        answer = dict(name=pen, answer=data["action"], answered=review.now())
        if english:
            summary = " ".join(data.get("summary", "").split())
            if len(summary) > 300 or not any(c.isalnum() for c in summary):
                raise error(400, "Summarize your review in up to 300 characters.")
            if not store.privacy_ready() or store.privacy_warn(summary):
                raise error(422, "Check the review for private details.")
            answer["summary"] = summary

        def update(threads):
            current = threads[change["id"]]
            if role == "author":
                # The author can review without sending an invitation to themselves.
                current.setdefault("requests", []).append(dict(recipient=user["id"], ai=False, **answer))
            else:
                pending(current, user["id"]).update(answer)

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


def latest_reviews(change, rounds):
    """Match people by recipient. Older snapshots have only a pen name."""
    latest = {}
    for sub in change["submissions"] if rounds else change["submissions"][-1:]:
        for answer in round_answers(change, sub):
            legacy = ("pen", answer["name"])
            latest.pop(legacy, None)
            latest[answer.get("recipient", legacy)] = (sub["n"], answer)
    return latest


def reviewers_card(change, role, options, form, rounds):
    """Keep the previous verdict visible until the new invitation is answered."""
    waiting = {}
    if role == "author" and change["status"] == "open":
        waiting = {r["recipient"]: r["name"] for r in change.get("requests", [])
                   if r.get("ai") is False and not r.get("answer")}
    lines = []
    for uid, (number, answer) in latest_reviews(change, rounds).items():
        name = answer["name"]
        status = VERDICTS[answer["answer"]]
        line = f'<bdi>{escape(name)}</bdi> · {status} on round {number}'
        if number != change["sent"]:
            line = f'<span class="earlier">{line}</span>'
            if "recipient" not in answer:
                uid = next((key for key, pen in waiting.items() if pen == name), None)
            if uid in waiting:
                waiting.pop(uid)
                line += " · Waiting"
            elif name in options:
                candidate, ai = options[name]
                if not ai and (uid is None or uid == candidate):
                    line += (form + f'<input type="hidden" name="again" value="{escape(name)}">'
                             f'<button name="action" value="ask" aria-label="Ask again · {escape(name)}">'
                             'Ask again</button></form>')
                    del options[name]
        lines.append(line)
    lines.extend(f'<bdi>{escape(name)}</bdi> · Waiting' for name in waiting.values())
    html = "<h2>Reviewers</h2>"
    if not lines:
        return html + "<p>No reviews yet this round.</p>"
    return html + "<ul>" + "".join(f"<li>{line}</li>" for line in lines) + "</ul>"


def advice_list(change, role, ai, t):
    lines = []
    for r in change.get("requests", []):
        if r["ai"] is not ai:
            continue
        if r.get("answer"):
            status = answer_label(r["answer"], t)
        elif role == "author" and change["status"] == "open":
            status = t("Waiting")
        else:
            continue
        lines.append(f'<li><bdi>{escape(r["name"])}</bdi> · {status}</li>')
    if not lines:
        return ""
    heading = t("AI advice") if ai else t("Looked at by")
    return f'<h2>{heading}</h2><ul>{"".join(lines)}</ul>'


def panel(store, user, fid, change, role, stamp, t, *, english=False):
    if role == "public" or not enabled(store, fid):
        return ""
    writable = change["status"] == "open" and mentions.allowed(store, fid, user)
    options = choices(store, user, fid, change) if writable and role == "author" else {}
    form = f'<form method="post"><input type="hidden" name="revision" value="{stamp}">'
    if english:
        html = reviewers_card(change, role, options, form, features.enabled(store.cfg, "proposal_rounds"))
    else:
        html = advice_list(change, role, False, t) + advice_list(change, role, True, t)
    if english and writable and can_review(change, role, user["id"]):
        html += (form + '<label>Your review<select name="action" required>'
                 '<option value="">Choose a verdict</option>')
        for key, label in VERDICTS.items():
            html += f'<option value="{key}">{label}</option>'
        html += ('</select></label><label>Summary<textarea name="summary" dir="auto" required '
                 'maxlength="300" rows="3"></textarea></label>'
                 '<p>Reviews are advice. Only the paper’s author decides.</p>'
                 '<button>Submit review</button></form>')
    if options:
        html += form + '<label>' + t("Reviewer") + ' <select name="pen" required>'
        for name, (_, ai) in sorted(options.items()):
            html += f'<option value="{escape(name)}">{"AI · " if ai else ""}{escape(name)}</option>'
        html += '</select></label> <button name="action" value="ask">' + t("Ask someone to look") + '</button></form>'
    if english:
        html += advice_list(change, role, True, t)
    elif writable and role == "reviewer" and pending(change, user["id"]):
        html += form + '<p>' + t("Your advice does not decide the change.") + '</p>'
        html += '<button name="action" value="right">' + t("Looks right") + '</button> '
        html += '<button name="action" value="needs">' + t("Needs changes") + '</button></form>'
    return html
