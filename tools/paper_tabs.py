"""Shared, script-free navigation for project and paper views."""
from html import escape


def render(label, items, active, *, paper=None, counts=None, fa=False):
    key_attr = f' data-repo="{escape(paper)}"' if paper else ''
    links = []
    for key, name, url in items:
        current = ' aria-current="page"' if key == active else ''
        badge = ''
        if counts and key in counts:
            value = str(counts[key])
            if fa:
                value = value.translate(str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹'))
            badge = f' <bdi>{value}</bdi>'
        links.append(f'<a data-tab="{key}" href="{escape(url)}"{current}>{escape(name)}{badge}</a>')
    return f'<nav class="pw-tabs"{key_attr} aria-label="{label}">' + ''.join(links) + '</nav>'
