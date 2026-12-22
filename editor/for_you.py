"""Private, read-time view of the current release and permitted member discussion."""
from datetime import datetime, timezone
from html import escape
from pathlib import Path
import re
import sqlite3
import sys
from typing import NamedTuple
from urllib.parse import parse_qs, urlencode
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # repo root, for the say package

import accounts
from say.record_structure import provenance
import auth
import contributions
import features
import identity
import proposals
import record_watch
from following import read_release, visible

PAGE = 15
BASE = "/account/following/"
ATOM = "{http://www.w3.org/2005/Atom}"
ORIGIN = "https://ososcience.duckdns.org"
KINDS = ("person", "paper", "project", "idea", "problem")
SLUG = r"[a-z0-9][a-z0-9-]*"
ROUTE = re.compile(r"/en/(?:" + SLUG + r"/)+")
UNAVAILABLE = (OSError, sqlite3.Error, KeyError, TypeError, ValueError, ET.ParseError)


class Event(NamedTuple):
    stamp: str
    key: str
    kind: str
    url: str
    title: str
    detail: str = ""

    def utc(self):
        when = datetime.fromisoformat(self.stamp)
        return when.astimezone(timezone.utc) if when.tzinfo else when.replace(tzinfo=timezone.utc)


def enabled(store, user):
    return (features.enabled(store.cfg, "following") and isinstance(user, auth.PersonSession)
            and contributions.member(user) and not user.get("pending") and not auth.expired(user))


def safe_title(text):
    try:
        return identity.public(text, 300) if isinstance(text, str) else ""
    except identity.Refused:
        return ""


