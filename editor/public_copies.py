"""Script-free copy reader, comparison, first look and independent paper forms."""
from collections import Counter
import difflib
from html import escape
import re
from urllib.parse import parse_qs, urlencode

import auth
import contributions
import copy_publication as pub
import features
import marks
import proposal_page
import proposals

ROUTE = re.compile(r"/(en|fa)/papers/([a-z0-9][a-z0-9-]*)/copies/"
                   r"(?:(?:(make|own|look)/|(copy|paper)/([a-z][a-z0-9-]{2,31})/)(compare/)?)?")


def aligned(base, side):
    """Match both texts to the same original paragraph numbers and insertion gaps."""
    out = {}
    for _, i, stop, j, end in difflib.SequenceMatcher(None, base, side, autojunk=False).get_opcodes():
        for offset, text in enumerate(side[j:end]):
            key = (i + offset, 0) if i + offset < stop else (stop, offset - (stop - i) + 1)
            out[key] = text
    return out


def differences(base, current, copy):
    left, right = aligned(base, current), aligned(base, copy)
    original = {(n, 0): text for n, text in enumerate(base)}
    keys = sorted(original.keys() | left.keys() | right.keys(), key=lambda p: (p[0], not p[1], p[1]))
    for key in keys:
        b, l, r = (side.get(key, "") for side in (original, left, right))
        if not (l or r):
            continue
        kind = "same" if l == r else "added" if not l else "removed" if not r else "changed"
        origin = "paper" if r == b else "copy" if l == b else "both"
        yield kind, origin, l, r


def link(url, label, *, context="", current=False):
    attrs = ' aria-current="page"' if current else ''
    if context:
        attrs += f' aria-label="{escape(label)} · {escape(context)}"'
    return f'<a href="{escape(url)}"{attrs}>{escape(label)}</a>'


def form(action, button, fields=""):
    return f'<form method="post">{fields}<button name="action" value="{action}">{button}</button></form>'


def integer(value):
    if not re.fullmatch("[1-9][0-9]{0,7}", value):
        raise pub.Refused(*pub.MISSING)
    return int(value)


