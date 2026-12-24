"""Shared navigation for the main build and for pages generated after it."""
import json
import os
import re

import yaml


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STYLE = '<link rel="stylesheet" href="/assets/osos-topbar.css">'
SCRIPT = '<script src="/assets/osos-topbar.js" defer></script>'
TAG = STYLE + SCRIPT
DOORS_TAG = '<link rel="stylesheet" href="/assets/osos-doors.css"><script src="/assets/osos-doors.js" defer></script>'


# Run before blocking styles and the deferred navigation, including on pages
# without their own theme picker. Storage may be disabled in private windows.
THEME = """<script id="osos-theme-init">(function(){
var t;
try{t=localStorage.getItem('osos.theme')}catch(e){}
if(t!=='light'&&t!=='dark')t=matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light';
document.documentElement.dataset.theme=t;
})();</script>
<style>@media screen{html[data-theme=dark]{color-scheme:dark;background:#14171a}
html[data-theme=light]{color-scheme:light}}</style>"""


def with_theme(page):
    if 'id="osos-theme-init"' in page:
        return page
    # Leave the encoding declaration at the beginning of the document.
    return re.sub(r'<head\b[^>]*>(?:\s*<meta\s+charset=[^>]+>)?', lambda m: m[0] + THEME,
                  page, count=1, flags=re.I)


def nav_data(lang, dist=None):
    """The doors, Add and the Status link from site/map/views.yml, for shell/topbar.js.
    On a Farsi page a door goes to /fa/... where that page exists."""
    with open(os.path.join(ROOT, "site", "map", "views.yml"), encoding="utf-8") as f:
        v = yaml.safe_load(f) or {}
    def one(e):
        t = e["target"]
        if lang == "fa" and dist and t.startswith("/en/") and os.path.exists(os.path.join(dist, "fa", t[4:].split("#")[0], "index.html")):
            t = "/fa/" + t[4:]
        r = {"id": e.get("id"), "label": e.get("label_fa") if lang == "fa" and e.get("label_fa") else e["label"], "target": t, "match": e.get("match", [])}
        if e.get("label_fa"):
            r["label_fa"] = e["label_fa"]               # the Explorer shows it when its address says ?lang=fa
        note = (e.get("note_fa") if lang == "fa" else None) or e.get("note")   # the small honest label under the word (state: partial, invite)
        if note:
            r["note"] = note
        if e.get("state"):
            r["state"] = e["state"]
        return r
    data = {"doors": [one(d) for d in v.get("doors") or []], "add": one(v["add"]) if v.get("add") and v.get("show_add") else None,
            "contribute": one(v["contribute"]) if v.get("contribute") else None,
            "status": one(v["status_link"]) if v.get("status_link") else None}
    data["pinContribute"] = True
    if lang == "en" and os.getenv("OSOS_STANDALONE_INDEXES") == "1":
        data["standaloneIndexes"] = True
    if lang == "en" and os.getenv("OSOS_ACCOUNT_THEME") == "1":
        data["accountTheme"] = True
    return data


def nav(lang, dist=None):
    return nav_tag(nav_data(lang, dist))


def nav_tag(data):
    return '<script>window.OSOS_NAV=%s</script>' % json.dumps(data, ensure_ascii=False).replace("</", "<\\/")


def fallback(lang):
    sign_in = ('<noscript id="account-noscript"><a href="/account/?lang=fa">ورود</a></noscript>'
               if lang == "fa" else '<noscript id="account-noscript"><a href="/account/">Sign in</a></noscript>')
    sign_in += ('<noscript><a href="/fa/search/">جست‌وجو</a></noscript>' if lang == "fa"
                else '<noscript><a href="/en/search/">Search</a></noscript>')
    return sign_in
