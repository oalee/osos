"""Small server-rendered account pages. No third-party assets, storage or scripts."""
from editor_brand import brand
import mcp_agent
import hmac
import proposal_page
import copy_publication
import json
from html import escape as esc
import os
import sqlite3
import time
import secrets
import re
from urllib.parse import parse_qs, quote, urlencode, urlparse

import decision as decisions_ui
import accounts
import account_queue
import notify
import auth
import contributions
import discuss
import features
import following
import for_you
import record_watch
import proposal_checks
import proposals
import wlf
import plain_texts
import identity as ids
import owner_invites
import reviewers
import writing

SESSION = "__Host-osos_session"
CSRF = "__Host-osos_form"
SETUP = "__Host-osos_setup"
ACTIONS = {"dead-ends", "code-task", "links", "discuss", "record-merge", "records", "project-join", "maintain", "reviewers", "notifications", "latex", "projects", "errors", "for-you", "data", "confirm", "login", "signup", "recover", "profile", "password", "delete", "logout", "everywhere",
           "report", "safety", "moderation", "inbox", "copy", "patch-code", "invitations", "contributions", "reports", "assistant", "agents", "following"}
COPY = re.compile(r"/edit/\?do=copy&paper=([a-z0-9-]+)&lang=(en|fa)(?:#(p-[a-z0-9-]+-[1-9][0-9]*))?")


def cookie(request, key):
    # Do not silently choose one of two session values (including separate
    # Cookie fields). Other applications on the site use unrelated cookies.
    values = [value for line in request.headers.get_all("Cookie", [])
              for part in line.split(";")
              for name, _, value in [part.strip().partition("=")] if name.strip() == key]
    if len(values) != 1 or not re.fullmatch(r"[a-zA-Z0-9_-]{1,128}", values[0]):
        return ""
    return values[0]


def set_cookie(key, value, ttl):
    age = "" if ttl is None else f"; Max-Age={ttl}"
    return "Set-Cookie", f"{key}={value}; Path=/{age}; Secure; HttpOnly; SameSite=Lax"


def redirect(request, url, headers=()):
    return request.send(303, b"", "text/plain", [("Location", url), *headers])


def begin(request, code):
    """Keep setup codes out of form HTML, subsequent URLs and referrers."""
    return redirect(request, "/account/signup/", [set_cookie(SETUP, code, 900)])


def csrf(key, session, action):
    return hmac.digest(key.encode(), (action + "|" + session).encode(), "sha256").hex()


def marked(name, test, ai, t):
    kind = t("AI agent") if ai else t("Test account") if test else ""
    return "<bdi>" + esc(name) + "</bdi>" + (" · " + kind if kind else "")


def translator(fa):
    def t(en, persian=None):
        return persian if fa and persian is not None else en
    return t


def problem(request, status, message, headers, *, retry=None):
    route = urlparse(request.path)
    fa = route.path.startswith("/fa/") or parse_qs(route.query).get("lang") == ["fa"]
    lang, direction = ("fa", "rtl") if fa else ("en", "ltr")
    t = translator(fa)
    path = retry or (route.path if route.path.startswith("/account/") else proposal_page.editor_url(request, route.path))
    title = esc(t(message or "This page is unavailable."))
    html = (f'<!doctype html><html lang="{lang}" dir="{direction}"><meta charset="utf-8"><meta name="color-scheme" content="light dark">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{title}</title><link rel="stylesheet" href="/account/style.css">'
            f'<main><h1>{title}</h1><a href="{esc(path)}">{t("Try again")}</a> · '
            f'<a href="/account/">{t("Your account")}</a></main></html>')
    return request.send(status, html.encode(), "text/html; charset=utf-8", headers)


def me(request, store):
    import features
    if "Authorization" in request.headers:
        return request.send(403, {})
    session = cookie(request, SESSION)
    user = auth.user_for_cookie(session)
    paper = parse_qs(urlparse(request.path).query).get("paper")
    flags = {"open_copies": features.enabled(store.cfg, "open_copies")} if paper else {}
    if paper and getattr(store, "reports", None) is not None:
        from say.reader_reports import PAPER
        if paper == [PAPER]:
            flags["reader_reports"] = True
    if (paper and any(features.enabled(store.cfg, key) for key in ("public_copies", "own_paper_from_this"))
            and any(paper == [sp["slug"]] for _, sp in contributions.spaces(store))):
        flags.update({key: features.enabled(store.cfg, key) for key in ("public_copies", "own_paper_from_this")})
    if features.enabled(store.cfg, "record_proposals"):
        flags["record_proposals"] = True
    if features.enabled(store.cfg, "record_links"):
        flags["record_links"] = True
    if features.enabled(store.cfg, "record_merge"):
        flags["record_merge"] = True
    if features.enabled(store.cfg, "record_adopt"):
        flags["record_adopt"] = True
    if features.enabled(store.cfg, "project_join"):
        flags["project_join"] = True
    if features.credits(store.cfg):
        flags["profile_credits"] = True
    if discuss.enabled(store) and store.cfg.get("follow_release_api"):
        flags["discuss"] = [f'/en/papers/{sp["slug"]}/' for _, sp in contributions.spaces(store)]
    switches = {"features": flags} if flags else {}
    if not user or not user.get("account"):
        info = dict(signed_in=False, **switches)
        if ids.signup_mode(store.cfg) == "open":
            info["signup"] = "open"
            if (features.enabled(store.cfg, "open_copies") and paper
                    and any(paper == [sp["slug"]] for _, sp in contributions.spaces(store))):
                info["may_copy"] = True
        return request.send(200, info)
    summary = account_queue.summary(store, user)
    waiting = summary.get("waiting")
    available = [label for label in store.roots if store.can_open(user, label)]
    can_decide = (isinstance(user, auth.PersonSession) and contributions.member(user)
                  and os.environ.get("OSOS_MADE_BY", "person") == "person" and any(
        store.scoped_user(user.copy(), label)["role"] == "author" for label in available))
    nonce = cookie(request, CSRF)
    if not re.fullmatch(r"[a-zA-Z0-9_-]{43}", nonce):
        nonce = ids.secret()
    headers = [set_cookie(CSRF, nonce, 3600)]
    with accounts.connect() as db:
        ready = not db.execute("SELECT dirty FROM accounts WHERE id=?", (user["id"],)).fetchone()[0]
        scopes = contributions.moderators(store, user)
        extra = {"moderation": contributions.waiting(db, scopes, count=True)} if scopes else {}
    if notify.enabled(store, user):
        try:
            extra["unread"] = notify.unread(notify.events(store, user))
        except (OSError, sqlite3.Error, KeyError, ValueError, proposals.Refused):
            extra["unread"] = None
    if for_you.enabled(store, user):
        extra["following"] = True
        if record_watch.enabled(store):
            extra["record_watch"] = True
    if summary:
        extra["for_you"] = True
        if summary["dashboard"]:
            extra["dashboard"] = True
    if any(owner_invites.papers(store, user)):
        extra["invitations"] = True
    if scopes:
        extra["moderation"] += sum(n for _, n in copy_publication.first_looks(store, user, scopes))
    if following.enabled(store, user):
        extra["follow_inbox"] = True
    return request.send(200, dict(signed_in=True, handle=user["account"], display_name=user["name"],
                                  platform_proposals=features.enabled(store.cfg, "platform_proposals"),
                                  test_account=user["test"], waiting=waiting, can_decide=can_decide, can_edit=bool(available),
                                  profile_ready=ready, logout_csrf=csrf(nonce, session, "logout"), **switches, **extra), headers=headers)


def invitation_info(setup, t):
    """Use only allow-listed public titles. Legacy links carry no verified issuer."""
    with accounts.connect() as db:
        rows = db.execute("""SELECT project,role FROM invites JOIN roles USING(uid)
                           WHERE digest=?""", (ids.digest(setup),)).fetchall()
        invitation = db.execute("""SELECT issuer.display_name,issuer.test,issuer.ai,i.expires
                      FROM invites i LEFT JOIN paper_invitations p ON p.uid=i.uid
                      LEFT JOIN accounts issuer ON issuer.id=p.issuer WHERE i.digest=?""",
                      (ids.digest(setup),)).fetchone()
    roles = {"author": t("Owner", "مسئول متن"), "maintainer": t("Maintainer", "نگه‌دارنده"),
             "co_writer": t("Co-writer", "هم‌نویس"), "reviewer": t("Reviewer", "بازبین"), "reader": t("Reader", "خواننده")}
    titles = {"open-science-civic-tech": t("Open science and civic technology", "علم باز و فناوری مدنی"),
              "osos": t(brand.EN, brand.FA)}
    lines = [roles[role] + " · " + titles.get(ids.PUBLIC_PROJECTS.get(label), titles["osos"]) for label, role in rows]
    detail = ""
    if invitation:
        if invitation[0]:
            detail += '<p>' + t("Invited by") + " · " + marked(*invitation[:3], t) + '</p>'
        if invitation[3]:
            detail += '<p>' + t("Expires") + " · " + time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(invitation[3])) + '</p>'
    return detail + "<p>" + t("Single-use invitation", "دعوت یک‌بارمصرف") + "</p>" + "".join(
        "<p>" + esc(line) + "</p>" for line in lines)


