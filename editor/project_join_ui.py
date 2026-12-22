"""English, script-free account view of one released project's tasks and people."""
from html import escape as esc
import time

import decision as decisions_ui
import for_you
import project_join as project
from say import join_requests as joins


def hidden(**values):
    return "".join(f'<input type="hidden" name="{key}" value="{esc(str(value))}">'
                   for key, value in values.items())


def board(db, store, slug, title, user, leads, members, t, wrap):
    uid = user["id"]
    members -= leads
    tasks = db.execute("""SELECT number,what,done_when,open_all,taken_by,finished FROM project_tasks
        WHERE project=? ORDER BY finished IS NOT NULL, number""", (slug,)).fetchall()
    helpers = {owner for _, _, _, _, owner, finished in tasks if finished is not None} - members - leads
    eligible = uid in leads or uid in members
    names = {}

    def pen(who):
        if who not in names:
            person = project.active(db, store, slug, who)
            name = for_you.safe_title(person["name"]) if person else ""
            names[who] = ('<bdi>' + esc(name or t("A contributor")) + '</bdi>' +
                          (" · " + t("Test account") if person and person["test"] else "") +
                          (" · " + t("You") if uid == who else ""))
        return names[who]

    def form(op, fields, submit, **keys):
        return wrap("project-join", hidden(project=slug, op=op, **keys) + fields, submit)

    def field(name, label, size, required=True):
        return (f'<label>{label}<input dir="auto" name="{name}" maxlength="{size}"' +
                (" required" if required else "") + "></label>")

    people = [f'<section><h2>{t("People")}</h2><ul>']
    for group, role in ((leads, t("Lead")), (members, t("Member")), (helpers, t("Helper"))):
        for who in sorted(group, key=pen):
            people.append(f'<li>{pen(who)} · {role}</li>')
    people.append('</ul><p>' + t("Leads maintain the page and decide on requests. Members can take team tasks. Helpers get credit for finished tasks without joining.") + '</p>')
    if not leads:
        people.append('<p>' + t("There is no active lead to answer requests right now.") + '</p>')
    people.append('</section>')

    count = sum(owner is None for *_, owner, finished in tasks)
    work = [f'<section><h2>{t("Tasks")} · {t("%s open") % count}</h2>',
            '<p>' + t("When you take a task or join, people signed in here can see your pen name.") + '</p>']
    mine = {}
    for number, what, done, public, owner, finished in tasks:
        context = f'<span class="task-context"> · <bdi>{esc(what)}</bdi></span>'
        work.append(f'<article><h3><bdi>{esc(what)}</bdi></h3><p>{t("Done when")} · <bdi>{esc(done)}</bdi></p>')
        if owner is None:
            label = t("Open to all") if public else t("Team only")
            work.append(f'<strong>{label}</strong>')
            if public or eligible:
                work.append(form("take", "", t("Take task") + context, task=number))
        else:
            status = t("Finished by") if finished is not None else t("Taken by")
            work.append(f'<strong>{status} · {pen(owner)}</strong>')
            if uid == owner:
                mine[number] = what
                if finished is None and (public or eligible):
                    work.append(form("finish", "", t("Finish task") + context, task=number))
        work.append('</article>')
    if uid in leads:
        fields = (field("what", t("What needs doing?"), 120) + field("done", t("Done when"), 320)
                  + '<label><input type="checkbox" name="all" value="yes">' + t("Open to all") + '</label>')
        work.append(form("add", fields, t("Add task")))
    work.append('</section>')

    now = time.time()
    words = decisions_ui.statuses(t)
    waiting = False
    history = []
    for number, applicant, sent, plan, what, decision, reason, lead in db.execute("""
            SELECT r.number,r.uid,r.sent,r.plan,t.what,r.decision,r.reason,r.lead
            FROM project_requests r LEFT JOIN project_tasks t ON r.task=t.number AND t.project=r.project
            WHERE r.project=? AND (r.uid=? OR ?) ORDER BY r.decision IS NOT NULL,r.number DESC""",
            (slug, uid, uid in leads)):
        if not decision and not project.active(db, store, slug, applicant):
            continue
        if not decision:
            waiting |= uid == applicant
            status = words["open"]
            if now - sent >= joins.WAIT:
                status += " · " + t("No answer yet")
        else:
            status = words[decision]
        history.append(f'<article><h3>{pen(applicant)} · {status}</h3>')
        if what:
            history.append(f'<p>{t("Task")} · <bdi>{esc(what)}</bdi></p>')
        if plan:
            history.append(f'<p dir="auto">{esc(plan)}</p>')
        if decision:
            history.append(f'<p>{pen(lead)} · <bdi>{esc(reason)}</bdi></p>')
        elif uid in leads and uid != applicant:
            history.append(decisions_ui.form(
                t, lambda fields, save: form("answer", fields, save, request=number),
                limit=420, name="decision",
                values={"accept": "accepted", "return": "returned", "decline": "declined"}))
        history.append('</article>')

    if not eligible and not waiting:
        fields = ('<p>' + t("Only you and the leads can read your request and the answer.") + '</p>'
                  + field("plan", t("What will you do? Write one sentence or choose a task you took."), 420, not mine))
        if mine:
            fields += ('<label>' + t("A task you took") + '<select name="task"><option value="">'
                       + t("Use my sentence") + '</option>' + "".join(
                           f'<option value="{n}">{esc(what)}</option>' for n, what in mine.items()) + '</select></label>')
        else:
            fields += hidden(task="")
        people.append(form("ask", fields, t("Ask to join")))
    if history:
        people.append('<section><h2>' + t("Request history") + '</h2>' + "".join(history) + '</section>')
    back = (f'<nav class="record-nav"><a href="/en/projects/{slug}/">{t("Back to the project")}</a>'
            f'<a href="/account/for-you/">{t("For you")}</a></nav>')
    status_line = ('<p role="status"><strong>' + t("Your request is waiting for the project lead") +
                   '</strong></p>') if waiting else ""
    return esc(title), status_line + back + '<div class="participation">' + "".join(work) + '<div>' + "".join(people) + '</div></div>'
