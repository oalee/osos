#!/usr/bin/env python3
"""On the generated record pages, "the author" in the text becomes a link to the author's profile in the Explorer (docs/DESIGN-2026-12-12-CONTRIBUTE.md 7.1).

  author_links.py DIST     rewrite DIST/en/decisions/index.html and DIST/en/records/**/index.html in place; the Markdown source is never touched.
The person is read from DIST/api/graph-views.json (the record marked author); no name is written here. Text inside links, scripts, styles, code, headings of the page head
and attributes is left alone, so no link is ever nested in another. Safe to run twice.
"""
import glob, json, os, re, sys

SKIP = {"a", "script", "style", "code", "pre", "title", "head", "button", "textarea"}
TAG = re.compile(r"<(/?)([a-zA-Z][a-zA-Z0-9]*)\b[^>]*?(/?)>|<!--.*?-->", re.S)
PHRASE = re.compile(r"\bthe author(?!&#39;s own)\b", re.I)


def rewrite(html, href):
    out, pos, stack = [], 0, []
    for m in TAG.finditer(html):
        chunk = html[pos:m.start()]
        if chunk and not stack:
            chunk = PHRASE.sub(lambda x: '<a class="author-link" href="%s">%s</a>' % (href, x.group(0)), chunk)
        out.append(chunk); out.append(m.group(0)); pos = m.end()
        if not m.group(2):
            continue
        name = m.group(2).lower()
        if name in SKIP and not m.group(3):
            if m.group(1):
                if name in stack:
                    del stack[len(stack) - 1 - stack[::-1].index(name):]
            else:
                stack.append(name)
    out.append(html[pos:] if stack else PHRASE.sub(lambda x: '<a class="author-link" href="%s">%s</a>' % (href, x.group(0)), html[pos:]))
    return "".join(out)


def main(dist):
    try:
        g = json.load(open(os.path.join(dist, "api", "graph-views.json"), encoding="utf-8"))
    except (OSError, ValueError):
        print("author_links: no graph, nothing done"); return
    who = next((n for n in g["nodes"] if n["kind"] == "person" and n.get("author")), None)
    if not who:
        print("author_links: no author record, nothing done"); return
    href = "/explore/#/people/" + who["id"][7:]
    files = [os.path.join(dist, "en", "decisions", "index.html")] + glob.glob(os.path.join(dist, "en", "records", "**", "index.html"), recursive=True)
    n = 0
    for f in files:
        if not os.path.isfile(f):
            continue
        s = open(f, encoding="utf-8").read()
        t = rewrite(s, href)
        if t != s:
            open(f, "w", encoding="utf-8").write(t); n += 1
    print("author_links: %d pages" % n)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "site/_build/staging/html")
