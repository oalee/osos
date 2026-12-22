"""Private applications for the ordinary, paper-specific reviewer grant."""
from html import escape
import json
import os
import secrets
import time

import advice
import auth
import contributions
import features
import identity
import mentions
import review

ROUTE = "/account/reviewers/"
FIELDS = {
    "fields": "What fields do you know well?",
    "areas": "Which areas could you check, such as methods, evidence or wording?",
    "conflicts": "What connections might affect your judgment? Write none if there are none.",
    "example": "Example of a past review in your own words (optional)",
}
PRACTICE = ("A writer wants to replace “Six of ten volunteers finished the course” "
            "with “Most students finish the course.” Only those ten volunteers were asked.")
PROMPT = "What does the evidence support? Suggest a fair revision and explain why."
STATUS = {"practice": "Practice review needed", "waiting": "Waiting for the paper owner",
          "question": "The owner has a question", "declined": "Application declined",
          "approved": "Application approved"}


def upgrade(db):
    db.execute("""CREATE TABLE IF NOT EXISTS reviewer_applications(
        uid TEXT REFERENCES accounts, project TEXT, state TEXT NOT NULL,
        revision TEXT UNIQUE NOT NULL, content TEXT NOT NULL,
        actor TEXT REFERENCES accounts, PRIMARY KEY(uid,project))""")


def human(db, uid):
    user = identity.person(db, uid)
    if (not contributions.member(user) or uid == "local" or features.identity(user).test
            or (user.get("flags") or {}).get("disabled")
            or db.execute("SELECT pending FROM accounts WHERE id=?", (uid,)).fetchone()[0]):
        raise PermissionError
    return auth.PersonSession(user)


def actor(db, store, session):
    if (not features.enabled(store.cfg, "reviewers") or not session
            or os.getenv("OSOS_MADE_BY", "person") != "person"):
        raise PermissionError
    row = db.execute("SELECT uid FROM sessions WHERE digest=? AND expires>?",
                     (identity.digest(session), time.time())).fetchone()
    if not row:
        raise PermissionError
    return human(db, row[0])


def answer(form, key):
    value = form.get(key, "").strip()
    if (not value and key != "example") or len(value) > 800 or "\0" in value:
        raise ValueError
    return value


def owner(store, user, label, space):
    return (space and features.identity(user).role(label) == "author"
            and store.can_open(user, label) and not store.hidden_for(user, label, space["doc"]))


def eligible(store, user, label):
    return (label in dict(contributions.papers(store, user))
            and features.identity(user).role(label) in (None, "reader"))


def change(db, store, session, form):
    """Called under BEGIN IMMEDIATE. Recheck both accounts before changing any role."""
    user = actor(db, store, session)
    uid = user["id"]
    op = form.get("operation")
    if op == "apply":
        label = form.get("paper")
        if not eligible(store, user, label) or form.get("conduct") != "yes":
            raise PermissionError
        data = {key: answer(form, key) for key in FIELDS}
        if db.execute("""SELECT count(*) FROM reviewer_applications
                          WHERE state IN ('waiting','practice','question')""").fetchone()[0] >= 500:
            raise OverflowError
        if not db.execute("""INSERT OR IGNORE INTO reviewer_applications VALUES(?,?,?,?,?,NULL)""",
                          (uid, label, "practice", secrets.token_hex(16), json.dumps(data))).rowcount:
            raise LookupError
        return

    row = db.execute("""SELECT uid,project,state,content FROM reviewer_applications
                        WHERE revision=?""", (form.get("revision"),)).fetchone()
    if not row:
        raise LookupError
    applicant, label, state, content = row
    if not eligible(store, human(db, applicant), label):
        raise PermissionError
    data = json.loads(content)
    if applicant == uid:
        if (state, op) not in (("practice", "practice"), ("question", "reply")):
            raise PermissionError
        data[op] = answer(form, op)
        state = "waiting"
    else:
        if (not owner(store, user, label, dict(contributions.papers(store, user)).get(label))
                or state != "waiting" or not data.get("practice")):
            raise PermissionError
        if op == "approve":
            db.execute("""INSERT INTO roles VALUES(?,?,'reviewer')
                          ON CONFLICT(uid,project) DO UPDATE SET role='reviewer'
                          WHERE roles.role='reader'""", (applicant, label))
            db.execute("UPDATE accounts SET dirty=1 WHERE id=?", (applicant,))
            state = "approved"
        elif op == "decline":
            data["reason"] = answer(form, "reason")
            state = "declined"
        elif op == "question" and "question" not in data:
            data["question"] = answer(form, "question")
            state = "question"
        else:
            raise PermissionError
    db.execute("""UPDATE reviewer_applications SET state=?,revision=?,content=?,actor=?
                  WHERE uid=? AND project=?""",
               (state, secrets.token_hex(16), json.dumps(data), uid, applicant, label))