class Page:
    def __init__(self, store, user, match, query):
        self.store, self.user = store, user
        self.lang, self.slug, manage, reader, self.handle, self.compare = match.groups()
        self.mode = manage or reader
        self.q = query
        self.root = f"/{self.lang}/papers/{self.slug}/"
        self.url = self.root + "copies/"
        self.sp = pub.space(store, self.slug)
        self.current = self.sp["released_version"]
        self.public = features.enabled(store.cfg, "public_copies")
        self.independent = features.enabled(store.cfg, "own_paper_from_this")
        self.moderator = self.sp["label"] in contributions.moderators(store, user)
        self.member = self.sp["label"] in dict(contributions.papers(store, user))
        self.own = self.mode in ("own", "paper")
        private_diff = (self.mode == "make" and self.compare and self.member
                        and features.enabled(store.cfg, "open_copies"))
        if ((self.own and not self.independent)
                or (self.mode != "own" and not self.public and not private_diff)
                or (self.mode == "look" and (not self.moderator or self.compare))):
            raise pub.Refused(*pub.MISSING)

    def t(self, en, fa=None):
        return fa if self.lang == "fa" and fa else en

    def byline(self, edition):
        return (self.t("Test account") + " · " if edition.get("test_account") else "") + escape(edition["pen"])

    def text(self, c, head):
        return pub.words(self.store, pub.read(c, head))

    def find_copy(self, handle, own=False):
        if self.public:
            row = next(pub.visible(self.store, self.sp, own, handle=handle), None)
            if row:
                return row[1]
        raise pub.Refused(*pub.MISSING)

    def compare_text(self, c, head, version):
        t = self.t
        selected = self.q.get("against", "current")
        view = self.q.get("view", "diff")
        if view == "pick" and self.public and self.lang == "en":
            return self.listing(pick=True)
        if view not in ("diff", "whole", "side"):
            raise pub.Refused(*pub.MISSING)
        peer = selected.startswith("copy-")
        if not peer and selected not in ("current", "base"):
            raise pub.Refused(*pub.MISSING)
        left_name, right_name = t("Original"), t("Copy")
        if peer:
            if self.lang != "en":
                raise pub.Refused(*pub.MISSING)
            c_other = self.find_copy(selected[5:])
            other = c_other["edition"]
            # Compare the two approved texts directly. They can have different bases.
            current = base = self.text(c_other, other["head"])
            left_name = self.byline(other)
            right_name = self.byline(c["edition"]) if self.handle else t("Your copy")
        else:
            base = pub.words(self.store, pub.source(self.sp, version))
            current = base if selected == "base" or self.current == version else pub.words(
                self.store, pub.source(self.sp, self.current))
        rows = list(differences(base, current, self.text(c, head)))
        counts = Counter(row[0] for row in rows)
        n, a, r = counts["changed"], counts["added"], counts["removed"]
        html = "<h2>" + t(f"{n} changed, {a} added, {r} removed · {len(current)} paragraphs in the original",
                          f"{n} تغییر، {a} افزوده، {r} حذف از {len(current)} بند متن اصلی") + "</h2>"
        if peer:
            html = ("<h2>" + t("From {left} to {right}").format(
                left=f"<bdi>{left_name}</bdi>", right=f"<bdi>{right_name}</bdi>") + "</h2><p>" +
                    t("{n} changed, {a} added, {r} removed").format(n=n, a=a, r=r) + "</p>")
        if version != self.current and not peer:
            gap = self.current - version
            html += '<p class="notice">' + t(
                f"The paper changed after the copy was made. {gap} versions behind.",
                f"پس از ساخت نسخه، مقاله تغییر کرده است. {gap} نگارش عقب‌تر است.") + "</p>"
        html += '<nav aria-label="' + t("Compare with") + '">' + link(f"?view={view}&against=current", t(f"Current version {self.current}", f"نگارش کنونی {self.current}"))
        html += link(f"?view={view}&against=base", t(f"Starting version {version}", f"نگارش آغازین {version}"))
        if self.public and self.lang == "en":
            html += link("?view=pick", t("Compare with another copy"))
        html += '</nav><nav aria-label="' + t("View") + '">' + "".join(
            link("?" + urlencode(dict(view=key, against=selected)), label, current=view == key) for key, label in [
            ("diff", t("Only what differs", "فقط تفاوت‌ها")), ("whole", t("Whole text", "همهٔ متن")),
            ("side", t("Side by side", "کنار هم"))]) + "</nav>"
        origins = {"paper": t("The paper changed", "مقاله تغییر کرد"), "copy": t("The copy changed", "نسخه تغییر کرد"),
                   "both": t("Both changed", "هر دو تغییر کردند")}
        if peer:
            origins = dict.fromkeys(origins, t("Different wording"))
        if view != "whole" and not n + a + r and self.lang == "en":
            html += "<p>" + t("The wording is the same.") + "</p>"
        for i, (kind, origin, left, right) in enumerate(rows, 1):
            if view != "whole" and kind == "same":
                continue
            label = origins[origin] if kind != "same" else t("Same wording", "متن یکسان")
            if peer and kind in ("added", "removed"):
                label = t("Added") if kind == "added" else t("Removed")
            html += f"<article><h2>{i} · {label}</h2>"
            if view == "side" and self.lang == "en":
                html += self.pair(left_name, right_name, left, right)
            elif view == "side":
                html += '<div class="pair">' + "".join(
                    f'<div><b>{title}</b><p dir="auto">{escape(value)}</p></div>'
                    for title, value in [(t("Original", "اصل"), left), (t("Copy", "نسخه"), right)]) + "</div>"
            else:
                diff = proposal_page.diff(left, right)
                if self.lang == "en":
                    for tag, word in (("del", t("Removed")), ("ins", t("Added"))):
                        diff = diff.replace(f"<{tag}>", f'<{tag}><span class="sr">{word} </span>')
                html += diff
            html += "</article>"
        return html

    def pair(self, left_name, right_name, left, right):
        return '<div class="pair">' + "".join(
            f'<div><bdi>{title}</bdi><p dir="auto">{escape(value) or self.t("No paragraph")}</p></div>'
            for title, value in [(left_name, left), (right_name, right)]) + "</div>"

    def family(self, rows, own):
        t = self.t
        versions = {}
        for c, _ in rows:
            versions.setdefault(c["edition"]["version"], []).append(c)
        root = link(self.root, t("Original paper")) + " · " + t("Version {n}").format(n=self.current)
        tree = '<details class="family" open><summary>' + t("Family tree") + '</summary>' + root + '<ul>'
        for version in sorted(versions, reverse=True):
            group = versions[version]
            tree += '<li>' + link(self.root + f"versions/#v{version}", t("From version {n}").format(n=version)) + '<ul>'
            for c in group[:5]:
                e = c["edition"]
                path = ("paper/" if own else "copy/") + e["handle"] + "/"
                tree += '<li>' + link(path, c["title"] if own else e["pen"]) + '</li>'
            if len(group) > 5:
                tree += '<li>' + link('#results', t("{n} more below").format(n=len(group) - 5)) + '</li>'
            tree += '</ul></li>'
        return tree + '</ul></details>'

    def summary(self):
        # Only the original reading page needs this small, uncached projection.
        count = sum(1 for _ in pub.visible(self.store, self.sp, False))
        papers, total = [], 0
        for _, c in pub.visible(self.store, self.sp, True):
            total += 1
            if len(papers) < 3:
                e = c["edition"]
                papers.append(dict(title=c["title"], by=e["pen"], handle=e["handle"], version=e["version"]))
        return dict(count=count, papers=papers, total=total)

    def public_change(self, c, threads):
        # A later admission at the same Git revision is still private.
        ticket = c["edition"].get("proposal")
        change = threads.get(ticket) if ticket else None
        if (change and change.get("kind") == "change" and change.get("number")
                and change.get("uid") == c["uid"] and change.get("head") == c["public_head"]
                and change.get("branch") == c["branch"] and features.enabled(self.store.cfg, "proposal_pages")
                and proposal_page.published(self.store, self.sp, change, threads)):
            return change

    def listing(self, pick=False):
        t = self.t
        tab = self.q.get("view", "recent")
        tabs = {"recent": t("Recently changed", "تغییرهای اخیر"), "open": t("With an open proposal", "با پیشنهاد باز")}
        if self.independent:
            tabs["papers"] = t("Papers based on this", "مقاله‌های بر پایهٔ این متن")
        if pick:
            tab = "pick"
            tabs = {"pick": t("Choose a copy")}
        query = self.q.get("q", "").strip() if self.lang == "en" else ""
        if len(query) > 80 or pub.INTERNAL.search(query) or re.search(r"[^\w .’'–-]", query):
            raise pub.Refused(*pub.MISSING)

        def address(view, page=1):
            params = dict(view=view, page=page)
            if query:
                params["q"] = query
            return "?" + urlencode(params)

        if tab not in tabs:
            raise pub.Refused(*pub.MISSING)
        own = tab == "papers"
        page = integer(self.q.get("page", "1"))
        threads = {} if pick or own else self.store.threads.load(self.sp["label"] + "/" + self.sp["doc"])
        rows = []
        for _, c in pub.visible(self.store, self.sp, own, query=query):
            if pick and self.mode == "copy" and self.handle == c["edition"]["handle"]:
                continue
            change = self.public_change(c, threads)
            state = change["status"] if change else None
            if tab != "open" or state == "open":
                rows.append((c, state))
        rows.sort(key=lambda pair: pair[0]["edition"].get("changed", pair[0]["edition"]["date"]), reverse=True)
        shown = rows[50*(page-1):50*page]
        html = "<h1>" + t("Copies", "نسخه‌ها") + "</h1><p>" + t(
            "These are separate, unreviewed texts. Only public copies appear here.",
            "این متن‌ها جدا و داوری‌نشده‌اند. فقط نسخه‌های عمومی اینجا می‌آیند.") + "</p>"
        if self.lang == "en":
            html = ("<h2>" + t("Choose a copy") + "</h2>" if pick else
                    "<h1>" + t("Copies of this paper") + "</h1><p>" +
                    t("Only public copies appear here. A copy has not been reviewed.") + "</p>")
        if not pick and self.member and not self.moderator:
            html += link("make/", t("Your copy", "نسخهٔ شما"))
            if self.independent:
                html += " · " + link("own/", t("Start a new paper from this", "مقالهٔ خودتان را از این آغاز کنید"))
        if not pick and self.moderator:
            html += " · " + link("look/", t("First looks", "نگاه نخست"))
        if not pick:
            html += '<nav aria-label="' + t("Filter copies") + '">' + "".join(
                link(address(k), v, current=k == tab) for k, v in tabs.items()) + "</nav>"
        if self.lang == "en":
            html += ('<form role="search" method="get"><label>' + (t("Find a pen name or paper title") if own else t("Find a pen name")) +
                     ' <input type="search" maxlength="80" name="q" value="' + escape(query) +
                     '"></label><button name="view" value="' + tab + '">' + t("Search") + '</button> ' + link("?view=" + tab, t("Clear")) + '</form>')
            if shown and not pick:
                html += self.family(shown, own)
            if not shown:
                html += '<p role="status">' + t("No public matches.") + '</p>'
        html += f'<p id="results" tabindex="-1">{len(rows)} · {tabs[tab]}</p>'
        labels = {"open": t("Open proposal", "پیشنهاد باز"), "decided": t("Decided", "تصمیم گرفته شد"),
                  "withdrawn": t("Withdrawn", "پس گرفته شد"), "returned": t("Returned", "بازگردانده شد")}
        compact = self.lang == "en" and not (pick or own)
        if compact:
            html += '<div class="copy-list">'
        for c, state in shown:
            e = c["edition"]
            url = ("paper/" if own else "copy/") + e["handle"] + "/"
            n, gap = e["count"], self.current - e["version"]
            context = e["pen"] if self.lang == "en" else ""
            html += '<article><h2 dir="auto">' + self.byline(e) + "</h2>"
            if pick:
                html += link("?against=copy-" + e["handle"] + "&view=side", t("Compare with {name}").format(name=e["pen"])) + "</article>"
                continue
            if own:
                html += escape(c["title"]) + " · " + escape(c["based"])
            elif self.lang == "en":
                status = labels.get(state, t("No proposal"))
                short = t("{n} ahead · {gap} behind").format(n=n, gap=gap)
                html += f'<small>{short} · {status}</small><span>'
                html += (t("Paragraphs ahead of the starting version · {n}").format(n=n) + " · " +
                         t("Versions behind the original · {n}").format(n=gap) + " · " + status)
            else:
                html += t(f"Differs in {n} paragraphs from its starting version · {gap} versions behind",
                          f"تفاوت در {n} بند با نگارش آغازین · {gap} نگارش عقب‌تر")
                html += " · " + labels.get(state, t("No proposal", "بدون پیشنهاد"))
            if self.lang == "en":
                if c.get("created"):
                    html += ' · ' + t("Started") + ' <time>' + escape(c["created"][:10]) + '</time>'
                html += ' · ' + t("Last change")
            html += f' · <time>{escape(e.get("changed", e["date"])[:10])}</time><br>'
            if compact:
                html += '</span>'
            html += link(url, t("Read", "خواندن"), context=context)
            if compact:
                html += '<span>'
            if self.lang == "en":
                html += " · " + link(url + "compare/?view=pick", t("Compare with another copy"), context=context)
            html += " · " + link(url + "compare/", t("Compare with the original", "مقایسه با متن اصلی"), context=context)
            if compact:
                html += '</span>'
            html += "</article>"
        if compact:
            html += '</div>'
        if page > 1:
            html += link(address(tab, page-1), t("Previous", "قبلی"))
        if len(rows) > page*50:
            html += link(address(tab, page+1), t("Next", "بعدی"))
        return html

    def credit(self, c):
        return ('<h1 dir="auto">' + escape(c["title"]) + '</h1><p dir="auto">' + escape(c["based"]) +
                " " + self.t("A separate paper. The original authors have not reviewed or approved it.",
                             "مقاله‌ای جداگانه است. نویسندگان اصلی آن را بررسی یا تأیید نکرده‌اند.") +
                " · " + escape(c["license"]) + "</p>")

    def reader(self, handler):
        t = self.t
        c = self.find_copy(self.handle, self.own)
        e = c["edition"]
        name = self.byline(e)
        html = self.credit(c) if self.own else '<h1 class="notice">' + t(
            f"A copy by {name}. Not the paper. Not reviewed.", f"نسخهٔ {name} است. مقالهٔ اصلی نیست. داوری نشده است.") + '</h1>'
        if self.own and self.lang == "en":
            html += "<p>" + t("By") + " <bdi>" + name + "</bdi></p>"
        if features.enabled(self.store.cfg, "moderation") and self.lang == "en":
            html += link(f"/account/report/?copy={self.slug}&type={self.mode}&handle={self.handle}",
                         t("Report this contribution")) + " · "
            html += link(f"/account/report/?handle={self.handle}", t("Report this account"))
        else:
            html += link(f"/account/report/?handle={self.handle}&lang={self.lang}", t(
                "Report a problem with this copy", "گزارش مشکل این نسخه"))
        if e.get("proposal") and features.enabled(self.store.cfg, "proposal_pages"):
            threads = self.store.threads.load(self.sp["label"] + "/" + self.sp["doc"])
            if change := self.public_change(c, threads):
                path = self.root + f'changes/{change["number"]}/'
                html += " · " + link(proposal_page.editor_url(handler, path), t("Proposal"))
        if self.compare:
            return html + self.compare_text(c, e["head"], e["version"])
        if self.lang == "en":
            html += " · " + link("compare/?view=pick", t("Compare with another copy"))
        html += " · " + link("compare/", t("Compare with the original", "مقایسه با متن اصلی"))
        return html + "".join('<p class="diff" dir="auto">' + escape(p) + "</p>" for p in self.text(c, e["head"]))

    def look(self, data, decide):
        t = self.t
        html = "<h1>" + t("Waiting for a first look", "در انتظار نگاه نخست") + "</h1>"
        for own in (False, True):
            for key, c in pub.visible(self.store, self.sp, own, "held"):
                e = c["edition"]
                if self.user["id"] == c["uid"]:
                    continue
                if data:
                    if data.get("stamp") != e["stamp"]:
                        continue
                    decide(self.store.scoped_user(auth.PersonSession(self.user), self.sp["label"]), self.sp["label"])
                    if data.get("action") == "pass":
                        pub.visibility(self.store, self.sp, key, c, "public", self.user)
                    elif data.get("action") == "decline":
                        pub.visibility(self.store, self.sp, key, c, "private", self.user, decline=True)
                    else:
                        raise pub.Refused(*pub.MISSING)
                    return
                html += "<article><h2>" + self.byline(e) + "</h2>"
                if e.get("proposal_title"):
                    html += "<p>" + escape(e["proposal_title"]) + "</p>"
                if own:
                    html += self.credit(c)
                html += "".join('<p dir="auto">' + escape(p) + "</p>" for p in self.text(c, e["head"]))
                html += form("pass", t("Pass for public reading", "اجازهٔ نمایش عمومی"),
                             f'<input type="hidden" name="stamp" value="{e["stamp"]}">'
                             '<button name="action" value="decline">' + t("Keep private", "خصوصی بماند") + "</button>") + "</article>"
        if data:
            raise pub.Refused(*pub.STALE)
        return html

    def copy_actions(self, c):
        base = f"/edit/?lang={self.lang}"
        links = link(base + f"&propose=1#fork={self.slug}", self.t("Propose these changes"))
        if c.get("base_version", self.current) < self.current:
            links += link(base + f"&update=1#fork={self.slug}", self.t("Update my copy"))
        return '<nav aria-label="' + self.t("Your copy") + '">' + links + '</nav>'

    def manage(self, data):
        t = self.t
        key, c = pub.mine(self.store, self.sp, self.user, self.own)
        if self.compare:
            if not c or data:
                raise pub.Refused(*pub.MISSING)
            if not self.own:
                self.store.flush(label=key)
            heading = self.credit(c) if self.own else "<h1>" + t("Your copy", "نسخهٔ شما") + "</h1>"
            if not self.own and self.lang == "en":
                heading += self.copy_actions(c)
            return heading + self.compare_text(c, pub.revision(c), c.get("base_version"))
        if data:
            action = data.get("action")
            if action == "create" and self.own and not c:
                pub.create_project(self.store, self.sp, self.user, integer(data.get("version", "")),
                                   data.get("title"), data.get("intent"))
                return
            if action == "save" and self.own and c:
                pub.save_body(c, self.user, data.get("body", ""), data.get("saved"))
                return
            if not self.public or action != "visibility" or data.get("audience") not in ("private", "held"):
                raise pub.Refused(*pub.MISSING)
            if not self.own and not c:
                self.store.copy_start(self.user, paper=self.slug)
                key, c = pub.mine(self.store, self.sp, self.user, False)
            if not c:
                raise pub.Refused(*pub.MISSING)
            pub.visibility(self.store, self.sp, key, c, data["audience"], self.user)
            return

        if not c and self.own:
            html = "<h1>" + t("Start a new paper from this", "مقالهٔ خودتان را از این آغاز کنید") + "</h1>"
            html += "<p><strong>" + t("You own the new paper and decide which changes to accept. This sends no changes to the original.") + "</strong></p>"
            try:
                based = pub.original_credit(self.store, self.sp, self.current)[0]
                pub.scan(self.store, based)
                credit = escape(based)
            except (pub.Refused, proposals.Refused, OSError):
                credit = t("Check the original authors and licence before starting.")
            html += '<p dir="auto">' + link(self.root + "versions/#v" + str(self.current),
                                            t("Original credit for the latest version")) + " · " + credit + "</p>"
            if self.public:
                html += link("../make/", t("To improve this paper, make a copy", "برای بهبود همین مقاله نسخه بسازید"))
            html += "<p>" + t(
                "A separate paper starts private. It keeps the text, figures, references, licence and permanent source credit. Authors, invitations, discussions, reviews, checks and private history stay behind.",
                "مقالهٔ جداگانه خصوصی آغاز می‌شود. متن، شکل‌ها، منابع، مجوز و ارجاع دائمی می‌ماند. نویسندگان، دعوت‌ها، گفت‌وگو، داوری، بررسی‌ها و تاریخچهٔ خصوصی منتقل نمی‌شوند.") + "</p>"
            return html + form("create", t("Start my paper", "آغاز مقاله"), (
                '<label>' + t("Released version", "نگارش منتشرشده") +
                f'<input required type="number" min="1" max="{self.current}" value="{self.current}" name="version"></label>'
                '<label>' + t("A different title", "عنوانی متفاوت") + '<input required name="title" maxlength="160"></label>'
                '<label>' + t("In one sentence, what will differ?", "در یک جمله چه چیزی تفاوت خواهد داشت؟") +
                '<input required name="intent" maxlength="350"></label>'))

        html = self.credit(c) if self.own else "<h1>" + t("Your copy", "نسخهٔ شما") + "</h1>"
        if c:
            if not self.own:
                if self.lang == "en":
                    html += self.copy_actions(c)
                html += link(f"/edit/#fork={self.slug}&lang={self.lang}", t("Edit your copy", "ویرایش نسخه")) + " · "
            html += link("compare/", t("Compare with the original", "مقایسه با متن اصلی"))
            if self.own:
                head = pub.revision(c)
                html += form("save", t("Save privately", "ذخیرهٔ خصوصی"),
                             f'<input type="hidden" name="saved" value="{escape(head)}">'
                             '<label>' + t("Manuscript", "متن مقاله") + '<textarea name="body" rows="18" required dir="auto">'
                             + escape(pub.read(c, head)) + "</textarea></label>")
        if self.public:
            state = (c or {}).get("visibility", "private")
            html += "<p><strong>" + {"private": t("Only you", "فقط شما"), "held": t("Waiting for a first look", "در انتظار نگاه نخست"),
                                      "public": t("Public save", "ذخیرهٔ عمومی")}[state] + "</strong></p>"
            if state == "public":
                html += link("../" + ("paper" if self.own else "copy") + "/" + c["edition"]["handle"] + "/",
                             t("Read the public save", "خواندن ذخیرهٔ عمومی"))
            html += form("visibility", t("Save choice", "ذخیرهٔ انتخاب") if c else t("Make your copy", "ساخت نسخه"),
                         '<fieldset><legend>' + t("Who can see it?", "چه کسی آن را می‌بیند؟") +
                         '</legend><label><input type="radio" name="audience" value="private" checked> ' +
                         t("Only you", "فقط شما") + '</label><label><input type="radio" name="audience" value="held"> ' +
                         t("Everyone after the paper’s author takes a first look. This save will be listed, readable and comparable, marked as separate. If an admitted proposal matches this save, readers can see its title, wording and status. Later edits stay private. A public save may already have been read.",
                           "همه پس از نگاه نخست نویسندهٔ مقاله. این ذخیره جداگانه فهرست می‌شود و قابل خواندن و مقایسه است. ویرایش‌های بعدی خصوصی می‌ماند. شاید ذخیرهٔ عمومی پیش‌تر خوانده شده باشد.") +
                         "</label></fieldset>")
        if not self.own and self.independent:
            html += link("../own/", t("Start a new paper from this", "مقالهٔ خودتان را از این آغاز کنید"))
        return html


