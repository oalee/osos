"""Small server-rendered account pages. No third-party assets, storage or scripts."""
import hmac
from html import escape as esc
from http.cookies import SimpleCookie
import json
import re
from urllib.parse import parse_qs

import accounts
import auth
import identity as ids

SESSION = "__Host-osos_session"
CSRF = "__Host-osos_form"
SETUP = "__Host-osos_setup"
ACTIONS = {"login", "signup", "recover", "profile", "password", "delete", "logout", "everywhere"}


def cookie(request, key):
    value = SimpleCookie(request.headers.get("Cookie", "")).get(key)
    return value.value if value else ""


def set_cookie(key, value, ttl):
    return "Set-Cookie", f"{key}={value}; Path=/; Max-Age={ttl}; Secure; HttpOnly; SameSite=Lax"


def redirect(request, url, headers=()):
    return request.send(303, b"", "text/plain", [("Location", url), *headers])


def begin(request, code):
    """Keep setup codes out of form HTML, subsequent URLs and referrers."""
    return redirect(request, "/account/signup/", [set_cookie(SETUP, code, 900)])


def csrf(key, session, action):
    return hmac.digest(key.encode(), (action + "|" + session).encode(), "sha256").hex()


def me(request):
    if "Authorization" in request.headers:
        return request.send(403, {})
    user = auth.user_for_cookie(cookie(request, SESSION))
    if not user or not user.get("account"):
        return request.send(200, {"signed_in": False})
    return request.send(200, dict(signed_in=True, handle=user["account"], display_name=user["name"],
                                  test_account=user["test"]))


