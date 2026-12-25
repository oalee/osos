"""Private, read-time For you rows. Only the aggregate count goes to /api/me."""
from dataclasses import dataclass
from html import escape
from pathlib import Path
import re
import sqlite3

import accounts
import auth
import contributions
import decision
import discuss
import features
import for_you
import plain_texts
import proposals
import review


@dataclass(frozen=True)
class Row:
    kind: str
    url: str
    title: str
    state: str
    waiting: int = 0
    number: int = 0
    record: str = ""


def member_rows(store, user):
    if not isinstance(user, auth.PersonSession) or not contributions.member(user):
        return
    if features.enabled(store.cfg, "record_proposals"):
        import record_edit, record_intake
        for waiting, url, title, state in record_intake.inbox(store, user):
            yield Row("New item", url, title, state, waiting)
        for waiting, url, title, n, state in record_edit.inbox(store, user):
            yield Row("Edit", url, title, state, waiting, n, record_edit.reader_address(url))
    if features.enabled(store.cfg, "record_links"):
        import record_links
        for waiting, url, source, target, state in record_links.inbox(store, user):
            yield Row("Link", url, source + " → " + target, state, waiting)
    if features.enabled(store.cfg, "record_merge") or features.enabled(store.cfg, "record_proposals"):
        import record_merge_ui
        for waiting, url, title, n, state, action in record_merge_ui.inbox(store, user):
            yield Row(action, url, title, state, waiting, n)
    if features.enabled(store.cfg, "record_adopt"):
        import record_maintain
        for waiting, url, title, state in record_maintain.inbox(store, user):
            yield Row("Adoption request", url, title, state, waiting)
    if features.enabled(store.cfg, "dead_end_proposals"):
        import dead_end_proposals
        for url, title, count in dead_end_proposals.inbox(store, user):
            yield Row("Tried, didn’t work", url, title, "review", count)
    if features.enabled(store.cfg, "project_join"):
        import project_join
        for count, title, url, state in project_join.inbox(store, user):
            yield Row("Join request", url, title, state, count)
    if discuss.enabled(store):
        for url, title in discuss.inbox(store, user):
            yield Row("Thread reply", url, title, "reply", int("reply" not in user.get("quiet", ())))


def paper_row(item, state, waiting, lang, fallback="/edit/inbox/"):
    url = fallback + ("?lang=fa" if lang == "fa" else "")
    slug, number = item.get("slug"), item.get("number")
    if (slug and slug != plain_texts.SLUG and re.fullmatch(for_you.SLUG, slug)
            and type(number) is int and number > 0):
        url = f"/edit/{lang}/papers/{slug}/changes/{number}/"
    else:
        number = 0
    title = for_you.safe_title(item.get("summary")) or for_you.safe_title(item.get("paper"))
    return Row("Paper proposal", url, title, state, waiting, number)


def submissions(store, user):
    """Copy-only members have no editor grant. Show only their own intake."""
    spaces = dict(contributions.copy_spaces(store, user))
    if not spaces:
        return
    with accounts.connect() as db:
        items = db.execute("""SELECT ticket,project,state,json_extract(payload,'$.slug'),
                json_extract(payload,'$.doc'),json_extract(payload,'$.form.summary')
            FROM intake WHERE uid=? AND kind='proposal' AND parent IS NULL
                AND state IN ('held','accepted')
            ORDER BY created DESC,rowid DESC LIMIT 20""", (user["id"],)).fetchall()
    papers = {}
    for ticket, project, state, slug, doc, title in items:
        space = spaces.get(project)
        if not space or features.identity(user).role(project) == "reviewer":
            continue
        if (space["slug"], space["doc"]) != (slug, doc):
            continue
        number = 0
        if state == "accepted":
            if project not in papers:
                with review._LOCK:
                    papers[project] = store.threads.load(project + "/" + doc)
            threads = papers[project]
            change = threads.get(ticket)
            if not change or change["uid"] != user["id"]:
                continue
            state = proposals.outcome(threads, change)[0]
            if state not in decision.SPEC["status"] or state == "withdrawn":
                continue
            title = change.get("title") or title
            if features.enabled(store.cfg, "proposal_pages"):
                number = change.get("number")
        yield paper_row(dict(slug=slug, number=number, summary=title, paper=space["label"]),
                        state, int(state == "returned"), "en", fallback="/account/#submissions")


def copy_updates(store, user):
    """Include private copies even before first submission or a shared editor grant."""
    if not (isinstance(user, auth.PersonSession) and contributions.member(user)
            and features.enabled(store.cfg, "proposal_inbox")
            and features.enabled(store.cfg, "proposal_pages")):
        return
    seen = set()
    for label, copy in proposals.load(store.review_dir).items():
        if copy.get("uid") != user["id"] or copy.get("kind") != "paper":
            continue
        # Match the first registered copy per paper, just as proposals.mine does.
        root = copy.get("root")
        if root in seen:
            continue
        seen.add(root)
        if (copy != store.copies.get(label) or not store.can_open(user, label)
                or not Path(copy["dir"]).is_dir()):
            continue
        space = store.update_space(user, copy)
        if not space or not re.fullmatch(for_you.SLUG, space["slug"]):
            continue
        base, version = copy.get("base_version"), space["released_version"]
        if type(base) is int and type(version) is int and 0 < base < version:
            gap = version - base
            title = for_you.safe_title(space["label"])
            detail = f"Paper version {version} · {gap} version{'s' if gap != 1 else ''} behind"
            yield Row("Your copy", f'/edit/?lang=en&update=1#fork={space["slug"]}',
                      f"{title} · {detail}" if title else detail, "behind")


