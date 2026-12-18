#!/usr/bin/env python3
"""Post-build step for the multilingual site (Python standard library only).

mystmd's book theme writes <html lang="en"> for every page and has no hreflang or language
switch. After the per-language builds are merged into DIST (DIST/en/..., DIST/fa/...) this:
  1. sets <html lang dir> for each page (fa -> rtl),
  2. adds <link rel="alternate" hreflang> for every language that has the same page, plus x-default,
  3. loads /assets/i18n.css and /assets/i18n.js (RTL fixes, same-page language switch),
  4. writes the root index.html (Accept-Language / remembered choice, default /en/),
  5. replaces mystmd's placeholder host (http://pre.render) by SITE_URL, writes per-language sitemaps with
     absolute URLs and hreflang alternates, a sitemap index and robots.txt,
  6. writes redirect stubs from the old single-language URLs (/how-it-works/ -> /en/how-it-works/, or /fa/...
     by remembered/browser language) and from the old Farsi slugs (osos-explainer-fa, osos-overview-fa).
SITE_URL (default https://ososcience.duckdns.org) is the public origin used in hreflang, sitemaps and canonical URLs.

  python3 postbuild.py DIST
"""
import os, re, sys

LANGS = {"en": "ltr", "fa": "rtl"}
DEFAULT = "en"
# K8: Persian pages of the project pages that do not exist as /fa/projects/SLUG/ yet: the address answers with a redirect, not a 404
FA_PROJECT_REDIRECTS = {"wlf-propaganda": "/fa/wlf-propaganda/"}
OLD_SLUGS = {"fa": {"osos-explainer-fa": "osos-explainer", "osos-overview-fa": "osos-overview"}}
SITE_URL = os.environ.get("SITE_URL", "https://ososcience.duckdns.org").rstrip("/")
RESERVED = {"en", "fa", "learn", "assets", "provenance-files"}


def redirect_page(url, title=None):
    lang = "fa" if url.startswith("/fa/") else DEFAULT
    title = title or ("رفتن به صفحهٔ جدید" if lang == "fa" else "Redirect")
    return ('<!DOCTYPE html><html lang="%s" dir="%s"><head><meta charset="utf-8"><meta name="robots" content="noindex, nofollow"><title>%s</title>'
            '<meta http-equiv="refresh" content="0;url=%s"><link rel="canonical" href="%s"></head>'
            '<body><a href="%s">%s</a></body></html>' % (lang, LANGS[lang], title, url, url, url, url))


def choose_page(rest):
    """Static redirect: remembered or browser language, default English."""
    return ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="robots" content="noindex, nofollow"><title>OSOS</title>'
            '<link rel="canonical" href="%(u)s/en/%(r)s">'
            '<script>(function(){var l="en",s=null;try{s=localStorage.getItem("osos-lang")}catch(e){}'
            'var n=(navigator.languages&&navigator.languages[0])||navigator.language||"";'
            'if(s==="fa"||s==="en")l=s;else if(n.toLowerCase().indexOf("fa")===0)l="fa";'
            'location.replace("/"+l+"/%(r)s"+location.hash)})()</script>'
            '<noscript><meta http-equiv="refresh" content="0;url=/en/%(r)s"></noscript></head>'
            '<body><a href="/en/%(r)s">English</a> · <a href="/fa/%(r)s" lang="fa">فارسی</a></body></html>'
            % {"u": SITE_URL, "r": rest})


def sitemaps(dist):
    def pages(lang):
        out = []
        base = os.path.join(dist, lang)
        for root, _, files in os.walk(base):
            if "index.html" in files and "_assets" not in root and "_public" not in root:
                out.append(os.path.relpath(root, base).replace(".", "") if root != base else "")
        return sorted(out)
    for lang in LANGS:
        for junk in ("sitemap.xml", "robots.txt", "sitemap_style.xsl"):
            p = os.path.join(dist, lang, junk)
            if os.path.exists(p):
                os.remove(p)
        rows = []
        for rest in pages(lang):
            tail = "/" + rest + "/" if rest else "/"
            alts = "".join('<xhtml:link rel="alternate" hreflang="%s" href="%s/%s%s"/>' % (l, SITE_URL, l, tail)
                           for l in LANGS if os.path.exists(os.path.join(dist, l, rest, "index.html")))
            alts += '<xhtml:link rel="alternate" hreflang="x-default" href="%s/%s%s"/>' % (SITE_URL, DEFAULT, tail)
            rows.append("<url><loc>%s/%s%s</loc>%s</url>" % (SITE_URL, lang, tail, alts))
        open(os.path.join(dist, lang, "sitemap.xml"), "w", encoding="utf-8").write(
            '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(rows) + "\n</urlset>\n")
    open(os.path.join(dist, "sitemap.xml"), "w", encoding="utf-8").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join("<sitemap><loc>%s/%s/sitemap.xml</loc></sitemap>\n" % (SITE_URL, l) for l in LANGS) + "</sitemapindex>\n")
    open(os.path.join(dist, "robots.txt"), "w").write("User-agent: *\nDisallow: /\nDisallow: /explore/\nDisallow: /api/\n")