def destination(value, fallback, store=None):
    import error_pilot
    if store and value.startswith("/account/dead-ends/?"):
        import dead_end_proposals
        if dead_end_proposals.destination(store, value):
            return value
    if store and value.startswith("/account/code-task/?"):
        import code_tasks
        if code_tasks.destination(store, value):
            return value
    if store and features.enabled(store.cfg, "record_links") and value.startswith("/account/links/?"):
        import record_links
        match = re.fullmatch(r"/account/links/\?record=([a-z][a-z0-9-]{0,79})&new", value)
        if match and record_links.Catalogue(store).get(match[1]):
            return value
    if store and discuss.enabled(store) and value.startswith(discuss.ROUTE + "?"):
        query = parse_qs(urlparse(value).query)
        url, at = query.get("on", []), query.get("at", [])
        if len(url) == 1 and for_you.ROUTE.fullmatch(url[0]):
            if value == discuss.address(url[0]):
                return value
            if (len(at) == 1 and re.fullmatch(r"/en/papers/[a-z0-9-]+/", url[0])
                    and re.fullmatch(r"p-[a-z0-9-]+-[1-9][0-9]*", at[0])
                    and value == discuss.address(url[0], at=at[0])):
                return value
    if store and value.startswith("/account/record-merge/?"):
        import record_merge_ui
        if record_merge_ui.destination(store, value):
            return value
    from say import record_maintenance
    prefix = record_maintenance.ROUTE + "?record="
    if store and value.startswith(prefix) and record_maintenance.source(store.cfg, value[len(prefix):]):
        return value
    if store and features.enabled(store.cfg, "project_join"):
        import project_join
        if project_join.destination(store, value):
            return value
    if store and features.enabled(store.cfg, "project_start") and value == "/account/projects/":
        return value
    if store and features.enabled(store.cfg, "record_proposals"):
        import record_edit, record_intake
        if record_edit.destination(store, value) or (
                value.startswith("/account/records/?raise=") and record_intake.destination(store, value)):
            return value
    if store and features.enabled(store.cfg, "project_start"):
        from say.project_lineage import KEY
        if value == "/account/projects/" or (value.startswith("/account/projects/?from=")
                                             and KEY.fullmatch(value.partition("=")[2])):
            return value
    if (value == "/edit/?lang=fa&paper=farsi-texts" and store
            and plain_texts.LABEL in getattr(store, "review_papers", {})):
        return value
    if store and features.enabled(store.cfg, "error_pilot") and error_pilot.DESTINATION.fullmatch(value):
        return value
    if value in ("/account/report/", "/account/report/?lang=fa"):
        return value
    match = COPY.fullmatch(value) or re.fullmatch(r"/edit/#fork=([a-z0-9-]+)&lang=(en|fa)", value)
    if (store and match and features.enabled(store.cfg, "open_copies")
            and any(sp["slug"] == match[1] for _, sp in contributions.spaces(store))):
        return value
    if re.fullmatch(r"/(?:en|fa|edit)/(?:[a-zA-Z0-9._-]+/)*", value) and ".." not in value:
        return value
    return fallback


def submission_panel(store, user, lang, t, api_error):
    """Moderated copies have a private ticket even without a numbered page."""
    if not contributions.member(user):
        return ""
    with accounts.connect() as db:
        rows = db.execute("""SELECT ticket,project FROM intake
            WHERE uid=? AND kind='proposal' AND state!='removed' AND parent IS NULL
            ORDER BY created DESC,rowid DESC LIMIT 20""", (user["id"],)).fetchall()
    if not rows:
        return ""
    spaces = dict(contributions.copy_spaces(store, user))
    items = []
    labels = decisions_ui.statuses(t)
    for ticket, project in rows:
        if project not in spaces:
            continue
        try:
            result = store.proposal_status(user, ticket, lang, include_checks=False)
        except api_error as error:
            if error.code == 404:
                continue
            raise
        parts = result["paragraphs"]
        if result.get("status") == "withdrawn":
            continue
        if result.get("held"):
            state = labels["held"]
        elif result.get("status") == "returned":
            state = labels["returned"] + ' · <bdi>' + esc(result["return_reason"]) + '</bdi>'
        elif result.get("outcome") == "partial":
            state = labels["partial"]
        elif any(p["state"] == "open" for p in parts):
            state = labels["open"]
        else:
            state = ' · '.join(labels[key] for key in labels if any(p["state"] == key for p in parts))
        reasons = dict.fromkeys(p["reason"] for p in parts
                                if p["state"] in ("accepted", "partial", "declined") and p.get("reason"))
        if lang == "en" and reasons:
            state += ' · ' + ' · '.join('<bdi>' + esc(reason) + '</bdi>' for reason in reasons)
        slug = spaces[project]["slug"]
        if result.get("number"):
            href = f'/edit/{lang}/papers/{slug}/changes/{result["number"]}/'
        else:
            href = "/edit/?" + urlencode(dict(proposal=ticket, lang=lang, paper=slug))
        credit = f'<p dir="auto">{esc(result["credit"])}</p>' if result.get("credit") else ""
        items.append(f'<li><a href="{esc(href)}"><bdi>{esc(result["summary"])}</bdi></a>'
                     f'<p>{state}</p>{credit}</li>')
    if not items:
        return ""
    return '<section id="submissions"><h2>' + t("Recent private proposals") + '</h2><ul>' + ''.join(items) + '</ul></section>'


def profile_address(name):
    key = ids.account_names.login_key(name)
    address = re.sub("[^a-z0-9]+", "-", key)[:32].strip("-")
    return address if ids.valid_handle(address) else "reader-x" + secrets.token_hex(4)


def copy_reader(shell, rows, fa, info):
    """The fragment scrolls to the actual private copy even without the editor JS."""
    title = "نسخهٔ خصوصی شما" if fa else "Your private copy"
    hint = "برای ویرایش، جاوااسکریپت را روشن کنید." if fa else "Turn on JavaScript to edit."
    lang = "fa" if fa else "en"
    t = translator(fa)
    if not fa:
        title = t("Your copy of %s") % esc(info["of"])
    route = wlf.reader(info["slug"]).replace("/en/", f"/{lang}/")
    back = f'<a href="{esc(route)}">{t("Back to the paper")}</a>'
    text = "".join(f'<p id="{esc(row["anchor"])}">{esc(row["text"])}</p>' for row in rows)
    reader = ('<noscript><style>body > :not(noscript){display:none!important}'
              'main{max-width:42rem;margin:auto;padding:1rem;overflow-wrap:anywhere}'
              'p:target{background:var(--warn-bg);outline:2px solid var(--accent)}</style>'
              f'<main lang="{lang}" dir="{t("ltr","rtl")}"><header><h1>{title}</h1>{back} · {hint}</header>'
              f'{text}</main></noscript>')
    return shell.replace(b"<body>", b"<body>" + reader.encode(), 1)


