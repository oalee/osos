"""Private project proposals. The accounts transaction serializes drafts and decisions."""
from html import escape
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import tempfile
import time

import accounts
import auth
import contributions
import decision as decisions_ui
import copy_publication
import features
import identity
import proposals
from say import project_lineage

ROUTE = "/account/projects/"
QUEUE = "project-start"
QUESTIONS = (
    "What problem do you see?",
    "Why does it matter? Who is affected?",
    "What do you want to do?",
    "What would show it worked?",
    "What will it cost?",
    "What backs this up? (sources)",
    "What could go wrong?",
    "What questions are open?",
)
ANSWERS = tuple(f"q{i}" for i in range(1, 9))
FIELDS = {"title": 100, **dict.fromkeys(ANSWERS, 420), "model": 60}
INVALID = "Remove private details, internal references or local paths before sending."
STALE = "This proposal has changed. Open the saved version and try again."


def upgrade(db):
    db.execute("""CREATE TABLE IF NOT EXISTS project_starts(
        number INTEGER PRIMARY KEY AUTOINCREMENT, uid TEXT NOT NULL REFERENCES accounts,
        revision INTEGER NOT NULL, state TEXT NOT NULL, content TEXT NOT NULL,
        ticket TEXT UNIQUE REFERENCES intake, slug TEXT UNIQUE)""")
    db.execute("CREATE INDEX IF NOT EXISTS project_owner ON project_starts(uid,state)")


def reviewer(user):
    return user["roles"].get("*") == "author" and os.getenv("OSOS_MADE_BY", "person") == "person"


def fresh(db, uid, error, session=None, *, scope=QUEUE):
    person = identity.person(db, uid)
    if (not contributions.member(person) or scope in person["blocked_papers"]
            or not db.execute("SELECT 1 FROM accounts WHERE id=? AND NOT pending", (uid,)).fetchone()
            or session is not None and not db.execute(
                "SELECT 1 FROM sessions WHERE uid=? AND digest=? AND expires>?",
                (uid, identity.digest(session), time.time())).fetchone()):
        raise error(403, "Sign in with an active member account.")
    return person


def load(db, user, number, error):
    row = db.execute("""SELECT p.uid,p.revision,p.state,p.content,p.ticket,p.slug
        FROM project_starts p LEFT JOIN intake i ON i.ticket=p.ticket
        WHERE p.number=? AND (p.uid=? OR (? AND p.state IN ('held','accepted')))
        AND (p.ticket IS NULL OR i.state!='removed')""", (number, user["id"], reviewer(user))).fetchone()
    if not row:
        raise error(404, "Proposal unavailable.")
    uid, rev, state, content, ticket, slug = row
    return dict(number=number, uid=uid, revision=rev, state=state,
                data=json.loads(content), ticket=ticket, slug=slug)


def clean(value, size, error):
    text = value.replace("\r\n", "\n").strip()
    if len(text) > size or re.search(r"[\x00-\x09\x0b-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]", text):
        raise error(400, "Check the length and characters in your answers.")
    return text


def origin(key, error):
    source = project_lineage.released(key)
    if not source or not project_lineage.valid(key, source):
        raise error(404, "This idea or problem is unavailable.")
    return dict(source=source, source_key=key)


def validate(store, data, error):
    if not store.privacy_ready():
        raise error(503, "Privacy checks are unavailable. Try again later.")
    if proposals.forbidden(data["title"]) or not re.search("[A-Za-z0-9]", data["title"]):
        raise error(400, "Choose a different project title.")
    if "source" in data:
        source = origin(data["source_key"], error)["source"]
        if source != data["source"] or any(store.privacy_warn(source[k]) for k in ("title", "by")):
            raise error(409, "Check the source and its credit before sending.")
    for key in (*FIELDS, "pen"):
        value = data[key]
        # Allow web references in sources. Reject path fragments elsewhere.
        plain = re.sub(r"\bhttps://[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}(?:/[^\s<>]*)?", "", value) if key == "q6" else value
        if (copy_publication.INTERNAL.search(value) or re.search(r"[\\/]|file:", plain, re.I)
                or store.privacy_warn(value) or "@" in value
                or key in ("title", "model", "pen") and "\n" in value):
            raise error(422, INVALID)


def credit(data, t):
    parts = [data["pen"]]
    if data["test"]:
        parts.append(t("Test account"))
    if data["model"]:
        parts.append(t("AI assistance") + " · " + data["model"])
    return " · ".join(parts)