def main(dist):
    for lang, d in LANGS.items():
        base = os.path.join(dist, lang)
        for root, _, files in os.walk(base):
            for f in files:
                if not f.endswith(".html"):
                    continue
                path = os.path.join(root, f)
                rel = os.path.relpath(path, base)                     # how-it-works/index.html
                url_rest = "/" + ("" if rel == "index.html" else re.sub(r"index\.html$", "", rel))
                html = open(path, encoding="utf-8").read()
                html = re.sub(r"<html\b[^>]*>", '<html lang="%s" dir="%s">' % (lang, d), html, count=1)
                alts = []
                for l in LANGS:
                    if os.path.exists(os.path.join(dist, l, rel)):
                        alts.append('<link rel="alternate" hreflang="%s" href="%s/%s%s">' % (l, SITE_URL, l, url_rest))
                        if l == DEFAULT:
                            alts.append('<link rel="alternate" hreflang="x-default" href="%s/%s%s">' % (SITE_URL, l, url_rest))
                extra = '<meta name="robots" content="noindex, nofollow">' + "".join(alts) + ('<link rel="stylesheet" href="/assets/i18n.css">'
                                         '<script defer src="/assets/i18n.js"></script>')
                html = html.replace("</head>", extra + "</head>", 1).replace("http://pre.render", SITE_URL + "/" + lang)
                open(path, "w", encoding="utf-8").write(html)
    for lang in LANGS:                      # same placeholder inside the per-page JSON files
        for root, _, files in os.walk(os.path.join(dist, lang)):
            for f in files:
                if f.endswith(".json"):
                    p = os.path.join(root, f)
                    t = open(p, encoding="utf-8").read()
                    if "pre.render" in t:
                        open(p, "w", encoding="utf-8").write(t.replace("http://pre.render", SITE_URL + "/" + lang))
    sitemaps(dist)
    root_html = ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>OSOS</title>'
                 '<meta name="robots" content="noindex, nofollow">'
                 '<meta name="viewport" content="width=device-width, initial-scale=1">'
                 '<link rel="alternate" hreflang="en" href="%(u)s/en/"><link rel="alternate" hreflang="fa" href="%(u)s/fa/">'
                 '<link rel="alternate" hreflang="x-default" href="%(u)s/en/">'
                 '<script>(function(){var l="en",s=null;try{s=localStorage.getItem("osos-lang")}catch(e){}'
                 'var n=(navigator.languages&&navigator.languages[0])||navigator.language||"";'
                 'if(s==="fa"||s==="en")l=s;else if(n.toLowerCase().indexOf("fa")===0)l="fa";'
                 'location.replace("/"+l+"/"+location.search+location.hash)})()</script>'
                 '<noscript><meta http-equiv="refresh" content="0;url=/en/"></noscript></head>'
                 '<body><p><a href="/en/">English</a> · <a href="/fa/" lang="fa">فارسی</a></p></body></html>') % {"u": SITE_URL}
    open(os.path.join(dist, "index.html"), "w", encoding="utf-8").write(root_html)
    slugs = sorted(d for d in os.listdir(os.path.join(dist, DEFAULT))
                   if os.path.isfile(os.path.join(dist, DEFAULT, d, "index.html")) and d not in RESERVED)
    for slug in slugs:                      # old single-language URLs
        os.makedirs(os.path.join(dist, slug), exist_ok=True)
        open(os.path.join(dist, slug, "index.html"), "w", encoding="utf-8").write(choose_page(slug + "/"))
    for lang, m in OLD_SLUGS.items():
        for old, new in m.items():
            p = os.path.join(dist, lang, old)
            os.makedirs(p, exist_ok=True)
            open(os.path.join(p, "index.html"), "w", encoding="utf-8").write(redirect_page("/%s/%s/" % (lang, new)))
    for slug, target in FA_PROJECT_REDIRECTS.items():
        p = os.path.join(dist, "fa", "projects", slug)
        if not os.path.isfile(os.path.join(p, "index.html")):   # the project pages are written by later build hooks, so their existence is not checked here
            os.makedirs(p, exist_ok=True)
            open(os.path.join(p, "index.html"), "w", encoding="utf-8").write(redirect_page(target))


if __name__ == "__main__":
    main(sys.argv[1])