def page(request, route, store, api_error):
    import account_data, assistant_drafts, journey_account, report_panel, error_pilot
    if not accounts.enabled() or "Authorization" in request.headers:
        return request.send(404, {})
    if route.path == notify.STOP:
        request.member_budget("unsubscribe", None)
        t = translator(False)
        if request.command == "GET":
            # Mail previews must be safe. Submit back to this capability URL.
            title = esc(t("Stop email digests"))
            body = ('<!doctype html><html lang="en" dir="ltr"><meta charset="utf-8">'
                    '<meta name="viewport" content="width=device-width, initial-scale=1">'
                    f'<title>{title}</title><main><h1>{title}</h1><form method="post">'
                    '<input type="hidden" name="List-Unsubscribe" value="One-Click">'
                    f'<button type="submit">{title}</button></form></main></html>')
            return request.send(200, body.encode(), "text/html; charset=utf-8")
        if (request.command != "POST" or request.headers.get("Content-Length") != "26"
                or request.headers.get_content_type() != "application/x-www-form-urlencoded"
                or request.rfile.read(26) != b"List-Unsubscribe=One-Click"):
            return request.send(400, {})
        keys = parse_qs(route.query, keep_blank_values=True).get("key", [])
        notify.unsubscribe(keys[0] if len(keys) == 1 else "")
        return request.send(200, t("Unsubscribe request processed.").encode(),
                            "text/plain; charset=utf-8", [("Referrer-Policy", "no-referrer")])
    action = route.path.removeprefix("/account/").rstrip("/")
    safety_page = (action in ("report", "safety", "moderation") and features.enabled(store.cfg, "moderation")
                   and not (action == "report" and parse_qs(route.query).get("lang") == ["fa"]))
    if action in ("safety", "moderation") and not safety_page:
        return request.send(404, {})
    if safety_page and action == "moderation" and request.command != "GET":
        return request.send(405, {})
    if action == "dead-ends":
        import dead_end_proposals
        if route.path != dead_end_proposals.ROUTE:
            return request.send(404, {})
        if request.command == "GET" and route.query in ("public=en", "public=fa"):
            request.member_budget(action, None)
            return request.send(200, {"records": proposal_page.public_declines(store, route.query[-2:], api_error)})
        if not features.enabled(store.cfg, "dead_end_proposals"):
            return request.send(404, {})
    if action == "code-task":
        import code_tasks
        if (route.path != code_tasks.ROUTE or not code_tasks.enabled(store.cfg)
                or request.command == "POST" and route.query):
            return request.send(404, {})
    if action == "record-merge":
        import record_merge_ui
        if not record_merge_ui.enabled(store.cfg) or route.path != record_merge_ui.ROUTE:
            return request.send(404, {})
    if action == "records":
        import record_edit
        if route.query.startswith("tidy") and request.command != "GET":
            return request.send(404, {})
        if not record_edit.enabled(store) or route.path != record_edit.pages.ROUTE:
            return request.send(404, {})
    if action == "maintain":
        import record_maintain_ui
        if not features.enabled(store.cfg, "record_adopt") or route.path != record_maintain_ui.pages.ROUTE:
            return request.send(404, {})
    if action == "latex":
        import latex_papers
        if not features.enabled(store.cfg, "latex_import") or route.path != latex_papers.ROUTE:
            return request.send(404, {})
    if action == "project-join":
        import project_join
        if not features.enabled(store.cfg, "project_join") or route.path != project_join.ROUTE:
            return request.send(404, {})
        if request.command == "GET" and not project_join.destination(store, request.path):
            return request.send(404, {})
    if action == "projects":
        import project_start
        if not features.enabled(store.cfg, "project_start") or route.path != project_start.ROUTE:
            return request.send(404, {})
    if action == "errors":
        if not any(sp["slug"] in (error_pilot.SLUG, wlf.SLUG)
                   for _, sp in contributions.spaces(store)) or not features.enabled(store.cfg, "error_pilot"):
            return request.send(404, {})
        if route.path != error_pilot.ROUTE:
            return request.send(404, {})
    if action == "links":
        import record_links
        if (route.path != record_links.ROUTE or not features.enabled(store.cfg, "record_links")
                or request.command == "POST" and route.query):
            return request.send(404, {})
    if action == "discuss" and (route.path != discuss.ROUTE or not discuss.enabled(store)):
        return request.send(404, {})
    if action == "notifications" and (route.path != notify.ROUTE or not features.enabled(store.cfg, "notifications")):
        return request.send(404, {})
    if action == "following" and not features.enabled(store.cfg, "following"):
        return request.send(404, {})
    if action in ("data", "for-you") and request.command != "GET":
        return request.send(405, {})
    if action == "reviewers" and (route.path != reviewers.ROUTE or not features.enabled(store.cfg, "reviewers")):
        return request.send(404, {})
    if action == "invitations" and not features.enabled(store.cfg, "owner_invites"):
        return request.send(404, {})
    mode = ids.signup_mode(store.cfg)
    if action == "join" and mode == "open":
        action = "signup"
    if action == "agents" and (request.command != "POST" or not mcp_agent.enabled(store)):
        return request.send(404, {})
    if action == "assistant" and (request.command != "POST" or not assistant_drafts.enabled(store)):
        return request.send(404, {})
    if action == "reports" and (request.command != "POST" or not report_panel.enabled(store)):
        return request.send(404, {})
    if action == "contributions" and (request.command != "POST" or not journey_account.stewards.active(store)):
        return request.send(404, {})
    if action and action not in ACTIONS:
        return request.send(404, {})
    fa = parse_qs(route.query).get("lang") == ["fa"]
    if safety_page or action in ("code-task", "links", "record-merge", "records", "project-join", "maintain", "latex", "reviewers", "notifications", "discuss"):
        fa = False
    lang = "fa" if fa else "en"
    suffix = "?lang=fa" if fa else ""
    targets = parse_qs(route.query).get("next", [])
    target = destination(targets[0], "", store) if len(targets) == 1 else ""
    if not action and not target and len(targets) == 1 and COPY.fullmatch(targets[0]):
        return request.send(404, {})
    t = translator(fa)

    session = cookie(request, SESSION)
    if request.command == "GET" and not action and COPY.fullmatch(target):
        actor = auth.user_for_cookie(session)
        if actor:
            info = store.copy_info(actor, COPY.fullmatch(target)[1]) if contributions.member(actor) else None
            if not info:
                return request.send(404, {})
            if info["copy"]:
                return redirect(request, target)
            action = "copy"
        else:
            action = "signup" if mode == "open" else "login"
    if action == "copy" and not features.enabled(store.cfg, "open_copies"):
        return request.send(404, {})

    theme = ""
    if not fa and action in ("login", "signup", "recover"):
        preference = parse_qs(route.query).get("theme")
        if preference in (["dark"], ["light"]):
            suffix = "?theme=" + preference[0]
            theme = f' data-theme="{preference[0]}"'

    def open_copy(session, headers):
        # Only a CSRF-checked POST can create a copy. GET and refresh are read-only.
        intent = COPY.fullmatch(target)
        actor = auth.user_for_cookie(session)
        if not intent or not contributions.member(actor):
            return request.send(404, {}, headers=headers)
        try:
            store.copy_start(actor, paper=intent[1], resume=True)
        except api_error as exc:
            if exc.msg == proposals.MISSING_RELEASE:
                retry = "/account/?" + urlencode(dict(lang=lang, next=target))
                return problem(request, exc.code, exc.msg, headers, retry=retry)
            return request.send(exc.code, {"error": t("Copy unavailable", "نسخه در دسترس نیست")}, headers=headers)
        return redirect(request, target, headers)

    nonce = cookie(request, CSRF)
    setup = cookie(request, SETUP)
    headers = [("Content-Security-Policy", "default-src 'none'; style-src 'self'; form-action 'self'; "
                "base-uri 'none'; frame-ancestors 'none'")]
    error = ""
    codes = []
    suggested_name = suggested_handle = ""
    record_preview = None
    issued_link = None
    if request.command == "POST":
        size = request.headers.get("Content-Length", "")
        multipart = action == "latex" and request.headers.get_content_type() == "multipart/form-data"
        limit = (8 << 20) + 4096 if multipart else 1600000 if action == "latex" else (
            98304 if action in ("dead-ends", "records", "record-merge") else 49152 if action in ("assistant", "projects", "reviewers") else 16384)
        if action == "latex":
            actor = auth.user_for_cookie(session)
            request.member_budget(action, actor)
            if not contributions.member(actor):
                return request.send(404, {})
        if (request.headers.get("Transfer-Encoding") or len(request.headers.get_all("Content-Length", [])) != 1
                or len(request.headers.get_all("Origin", [])) != 1
                or not action or not size.isdecimal() or len(size) > len(str(limit)) or not 0 < int(size) <= limit
                or (not multipart and request.headers.get_content_type() != "application/x-www-form-urlencoded")
                or request.headers.get("Origin") != "https://" + request.headers["Host"]
                or not re.fullmatch(r"[a-zA-Z0-9_-]{43}", nonce)):
            return request.send(403, {})
        try:
            raw = request.rfile.read(int(size))
            if len(raw) != int(size):
                raise ValueError
            values = latex_papers.upload(request.headers, raw) if multipart else parse_qs(raw.decode(), keep_blank_values=True,
                              strict_parsing=True, errors="strict", max_num_fields=512 if action == "record-merge" else 60 if action == "reports" else 24 if action in ("profile", "projects", "records") else 12)
        except ValueError:
            return request.send(400, {})
        form = {k: v[0] for k, v in values.items() if len(v) == 1}
        if len(values) != len(form) or not hmac.compare_digest(
                form.pop("csrf", "").encode(), csrf(nonce, session, action).encode()):
            return request.send(403, {})
        if action == "reviewers":
            request.member_budget(action, auth.user_for_cookie(session))
            try:
                with accounts.connect(write=True) as db:
                    reviewers.change(db, store, session, form)
            except PermissionError:
                return problem(request, 403, t("You cannot take this action."), headers)
            except LookupError:
                return problem(request, 409, t("This application has changed. Open it again."), headers)
            except ValueError:
                return problem(request, 400, t("Complete each required answer in 800 characters or fewer."), headers)
            except OverflowError:
                return problem(request, 429, t("Applications are full. Try again later."), headers)
            except sqlite3.Error:
                return problem(request, 503, t("Applications are temporarily unavailable."), headers)
            return redirect(request, reviewers.ROUTE, headers)
        if action == "discuss":
            actor = auth.user_for_cookie(session)
            request.member_budget(action, actor)
            try:
                url = discuss.write(store, actor, session, form, api_error)
            except api_error as exc:
                return problem(request, exc.code, exc.msg, headers, retry=discuss.address(form.get("on", "")))
            return redirect(request, url, headers)
        if action == "notifications":
            actor = auth.user_for_cookie(session)
            request.member_budget(action, actor)
            if not notify.enabled(store, actor):
                return request.send(403, {})
            try:
                result = notify.update(store, actor, form)
            except ValueError:
                return problem(request, 400, t("Refresh your notifications and try again."), headers)
            return redirect(request, notify.ROUTE + "?result=" + result, headers)
        if action in ("code-task", "links", "record-merge", "records", "project-join", "projects", "following", "assistant", "agents", "safety", "report", "inbox", "reports", "contributions"):
            actor = auth.user_for_cookie(session)
            request.member_budget(action, actor)
        if action == "dead-ends":
            actor = auth.user_for_cookie(session)
            request.member_budget(action, actor)
            try:
                result = dead_end_proposals.screen(store, actor, session, route.query, form, t, None, api_error)
            except api_error as exc:
                retry = destination("/account/dead-ends/?project=" + form.get("project", ""), "/en/dead-ends/", store)
                return problem(request, exc.code, exc.msg, headers, retry=retry)
            if isinstance(result, bytes):
                return request.send(200, result, "application/octet-stream",
                                    headers + [("Content-Disposition", 'attachment; filename="dead-ends.patch"')])
            return redirect(request, result, headers)
        if action == "links":
            try:
                url = record_links.write(store, actor, session, form, api_error)
            except api_error as exc:
                retry = "/account/"
                if form.get("op") == "send":
                    retry = destination(record_links.pages.address(form.get("source", "")) + "&new", retry, store)
                elif re.fullmatch("[1-9][0-9]{0,14}", form.get("number", "")):
                    retry = record_links.proposal(form["number"])
                return problem(request, exc.code, t(exc.msg), headers, retry=retry)
            return redirect(request, url, headers)
        if action == "maintain":
            actor = auth.user_for_cookie(session)
            request.member_budget(action, actor)
            try:
                url = record_maintain_ui.screen(store, actor, session, route.query, form, t, None, api_error)
            except api_error as exc:
                retry = destination(record_maintain_ui.pages.address(form.get("record", "")), "/account/", store)
                return problem(request, exc.code, t(exc.msg), headers, retry=retry)
            return redirect(request, url, headers)
        if action == "latex":
            url = latex_papers.screen(store, auth.user_for_cookie(session), route.query, form, t, None, api_error)
            return redirect(request, url, headers)
        target = destination(form.get("next", ""), "", store)
        if action == "record-merge":
            url = record_merge_ui.screen(store, actor, session, route.query, form, t, None, api_error)
            return redirect(request, url, headers)
        if action == "records":
            import record_intake
            if form.get("op") == "place":
                # Render the next form with the normal account wrapper. Keep drafts out of URLs.
                record_preview = form
            elif "submission" in form or form.get("op") == "submit-item":
                url = record_intake.screen(store, actor, session, route.query, form, None, api_error)
                return redirect(request, url, headers)
            else:
                url = record_edit.screen(store, actor, session, route.query, form, t, None, api_error)
                return redirect(request, url, headers)
        if action == "code-task":
            try:
                url = code_tasks.screen(actor, session, form.get("task", ""), form, None, api_error)
            except api_error as exc:
                return problem(request, exc.code, exc.msg, headers, retry="/en/contribute/tasks/")
            return redirect(request, url, headers)
        if action == "project-join":
            try:
                url = project_join.screen(store, actor, session, route.query, form, t, None, api_error)
            except api_error as exc:
                retry = project_join.ROUTE + "?project=" + form.get("project", "")
                return problem(request, exc.code, exc.msg, headers, retry=destination(retry, "/en/projects/", store))
            return redirect(request, url, headers)
        if action == "projects":
            url = project_start.screen(store, actor, session, route.query, form, t, None, api_error)
            return redirect(request, url, headers)
        if action == "copy":
            return open_copy(session, headers)
        if action == "following":
            view, page = for_you.location(route.query, api_error, record_watch.enabled(store))
            for_you.request(store, actor, form, True, api_error)
            return redirect(request, for_you.address(view, page), headers)
        if action == "patch-code":
            import platform_proposals as patches
            if not patches.enabled(store.cfg):
                return request.send(404, {})
            code = patches.issue(session)
            if not code:
                return request.send(403, {})
            heading = t("One code for this proposal", "یک کد برای یک دور پیشنهاد")
            hint = t("Enter this code in the proposal tool within ten minutes. Keep it private.",
                     "تا ده دقیقه این کد را در tools/propose.py وارد کنید. آن را محرمانه نگه دارید.")
            page_html = (f'<!doctype html><html lang="{lang}" dir="{t("ltr","rtl")}"><meta charset="utf-8"><meta name="color-scheme" content="light dark">'
                         '<meta name="viewport" content="width=device-width, initial-scale=1">'
                         f'<title>{heading}</title><link rel="stylesheet" href="/account/style.css">'
                         f'<main><h1>{heading}</h1><p>{hint}</p><code dir="ltr">{code}</code></main></html>')
            return request.send(200, page_html.encode(), "text/html; charset=utf-8", headers)
        if action == "agents":
            try:
                with accounts.connect(write=True) as db:
                    token = mcp_agent.manage_session(db, store, session, form)
            except (ValueError, KeyError, PermissionError, sqlite3.Error):
                return request.send(400, {"error": t("Check your agent settings and active token count.")})
            if token is None:
                return redirect(request, "/account/" + suffix + "#agents")
            html = ('<!doctype html><html lang="en" dir="ltr"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
                    '<title>' + t("MCP token") + '</title><main><p>' + t("Save this token privately now. It appears only once.") +
                    '</p><code style="overflow-wrap:anywhere">' + esc(token) + '</code><p><a href="/account/#agents">' +
                    t("Return to agent settings") + '</a></p></main></html>')
            return request.send(200, html.encode(), "text/html; charset=utf-8", headers)
        if action == "assistant":
            form.pop("next", None)
            try:
                result = assistant_drafts.handle(store, session, form)
            except OverflowError:
                return request.send(429, {"error": t("Draft limit reached.")})
            except (ValueError, KeyError, PermissionError, OSError, sqlite3.Error):
                return request.send(400, {"error": t("Check your draft and reopen it from your account.")})
            if result is None:
                return redirect(request, "/account/" + suffix + "#assistants")
            html = assistant_drafts.response(result, t, csrf(nonce, session, action), suffix, lang)
            return request.send(200, html, "text/html; charset=utf-8", headers)
        if action == "reports":
            form.setdefault("op", "save")
            try:
                report_panel.handle(store, actor, form)
            except (ValueError, KeyError, PermissionError, OSError, sqlite3.Error):
                return request.send(400, {})
            return redirect(request, "/account/" + suffix + ("#results" if form["op"] == "result" else "#reviews"))
        if action == "contributions":
            try:
                answer = journey_account.handle(store, actor, form, lang)
            except (ValueError, KeyError, PermissionError, OSError, sqlite3.Error):
                return request.send(400, {})
            if answer:
                return redirect(request, "/account/?" + urlencode({"lang": lang, "question": answer}) + "#answers")
            return redirect(request, "/account/" + suffix)
        if not safety_page and action in ("report", "inbox"):
            if not contributions.member(actor):
                return request.send(403, {})
            if action == "inbox":
                contributions.decision(store, actor, form, api_error, session)
                return redirect(request, "/account/inbox/" + suffix)
            with accounts.connect(write=True) as db:
                ok = contributions.report(db, actor, form.get("handle", ""), form.get("reason", ""))
            if not ok:
                return request.send(429, {})
            return redirect(request, "/account/report/?sent=1" + ("&lang=fa" if fa else ""))
        if action == "signup" and mode == "open":
            name = form.get("name", "").strip()[:40]
            if form.get("suggest") == "yes":
                suggested_name = name or ("خواننده " if fa else "Reader ") + secrets.token_hex(3)
                suggested_handle = profile_address(suggested_name)
            elif not form.get("handle", "").strip():
                form["handle"] = profile_address(name)
    if action == "invitations" and request.command == "POST":
        try:
            with accounts.connect(write=True) as db:
                issued_link = owner_invites.change(db, store, session, form)
        except PermissionError:
            return request.send(403, {})
        except OverflowError:
            return request.send(429, {})
        if not issued_link:
            return redirect(request, "/account/invitations/" + suffix)
    elif not safety_page and request.command == "POST" and action != "errors" and not suggested_handle and record_preview is None:
        if action == "signup" and setup and not form.get("invite"):
            form["invite"] = setup
        errors = []
        leaving = auth.user_for_cookie(session) if action == "delete" else None
        if action == "login":
            try:
                result = accounts.login(form, session, request.client())
            except accounts.LoginBusy:
                return request.send(503, {})
            persistent = form.get("remember") == "yes"
        else:
            with accounts.connect(write=True) as db:
                try:
                    result = ids.submit(db, action, form, session, request.client(), mode=mode, nonce=nonce, errors=errors)
                except ids.NameTaken:
                    result = None
                    suggested_name = t("Reader") + " " + secrets.token_hex(3)
                    suggested_handle = profile_address(suggested_name)
                if result and result[0]:
                    persistent = db.execute("SELECT persistent FROM sessions WHERE digest=?",
                                            (ids.digest(result[0]),)).fetchone()[0]
        if result is None:
            if action == "confirm":
                return request.send(400, {})
            error = t("Check your details. If you’ve tried several times, wait before trying again.",
                      "انجام نشد. اطلاعات را بررسی کنید. پس از چند تلاش کمی صبر کنید و دوباره امتحان کنید.")
            if action == "delete":
                error = t("Check your pen name, current password and credit choice.")
            if action in ("signup", "profile"):
                error = t("Check your invitation and the instructions for each field. Try another pen name or profile address.",
                          "دعوت و ضوابط را بررسی کنید. نام قلمی یا نشانی نمایهٔ دیگری را امتحان کنید.")
                if mode == "open":
                    error = t("Check the answer and your details. Try another pen name or address. After repeated attempts, wait and try again.",
                              "پاسخ و اطلاعات را بررسی کنید. نام قلمی یا نشانی دیگری را امتحان کنید. پس از چند تلاش کمی صبر کنید.")
                if action == "profile":
                    error = t("Check the pen name and remove links, addresses or private details.",
                              "نام قلمی را بررسی و پیوندها، نشانی‌ها و اطلاعات خصوصی را حذف کنید.")
                if not 2 <= len(form.get("name", "").strip()) <= 40:
                    error = t("Use 2–40 characters for your pen name.", "نام قلمی باید ۲ تا ۴۰ نویسه باشد.")
                elif errors == ["cooldown"]:
                    error = t("You can change your pen name once every 90 days. Keep your current name to save other changes.")
                elif errors == ["name"]:
                    error = t("Choose a different pen name. This one is taken or too close to another name.")
                elif errors == ["handle"]:
                    error = t("Choose another profile address. That address is unavailable or invalid.")
                elif action == "signup":
                    if not ids.valid_handle(ids.account_names.login_key(form.get("handle", ""))):
                        error = t("Check the profile address. Start with a letter and end with a letter or number.",
                                  "نشانی نمایه را بررسی کنید. با حرف شروع کنید و با حرف یا عدد تمام کنید.")
                    elif suggested_name:
                        error = t("That pen name is taken. Try ") + esc(suggested_name) + "."
                    elif len(form.get("password", "")) < ids.MIN_PASSWORD:
                        error = t("The password is too short.", "رمز کوتاه است.")
        else:
            session, codes = result
            if leaving:
                try:
                    account_data.cleanup(store, leaving["id"])
                except (OSError, ValueError, sqlite3.Error, api_error):
                    return request.send(503, {"error": t("You can no longer sign in. We could not finish deleting your private data.")},
                                        headers=[set_cookie(SESSION, "", 0)])
            ttl = (ids.REMEMBER_TTL if persistent else None) if session else 0
            headers += [set_cookie(SESSION, session, ttl), set_cookie(SETUP, "", 0)]
            if not codes:
                headers.append(set_cookie(CSRF, "", 0))
                default = "/account/" + suffix if session else f"/{lang}/"
                if action in ("login", "confirm") and COPY.fullmatch(target):
                    return open_copy(session, headers)
                return redirect(request, target or default, headers)
            nonce = ""
    if not re.fullmatch(r"[a-zA-Z0-9_-]{43}", nonce):
        nonce = ids.secret()
        headers.append(set_cookie(CSRF, nonce, 3600))
    user = auth.user_for_cookie(session)
    if request.command == "GET" and action in ("code-task", "links", "discuss", "record-merge", "records", "project-join", "projects", "following", "safety", "moderation", "report", "inbox"):
        request.member_budget(action, user)
    if not safety_page and not codes and not user and action not in ("signup", "recover", "login", "links", "maintain", "reviewers", "discuss"):
        if action in ("dead-ends", "code-task", "records", "record-merge", "project-join"):
            if request.command != "GET" or not destination(request.path, "", store):
                return request.send(404, {})
            return redirect(request, "/account/login/?" + urlencode({"next": request.path}), headers)
        if action == "project-join":
            return redirect(request, "/account/login/?" + urlencode({"next": request.path}), headers)
        if action == "projects":
            return redirect(request, "/account/login/?" + urlencode({"next": destination(request.path, project_start.ROUTE, store)}), headers)
        if action == "errors":
            if request.command != "GET" or not error_pilot.DESTINATION.fullmatch(request.path):
                return request.send(403, {})
            return redirect(request, "/account/login/?" + urlencode({"next": request.path}), headers)
        if action == "report":
            query = urlencode({"lang": lang, "next": "/account/report/" + suffix})
            return redirect(request, "/account/login/?" + query, headers)
        return redirect(request, "/account/login/" + suffix, headers)
    if user and action in ("login", "signup") and COPY.fullmatch(target) and not codes and not error:
        action = "copy"
    if user and action == "login" and not codes and not error:
        return redirect(request, "/account/" + suffix, headers)

    def link(path, label):
        query = suffix
        if target and path in ("signup", "login", "recover"):
            query += ("&amp;" if query else "?") + urlencode({"next": target})
        return f'<a href="/account/{path + "/" if path else ""}{query}">{label}</a>'

    def field(name, label, kind="text", value="", attrs="", optional=False):
        required = "" if optional else " required"
        return (f'<label>{label}<input type="{kind}" name="{name}" value="{esc(value)}" '
                f'{attrs}{required}></label>')

    def form_html(path, content, button, extra=""):
        if target:
            content += f'<input type="hidden" name="next" value="{esc(target)}">'
        return (f'<form method="post" action="/account/{path}/{suffix}">'
                f'<input type="hidden" name="csrf" value="{csrf(nonce, session, path)}">'
                f'{content}<button type="submit">{button}</button>{extra}</form>')

    login = t("Sign in", "ورود")
    signup = t(f"Join {esc(brand.EN)}", f"پیوستن به {esc(brand.FA)}")
    recover = t("Forgot password?", "رمز را فراموش کرده‌اید؟")
    logout = t("Sign out", "خروج")
    everywhere = t("Sign out everywhere", "خروج از همهٔ دستگاه‌ها")
    delete = t("Delete account", "حذف حساب")
    change = t("Change password", "تغییر رمز")
    settings = t("Your account", "حساب شما")
    label = t("Profile address", "نشانی نمایه") if action == "signup" else t("Pen name or profile address", "نام قلمی یا نشانی نمایه")
    handle = field("handle", label,
                   attrs='dir="auto" autocomplete="username" autocapitalize="none" maxlength="40"')
    pen = t("Pen name", "نام قلمی")
    current = field("current", t("Current password", "رمز کنونی"), "password", attrs='autocomplete="current-password"')
    new = field("password", t("New password", "رمز تازه") + t(" (minimum %d characters)", " (حداقل %d نویسه)") % ids.MIN_PASSWORD,
                "password", attrs=f'autocomplete="new-password" minlength="{ids.MIN_PASSWORD}" maxlength="256"')
    download = link("data", t("Download my data"))
    if action in ("data", "for-you") and not user.get("account"):
        return request.send(403, {})
    if action == "data":
        return request.send(200, account_data.download(store, user, lang),
                            "application/json; charset=utf-8",
                            headers + [("Content-Disposition", 'attachment; filename="account.json"')])
    if action == "discuss":
        import discuss_ui
        try:
            title, body = discuss_ui.screen(store, user, route.query, t, form_html, api_error)
        except api_error as exc:
            return problem(request, exc.code, exc.msg, headers, retry="/en/")
    elif safety_page:
        import safety_ui
        target = ""
        try:
            result = safety_ui.screen(store, action, user, session, route.query,
                                      form if request.command == "POST" else None, request.client(), t, form_html)
        except PermissionError:
            return problem(request, 403, t("This action requires permission."), headers)
        except OverflowError:
            return problem(request, 429, t("Too many reports. Try again later."), headers)
        except (ValueError, KeyError):
            return problem(request, 400, t("Check the reason and the report details."), headers)
        except (LookupError, copy_publication.Refused):
            return problem(request, 409, t("This item has changed. Open it again."), headers)
        except (sqlite3.Error, OSError):
            return problem(request, 503, t("Safety review is unavailable."), headers)
        if result is None:
            return redirect(request, "/account/safety/")
        title, body = result
        body += '<nav>' + link("report", t("Reports and appeals")) + " · " + link("moderation", t("Removal counts")) + "</nav>"
        if user:
            body += link("", settings)
    elif action == "links":
        import record_links_ui
        target = ""
        title, body = record_links_ui.screen(store, user, session, route.query, t, form_html, api_error)
    elif action == "maintain":
        request.member_budget(action, user)
        target = ""
        title, body = record_maintain_ui.screen(store, user, session, route.query, None, t, form_html, api_error)
    elif action == "latex":
        request.member_budget(action, user)
        target = ""
        result = latex_papers.screen(store, user, route.query, None, t, form_html, api_error)
        if isinstance(result, bytes):
            return request.send(200, result, "application/zip",
                                headers + [("Content-Disposition", 'attachment; filename="paper.zip"')])
        title, body = result
    elif action == "record-merge":
        target = ""
        title, body = record_merge_ui.screen(store, user, session, route.query, None, t, form_html, api_error)
    elif action == "records":
        target = ""
        if route.query.startswith("tidy"):
            import record_tidy
            title, body = record_tidy.screen(store, user, session, route.query, api_error)
        elif record_preview is not None or route.query.startswith(("raise=", "submission=")):
            import record_intake
            title, body = record_intake.screen(store, user, session, route.query, record_preview, form_html, api_error)
        else:
            title, body = record_edit.screen(store, user, session, route.query, None, t, form_html, api_error)
    elif action == "dead-ends":
        request.member_budget(action, user)
        target = ""
        title, body = dead_end_proposals.screen(store, user, session, route.query, None, t, form_html, api_error)
    elif action == "code-task":
        target = ""
        if not route.query.startswith("task="):
            return request.send(404, {})
        title, body = code_tasks.screen(user, session, route.query[5:], None, form_html, api_error)
    elif action == "project-join":
        target = ""
        title, body = project_join.screen(store, user, session, route.query, None, t, form_html, api_error)
    elif action == "projects":
        target = ""
        result = project_start.screen(store, user, session, route.query, None, t, form_html, api_error)
        if isinstance(result, bytes):
            return request.send(200, result, "application/octet-stream",
                                headers + [("Content-Disposition", 'attachment; filename="project.bundle"')])
        title, body = result
    elif action == "errors":
        if request.command == "POST" and form.get("op") == "submit" and not request.allow_error_submission():
            raise api_error(429, "Too many reports. Try again in a minute.")
        title = t("Paper error reports")
        target = ""
        body = error_pilot.screen(store, user, session, route.query, form if request.command == "POST" else None,
                                  t, form_html, api_error)
    elif action == "notifications":
        request.member_budget(action, user)
        if not notify.enabled(store, user):
            return request.send(403, {})
        title = t("Notifications")
        target = ""
        body = notify.centre(store, user, t, form_html, parse_qs(route.query).get("result", [""])[0])
    elif action == "for-you":
        summary = account_queue.summary(store, user, fa=fa, include_updates=True)
        watching = not fa and record_watch.enabled(store) and for_you.enabled(store, user)
        if not summary:
            if watching:
                return redirect(request, for_you.BASE, headers)
            return request.send(404, {})
        title = t("For you")
        body = '<p>' + t("Only you can see this page.") + '</p>'
        feed = ""
        activity = {row.record: "" for row in summary["rows"] if row.record}
        if watching:
            try:
                feed = for_you.screen(store, user, "", t, csrf(nonce, session, "following"), api_error,
                                      activity_by_record=activity)
            except api_error as exc:
                if exc.code != 503:
                    raise
                feed = '<p role="alert">' + t("Following is temporarily unavailable.") + '</p>'
        body += account_queue.render(summary, t, suffix, activity) + feed
        if not fa and features.enabled(store.cfg, "record_proposals"):
            import record_tidy
            body += record_tidy.panel(store, user)
        if contributions.moderators(store, user):
            body += link("inbox", t("First look · decide what goes to review")) + " · "
        if report_panel.enabled(store) and "reviewer" in report_panel.grants(store, user).values():
            body += f'<a href="/account/{suffix}#reviews">' + t("Your reviews and credit") + '</a> · '
        label = t("Open the dashboard") if summary["dashboard"] else t("Open my inbox")
        if summary["papers"]:
            body += f'<a href="/edit/inbox/{suffix}">{label}</a> · '
        body += link("", settings)
    elif action == "copy":
        title = t("Your private copy", "نسخهٔ خصوصی شما")
        body = form_html("copy", "", t("Continue to your copy", "رفتن به نسخهٔ شما"))
    elif action == "following":
        if not for_you.enabled(store, user):
            return request.send(404, {})
        import inbox
        title = t("Following") if inbox.available(store, user) else t("For you")
        try:
            body = for_you.screen(store, user, route.query, t, csrf(nonce, session, action), api_error)
        except api_error as exc:
            if exc.code != 503:
                raise
            return problem(request, 503, "Following is temporarily unavailable.", headers)
        body += link("", settings)
    elif action == "reviewers":
        request.member_budget(action, user)
        title = t(f"Review for {esc(brand.EN)}", f"بازبینی برای {esc(brand.FA)}")
        target = ""
        try:
            with accounts.connect() as db:
                body = reviewers.screen(db, store, session if user else "", t, form_html)
        except PermissionError:
            return problem(request, 403, t("A personal account is required."), headers)
        except (sqlite3.Error, OSError):
            return problem(request, 503, t("Applications are temporarily unavailable."), headers)
        if user:
            body += link("", settings)
    elif action == "invitations":
        if not any(owner_invites.papers(store, user)):
            return request.send(403, {})
        title = t("Paper invitations", "دعوت به همکاری در مقاله")
        body = owner_invites.screen(store, user, t, form_html, issued_link) + link("", settings)
    elif codes:
        title = t("Save your recovery codes", "کدهای بازیابی را نگه دارید")
        body = '<p>' + t("You’ll see these codes only once. Save them somewhere private. Using one replaces the whole set.",
                         "فقط یک بار نمایش داده می‌شوند. در جای امنی نگه دارید. استفاده از یک کد همهٔ آن‌ها را جایگزین می‌کند.") + '</p>'
        if action == "signup":
            body += '<p>' + label + ' <bdi>' + esc(form["handle"]) + '</bdi></p>'
        body += '<pre dir="ltr">' + "\n".join(codes) + '</pre>'
        body += ('<a download="codes.txt" href="data:text/plain;charset=utf-8,' +
                 quote("\n".join(codes) + "\n") + '">' + t("Download codes") + '</a>')
        if action == "signup" and not target:
            with accounts.connect() as db:
                if db.execute("""SELECT 1 FROM sessions JOIN roles USING(uid)
                                 WHERE digest=? AND role!='reader'""", (ids.digest(session),)).fetchone():
                    target = "/edit/"
        body += form_html("confirm", '<label><input type="checkbox" name="saved" value="yes" required>' +
                          t("I saved these codes. If I lose my password and these codes, I lose access.",
                            "کدها را ذخیره کردم. اگر رمز و کدها را گم کنم، دسترسی را از دست می‌دهم.") +
                          '</label>', t("Done", "انجام شد"))
    elif action == "login":
        title = login
        body = form_html(action, handle + field("password", t("Password", "رمز"), "password",
                                                attrs='autocomplete="current-password"') +
                         '<label><input type="checkbox" name="remember" value="yes">' +
                         t("Keep me signed in for 30 days. Leave unchecked on shared devices.",
                           "مرا وارد نگه دار. در دستگاه مشترک این گزینه را انتخاب نکنید.") + '</label>', login)
        body += '<p>' + t("Otherwise, sign-in lasts until you close the browser or seven days, whichever comes first.",
                          "در غیر این صورت، با بستن مرورگر یا پس از هفت روز، هرکدام زودتر باشد، از حساب خارج می‌شوید.") + '</p>'
        body += link("recover", recover) + " · " + link("signup", signup)
        if not fa and features.enabled(store.cfg, "reviewers"):
            body += " · " + link("reviewers", t(f"Review for {esc(brand.EN)}", f"بازبینی برای {esc(brand.FA)}"))
    elif action == "signup":
        # A preview is a separate POST. Never put a password or invitation in it.
        preview = mode == "open" and request.command == "GET"
        title = t("Finish joining") if not fa and mode == "open" and not preview else signup
        invite_details = invitation_info(setup, t) if setup else ""
        invitation = field("invite", t("Invitation code", "کد دعوت"), attrs='autocomplete="off" dir="ltr"',
                           optional=mode == "open" or bool(setup))
        if setup:
            invitation = invite_details + (
                '<details><summary>' + t("Use a different code", "استفاده از کد دیگر") + '</summary>' + invitation + '</details>')
        elif mode == "open":
            invitation = ('<details><summary>' + t("I have an invitation", "دعوت‌نامه دارم")
                          + '</summary>' + invitation + '</details>')
        check = limits = ""
        if preview:
            intro = t("Joining is free.", "عضویت رایگان است.")
            if features.enabled(store.cfg, "open_copies"):
                intro += " " + t(
                    "You can make one private copy per open paper. A moderator takes a first look at your proposal. The author decides what to accept.",
                    "از هر مقالهٔ باز می‌توانید یک نسخهٔ خصوصی بسازید. نخست نویسنده پیشنهاد شما را می‌بیند.")
            elif not fa and not setup:
                intro += " " + t("You need a reviewer invitation to make a private copy of a paper.")
        elif mode == "open":
            limits = '<p class="terms">' + t(
                "For your first seven days you can send up to %d proposals, comments or replies in total per 24 hours. Next, save eight recovery codes.",
                "در هفت روز نخست، در هر ۲۴ ساعت در مجموع تا %d پیشنهاد، نظر یا پاسخ می‌توانید بفرستید. در گام بعد هشت کد بازیابی را نگه دارید.") % contributions.NEW_DAILY + '</p>'
            a, b, ticket = ids.challenge(nonce)
            check = (f'<input type="hidden" name="challenge" value="{ticket}">' +
                     field("answer", t("What is", "حاصل جمع") + f' <bdi dir="ltr">{a} + {b}</bdi> ' + t("?", "چند است؟"),
                           attrs='inputmode="numeric" maxlength="2" autocomplete="off"'))
        info = t("You can’t change this address after you join. Use 3–32 lowercase English letters, numbers or hyphens. Start with a letter and end with a letter or number.",
                 "نام قلمی با ۲ تا ۴۰ نویسه انتخاب کنید. نشانی عمومی نمایه ثابت است. با حرف کوچک انگلیسی شروع کنید و از ۳ تا ۳۲ حرف کوچک انگلیسی، عدد یا خط تیره استفاده کنید. نیازی به ایمیل نیست.")
        warning = t("If you’re at risk, choose a name you use nowhere else. Timing and writing style can identify you. Published work and past profiles stay public.",
                    "اگر شناسایی برایتان خطرناک است، نامی انتخاب کنید که جای دیگری به کار نمی‌برید. کار و نسخه‌های قبلی نمایه عمومی می‌مانند. زمان و سبک نوشتن می‌تواند شما را شناسایی کند.")
        name_label = pen if fa else t("Pen name (2–40 characters)")
        if error and not suggested_name:
            suggested_name = form.get("name", "")[:40]
            suggested_handle = form.get("handle", "")[:32]
        hint_id = ' aria-describedby="name-hint"' if preview else ""
        name_field = field("name", name_label, value=suggested_name, optional=preview,
                           attrs='minlength="2" maxlength="40" dir="auto" autocomplete="off"' + hint_id)
        warning = f'<aside class="name-warning">{warning}</aside>'
        if preview:
            hint = t("Leave blank for a suggested name. No email needed.")
            body = '<p class="existing">' + t("Already a member?") + " " + link("login", login) + '</p>'
            body += form_html(action, invite_details + warning +
                             name_field + '<input type="hidden" name="suggest" value="yes">',
                             t("Continue: preview my profile address", "پیشنهاد نام یا پیش‌نمایش نشانی"), f'<small id="name-hint">{hint}</small>')
            body += f'<p class="terms">{intro}</p>'
        else:
            address = field("handle", label, value=suggested_handle,
                            attrs='dir="ltr" autocomplete="username" autocapitalize="none" '
                                  'minlength="3" maxlength="32" aria-describedby="address-hint"')
            fields = (warning + name_field + address + f'<small id="address-hint">{info}</small>' +
                      new + check + invitation + limits)
            body = form_html(action, fields, signup) + link("login", login)
        if mode == "open" and not fa:
            step = t("Step 1 of 2") if preview else t("Step 2 of 2")
            body = f'<p class="signup-step">{step}</p>' + body
        if mode == "invite":
            body += f' · <a href="/{lang}/contribute/">' + t("Ask to join", "درخواست پیوستن") + '</a>'
    elif action == "recover":
        title = t("Reset password", "بازیابی رمز")
        body = '<p>' + t("Using one code signs you out everywhere and replaces all eight codes. Without a code, you can start a separate account.",
                         "با یک کد از همهٔ دستگاه‌ها خارج می‌شوید و هر هشت کد عوض می‌شوند. بدون کد می‌توانید حساب جداگانه‌ای بسازید.") + '</p>'
        body += '<p>' + t("Nobody can reset your account without a code. Existing credit stays under the old pen name.") + '</p>'
        body += form_html(action, handle + field("code", t("Recovery code", "کد بازیابی"), attrs='autocomplete="off" dir="ltr"') + new, title)
        body += link("login", login)
    elif action == "report":
        title = t("Report an account", "گزارش یک حساب")
        body = '<p>' + t("Only site moderators receive this report. Leave out personal details.",
                         "فقط مدیران سایت این گزارش را می‌بینند. اطلاعات شخصی را ننویسید.") + '</p>'
        if parse_qs(route.query).get("sent") == ["1"]:
            body += '<p role="status">' + t("Thank you. We cannot confirm account details.",
                                             "سپاس. نمی‌توانیم اطلاعات حساب را تأیید کنیم.") + '</p>'
        target_handle = parse_qs(route.query).get("handle", [""])[0]
        body += form_html(action, field("handle", t("Profile address", "نشانی نمایه"),
                                       value=target_handle if ids.valid_handle(target_handle) else "", attrs='maxlength="32" dir="ltr"') +
                          '<label>' + t("What happened?", "چه اتفاقی افتاد؟") +
                          '<textarea dir="auto" name="reason" maxlength="1000" required></textarea></label>',
                          t("Send privately", "ارسال خصوصی"))
        body += link("", settings)
    elif action == "inbox":
        scopes = contributions.moderators(store, user)
        title = t("For you · First look", "برای شما · صندوق مشارکت‌ها")
        with accounts.connect() as db:
            queue = contributions.waiting(db, scopes)
        if scopes:
            body = ""
            for space, count in copy_publication.first_looks(store, user, scopes):
                url = f'/edit/{lang}/papers/{space["slug"]}/copies/look/'
                body += f'<p><a href="{url}">{t("Public copies awaiting a first look")} · {esc(space["label"])} ({count})</a></p>'
            body += moderation(queue, scopes, t, field, form_html, store, lang, bool(body))
        else:
            title = t("Your contributions")
            body = personal_inbox(store, user, t, lang) + link("", settings)
        import inbox
        if scopes and inbox.available(store, user):
            body += f'<p><a href="/edit/inbox/{suffix}">' + t("Review proposals after the first look and choose which edits to accept") + '</a></p>'
        elif scopes and lang == "en" and features.enabled(store.cfg, "proposal_pages"):
            # First look and paragraph decisions are separate even without the review inbox.
            for label, paper in contributions.papers(store, user):
                if label in scopes and label in store.review_papers and store.can_open(user, label):
                    href = "/edit/?lang=en#review=" + paper["slug"]
                    body += f'<p><a href="{esc(href)}">{t("Review edits in the editor")} · {esc(label)}</a></p>'
        if lang == "en" and features.enabled(store.cfg, "latex_import") and contributions.member(user):
            body += "<p>" + link("latex", t("Import or edit a private LaTeX paper")) + "</p>"
        if lang == "en" and features.enabled(store.cfg, "project_start") and contributions.member(user):
            body += "<p>" + link("projects", t("Project proposals and first looks")) + "</p>"
    elif action == "password":
        title, body = change, form_html(action, current + new, change)
    elif action == "delete":
        title = delete
        body = ('<p class="final-warning">' + t("Deletion is immediate and cannot be undone.") + '</p>'
                '<div class="consequences"><section><h2>' + t("Deleted") + '</h2><p>' +
                t("Sign-in, recovery codes, email, settings, follows, unsent private paper copies and profile text.") +
                '</p></section><section><h2>' + t("Stays") + '</h2><p>' +
                t("Published work stays. Older copies may show your name and profile text.") +
                '</p></section></div>' + download + " · " + link("", t("Cancel")))
        if fa:
            body += '<p>' + t("Older copies may still show your name.",
                               "دسترسی، کدها، ایمیل و متن نمایه برای همیشه حذف می‌شوند. مشارکت‌ها باقی می‌مانند. نامتان ممکن است در تاریخچهٔ گیت و نسخه‌های پیشین باقی بماند.") + '</p>'
        body += form_html(action, '<fieldset><legend>' + t("Credit for your work") + '</legend>' +
                          '<label><input type="radio" name="credit" value="keep" checked required>' +
                          t("Keep my pen name", "نام مستعارم روی مشارکت‌ها بماند") +
                          '</label><label><input type="radio" name="credit" value="former" required>' +
                          t("Remove my profile and credit “a former contributor”", "با عنوان «مشارکت‌کنندهٔ پیشین»") + '</label></fieldset>' +
                          field("name", '<span>' + t("Type your pen name") + " · " +
                                marked(user["name"], user["test"], False, t) + '</span>',
                                attrs='dir="auto" autocomplete="off"') + current, delete)
    elif action in ("logout", "everywhere"):
        title = logout if action == "logout" else everywhere
        body = form_html(action, "", title)
    else:
        title = settings
        with accounts.connect() as db:
            name, about, about_fa, email, dirty, listed = db.execute(
                "SELECT display_name,about,about_fa,email,dirty,listed FROM accounts WHERE id=?", (user["id"],)).fetchone()
            held_profile = db.execute("SELECT removed FROM self_registered WHERE uid=? AND NOT admitted",
                                      (user["id"],)).fetchone()
            renamed, _, prefs = ids.settings(db, user["id"])
            invited = account_data.issuer(db, user["id"])
            sessions = db.execute("SELECT count(*) FROM sessions WHERE uid=? AND expires>unixepoch()", (user["id"],)).fetchone()[0]
        body = ''
        if not fa:
            if features.enabled(store.cfg, "error_pilot"):
                body += "<p>" + link("errors", t("Paper error reports")) + "</p>"
                if any(sp["slug"] == wlf.SLUG for _, sp in contributions.papers(store, user)):
                    body += '<p><a href="/account/errors/?paper=wlf-propaganda">' + t("Propaganda paper issues", "مسئله‌های مقالهٔ تبلیغات") + "</a></p>"
            body += '<p><a href="/en/contribute/">' + t("Find ways to contribute") + '</a></p>'
        body += '<p>' + t("Profile address") + ' · ' + marked(user["account"], user["test"], False, t) + '</p>'
        body += (f'<nav class="sections" aria-label="{settings}"><a href="#profile">' + t("Profile") +
                 '</a><a href="#private">' + t("Private settings") +
                 '</a><a href="#devices">' + t("Sign-in") +
                 '</a><a href="#data">' + t("Your data") + '</a></nav>')
        import inbox
        has_inbox = inbox.available(store, user)
        if not fa and not has_inbox:
            has_inbox = bool(account_queue.summary(store, user))
        if has_inbox:
            body += link("for-you", t("For you")) + " · "
        import platform_proposals as patches
        if patches.enabled(store.cfg) and patches.eligible(user):
            body += link("propose", t("Propose a platform change", "پیشنهاد تغییر در سکو"))
            body += form_html("patch-code", '<p dir="ltr">' + esc(patches.author(user)) +
                              ' · 00:00 UTC</p>', t("Get a one-time code for the proposal tool",
                                                    "دریافت کد یک‌بارمصرف برای tools/propose.py"))
            with accounts.connect() as db:
                pages = db.execute("SELECT number,receipt_hash FROM patch_pages WHERE uid=? ORDER BY number DESC LIMIT 20",
                                   (user["id"],)).fetchall()
            statuses = {} if fa else patches.account_statuses(store.cfg, pages)
            for number, key in pages:
                status = ' · Accepted · ' + esc(statuses[key]) if statuses.get(key) else ''
                body += f'<p><a href="{patches.url(lang, number)}">' + t("Code proposal", "پیشنهاد کد") + f' {number}</a>{status}</p>'
        if not fa and features.enabled(store.cfg, "reviewers") and contributions.member(user):
            body += link("reviewers", t(f"Review for {esc(brand.EN)}", f"بازبینی برای {esc(brand.FA)}")) + " · "
        if any(owner_invites.papers(store, user)):
            body += link("invitations", t("Paper invitations", "دعوت به همکاری در مقاله")) + " · "
        if for_you.enabled(store, user):
            body += link("following", t("Following") if has_inbox else t("For you")) + " · "
        for room in writing.available(store, user):
            if room["role"] == "co_writer":
                section = room["id"].rsplit("/", 1)[-1]
                body += (f'<p><a href="/edit/?write&amp;lang={lang}#section={section}">' +
                         t("Open private section draft") + ' · <bdi>' + esc(room["paper"]) +
                         '</bdi> · <bdi>' + esc(room["title"]) + '</bdi></a></p>')
        saved, available = [], []
        for _, space in contributions.copy_spaces(store, user):
            slug = esc(space["slug"])
            if fa:
                body += (f'<p><a href="/edit/#fork={slug}&amp;lang={lang}">' +
                         t("Make or open my copy", "ساختن یا باز کردن نسخهٔ من") + f' · <bdi>{esc(space["label"])}</bdi></a></p>')
                continue
            info = store.copy_info(user, space["slug"])
            existing = info and info["copy"]
            label = t("Go to my copy") if existing else t("Make my copy")
            item = f'<a href="/edit/#fork={slug}&amp;lang={lang}">{label} · <bdi>{esc(space["label"])}</bdi></a>'
            if existing:
                base = store.copies.get(existing, {}).get("base_version")
                version = space.get("released_version")
                if type(base) is int and type(version) is int and 0 < base < version:
                    message = t("Your copy started at version %d. See what changed through version %d.") % (base, version)
                    item += f' <a href="/en/papers/{slug}/versions/#v{version}">{message}</a>'
            (saved if existing else available).append(f'<li>{item}</li>')
        if saved:
            body += '<section id="copies"><h2>' + t("My saved copies") + '</h2><ul>' + ''.join(saved) + '</ul></section>'
        body += submission_panel(store, user, lang, t, api_error)
        if available:
            body += '<details><summary>' + t("Papers I can copy") + '</summary><ul>' + ''.join(available) + '</ul></details>'
        if not fa and mcp_agent.enabled(store):
            body += mcp_agent.panel(store, user, t, form_html, request.headers["Host"])
        body += assistant_drafts.panel(store, user, t, form_html)
        if report_panel.enabled(store):
            body += report_panel.panel(store, user, form_html)
        if not fa and features.enabled(store.cfg, "record_proposals") and contributions.member(user):
            import record_intake
            body += record_intake.panel(store)
        if journey_account.available(store, user):
            question = parse_qs(route.query).get("question", [""])[0]
            body += journey_account.panel(store, user, t, lang, form_html, question)
        if contributions.moderators(store, user):
            body += "<p>" + link("inbox", t("For you · First look", "برای شما · صندوق مشارکت‌ها")) + "</p>"
        else:
            body += "<p>" + link("inbox", t("Your contributions")) + "</p>"
        if lang == "en" and features.enabled(store.cfg, "latex_import") and contributions.member(user):
            body += "<p>" + link("latex", t("Import or edit a private LaTeX paper")) + "</p>"
        if lang == "en" and features.enabled(store.cfg, "project_start") and contributions.member(user):
            body += "<p>" + link("projects", t("Start a project or open your proposals")) + "</p>"
        body += "<p>" + link("report", t("Report an account", "گزارش یک حساب")) + "</p>"
        if (plain_texts.LABEL in getattr(store, "review_papers", {})
                and store.can_open(user, plain_texts.LABEL)):
            body += '<p><a lang="fa" dir="rtl" href="/edit/?lang=fa&amp;paper=farsi-texts">متن‌های سادهٔ فارسی</a></p>'
        if not fa and features.enabled(store.cfg, "moderation"):
            import safety
            with accounts.connect() as db:
                if safety.admin(user) or safety.role(db, user["id"]):
                    body += "<p>" + link("safety", t("Safety")) + "</p>"
            body += "<p>" + link("report", t("Check a report or appeal a decision")) + "</p>"
        if user["test"]:
            body += '<strong>' + t("Test account", "حساب آزمایشی") + '</strong>'
        if held_profile and held_profile[0]:
            visibility = '<p id="credits">' + t(
                "Your profile is marked for removal. Earlier releases may still show your profile.") + '</p>'
        elif held_profile:
            visibility = '<p id="credits">' + t(
                "Your profile is private. After a moderator accepts your first contribution, "
                "these fields become public when we first publish your profile.",
                "نمایهٔ شما تا پذیرش یک مشارکت توسط ناظر خصوصی می‌ماند.") + '</p>'
        elif dirty:
            visibility = '<p>' + t(
                "Your latest changes will appear when we next publish updated profiles on the site.",
                "تغییرات پس از انتقال نمایه و انتشار سایت دیده می‌شوند.") + '</p>'
        else:
            visibility = '<p>' + t("Anyone can read the published version of these fields.") + '</p>'
            body += f'<a href="/{lang}/people/{user["account"]}/">' + t("Public profile", "نمایهٔ عمومی") + '</a>'
        if lang == "en" and not held_profile and features.credits(store.cfg):
            import profile_credits
            rows = profile_credits.load(store, user, user["account"], t, api_error)
            body += '<section id="credits"><h2>' + t("Your credit") + '</h2>'
            if rows is None:
                body += '<p>' + t("Current credit is unavailable. Try again later.") + '</p>'
            elif rows:
                body += '<p>' + t("You can see accepted work here before your public profile updates.") + '</p>'
                body += '<ul>' + ''.join('<li><a href="' + esc(r["url"]) + '">' + esc(r["text"]) +
                                         '</a></li>' for r in rows) + '</ul>'
            else:
                body += '<a href="/en/contribute/">' + t("Find a claim to check or a paper to improve") + '</a>'
            body += '</section>'
        legend = t("Profile") if held_profile else t("Public", "عمومی")
        history = t("Earlier versions stay in the public history even if you delete your profile. Leave out details that could identify you.",
                    None if held_profile or dirty else
                    "این بخش برای همه خواندنی است. نسخه‌های قبلی حتی پس از حذف در تاریخچهٔ عمومی گیت باقی می‌مانند. از نوشتن اطلاعات شناسایی خودداری کنید.")
        fields = f'<fieldset id="profile"><legend>{legend}</legend>{visibility}<p>{history}</p>'
        locked = renamed is not None and time.time() < renamed + ids.RENAME_INTERVAL
        attrs = 'dir="auto" minlength="2" maxlength="40"' + (' readonly' if locked else '')
        fields += field("name", pen + (" · " + t("Test account") if user["test"] else ""), value=name, attrs=attrs)
        if locked:
            until = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(renamed + ids.RENAME_INTERVAL + 60))
            fields += '<small>' + t("You can rename again after") + f' <bdi>{until}</bdi></small>'
        else:
            fields += '<small>' + t("One change every 90 days. Your profile address stays the same.") + '</small>'
        for key, label, value, direction in (("about", t("About (English)", "درباره (انگلیسی)"), about, "ltr"),
                                             ("about_fa", t("About (Persian)", "درباره (فارسی)"), about_fa, "rtl")):
            fields += f'<label>{label}<textarea name="{key}" dir="{direction}" maxlength="600">{esc(value)}</textarea></label>'
        def option(key, text):
            check = ' checked' if prefs.get(key) else ''
            return f'<label><input type="checkbox" name="{key}" value="yes"{check}>{text}</label>'

        fields += '<input type="hidden" name="settings" value="yes"><h2>' + t("Languages you work in") + '</h2>'
        fields += option("en", t("English")) + option("fa", t("Farsi"))
        fields += '<h2>' + t("Profile visibility") + '</h2><p>' + t("Published profiles always show accepted changes, papers and projects.") + '</p>'
        fields += option("hide_comments", t("Hide my list of comments"))
        fields += option("hide_active", t("Hide my monthly activity"))
        fields += option("hours", t("Show project hours")) + option("finances", t("Show project finances"))
        unlisted = t("Hide me from the people list. This does not hide a published profile or credits.",
                     None if held_profile else
                     "مرا در فهرست افراد نشان نده. نمایه و نامم در مشارکت‌ها عمومی می‌ماند.")
        fields += ('<label><input type="checkbox" name="unlisted" value="yes"' + ('' if listed else ' checked') +
                   '>' + unlisted + '</label></fieldset>')
        private = '<fieldset class="private" id="private"><legend>' + t("Private", "خصوصی") + '</legend><p>' + t(
            "Signed-in sessions (including this one)", "نشست‌های فعال (شامل این نشست)") + f' · {sessions}</p>'
        if invited:
            private += '<p>' + t("Invited by") + " · " + marked(*invited, t) + '</p>'
        private += '<h2>' + t("Notifications") + '</h2>'
        if has_inbox and "reviewer" in user.get("roles", {}).values():
            private += '<p>' + t("In “For you”, decisions stay under “Waiting for you”. You can move mentions and replies to “Yours”.") + '</p>'
            private += option("quiet_mention", t("Move mentions to Yours")) + option("quiet_reply", t("Move replies to Yours"))
        elif has_inbox:
            private += '<p>' + t("Check “For you” to see what needs your attention. You won’t need email.") + '</p>'
        if not ids.EMAIL:
            private += '<p>' + t("Email notifications are off.") + '</p>'
        if ids.EMAIL:
            private += field("email", t("Private notification email (optional)", "ایمیل خصوصی اعلان‌ها (اختیاری)"),
                            "email", email or "", optional=True)
        private += '</fieldset>'
        body += form_html("profile", fields + private, t("Save profile", "ذخیرهٔ نمایه"))
        if not fa and notify.enabled(store, user):
            body += notify.preferences(store, user, email, t, form_html)
        body += '<h2 id="devices">' + t("Sign-in and devices") + '</h2><p>' + t("We count signed-in browsers without storing device details.") + '</p>'
        body += link("password", change)
        body += form_html("logout", "", logout) + form_html("everywhere", "", everywhere)
        body += '<h2 id="data">' + t("Your data") + '</h2>' + download + " · " + link("delete", delete)

    intent = COPY.fullmatch(target)
    if intent and action in ("login", "signup", "recover", "copy"):
        # destination() already checked eligibility. Never use a workspace label or file name.
        paper = t("Back to the paper")
        if intent[1] == "open-science-civic-tech":
            paper = t("Back to %s") % t("Carrying ideas further: open science as civic technology")
        if fa and (codes or action == "signup"):
            step = t("1. Join · 2. Save recovery codes · 3. Your private copy",
                     "۱. عضویت · ۲. ذخیرهٔ کدهای بازیابی · ۳. نسخهٔ خصوصی شما")
        elif codes:
            step = t("Save your recovery codes to open your private copy.")
        elif action in ("signup", "recover"):
            step = t("After setup, you’ll go straight to your private copy.")
        elif action == "login":
            step = t("Sign in to open your private copy.")
        else:
            step = t("Your private copy of this paper")
        href = wlf.reader(intent[1]).replace("/en/", f"/{intent[2]}/")
        if intent[3]:
            href += "#" + intent[3]
        body = (f'<div class="copy-context"><p>{step}</p>'
                f'<a href="{href}"><bdi>{esc(paper)}</bdi></a></div>' + body)
    message = f'<p role="alert">{error}</p>' if error else ""
    switch = "?lang=" + t("fa", "en")
    if action == "dead-ends":
        switch = "?project=" + route.query.split("&")[0].split("=")[1] + t("&amp;lang=fa", "")
    if target:
        switch += "&amp;" + urlencode({"next": target})
    navigation = "".join(f'<a href="/{lang}/{path}/">{label}</a>' for path, label in [
        ("learn", t("Learn", "یادگیری")), ("problems", t("Problems", "مسئله‌ها")),
        ("projects", t("Research", "پژوهش")), ("people", t("People", "افراد")),
        ("about", t("About", "درباره")), ("contribute", t("Contribute", "مشارکت"))])
    language_link = "" if safety_page or action in ("code-task", "links", "record-merge", "records", "project-join", "maintain", "errors", "projects", "latex", "reviewers", "notifications", "discuss") else f'<a href="{switch}">{t("فارسی","English")}</a>'
    main_attrs = ' class="feed-page"' if action in ("following", "for-you") else ""
    if action == "links":
        main_attrs = ' class="record-links"'
    if action == "discuss":
        main_attrs = ' class="discussion"'
    if action in ("records", "record-merge"):
        main_attrs = ' class="record-review"'
    if action == "maintain":
        main_attrs = ' class="record-care"'
    if action == "reviewers":
        main_attrs = ' class="reviewers"'
    if action == "project-join":
        main_attrs = ' class="project-join"'
    if action == "projects":
        main_attrs = ' class="projects"'
    if safety_page:
        main_attrs = ' class="safety"'
    back = ""
    if not fa and action in ("login", "signup", "recover"):
        main_attrs = ' class="entry"'
        if target.startswith("/en/"):
            caption = t("Back to Papers") if target == "/en/papers/" else t("Back to the previous page")
            back = f'<a class="entry-back" href="{esc(target)}">{caption}</a>'
    markup = f"""<!doctype html><html lang="{lang}" dir="{t('ltr','rtl')}"{theme}><head>
<meta charset="utf-8"><meta name="color-scheme" content="light dark"><meta name="referrer" content="same-origin"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · {esc(brand.name(lang))}</title><link rel="stylesheet" href="/account/style.css"></head>
<body><header><a href="/{lang}/">{esc(brand.name(lang))}</a>{navigation}{language_link}</header>
<main{main_attrs}>{back}<h1>{title}</h1>{message}{body}</main></body></html>"""
    request.send(400 if error else 200, markup.encode(), "text/html; charset=utf-8", headers)