def article(data, t, *, proposal=False, standalone=False):
    role = t("Proposed by") if proposal else t("Project lead")
    heading, sub = ("h1", "h2") if standalone else ("h2", "h3")
    body = f'<article><{heading} dir="auto">' + escape(data["title"]) + f'</{heading}><p>' + role + ' · <bdi>'
    body += escape(credit(data, t)) + '</bdi></p>'
    if data.get("source"):
        body += project_lineage.attribution(data["source"], t)
    for question, key in zip(QUESTIONS, ANSWERS):
        body += f'<{sub}>' + t(question) + f'</{sub}><p dir="auto">' + escape(data[key]).replace("\n", "<br>") + '</p>'
    return body + '<p>' + t("CC BY 4.0") + '</p></article>'


def files(data, t):
    # Plain text in indented Markdown blocks cannot embed links, images or markup.
    def literal(text):
        return "\n".join("    " + line for line in text.split("\n"))

    readme = literal(data["title"]) + "\n\n" + t("Project lead") + "\n\n" + literal(credit(data, t))
    if data.get("source"):
        source = data["source"]
        readme += "\n\n" + t("Built on") + "\n\n" + literal(
            "\n".join(filter(None, (source["title"], source["by"], source["url"]))))
    for question, key in zip(QUESTIONS, ANSWERS):
        readme += "\n\n## " + t(question) + "\n\n" + literal(data[key])
    page = ('<!doctype html><html lang="en" dir="ltr"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<title>' + escape(data["title"]) + '</title>'
            '<style>main{max-width:40rem;margin:2rem auto;padding:0 1rem;font:1rem/1.6 system-ui,sans-serif;'
            'overflow-wrap:anywhere}h1{font-size:1.75rem}h2{font-size:1.1rem;margin-block-end:0}p{margin-block-start:.25rem}</style>'
            '<main>' + article(data, t, standalone=True) + '</main></html>\n')
    return {"README.md": readme + "\n\n" + t("CC BY 4.0") + "\n", "index.html": page}


def repository(store, slug, ticket, contents):
    """Build from cleared fields only. Never open a remote or an existing editor root."""
    parent = store.review_dir / "started-projects"
    target = parent / slug
    if proposals.forbidden(target) or target.resolve() != target.absolute():
        raise OSError
    parent.mkdir(exist_ok=True, mode=0o700)
    if target.exists():
        # A process may have stopped between the atomic rename and SQLite commit.
        marker = target / ".git" / "first-look"
        if (marker.read_text() == ticket and (target / ".git" / "start.bundle").is_file() and
                all((target / name).read_text() == text for name, text in contents.items())):
            return
        raise FileExistsError
    with tempfile.TemporaryDirectory(dir=parent) as tmp:
        path = Path(tmp) / "project"
        path.mkdir(mode=0o700)
        env = dict(PATH=os.defpath, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
                   GIT_AUTHOR_NAME="OSOS", GIT_AUTHOR_EMAIL="editor@osos.local",
                   GIT_COMMITTER_NAME="OSOS", GIT_COMMITTER_EMAIL="editor@osos.local")

        def git(*args):
            subprocess.run(["git", "-c", "core.hooksPath=/dev/null", *args], cwd=path, env=env,
                           check=True, capture_output=True, timeout=10)

        git("init", "--template=", "-q", "-b", "main")
        for name, text in contents.items():
            (path / name).write_text(text, encoding="utf-8")
        git("add", "--", *contents)
        git("commit", "-q", "-m", "Start project\n\nAI draft, not reviewed by a person.")
        # Freeze the initial main only. Later work can never enter this download.
        git("bundle", "create", ".git/start.bundle", "main")
        git("bundle", "verify", ".git/start.bundle")
        (path / ".git" / "first-look").write_text(ticket)
        path.rename(target)


def save(db, store, user, item, form, error):
    fields = {"op", "revision", "number", *FIELDS}
    if item is None and "source" in form:
        fields.add("source")
    if set(form) != fields:
        raise error(400, "Check your proposal fields.")
    data = {k: clean(form[k], size, error) for k, size in FIELDS.items()}
    if not data["title"]:
        raise error(400, "Give the draft a title.")
    if item and "source" in item["data"]:
        data.update(source=item["data"]["source"], source_key=item["data"]["source_key"])
    elif "source" in form:
        data.update(origin(form["source"], error))
    data.update(pen=user["name"], test=features.identity(user).test)
    content = json.dumps(data, ensure_ascii=False)
    if item is None:
        contributions.copy_budget(user, store.review_dir, transaction=db)
        if db.execute("""SELECT count(*) FROM project_starts p LEFT JOIN intake i ON p.ticket=i.ticket
                WHERE p.uid=? AND p.state IN ('draft','returned') AND (i.state IS NULL OR i.state!='removed')""",
                      (user["id"],)).fetchone()[0] >= 12:
            raise error(429, "Finish or discard an existing draft first.")
    contributions.copy_budget(user, store.review_dir, content, transaction=db)
    if item is None:
        return db.execute("""INSERT INTO project_starts(uid,revision,state,content)
            VALUES(?,1,'draft',?)""", (user["id"], content)).lastrowid
    db.execute("UPDATE project_starts SET content=?,revision=revision+1 WHERE number=?", (content, item["number"]))
    return item["number"]