def summary(store, user, *, fa=False, include_updates=False):
    import decisions
    import inbox
    rows = [] if fa else list(member_rows(store, user))
    papers = inbox.available(store, user)
    record_page = not fa and features.enabled(store.cfg, "record_proposals") and contributions.member(user)
    if not (papers or rows or record_page):
        return {}
    dashboard = papers and decisions.author(store, user)
    total = sum(row.waiting for row in rows)
    groups = {}
    if papers:
        try:
            view = decisions.present(store, user) if dashboard else inbox.project(store, user)
            if view["errors"]:
                total = None
            else:
                total += inbox.waiting_count(view)
                if not fa and contributions.member(user):
                    for row in submissions(store, user):
                        rows.append(row)
                        total += row.waiting
                lang = "fa" if fa else "en"
                for item in view["waiting"]:
                    kind = "opinion" if item.get("state") == "asked" else item["kind"]
                    size = item.get("size", 1)
                    if kind == "change" and (item.get("number") or item.get("summary") or item.get("title")):
                        proposal = dict(item, summary=item.get("summary") or item.get("title"))
                        rows.append(paper_row(proposal, "review", size, lang))
                    else:
                        groups[kind] = groups.get(kind, 0) + size
                groups.update(view.get("paper_reports", {}))
                recent = 0
                for item in view.get("yours", ()):
                    state = item.get("state")
                    if state in ("sent", "open", "held") and item["kind"] in ("change", "suggestion"):
                        rows.append(paper_row(item, "open" if state == "sent" else state, 0, lang))
                    elif state == "returned" and item.get("number"):
                        rows.append(paper_row(item, state, 1, lang))
                        total += 1
                    elif state in ("accepted", "partial", "declined", "returned", "rejected") and recent < 5:
                        rows.append(paper_row(item, "declined" if state == "rejected" else state, 0, lang))
                        recent += 1
        except (OSError, ValueError, KeyError, TypeError, sqlite3.Error):
            total = None
    result = dict(dashboard=dashboard, papers=papers, waiting=total, groups=groups, rows=rows)
    if papers and include_updates and not fa:
        # Optional updates never affect the bar count, even if the registry is unavailable.
        try:
            updates = list(copy_updates(store, user))
        except (OSError, ValueError, KeyError, TypeError, proposals.Refused):
            result["updates_unavailable"] = True
        else:
            rows.extend(updates)
    return result


def render(summary, t, suffix, activity):
    words = decision.statuses(t)
    words.update(answer=t("Open for answers"), decide=t("Review the objection"),
                 branch=t("Proposed for a child of a record you maintain"),
                 contested=t("Waiting for a steward"), reply=t("New reply"), behind=t("Update my copy"))
    waiting, sent, recent = {}, {}, {}

    def add(group, kind, title, url, status, key=None):
        _, links = group.setdefault(key or (kind, url), (kind, []))
        link = f'<a href="{escape(url)}">{status}'
        if title:
            link += f' · <bdi>{escape(title)}</bdi>'
        links.append(link + '</a>')

    for row in summary["rows"]:
        if row.waiting:
            group = waiting
        elif row.state in ("open", "held", "contested"):
            group = sent
        else:
            group = recent
        label = t(row.kind)
        status = t("%s waiting") % row.waiting if row.state == "review" else words[row.state]
        title = row.title
        if row.number:
            status += " · " + t("Proposal %d") % row.number
        # Coalesce simultaneous edits and followed activity without losing any destinations.
        if row.record:
            if row.record in group:
                title = ""
            if activity.get(row.record):
                add(group, label, title, row.record, activity.pop(row.record), row.record)
                title = ""
        add(group, label, title, row.url, status, row.record)

    labels = {"change": t("Decide which wording to accept"), "suggestion": t("Review suggested wording"),
              "opinion": t("Give a second opinion"), "appeal": t("Give a second opinion on an appeal"),
              "reviews": t("Answer review points"), "results": t("Check reports from people who repeated the work"),
              "join": t("Review access requests"), "comment": t("Reply to or resolve comments"),
              "paragraph": t("Reply to or resolve paragraph comments")}
    for kind, count in sorted(summary["groups"].items()):
        if count:
            url = f"/account/{suffix}#{kind}" if kind in ("reviews", "results") else "/edit/inbox/" + suffix
            label = labels.get(kind) or t(kind.replace("_", " ").capitalize())
            add(waiting, t("Paper proposal") if kind == "change" else t("Review"), "", url,
                escape(label) + f" · {count}", ("group", kind))

    def section(heading, group):
        body = f'<h2>{heading}</h2>'
        if not group:
            return body
        body += '<ul class="queue">'
        for label, links in group.values():
            body += '<li><strong>' + escape(label) + '</strong><div>' + "".join(links) + '</div></li>'
        return body + '</ul>'

    total = summary["waiting"]
    heading = t("Waiting for you")
    if total is None:
        body = '<p role="alert">' + t("We couldn’t count what’s waiting. Reload this page to try again.") + '</p>'
    else:
        heading += f" · {total}"
        body = ""
    body += section(heading, waiting)
    body += section(t("Yours, waiting on others"), sent)
    if not sent:
        body += '<p>' + t("You have no pending requests.") + '</p>'
    if recent:
        body += section(t("Recent decisions and updates"), recent)
    if summary.get("updates_unavailable"):
        body += '<p role="alert">' + t("We couldn’t check your copies for updates. Reload this page to try again.") + '</p>'
    return body
