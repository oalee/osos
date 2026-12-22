"""Introduce the founder once in English page prose at shared shell injection."""
from html import escape
from html.parser import HTMLParser
import re

from field import profile_name


class FirstMention(HTMLParser):
    # Preserve the original markup (including scripts and entity spelling).
    skip = {'head', 'script', 'style', 'template', 'pre', 'code', 'blockquote',
            'q', 'a', 'button', 'textarea', 'title', 'option', 'svg'}
    depth = 0
    position = None

    def handle_starttag(self, tag, attrs):
        if tag in self.skip:
            self.depth += 1

    def handle_endtag(self, tag):
        if tag in self.skip:
            self.depth = max(0, self.depth - 1)

    def handle_data(self, data):
        if self.depth or self.position:
            return
        match = re.search(r'\b[Tt]he founder\b(?! of | \()', data)
        if match:
            line, col = self.getpos()
            self.position = line, col + match.end()


def introduce_founder(html, path):
    if (not path.startswith('/en/') or path in ('/en/', '/en/index.html')
            or 'the founder' not in html.lower() or re.search(r'[Tt]he founder \(', html)):
        return html
    parser = FirstMention(convert_charrefs=False)
    parser.feed(html)
    parser.close()
    if not parser.position:
        return html
    line, col = parser.position
    offset = sum(map(len, html.splitlines(True)[:line - 1])) + col
    name = escape(profile_name())
    link = f' (<a href="/en/people/maintainer/"><bdi>{name}</bdi></a>)'
    return html[:offset] + link + html[offset:]