def send(db, store, user, item, form, error):
    data = item["data"]
    if set(form) != {"op", "revision", "number", "consent", "reply"} or form["consent"] != "yes":
        raise error(400, "Confirm the credit and licence before sending.")
    if data["pen"] != user["name"] or data["test"] != features.identity(user).test:
        raise error(409, "Your credit changed. Edit and save the draft again.")
    if not all(data[key] for key in ANSWERS):
        raise error(400, "Answer each question or write “I don’t know”.")
    validate(store, data, error)
    if db.execute("""SELECT 1 FROM project_starts p JOIN intake i ON p.ticket=i.ticket
            WHERE p.uid=? AND i.state='held'""", (user["id"],)).fetchone():
        raise error(409, "One project at a time can wait for a first look. Your draft is saved.")
    reply = clean(form["reply"], 700, error)
    ticket, _ = contributions.admit(db, user, QUEUE, QUEUE, dict(number=item["number"], reply=reply), error)
    db.execute("UPDATE project_starts SET state='held',ticket=?,revision=revision+1 WHERE number=?",
               (ticket, item["number"]))


def decide(db, store, user, item, form, t, error):
    if not reviewer(user) or user["id"] == item["uid"] or item["state"] != "held":
        raise error(403, "A different site author must decide.")
    if set(form) != {"op", "revision", "number", "reason"} or not form["reason"].strip():
        raise error(400, "Give a reason for your decision.")
    reason = clean(form["reason"], 700, error)
    state = {"accept": "accepted", "decline": "declined", "return": "returned"}[form["op"]]
    ticket = item["ticket"]
    if not db.execute("""UPDATE intake SET state=?,actor=?,reason=? WHERE ticket=? AND state='held'
            AND kind=? AND uid=?""", (state, user["id"], reason, ticket, QUEUE, item["uid"])).rowcount:
        raise error(409, STALE)
    slug = None
    if state == "accepted":
        owner = fresh(db, item["uid"], error)
        data = item["data"]
        if owner["name"] != data["pen"] or features.identity(owner).test != data["test"]:
            raise error(409, "The credit changed. Return this proposal for another preview.")
        validate(store, data, error)
        slug = proposals.slug(data["title"])[:64].rstrip("-")
        scope = "project:" + slug
        if (scope in store.roots or db.execute("SELECT 1 FROM roles WHERE project=?", (scope,)).fetchone()
                or db.execute("SELECT 1 FROM project_starts WHERE slug=?", (slug,)).fetchone()):
            raise error(409, "That project name is taken. Return it for a different title.")
        contents = files(data, t)
        contributions.copy_budget(owner, store.review_dir, "".join(contents.values()), transaction=db)
        db.execute("INSERT INTO roles VALUES(?,?,'maintainer')", (item["uid"], scope))
        repository(store, slug, ticket, contents)
    db.execute("UPDATE project_starts SET state=?,slug=?,revision=revision+1 WHERE number=?",
               (state, slug, item["number"]))


def change(db, store, user, form, t, error):
    number = form.get("number", "")
    if not re.fullmatch(r"[0-9]{1,16}", number):
        raise error(400, "Choose a proposal.")
    number = int(number)
    item = load(db, user, number, error) if number else None
    if form.get("revision") != str(item["revision"] if item else 0):
        raise error(409, STALE)
    op = form.get("op")
    if item and op in ("accept", "return", "decline"):
        decide(db, store, user, item, form, t, error)
    elif item and (item["uid"] != user["id"] or item["state"] not in ("draft", "returned")):
        raise error(409, STALE)
    elif op == "save":
        return save(db, store, user, item, form, error)
    elif item and op == "discard" and set(form) == {"op", "revision", "number"}:
        db.execute("DELETE FROM project_starts WHERE number=?", (number,))
        return 0
    elif item and op == "send":
        send(db, store, user, item, form, error)
    else:
        raise error(400, "Check the action.")
    return number


