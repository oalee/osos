"""Small server-rendered account pages. No third-party assets, storage or scripts."""
import hmac
from html import escape as esc
from http.cookies import SimpleCookie
import os
import sqlite3
import re
from urllib.parse import parse_qs

import accounts
import auth
import identity as ids

SESSION = "__Host-osos_session"
CSRF = "__Host-osos_form"
SETUP = "__Host-osos_setup"
ACTIONS = {"confirm", "login", "signup", "recover", "profile", "password", "delete", "logout", "everywhere"}


def cookie(request, key):
    value = SimpleCookie(request.headers.get("Cookie", "")).get(key)
    return value.value if value else ""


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


def me(request, store):
    import features
    if "Authorization" in request.headers:
        return request.send(403, {})
    session = cookie(request, SESSION)
    user = auth.user_for_cookie(session)
    if not user or not user.get("account"):
        return request.send(200, {"signed_in": False})
    waiting = None
    if store.cfg.get("features", {}).get("inbox"):
        try:
            import decisions, inbox
            if inbox.available(store, user):
                result = (decisions.present(store, user) if decisions.author(store, user)
                          else inbox.project(store, user, count_only=True))
                if not result["errors"]:
                    waiting = result.get("total", len(result["waiting"]))
        except (ImportError, OSError, ValueError, sqlite3.Error):
            pass
    available = [label for label in store.roots if store.can_open(user, label)]
    can_decide = (os.environ.get("OSOS_MADE_BY") == "person" and any(
        store.scoped_user(user.copy(), label)["role"] == "author" for label in available))
    nonce = cookie(request, CSRF)
    if not re.fullmatch(r"[a-zA-Z0-9_-]{43}", nonce):
        nonce = ids.secret()
    headers = [set_cookie(CSRF, nonce, 3600)]
    with accounts.connect() as db:
        ready = not db.execute("SELECT dirty FROM accounts WHERE id=?", (user["id"],)).fetchone()[0]
    return request.send(200, dict(signed_in=True, handle=user["account"], display_name=user["name"],
                                  platform_proposals=features.enabled(store.cfg, "platform_proposals"),
                                  test_account=user["test"], waiting=waiting, can_decide=can_decide, can_edit=bool(available),
                                  profile_ready=ready, logout_csrf=csrf(nonce, session, "logout")), headers=headers)


def invitation_info(setup, t):
    """Use only allow-listed public titles. Legacy links carry no verified issuer."""
    with accounts.connect() as db:
        rows = db.execute("""SELECT project,role FROM invites JOIN roles USING(uid)
                           WHERE digest=?""", (ids.digest(setup),)).fetchall()
    roles = {"author": t("Owner", "مسئول متن"), "maintainer": t("Maintainer", "نگه‌دارنده"),
             "reviewer": t("Reviewer", "بازبین"), "reader": t("Reader", "خواننده")}
    titles = {"open-science-civic-tech": t("Open science and civic technology", "علم باز و فناوری مدنی"),
              "osos": "OSOS"}
    lines = [roles[role] + " · " + titles.get(ids.PUBLIC_PROJECTS.get(label), "OSOS") for label, role in rows]
    return "<p>" + t("Single-use invitation", "دعوت یک‌بارمصرف") + "</p>" + "".join(
        "<p>" + esc(line) + "</p>" for line in lines)


def destination(value, fallback):
    if re.fullmatch(r"/(?:en|fa|edit)/(?:[a-zA-Z0-9._-]+/)*", value) and ".." not in value:
        return value
    return fallback