def dashboard(store, user, label, space, t):
    import review_session
    fid = label + "/" + space["doc"]
    if not advice.enabled(store, fid) or not mentions.allowed(store, fid, user):
        return "<p>" + t("Review requests are closed for this paper.") + "</p>"
    with review._LOCK:
        threads = store.threads.load(fid)
    waiting, history = [], []
    for change in threads.values():
        if (change["kind"] != "change" or not change.get("number")
                or change["uid"] == user["id"] or change["status"] == "held"):
            continue
        for request in change.get("requests", []):
            if request["recipient"] != user["id"] or request.get("ai"):
                continue
            url = f'/en/papers/{escape(space["slug"])}/changes/{int(change["number"])}/'
            link = f'<a href="{url}">' + t("Proposal %s") % int(change["number"]) + "</a>"
            if request.get("answer"):
                result = advice.answer_label(request["answer"], t)
                history.append((request["answered"], link + " · " + result))
            elif change["status"] == "open":
                target = review_session.response_target(change)
                due = t("Due %s UTC") % escape(str(target["due"])) if target else t("No due date set")
                waiting.append((request["at"], link + " · " + due))
            else:
                history.append((request["at"], link + " · " + t("Closed without a reply")))

    def group(title, rows):
        items = "".join("<li>" + html + "</li>" for _, html in rows)
        return "<h3>" + title + "</h3>" + ("<ul>" + items + "</ul>" if items else "<p>" + t("No items.") + "</p>")

    return (group(t("Waiting for you"), sorted(waiting))
            + group(t("Your review history"), sorted(history, reverse=True)))


def guide(t):
    return "".join("<h2>" + t(title) + "</h2><p>" + t(text) + "</p>" for title, text in (
        ("What you’ll do", "Check one proposed change against its evidence. Explain what you would keep or change. "
         "The paper owner decides what goes in. Only people can review or accept work."),
        ("Time needed", "Allow about 5 minutes for practice and 20 to 30 minutes for a short review. "
         "Tell the owner if you cannot meet a due date."),
        ("Code of conduct", "Be specific and kind. Critique the claim and respect the writer. Keep drafts and "
         "discussion private. Never share them with an AI tool."),
        ("Conflicts of interest", "Tell the owner about personal, financial or professional ties. "
         "Step aside if you worked on the change or cannot be impartial."),
        ("Credit", "Your reviewer role may appear on your public profile. For an acknowledgement, agree in writing "
         "whether to use your name, a pen name or no name. Authorship requires a separate agreement.")))


def screen(db, store, session, t, form):
    body = guide(t)
    if not session:
        return body + '<a href="/account/login/">' + t("Sign in to apply from your account") + '</a>'
    user = actor(db, store, session)
    uid = user["id"]

    def field(key, label):
        required = "" if key == "example" else " required"
        return (f'<label>{t(label)}<textarea dir="auto" name="{key}" maxlength="800"'
                f'{required}></textarea></label>')

    def submit(op, caption, inputs="", revision=""):
        hidden = f'<input type="hidden" name="operation" value="{op}">'
        if revision:
            hidden += f'<input type="hidden" name="revision" value="{escape(revision)}">'
        return form("reviewers", hidden + inputs, t(caption))

    def details(data, keys):
        return "".join("<p><strong>" + t(label) + '</strong> <bdi>' + escape(data[key]) + "</bdi></p>"
                       for key, label in keys.items() if data.get(key))

    for label, space in contributions.papers(store, user):
        role = features.identity(user).role(label)
        heading = "<h2>" + escape(label) + "</h2>"
        if owner(store, user, label, space):
            body += heading + "<h3>" + t("Reviewer applications") + "</h3>"
            queue = ""
            for applicant, revision, content in db.execute("""SELECT uid,revision,content
                    FROM reviewer_applications WHERE project=? AND state='waiting' ORDER BY rowid""", (label,)):
                try:
                    candidate = human(db, applicant)
                except PermissionError:
                    continue
                if applicant == uid or not eligible(store, candidate, label):
                    continue
                data = json.loads(content)
                queue += "<article><h4><bdi>" + escape(candidate["name"]) + "</bdi></h4>"
                queue += details(data, FIELDS) + "<blockquote>" + t(PRACTICE) + "</blockquote>"
                queue += details(data, {"practice": PROMPT, "question": "Your question", "reply": "Their reply"})
                queue += submit("approve", "Approve practice and grant reviewer access", revision=revision)
                if "question" not in data:
                    queue += submit("question", "Ask a question", field("question", "Your question"), revision)
                queue += submit("decline", "Decline application", field("reason", "Reason for declining"), revision) + "</article>"
            body += queue or "<p>" + t("No applications waiting.") + "</p>"
        elif role == "reviewer":
            body += heading + '<p role="status">' + t("You are a reviewer for this paper.") + "</p>"
            body += dashboard(store, user, label, space, t)
        elif eligible(store, user, label):
            body += heading
            row = db.execute("SELECT state,revision,content FROM reviewer_applications WHERE uid=? AND project=?",
                             (uid, label)).fetchone()
            if not row:
                inputs = f'<input type="hidden" name="paper" value="{escape(label)}">'
                inputs += "".join(field(key, label_text) for key, label_text in FIELDS.items())
                inputs += '<label><input type="checkbox" name="conduct" value="yes" required>' + t(
                    "I will follow the code of conduct and disclose conflicts.") + "</label>"
                body += "<p>" + t("The paper owner will see your pen name and answers after practice. "
                                 "Leave out private details. Apply for one paper at a time.") + "</p>"
                body += submit("apply", "Continue to practice", inputs)
                continue
            state, revision, content = row
            data = json.loads(content)
            body += '<p role="status">' + t(STATUS[state]) + "</p>"
            body += details(data, {"question": "Owner’s question", "reply": "Your reply", "reason": "Reason"})
            if state == "practice":
                body += "<blockquote>" + t(PRACTICE) + "</blockquote>"
                body += submit("practice", "Send application", field("practice", PROMPT), revision)
            elif state == "question":
                body += submit("reply", "Send reply", field("reply", "Your answer"), revision)
            elif state == "approved":
                body += "<p>" + t("Reviewer access is no longer active.") + "</p>"
    return body