def maintains(user, item):
    return (user["id"] == item["uid"] and item["state"] == "accepted"
            and user["roles"].get("project:" + item["slug"]) == "maintainer")


def download(store, item):
    path = store.review_dir / "started-projects" / item["slug"] / ".git"
    bundle = path / "start.bundle"
    if (bundle.resolve() != bundle.absolute() or bundle.stat().st_size > 1_000_000
            or (path / "first-look").read_text() != item["ticket"]):
        raise OSError
    return bundle.read_bytes()


def screen(store, actor, session, query, form, t, wrap, error):
    if not isinstance(actor, auth.PersonSession) or not contributions.member(actor):
        raise error(403, "Sign in with an active member account.")
    try:
        with accounts.connect(write=form is not None) as db:
            user = fresh(db, actor["id"], error, session)
            if form is not None:
                if query:
                    raise error(400, "Check the form address.")
                number = change(db, store, user, form, t, error)
                if form["op"] in ("return", "decline"):
                    return ROUTE + "?reviewed"
                return ROUTE + (f"?view={number}" if number else "")
            if query in ("", "reviewed"):
                return dashboard(db, user, t, query)
            if query.startswith("from="):
                return editor(None, t, wrap, origin(query[5:], error))
            if query == "new":
                return editor(None, t, wrap)
            match = re.fullmatch(r"(edit|view|page|git)=([1-9][0-9]{0,15})", query)
            if not match:
                raise error(404, "Proposal unavailable.")
            item = load(db, user, int(match[2]), error)
            if match[1] == "edit":
                if user["id"] != item["uid"] or item["state"] not in ("draft", "returned"):
                    raise error(409, STALE)
                return editor(item, t, wrap)
            if match[1] == "git":
                if not maintains(user, item):
                    raise error(404, "Project unavailable.")
                return download(store, item)
            if match[1] == "page":
                if item["state"] != "accepted":
                    raise error(404, "Project unavailable.")
                body = back(t) + '<p>' + t("Private until released by the site author.") + '</p>'
                if maintains(user, item):
                    body += (f'<a href="?git={item["number"]}" download>' +
                             t("Download the initial Git repository") + '</a><p>' +
                             t("To work on your copy, run") + '</p><pre dir="ltr">git clone -b main project.bundle</pre>')
                return t("Project page"), body + article(item["data"], t)
            return detail(db, item, user, t, wrap)
    except proposals.Refused as exc:
        raise error(exc.code, exc.msg) from None
    except (sqlite3.Error, OSError, subprocess.SubprocessError):
        raise error(503, "Project storage unavailable. Check your saved proposals before trying again.") from None


def back(t):
    return '<a href="' + ROUTE + '">' + t("All proposals") + '</a>'


def status(state, t):
    return t("Private draft") if state == "draft" else decisions_ui.statuses(t)[state]


def dashboard(db, user, t, query):
    body = '<a href="/account/">' + t("Your account") + '</a>'
    if query and reviewer(user):
        body += '<p role="status">' + t("Decision saved. The proposer can read your reason.") + '</p>'
    body += ('<p>' + t("Start with eight short answers. Save privately, preview, then decide whether to send.") +
             '</p><a class="start-project" href="?new">' + t("Start a project") + '</a>')
    if reviewer(user):
        body += '<h2>' + t("Proposals for a first look") + '</h2>'
        queue = db.execute("""SELECT p.number,json_extract(p.content,'$.title') FROM project_starts p
            JOIN intake i ON i.ticket=p.ticket WHERE i.state='held' AND p.state='held' AND p.uid!=?
            ORDER BY i.created""", (user["id"],)).fetchall()
        body += ''.join(f'<a href="?view={n}"><bdi>{escape(title)}</bdi></a><br>' for n, title in queue)
        if not queue:
            body += '<p>' + t("No projects waiting.") + '</p>'
    body += '<h2>' + t("Your proposals") + '</h2>'
    rows = db.execute("""SELECT p.number,json_extract(p.content,'$.title'),p.state FROM project_starts p
        LEFT JOIN intake i ON p.ticket=i.ticket WHERE p.uid=? AND (p.ticket IS NULL OR i.state!='removed')
        ORDER BY p.number DESC""", (user["id"],)).fetchall()
    for n, title, state in rows:
        body += f'<div><a href="?view={n}"><bdi>{escape(title)}</bdi></a> · {status(state, t)}</div>'
    return t("Projects"), body if rows else body + '<p>' + t("No saved proposals yet.") + '</p>'