def personal_inbox(store, user, t, lang):
    spaces = dict(contributions.papers(store, user))
    copies = dict(contributions.copy_spaces(store, user))
    papers = {}
    with accounts.connect() as db:
        rows = db.execute("""SELECT ticket,project,state,kind,reason,json_extract(payload,'$.form.summary') FROM intake
            WHERE uid=? AND kind NOT IN ('report','error','discussion') AND state!='removed' AND parent IS NULL
            ORDER BY rowid DESC LIMIT 50""", (user["id"],)).fetchall()
    body = ""
    for ticket, project, state, kind, reason, summary in rows:
        if project not in spaces:
            continue
        title = esc(spaces[project]["label"])
        next_step = ""
        if kind == "proposal":
            if project not in copies:
                continue
            sp = copies[project]
            title = esc(summary or sp["label"])
            if state == "accepted":
                if project not in papers:
                    papers[project] = store.threads.load(project + "/" + sp["doc"])
                threads = papers[project]
                change = threads.get(ticket)
                if not change or change["uid"] != user["id"]:
                    continue
                title = esc(change.get("summary") or sp["label"])
                state = proposals.outcome(threads, change)[0]
                reason = (change["submissions"][-1]["returned"]["reason"] if state == "returned" else "")
                if change.get("number") and features.enabled(store.cfg, "proposal_pages"):
                    url = f'/edit/{lang}/papers/{sp["slug"]}/changes/{change["number"]}/'
                    title = f'<a href="{url}">{title}</a>'
            if (lang == "en" and state in ("rejected", "declined", "partial", "returned")
                    and (info := store.copy_info(user, sp["slug"])) and info["copy"]):
                action = t("Revise my copy")
                name = esc(action + " — " + (summary or sp["label"]))
                next_step = f'<a aria-label="{name}" href="/edit/#fork={esc(sp["slug"])}&amp;lang={lang}">{action}</a>'
        words = decisions_ui.statuses(t)
        label = words.get("declined" if state == "rejected" else state, t(state.capitalize()))
        body += f'<article><h2>{title}</h2><p>{label}</p><p dir="auto">{esc(reason or "")}</p>{next_step}</article>'
    return body or "<p>" + t("No contributions yet.") + "</p>"