def post_data(handler):
    headers = handler.headers
    if headers.get("Origin") != "https://" + headers.get("Host", ""):
        raise pub.Refused(*pub.MISSING)
    if (headers.get_content_type() != "application/x-www-form-urlencoded" or headers.get("Transfer-Encoding")
            or len(headers.get_all("Content-Length", [])) != 1):
        raise pub.Refused(*pub.MISSING)
    try:
        n = int(headers["Content-Length"])
        if 0 < n <= 2000000:
            raw = handler.rfile.read(n)
            if len(raw) != n:
                raise ValueError
            data = parse_qs(raw.decode(), max_num_fields=6, keep_blank_values=True,
                            strict_parsing=True, errors="strict")
            if data and all(len(v) == 1 for v in data.values()):
                return {k: v[0] for k, v in data.items()}
    except ValueError:
        pass
    raise pub.Refused(*pub.MISSING)


def handle(handler, store, match, user, error, decide):
    post = handler.command == "POST"
    lang = match[1]
    try:
        data = post_data(handler) if post else None
        query = {k: v[0] for k, v in parse_qs(handler.path.partition("?")[2]).items()}
        with store.lock:
            page = Page(store, user, match, query)
            if page.mode == "look":
                body = page.look(data, decide)
            elif page.mode in ("make", "own"):
                body = page.manage(data)
            elif post:
                raise pub.Refused(*pub.MISSING)
            elif not page.mode and lang == "en" and query.get("view") == "family":
                return handler.send(200, page.summary())
            else:
                body = page.reader(handler) if page.mode else page.listing()
    except pub.Refused as exc:
        raise error(exc.status, exc.fa if lang == "fa" else exc.en)
    except proposals.Refused as exc:
        if exc.code in (413, 429, 503):
            raise error(exc.code, exc.msg) from None
        raise error(409, "Check the released version and try again.") from None
    except (marks.Conflict, OSError):
        raise error(409, "Check the released version and try again." if lang == "en" else "نگارش منتشرشده را بررسی کنید.")
    if post:
        return handler.send(303, b"", "text/plain", [("Location", proposal_page.editor_url(handler, match[0]))])
    t = page.t
    nav = link(page.root, t("Original paper", "مقالهٔ اصلی"))
    if page.public:
        nav += link(proposal_page.editor_url(handler, page.url), t("Copies", "نسخه‌ها"))
    direction = "rtl" if lang == "fa" else "ltr"
    html = (f'<!doctype html><html lang="{lang}" dir="{direction}"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow">'
            '<title>' + t("Copies", "نسخه‌ها") + '</title><style>' + proposal_page.STYLE +
            'label{display:block;padding:.6em}input{font:inherit;max-width:100%}.notice{border-inline-start:.35em solid #995116;'
            'padding:1em;background:#fff2d6}.pair{display:grid;grid-template-columns:1fr 1fr;gap:1em}'
            '.sr{position:absolute;width:1px;height:1px;overflow:clip;clip-path:inset(50%)}'
            'main{max-width:52rem;margin:auto}fieldset{min-width:0}form[role=search] label{display:inline-block;max-width:100%}'
            'input[type=search]{min-height:44px;padding:.4em}.family{margin-block:1em}.family ul{list-style:none;'
            'padding-inline-start:1em;border-inline-start:2px solid currentColor;margin-block:0}.family li{margin:0}'
            '.family ul ul{display:flex;flex-wrap:wrap;gap:0 1em}.family a{overflow-wrap:anywhere}'
            '.copy-list small{display:none}'
            '@media(max-width:38rem){.copy-list article>span{display:none}.copy-list small{display:block;grid-column:1/-1}'
            '.copy-list article{display:grid;grid-template-columns:1fr auto;align-items:center;'
            'column-gap:.6em;padding:.6em 1em}.copy-list article>a{grid-area:1/2;font-weight:600}}'
            '@media(max-width:38rem){.pair{display:block}.pair>div+div{border-block-start:1px solid}}'
            '@media(prefers-color-scheme:dark){.notice{background:#392e1b;border-color:#ffc575}}'
            '</style><main><nav aria-label="' + t("Paper") + '">' + nav + '</nav>' + body + '</main></html>')
    return handler.send(200, html.encode(), "text/html; charset=utf-8", [
        ("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'; form-action 'self'; base-uri 'none'")])