def hidden(item, op=None):
    content = (f'<input type="hidden" name="number" value="{item["number"] if item else 0}">'
               f'<input type="hidden" name="revision" value="{item["revision"] if item else 0}">')
    return content + (f'<input type="hidden" name="op" value="{op}">' if op else "")


def editor(item, t, wrap, initial=None):
    data = item["data"] if item else initial or {}
    intro = (back(t) + '<p>' + t("Only you can see this draft. Leave blanks or write “I don’t know”.") +
             ' ' + t("Each answer can be up to 420 characters.") + '</p>')
    fields = hidden(item, "save")
    if data.get("source"):
        intro += project_lineage.attribution(data["source"], t)
        if not item:
            fields += '<input type="hidden" name="source" value="' + escape(data["source_key"]) + '">'
    fields += ('<label>' + t("Project title") + '<input required name="title" dir="auto" maxlength="100" value="' +
               escape(data.get("title", "")) + '"></label>')
    for i, (q, key) in enumerate(zip(QUESTIONS, ANSWERS), 1):
        fields += (f'<label>{i}. ' + t(q) + f'<textarea dir="auto" maxlength="420" name="{key}">' +
                   escape(data.get(key, "")) + '</textarea></label>')
    fields += ('<label>' + t("If AI helped, name the model") +
               '<input dir="auto" name="model" maxlength="60" value="' + escape(data.get("model", "")) +
               '"></label><p>' + t("Leave out private details. Put https links in sources only.") + '</p>')
    return t("Start a project"), intro + wrap("projects", fields, t("Save private draft and preview"))


def detail(db, item, user, t, wrap):
    n, state, data = item["number"], item["state"], item["data"]
    draft = state in ("draft", "returned")
    body = back(t) + '<p role="status">' + status(state, t) + '</p>'
    if draft:
        body += f'<a href="?edit={n}">' + t("Edit draft") + '</a>'
        if all(data[key] for key in ANSWERS):
            body += ' · <a href="#next">' + t("Go to sending options") + '</a>'
    elif state == "held" and user["id"] != item["uid"]:
        body += '<a href="#next">' + t("Go to decision") + '</a>'
    if state == "accepted":
        body += (f'<a class="start-project" href="?page={n}">' + t("Open project page") + '</a><p>' +
                 t("The Git repository has a README. The site author decides when to publish.") + '</p>')
    thread = ""
    for reply, reason in db.execute("""SELECT json_extract(payload,'$.reply'),reason FROM intake
            WHERE uid=? AND kind=? AND json_extract(payload,'$.number')=? AND state!='removed'
            ORDER BY rowid""", (item["uid"], QUEUE, n)):
        for label, message in ((t("Proposer"), reply), (t("Site author"), reason)):
            if message:
                thread += '<p><strong>' + label + '</strong> · <bdi>' + escape(message) + '</bdi></p>'
    if thread:
        body += '<aside><h2>' + t("Private conversation") + '</h2>' + thread + '</aside>'
    body += article(data, t, proposal=True)
    if draft:
        if all(data[key] for key in ANSWERS):
            fields = (hidden(item, "send") + '<label>' + t("Private note to the site author (optional)") +
                      '<textarea name="reply" dir="auto" maxlength="700"></textarea></label>' +
                      '<label><input type="checkbox" name="consent" value="yes" required>' +
                      t("If accepted, I’ll maintain this project and agree to publication under CC BY 4.0 with the credit shown. Git keeps earlier versions.") +
                      '</label><p>' + t("You can’t edit this version once you send it. Only you and the site authors can see your proposal.") + '</p>')
            body += '<h2 id="next">' + t("First look") + '</h2>' + wrap("projects", fields, t("Send for a first look"))
        else:
            body += '<p>' + t("Answer all eight questions before sending.") + '</p>'
        body += ('<details><summary>' + t("Discard draft") + '</summary>' +
                 wrap("projects", hidden(item, "discard"), t("Permanently discard this draft")) + '</details>')
    elif state == "held" and user["id"] != item["uid"]:
        fields = (hidden(item) + '<h2 id="next">' + t("First look") + '</h2><p>' +
                  t("If you accept, the project gets a private page and a place to keep its files in Git. The person who proposed it takes charge.") + '</p>')
        body += decisions_ui.form(t, lambda controls, save: wrap("projects", controls, save),
                                  fields, limit=700)
    return t("Saved preview") if draft else t("Project proposal"), body