def page(request, route):
    if not accounts.enabled() or "Authorization" in request.headers:
        return request.send(404, {})
    action = route.path.removeprefix("/account/").rstrip("/")
    if action and action not in ACTIONS:
        return request.send(404, {})
    fa = parse_qs(route.query).get("lang") == ["fa"]
    lang = "fa" if fa else "en"
    suffix = "?lang=fa" if fa else ""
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
        if (not action or not size.isdecimal() or len(size) > 5 or not 0 < int(size) <= 16384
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
        if action == "signup" and setup and not form.get("invite"):
            form["invite"] = setup
        with accounts.connect(write=True) as db:
            result = ids.submit(db, action, form, session, request.client())
        if result is None:
            error = t("That didn’t work. Check your details or try again later.",
                      "انجام نشد. اطلاعات را بررسی کنید یا بعداً دوباره تلاش کنید.")
        else:
            session, codes = result
            headers += [set_cookie(SESSION, session, ids.TTL if session else 0),
                        set_cookie(CSRF, "", 0), set_cookie(SETUP, "", 0)]
            if not codes:
                return redirect(request, "/account/" + suffix if session else f"/{lang}/", headers)
    if not re.fullmatch(r"[a-zA-Z0-9_-]{43}", nonce):
        nonce = ids.secret()
        headers.append(set_cookie(CSRF, nonce, 3600))
    user = auth.user_for_cookie(session)
    if not user and action not in ("signup", "recover", "login"):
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
        return (f'<form method="post" action="/account/{path}/{suffix}">'
                f'<input type="hidden" name="csrf" value="{csrf(nonce, session, path)}">'
                f'{content}<button type="submit">{button}</button></form>')

    login = t("Sign in", "ورود")
    signup = t("Create account", "ساخت حساب")
    recover = t("Forgot password?", "رمز را فراموش کرده‌اید؟")
    logout = t("Sign out", "خروج")
    everywhere = t("Sign out everywhere", "خروج از همهٔ دستگاه‌ها")
    delete = t("Delete account", "حذف حساب")
    change = t("Change password", "تغییر رمز")
    settings = t("Your account", "حساب شما")
    handle = field("handle", t("Handle", "شناسه"), attrs='dir="ltr" autocomplete="username" autocapitalize="none" maxlength="32"')
    pen = t("Public pen name", "نام مستعار عمومی")
    current = field("current", t("Current password", "رمز کنونی"), "password", attrs='autocomplete="current-password"')
    new = field("password", t("New password", "رمز تازه") + t(" (minimum %d characters)", " (حداقل %d نویسه)") % ids.MIN_PASSWORD,
                "password", attrs=f'autocomplete="new-password" minlength="{ids.MIN_PASSWORD}" maxlength="256"')
    if codes:
        title = t("Save your recovery codes", "کدهای بازیابی را نگه دارید")
        body = '<p>' + t("Shown only once. Save these somewhere private. Using one replaces the whole set.",
                         "فقط یک بار نمایش داده می‌شوند. در جای امنی نگه دارید. استفاده از یک کد همهٔ آن‌ها را جایگزین می‌کند.") + '</p>'
        body += '<pre dir="ltr">' + "\n".join(codes) + '</pre>'
        body += f'<a href="/account/{suffix}">{settings}</a> · <a href="/edit/">{t("Open editor","ویرایشگر")}</a>'
    elif action == "login":
        title = login
        body = form_html(action, handle + field("password", t("Password", "رمز"), "password",
                                                attrs='autocomplete="current-password"'), login)
        body += link("recover", recover) + " · " + link("signup", signup)
    elif action == "signup":
        title = signup
        invitation = field("invite", t("Invitation code", "کد دعوت"), attrs='autocomplete="off" dir="ltr"',
                           optional=ids.SIGNUP == "open" or bool(setup))
        if setup:
            invitation = '<p>' + t("Invitation link received.", "پیوند دعوت دریافت شد.") + '</p>' + (
                '<details><summary>' + t("Use a different code", "استفاده از کد دیگر") + '</summary>' + invitation + '</details>')
        info = t("Your handle and pen name are public across OSOS. Use 3–32 lowercase English letters, numbers or hyphens for the handle. Start with a letter. No email needed.",
                 "شناسه و نام مستعار شما در سراسر اوسوس عمومی است. شناسه را با حرف کوچک انگلیسی شروع کنید و از ۳ تا ۳۲ حرف کوچک انگلیسی، عدد یا خط تیره استفاده کنید. نیازی به ایمیل نیست.")
        body = form_html(action, invitation + f"<p>{info}</p>" + handle + field("name", pen, attrs='maxlength="60" dir="auto"') + new, signup)
        body += link("login", login)
    elif action == "recover":
        title = t("Reset password", "بازیابی رمز")
        body = form_html(action, handle + field("code", t("Recovery code", "کد بازیابی"), attrs='autocomplete="off" dir="ltr"') + new, title)
        body += link("login", login)
    elif action == "password":
        title, body = change, form_html(action, current + new, change)
    elif action == "delete":
        title = delete
        warning = t("This permanently closes your account. Earlier Git history and copies can still show your name.",
                    "حساب برای همیشه بسته می‌شود. نامتان ممکن است در تاریخچهٔ گیت و نسخه‌های پیشین باقی بماند.")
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
            name, about, about_fa, projects, email, dirty = db.execute(
                "SELECT display_name,about,about_fa,projects,email,dirty FROM accounts WHERE id=?", (user["id"],)).fetchone()
        body = '<p><bdi>' + esc(user["account"]) + '</bdi></p>'
        if user["test"]:
            body += '<strong>' + t("Test account", "حساب آزمایشی") + '</strong>'
        if dirty:
            body += '<p>' + t("Changes are waiting for the next profile export and site release.",
                              "تغییرات پس از انتقال نمایه و انتشار سایت دیده می‌شوند.") + '</p>'
        else:
            body += f'<a href="/{lang}/people/{user["account"]}/">' + t("Public profile", "نمایهٔ عمومی") + '</a>'
        fields = field("name", pen, value=name, attrs='dir="auto" maxlength="60"')
        for key, label, value, direction in (("about", t("About (English)", "درباره (انگلیسی)"), about, "ltr"),
                                             ("about_fa", t("About (Persian)", "درباره (فارسی)"), about_fa, "rtl")):
            fields += f'<label>{label}<textarea name="{key}" dir="{direction}" maxlength="600">{esc(value)}</textarea></label>'
        fields += field("projects", t("Public projects (space-separated slugs)", "پروژه‌های عمومی (نامک‌ها با فاصله)"),
                        value=" ".join(json.loads(projects)), attrs='dir="ltr"', optional=True)
        if ids.EMAIL:
            fields += field("email", t("Private notification email (optional)", "ایمیل خصوصی اعلان‌ها (اختیاری)"),
                            "email", email or "", optional=True)
        body += form_html("profile", fields, t("Save profile", "ذخیرهٔ نمایه"))
        body += link("password", change) + " · " + link("delete", delete)
        body += form_html("logout", "", logout) + form_html("everywhere", "", everywhere)

    message = f'<p role="alert">{error}</p>' if error else ""
    markup = f"""<!doctype html><html lang="{lang}" dir="{t('ltr','rtl')}"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · OSOS</title><link rel="stylesheet" href="/account/style.css"></head>
<body><header><a href="/{lang}/">OSOS</a> · <a href="?lang={t('fa','en')}">{t('فارسی','English')}</a></header>
<main><h1>{title}</h1>{message}{body}</main></body></html>"""
    request.send(400 if error else 200, markup.encode(), "text/html; charset=utf-8", headers)