class Release:
    """Only read projections from a single pinned release. No working tree fallback."""
    def __init__(self, store, *, discussion=False):
        api = Path(store.cfg.get("follow_release_api") or "")
        if not api.is_absolute():
            raise ValueError("Missing release")
        self.api = api.resolve(strict=True)
        self.targets = {}
        self.projects = {}
        self.papers = {}
        self.people = {}
        self.items = []
        self.watch = not discussion and record_watch.enabled(store)
        self.history = {}

        def add(kind, row, url, title):
            title = safe_title(title)
            if (not title or ((discussion or self.watch) and (row.get("wlf_text") or row.get("discussion_excluded")))
                    or not visible(row) or not ROUTE.fullmatch(url)
                    or proposals.forbidden(url.lstrip("/"), title)):
                return False
            if url in self.targets:
                raise ValueError("Ambiguous route")
            self.targets[url] = (kind, title)
            return True

        for row in self.read("projects")["projects"]:
            slug = row["slug"]
            url = f"/en/projects/{slug}/"
            if re.fullmatch(SLUG, slug) and add("project", row, url, row["title"]):
                self.projects[slug] = url
        for slug, row in self.read("papers")["papers"].items():
            url = row["url"]
            if (slug in self.projects and url in (f"/en/papers/{slug}/", f"/en/{slug}-paper/")
                    and add("paper", row, url, row["title"])):
                self.papers[slug] = url
        for row in self.read("people")["people"]:
            url = f'/en/people/{row["id"]}/'
            if (not row.get("former") and not row.get("ai")
                    and re.fullmatch(SLUG, row["id"]) and add("person", row, url, row["display_name"])):
                self.people[url] = row.get("work", [])
        for row in self.read("items"):
            kind, url = row["kind"], row["url"]
            if (kind not in ("idea", "problem", "question") or not visible(row)
                    or not re.fullmatch(f"/en/{kind}s/(?:{SLUG}/)+", url)
                    or not safe_title(row["title"]) or proposals.forbidden(url[1:], row["title"], *row["project"])):
                continue
            if (discussion or self.watch) and (row.get("wlf_text") or row.get("discussion_excluded") or proposals.forbidden(row.get("id"))):
                continue
            if discussion or self.watch or kind != "question":
                add(kind, row, url, row["title"])
            self.items.append(row)
        if self.watch:
            try:
                histories = self.read("record-watch")
            except FileNotFoundError:
                histories = {}  # Earlier releases still support ordinary follows.
            self.history = {url: changes for url, changes in histories.items()
                            if url in self.targets and self.targets[url][0] in ("idea", "problem", "project", "question")}

    def read(self, name):
        return read_release(self.api, name)

    def paper_events(self, slug):
        url = self.papers[slug]
        file = self.api.parent / "en/feeds" / (slug + ".atom")
        if not file.resolve(strict=True).is_relative_to(self.api.parent):
            raise ValueError("Outside release")
        feed = ET.fromstring(file.read_bytes())
        if feed.tag != ATOM+"feed" or feed.findtext(ATOM+"id") != ORIGIN+f"/en/feeds/{slug}.atom":
            raise ValueError("Wrong feed")
        for entry in feed.findall(ATOM+"entry"):
            text = entry.findtext(ATOM+"title", "")
            link = entry.find(ATOM+"link")
            dest = url
            number = ""
            if text.partition(" · ")[0] == "Change accepted":
                kind = "accepted"
            elif text == "Error report made public":
                kind = "error"
            elif match := re.fullmatch(r"Version ([1-9][0-9]{0,8})", text):
                kind, number = "version", match[1]
                dest = f"/en/papers/{slug}/versions/"
            else:
                continue
            if link is None or link.get("href") != ORIGIN+dest:
                continue
            stamp = entry.findtext(ATOM+"updated", "")
            key = entry.findtext(ATOM+"id")
            if not key:
                raise ValueError("Missing entry identifier")
            yield Event(stamp, key, kind, dest, self.targets[url][1], number)

    def item_events(self, saved):
        related = {}
        if any(self.targets[url][0] in ("idea", "problem") for url in saved):
            # Match the public item key conversion used by items_index.public_id.
            ids = {row["id"] for row in self.items if row["url"] in saved}
            for q in self.read("qa")["questions"]:
                if visible(q) and any(re.sub(r"^(?:osos|problem)/", "", key).replace("/", "-").lower() in ids
                                      for key in q.get("asks_about", [])):
                    related[f'/en/questions/{q["slug"]}/'] = q["asked"]
        for row in self.items:
            url, title = row["url"], row["title"]
            if (url not in saved and url not in related and not any(
                    self.projects.get(s) in saved or (row["kind"] == "question" and self.papers.get(s) in saved)
                    for s in row["project"])):
                continue
            created = related.get(url) or row.get("created")
            updated = row.get("updated") or created
            if row["kind"] == "question" and created:
                yield Event(created, url, "question", url, title)
            if updated and (row["kind"] != "question" or updated != created):
                counts = row["counts"]
                # Public item records give totals and a last edit day, not reply timestamps.
                activity = "replies" if counts.get("replies") or counts.get("answers") else "updated"
                yield Event(updated, url, activity, url, title)

    def events(self, store, db, user, saved):
        slugs = {s for s, url in self.papers.items() if url in saved or self.projects[s] in saved}
        for slug in sorted(slugs):
            yield from self.paper_events(slug)
        # Work credits have no Atom entry ID. A date and a project alone
        # cannot establish which change belongs to a particular person.
        for url in sorted(saved & self.people.keys()):
            for i, work in enumerate(self.people[url]):
                slug, day = work["project"], work["date"]
                if not visible(work) or slug not in self.projects or not day:
                    continue
                kind = work["kind"]
                if kind not in ("accepted", "comments"):
                    continue
                dest = self.papers.get(slug, self.projects[slug])
                yield Event(day, f"{url}{i}", kind, dest, self.targets[dest][1], self.targets[url][1])
        yield from self.item_events(saved)
        if store.paragraph_comments and slugs:
            for label, paper in contributions.papers(store, user):
                if paper["slug"] not in slugs:
                    continue
                url = self.papers[paper["slug"]]
                for ticket, created, kind in db.execute("""
                    SELECT m.ticket,m.created,CASE WHEN m.kind='reply' THEN 'reply'
                        ELSE json_extract(m.payload,'$.kind') END
                    FROM intake m WHERE m.project=? AND m.state IN ('accepted','resolved')
                    AND ((m.kind='comment' AND m.parent IS NULL) OR
                         (m.kind='reply' AND EXISTS (SELECT 1 FROM intake p WHERE p.ticket=m.parent
                          AND p.project=m.project AND p.kind='comment' AND p.state IN ('accepted','resolved'))))
                    """, (label,)):
                    if kind in ("reply", "error", "question"):
                        stamp = datetime.fromtimestamp(created, timezone.utc).isoformat()
                        yield Event(stamp, ticket, kind, url, self.targets[url][1])


def subscriptions(db, uid):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='following'").fetchone():
        return set()
    return {row[0] for row in db.execute("SELECT url FROM following WHERE uid=?", (uid,))}