def moderation(queue, scopes, t, field, form_html, store, lang, has_copies=False):
    """Only private, escaped previews. A moderator approves admission, never a merge."""
    def hidden(key, value):
        return f'<input type="hidden" name="{key}" value="{esc(value)}">'

    def controls(ops, kind=None):
        names = dict(accept=t("Accept for review", "پذیرش برای بررسی"),
                     decline=t("Dismiss", "کنار گذاشتن"), block=t("Block account", "مسدود کردن حساب"),
                     remove=t("Remove all from this account", "حذف همهٔ مشارکت‌های این حساب"))
        if kind in ("comment", "reply"):
            names["accept"] = t("Show in member discussion")
        elif kind in discuss.KINDS:
            names["accept"] = t("Show in public discussion")
        elif kind == "proposal":
            names["accept"] = t("Send to the author for review")
        return "".join('<label><input type="radio" name="operation" value="' + op +
                       '" required>' + names[op] + '</label>' for op in ops) + field(
                           "reason", t("Reason", "دلیل") + (t(" (optional for acceptance)") if "accept" in ops else ""),
                           attrs='maxlength="300" dir="auto"', optional="accept" in ops)

    def scope_name(scope):
        return t("Whole site", "کل سایت") if scope == "*" else esc(scope)

    body = '<h2>' + t("First look · decide what goes to review") + '</h2>'
    body += '<p>' + t("Members can read comments you approve. Proposals go to the author for review, one paragraph at a time. Removing work here leaves published history intact.",
                     "نظرهای پذیرفته‌شده در گفت‌وگوی اعضا دیده می‌شوند. تغییرها برای بررسی بندها می‌روند. حذف مشارکت‌ها تاریخچهٔ منتشرشده را پاک نمی‌کند.") + '</p>'
    confirm = t("Confirm decision", "تأیید تصمیم")
    for ticket, handle, project, kind, first, raw, test in queue:
        item = json.loads(raw)
        preview = item.get("text", "")
        if kind == "proposal":
            form = item["form"]
            preview = "\n".join([form["summary"], *(c["statement"] for c in form["claims"])])
            if form["ai"]:
                preview += "\nAI · " + form["ai_model"]
        elif kind in discuss.KINDS:
            preview = item["url"] + item.get("anchor", "") + "\n" + preview
            if item.get("edit"):
                preview = t("Edit") + " " + str(item["edit"]) + " · " + preview
        elif kind == "proposal-comment":
            preview = t("Proposal") + " " + str(item["number"]) + "\n" + preview
        elif item.get("quote"):
            preview = item["quote"] + "\n\n" + preview
        title = t(contributions.FIRST, "مشارکت‌کنندهٔ تازه، نخستین مشارکت") if first else ""
        body += ('<article><h2><bdi>' + esc(handle) + '</bdi> · ' + scope_name(project) +
                 ' · ' + esc(kind) + (' · ' + t('Test account') if test else '') + '</h2><strong>' + title +
                 '</strong><pre dir="auto">' + esc(preview) + '</pre>')
        if kind == "proposal":
            for part in item["paragraphs"]:
                body += proposal_page.diff(part["before"], part["after"])
                if lang == "en":
                    body += proposal_page.explanation(form.get("paragraph_reasons", {}).get(part.get("key")))
            for line in proposal_checks.intake(store, project, item, lang):
                body += "<p>" + ("✓ " if line["passed"] else "⚠ ") + esc(line["text"]) + "</p>"
        ops = ["decline", "block", "remove"]
        if kind != "report":
            ops.insert(0, "accept")
        body += form_html("inbox", hidden("ticket", ticket) + hidden("project", project)
                          + hidden("handle", handle) + controls(ops, kind), confirm) + '</article>'
    if not queue and not has_copies:
        body += '<p>' + t("Nothing waiting.", "موردی در انتظار نیست.") + '</p>'
    options = "".join(f'<option value="{esc(s)}">{scope_name(s)}</option>' for s in sorted(scopes))
    return body + form_html("inbox", field("handle", t("Profile address", "نشانی نمایه")) +
                            '<label>' + t("Scope", "دامنه") + '<select name="project">' + options +
                            '</select></label>' + controls(["block", "remove"]), confirm)