def page(request, route):
    if not accounts.enabled() or "Authorization" in request.headers:
        return request.send(404, {})
    action = route.path.removeprefix("/account/").rstrip("/")
    if action and action not in ACTIONS:
        return request.send(404, {})
    fa = parse_qs(route.query).get("lang") == ["fa"]
    lang = "fa" if fa else "en"
    suffix = "?lang=fa" if fa else ""
    target = destination(parse_qs(route.query).get("next", [""])[0], "")
    def t(en, persian):
        return persian if fa else en

    session = cookie(request, SESSION)
    nonce = cookie(request, CSRF)
    setup = cookie(request, SETUP)
    headers = [("Content-Security-Policy", "default-src 'none'; style-src 'self'; form-action 'self'; "
                "base-uri 'none'; frame-ancestors 'none'")]
    error = ""
    codes = []
    if request.command == "POST":
        size = request.headers.get("Content-Length", "")
        if (request.headers.get("Transfer-Encoding") or len(request.headers.get_all("Content-Length", [])) != 1
                or len(request.headers.get_all("Origin", [])) != 1
                or not action or not size.isdecimal() or len(size) > 5 or not 0 < int(size) <= 16384
                or request.headers.get_content_type() != "application/x-www-form-urlencoded"
                or request.headers.get("Origin") != "https://" + request.headers["Host"]
                or not nonce):
            return request.send(403, {})
        try:
            values = parse_qs(request.rfile.read(int(size)).decode(), keep_blank_values=True,
                              strict_parsing=True, errors="strict", max_num_fields=12)
        except ValueError:
            return request.send(400, {})
        form = {k: v[0] for k, v in values.items() if len(v) == 1}
        if len(values) != len(form) or not hmac.compare_digest(
                form.pop("csrf", "").encode(), csrf(nonce, session, action).encode()):
            return request.send(403, {})
        target = destination(form.get("next", ""), "")
        if action == "signup" and setup and not form.get("invite"):
            form["invite"] = setup
        with accounts.connect(write=True) as db:
            result = ids.submit(db, action, form, session, request.client())
            if result and result[0]:
                persistent = db.execute("SELECT persistent FROM sessions WHERE digest=?",
                                        (ids.digest(result[0]),)).fetchone()[0]
        if result is None:
            if action == "confirm":
                return request.send(400, {})
            error = t("That didn’t work. Check your details. After repeated attempts, wait and try again.",
                      "انجام نشد. اطلاعات را بررسی کنید. پس از چند تلاش کمی صبر کنید و دوباره امتحان کنید.")
            if action in ("signup", "profile"):
                error = t("Check the invitation and field rules. Try a different pen name or profile address.",
                          "دعوت و ضوابط را بررسی کنید. نام قلمی یا نشانی نمایهٔ دیگری را امتحان کنید.")
                if action == "profile":
                    error = t("Check the pen name and remove links, addresses or private details.",
                              "نام قلمی را بررسی و پیوندها، نشانی‌ها و اطلاعات خصوصی را حذف کنید.")
                if not 2 <= len(form.get("name", "").strip()) <= 40:
                    error = t("Use 2–40 characters for your pen name.", "نام قلمی باید ۲ تا ۴۰ نویسه باشد.")
                elif action == "signup":
                    if not ids.valid_handle(ids.account_names.login_key(form.get("handle", ""))):
                        error = t("Check the profile address. Start with a letter and end with a letter or number.",
                                  "نشانی نمایه را بررسی کنید. با حرف شروع کنید و با حرف یا عدد تمام کنید.")
                    elif len(form.get("password", "")) < ids.MIN_PASSWORD:
                        error = t("The password is too short.", "رمز کوتاه است.")
        else:
            session, codes = result
            ttl = (ids.REMEMBER_TTL if persistent else None) if session else 0
            headers += [set_cookie(SESSION, session, ttl), set_cookie(SETUP, "", 0)]
            if not codes:
                headers.append(set_cookie(CSRF, "", 0))
                default = "/account/" + suffix if session else f"/{lang}/"
                return redirect(request, target or default, headers)
            nonce = ""
    if not re.fullmatch(r"[a-zA-Z0-9_-]{43}", nonce):
        nonce = ids.secret()
        headers.append(set_cookie(CSRF, nonce, 3600))
    user = auth.user_for_cookie(session)
    if not codes and not user and action not in ("signup", "recover", "login"):
        return redirect(request, "/account/login/" + suffix, headers)
    if user and action == "login" and not codes and not error:
        return redirect(request, "/account/" + suffix, headers)

    def link(path, label):
        return f'<a href="/account/{path}/{suffix}">{label}</a>'

    def field(name, label, kind="text", value="", attrs="", optional=False):
        required = "" if optional else " required"
        return (f'<label>{label}<input type="{kind}" name="{name}" value="{esc(value)}" '
                f'{attrs}{required}></label>')

    def form_html(path, content, button):
        if target:
            content += f'<input type="hidden" name="next" value="{esc(target)}">'
        return (f'<form method="post" action="/account/{path}/{suffix}">'
                f'<input type="hidden" name="csrf" value="{csrf(nonce, session, path)}">'
                f'{content}<button type="submit">{button}</button></form>')

    login = t("Sign in", "ورود")
    signup = t("Join OSOS", "پیوستن به اوسوس")
    recover = t("Forgot password?", "رمز را فراموش کرده‌اید؟")
    logout = t("Sign out", "خروج")
    everywhere = t("Sign out everywhere", "خروج از همهٔ دستگاه‌ها")
    delete = t("Delete account", "حذف حساب")
    change = t("Change password", "تغییر رمز")
    settings = t("Your account", "حساب شما")
    label = t("Profile address", "نشانی نمایه") if action == "signup" else t("Pen name or profile address", "نام قلمی یا نشانی نمایه")
    handle = field("handle", label, attrs='dir="auto" autocomplete="username" autocapitalize="none" maxlength="40"')
    pen = t("Pen name", "نام قلمی")
    current = field("current", t("Current password", "رمز کنونی"), "password", attrs='autocomplete="current-password"')
    new = field("password", t("New password", "رمز تازه") + t(" (minimum %d characters)", " (حداقل %d نویسه)") % ids.MIN_PASSWORD,
                "password", attrs=f'autocomplete="new-password" minlength="{ids.MIN_PASSWORD}" maxlength="256"')
    if codes:
        title = t("Save your recovery codes", "کدهای بازیابی را نگه دارید")
        body = '<p>' + t("Shown only once. Save these somewhere private. Using one replaces the whole set.",
                         "فقط یک بار نمایش داده می‌شوند. در جای امنی نگه دارید. استفاده از یک کد همهٔ آن‌ها را جایگزین می‌کند.") + '</p>'
        body += '<pre dir="ltr">' + "\n".join(codes) + '</pre>'
        if action == "signup":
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
                         t("Keep me signed in. Leave unchecked on shared devices.",
                           "مرا وارد نگه دار. در دستگاه مشترک این گزینه را انتخاب نکنید.") + '</label>', login)
        body += link("recover", recover) + " · " + link("signup", signup)
    elif action == "signup":
        title = signup
        invitation = field("invite", t("Invitation code", "کد دعوت"), attrs='autocomplete="off" dir="ltr"',
                           optional=ids.SIGNUP == "open" or bool(setup))
        if setup:
            invitation = invitation_info(setup, t) + (
                '<details><summary>' + t("Use a different code", "استفاده از کد دیگر") + '</summary>' + invitation + '</details>')
        info = t("Choose a pen name of 2–40 characters. Your public profile address is permanent. Use 3–32 lowercase English letters, numbers or hyphens, beginning with a letter. No email needed.",
                 "نام قلمی با ۲ تا ۴۰ نویسه انتخاب کنید. نشانی عمومی نمایه ثابت است. با حرف کوچک انگلیسی شروع کنید و از ۳ تا ۳۲ حرف کوچک انگلیسی، عدد یا خط تیره استفاده کنید. نیازی به ایمیل نیست.")
        warning = t("If identification could put you at risk, choose a name you use nowhere else. Your work and older profile versions stay public. Timing and writing style can identify you.",
                    "اگر شناسایی برایتان خطرناک است، نامی انتخاب کنید که جای دیگری به کار نمی‌برید. کار و نسخه‌های قبلی نمایه عمومی می‌مانند. زمان و سبک نوشتن می‌تواند شما را شناسایی کند.")
        body = form_html(action, invitation + f"<p>{info}</p><aside>{warning}</aside>" +
                         field("name", pen, attrs='minlength="2" maxlength="40" dir="auto"') + handle + new, signup)
        body += link("login", login) + f' · <a href="/{lang}/contribute/">' + t("Ask to join", "درخواست پیوستن") + '</a>'
    elif action == "recover":
        title = t("Reset password", "بازیابی رمز")
        body = '<p>' + t("Using one code signs you out everywhere and replaces all eight codes. Without a code, ask for a new invitation to start another account.",
                         "با یک کد از همهٔ دستگاه‌ها خارج می‌شوید و هر هشت کد عوض می‌شوند. بدون کد، برای حساب تازه درخواست دعوت کنید.") + '</p>'
        body += form_html(action, handle + field("code", t("Recovery code", "کد بازیابی"), attrs='autocomplete="off" dir="ltr"') + new, title)
        body += link("login", login)
    elif action == "password":
        title, body = change, form_html(action, current + new, change)
    elif action == "delete":
        title = delete
        warning = t("This permanently deletes access, recovery codes, email and profile text. Contributions stay. Earlier Git history and copies can still show your name.",
                    "دسترسی، کدها، ایمیل و متن نمایه برای همیشه حذف می‌شوند. مشارکت‌ها باقی می‌مانند. نامتان ممکن است در تاریخچهٔ گیت و نسخه‌های پیشین باقی بماند.")
        body = form_html(action, f"<p>{warning}</p>" + current +
                         '<label><input type="radio" name="credit" value="keep" required>' +
                         t("Keep my pen name on contributions", "نام مستعارم روی مشارکت‌ها بماند") +
                         '</label><label><input type="radio" name="credit" value="former" required>' +
                         t("Use “a former contributor”", "با عنوان «مشارکت‌کنندهٔ پیشین»") + '</label>', delete)
    elif action in ("logout", "everywhere"):
        title = logout if action == "logout" else everywhere
        body = form_html(action, "", title)
    else:
        title = settings
        with accounts.connect() as db:
            name, about, about_fa, email, dirty, listed = db.execute(
                "SELECT display_name,about,about_fa,email,dirty,listed FROM accounts WHERE id=?", (user["id"],)).fetchone()
            sessions = db.execute("SELECT count(*) FROM sessions WHERE uid=? AND expires>unixepoch()", (user["id"],)).fetchone()[0]
        body = '<p><bdi>' + esc(user["account"]) + '</bdi></p>'
        if user["test"]:
            body += '<strong>' + t("Test account", "حساب آزمایشی") + '</strong>'
        if dirty:
            body += '<p>' + t("Changes are waiting for the next profile export and site release.",
                              "تغییرات پس از انتقال نمایه و انتشار سایت دیده می‌شوند.") + '</p>'
        else:
            body += f'<a href="/{lang}/people/{user["account"]}/">' + t("Public profile", "نمایهٔ عمومی") + '</a>'
        fields = '<fieldset><legend>' + t("Public", "عمومی") + '</legend><p>' + t(
            "Anyone can read these fields. Older versions stay in public Git history, even after deletion. Leave out identifying details.",
            "این بخش برای همه خواندنی است. نسخه‌های قبلی حتی پس از حذف در تاریخچهٔ عمومی گیت باقی می‌مانند. از نوشتن اطلاعات شناسایی خودداری کنید.") + '</p>'
        fields += field("name", pen, value=name, attrs='dir="auto" minlength="2" maxlength="40"')
        for key, label, value, direction in (("about", t("About (English)", "درباره (انگلیسی)"), about, "ltr"),
                                             ("about_fa", t("About (Persian)", "درباره (فارسی)"), about_fa, "rtl")):
            fields += f'<label>{label}<textarea name="{key}" dir="{direction}" maxlength="600">{esc(value)}</textarea></label>'
        fields += '<label><input type="checkbox" name="unlisted" value="yes"' + ('' if listed else ' checked') + '>' + t(
            "Hide me from the people list. My profile and credits stay public.",
            "مرا در فهرست افراد نشان نده. نمایه و نامم در مشارکت‌ها عمومی می‌ماند.") + '</label></fieldset>'
        private = '<fieldset class="private"><legend>' + t("Private", "خصوصی") + '</legend><p>' + t(
            "Signed-in sessions (including this one)", "نشست‌های فعال (شامل این نشست)") + f' · {sessions}</p>'
        if ids.EMAIL:
            private += field("email", t("Private notification email (optional)", "ایمیل خصوصی اعلان‌ها (اختیاری)"),
                            "email", email or "", optional=True)
        private += '</fieldset>'
        body += form_html("profile", fields + private, t("Save profile", "ذخیرهٔ نمایه"))
        body += link("password", change) + " · " + link("delete", delete)
        body += form_html("logout", "", logout) + form_html("everywhere", "", everywhere)

    message = f'<p role="alert">{error}</p>' if error else ""
    navigation = "".join(f'<a href="/{lang}/{path}/">{label}</a>' for path, label in [
        ("learn", t("Learn", "یادگیری")), ("papers", t("Papers", "مقاله‌ها")), ("people", t("People", "افراد"))])
    markup = f"""<!doctype html><html lang="{lang}" dir="{t('ltr','rtl')}"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · OSOS</title><link rel="stylesheet" href="/account/style.css"></head>
<body><header><a href="/{lang}/">OSOS</a>{navigation}<a href="?lang={t('fa','en')}">{t('فارسی','English')}</a></header>
<main><h1>{title}</h1>{message}{body}</main></body></html>"""
    request.send(400 if error else 200, markup.encode(), "text/html; charset=utf-8", headers)