def request(store, user, data, post, error):
    if not enabled(store, user):
        raise error(404, "Not found")
    if not isinstance(data, dict):
        raise error(400, "Invalid request")
    url = data.get("url")
    action = data.get("action") if post else "status"
    fields = {"url", "action"} if post else {"url"}
    if action == "seen":
        if not record_watch.enabled(store):
            raise error(404, "Not found")
        fields.add("version")
    if (set(data) != fields or not isinstance(url, str) or len(url) > 400
            or (post and action not in ("follow", "unfollow", "seen"))):
        raise error(400, "Invalid request")
    url = re.sub("^/fa/", "/en/", url)
    try:
        release = None if action == "unfollow" else Release(store)
        if release and url not in release.targets:
            raise error(404, "Not found")
        uid = user["id"]
        with accounts.connect(write=post) as db:
            import record_merge
            url = record_merge.current_url(db, url)
            if (post or record_watch.enabled(store)) and not identity.person(db, uid):
                raise error(403, "Account unavailable")
            history = release.history.get(url) if release and record_watch.enabled(store) else None
            if action == "seen":
                if history is None or url not in subscriptions(db, uid):
                    raise error(404, "Not found")
                version = data["version"]
                old = record_watch.positions(db, uid).get(url)
                if type(version) is not int or version != len(history["changes"])+1 or (old and old[0] > version):
                    raise error(409, "Refresh the record.")
                record_watch.remember(db, uid, url, version)
            elif post:
                db.execute("""CREATE TABLE IF NOT EXISTS following(
                    uid TEXT REFERENCES accounts ON DELETE CASCADE, url TEXT, PRIMARY KEY(uid,url))""")
                db.execute("""CREATE TRIGGER IF NOT EXISTS clear_following AFTER UPDATE OF deleted ON accounts
                    WHEN NEW.deleted=1 BEGIN DELETE FROM following WHERE uid=NEW.id; END""")
                if action == "follow":
                    db.execute("INSERT OR IGNORE INTO following VALUES(?,?)", (uid, url))
                    if history is not None:
                        record_watch.remember(db, uid, url, len(history["changes"])+1, initial=True)
                else:
                    db.execute("DELETE FROM following WHERE uid=? AND url=?", (uid, url))
                    if record_merge.table(db, "moved_follows"):
                        db.execute("DELETE FROM moved_follows WHERE uid=? AND url=?", (uid, url))
            result = {"following": url in subscriptions(db, uid)}
            if not post and history is not None and result["following"]:
                previous = record_watch.positions(db, uid).get(url)
                result["watch"] = record_watch.strip(store, user, history, url, previous)
            return result
    except UNAVAILABLE:
        raise error(503, "Following is temporarily unavailable.")


def location(query, error, watch=False):
    params = parse_qs(query, keep_blank_values=True)
    view = params.get("view", ["updates"])[0]
    page = params.get("page", ["1"])[0]
    views = ("updates", "saved", *KINDS) + (("question",) if watch else ())
    if (view not in views or not re.fullmatch("[1-9][0-9]{0,5}", page)
            or set(params) - {"view", "page", "lang"} or any(len(v) != 1 for v in params.values())):
        raise error(400, "Invalid page")
    return view, int(page)


def address(view, page=1):
    return BASE + "?" + urlencode({"view": view, "page": page})


def screen(store, user, query, t, csrf, error, *, activity_by_record=None):
    watch = record_watch.enabled(store) and parse_qs(query).get("lang") != ["fa"]
    view, page = location(query, error, watch)
    try:
        release = Release(store)
        with accounts.connect() as db:
            saved = subscriptions(db, user["id"])
            import record_merge
            moved = {u for u, in db.execute("SELECT url FROM moved_follows WHERE uid=?", (user["id"],))
                     } if record_merge.table(db, "moved_follows") else set()
            if view == "updates":
                events = release.events(store, db, user, saved & release.targets.keys())
                if watch:
                    groups = record_watch.group(list(events), release, saved,
                                                record_watch.positions(db, user["id"]), Event)
                    rows = list(groups)
                else:
                    rows = sorted(set(events), key=lambda e: (e.utc(), e.key, e.kind, e.url), reverse=True)
            else:
                urls = saved if view == "saved" else [u for u, (k, _) in release.targets.items() if k == view]
                rows = sorted(urls, key=lambda u: (release.targets.get(u, ("", ""))[1].casefold(), u))
    except UNAVAILABLE:
        raise error(503, "Following is temporarily unavailable.")

    categories = dict(person=t("People"), paper=t("Papers"), project=t("Projects"),
                      idea=t("Ideas"), problem=t("Problems"))
    types = dict(person=t("Person"), paper=t("Paper"), project=t("Project"),
                 idea=t("Idea"), problem=t("Problem"))
    if release.watch:
        types["question"] = t("Question")
    if watch:
        categories["question"] = t("Questions")
    labels = dict(accepted=t("Change accepted"), version=t("New version"), error=t("Error reported"),
                  question=t("New question"), reply=t("New reply"), comments=t("Comment"),
                  replies=t("Updated with replies"), updated=t("Updated"))

    if watch:
        labels["addresses"] = t("New idea addressing this problem")

    def link(key, label, number=1, active=False):
        current = ' aria-current="page"' if active else ""
        return f'<a href="{escape(address(key, number))}"{current}>{label}</a>'

    def reader(url, title):
        return f'<a href="{escape(url)}"><bdi>{escape(title)}</bdi></a>'

    def activity(events):
        latest = {}
        for event in events:
            latest.setdefault(event.kind, event)
        return " · ".join(labels[e.kind] + (" · " + escape(e.detail) if e.detail else "")
                          for e in latest.values())

    # Keep decision links together with updates, even when the feed is paginated.
    body = ""
    matching = {}
    if watch and view == "updates" and activity_by_record:
        matching = {url: activity(groups[url]) for url in activity_by_record.keys() & groups.keys()}
        activity_by_record.update(matching)
        rows = [url for url in rows if url not in matching]
    body += '<div class="following"><p>' + t("Only you can see what you follow. We won’t send email.") + '</p>'
    body += '<nav aria-label="' + t("Following") + '">'
    body += link("updates", t("Updates"), active=view == "updates")
    body += link("saved", t("Following") + f" ({len(saved)})", active=view == "saved")
    body += link("person", t("Discover"), active=view in categories) + '</nav>'
    if view in categories:
        body += '<nav aria-label="' + t("Browse by type") + '">' + "".join(
            link(key, label, active=view == key) for key, label in categories.items()) + '</nav>'
    pages = max(1, (len(rows)+PAGE-1)//PAGE)
    page = min(page, pages)
    if not rows and matching:
        return body + "</div>"
    if not rows:
        if view in categories:
            body += '<p>' + t("Nothing here yet. Try another category.") + '</p>'
        elif not saved:
            body += '<h2>' + t("What would you like to follow?") + '</h2><p>' + t(
                "Choose a person, paper, project, idea or problem to see recent changes here.") + '</p>'
            body += '<nav>' + "".join(link(key, label) for key, label in categories.items()) + '</nav>'
        else:
            body += '<p>' + t("No updates yet. Check back after the next change.") + '</p>'
    else:
        body += '<ul>'
        for row in rows[(page-1)*PAGE:page*PAGE]:
            if view == "updates":
                if watch:
                    events = groups[row]
                    label = activity(events)
                    row = events[0]._replace(url=row)
                else:
                    label = labels[row.kind] + (" · " + escape(row.detail) if row.detail else "")
                when = row.utc()
                body += (f'<li class="update"><div><span>{label}</span>'
                         f'<time datetime="{when.date()}">{when:%d %b %Y}</time></div>'
                         f'{reader(row.url, row.title)}</li>')
            else:
                url = row
                kind, title = release.targets.get(url, ("", t("No longer available")))
                action = "unfollow" if url in saved else "follow"
                label = t("Unfollow") if url in saved else t("Follow")
                heading = reader(url, title) if kind else title
                if url in moved and url in saved:
                    heading += '<small>' + provenance(t) + '</small>'
                body += (f'<li><div><span>{types.get(kind, "")}</span>{heading}</div>'
                         f'<form method="post" action="{escape(address(view, page))}">'
                         f'<input type="hidden" name="csrf" value="{csrf}">'
                         f'<input type="hidden" name="url" value="{escape(url)}">'
                         f'<button name="action" value="{action}" aria-label="{label} {escape(title)}">'
                         f'{label}</button></form></li>')
        body += '</ul>'
    if len(rows) > PAGE and matching:
        body += link("updates", t("All updates"))
    elif len(rows) > PAGE:
        body += '<nav aria-label="' + t("Pages") + '">'
        if page > 1:
            body += link(view, t("Newer") if view == "updates" else t("Previous"), page-1)
        body += '<span>' + t("Page %d of %d") % (page, pages) + '</span>'
        if page*PAGE < len(rows):
            body += link(view, t("Older") if view == "updates" else t("Next"), page+1)
        body += '</nav>'
    return body + '</div>'
