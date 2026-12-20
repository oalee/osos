"""Static design trials. The page owns its routes, translated copy and markup."""
from html import escape
import re
from urllib.parse import urlencode

if __package__:
    from .contribution_door import live_kinds
else:
    from contribution_door import live_kinds


WORDS = {
    "en": ("Design trial", "Try another design", "Which do you prefer? Leave a note"),
    "fa": ("طرح آزمایشی", "طرح دیگری را امتحان کنید", "کدام را ترجیح می‌دهید؟ یادداشت بگذارید"),
}


def pages(base, lang, designs, render, *, default=None, chosen_labels=None):
    """Yield (URL, HTML) for the ordinary page and each named trial.

    designs maps public slugs to localized (title, one-line description) pairs.
    render(name, url) returns a complete document, with a <main> and </head>.
    A normal indexable page uses a None key. A prototype may set default to
    one of its named trials, so even the base URL is marked as a trial.
    chosen_labels names adopted views and keeps the base route stable after a trial.
    """
    if not re.fullmatch(r"/" + lang + r"/(?:[a-z0-9][a-z0-9-]*/)*", base):
        raise ValueError("Expected a localized page directory")
    if default not in designs or (default and None in designs):
        raise ValueError("Provide one default design")
    routes = {}
    for key in designs:
        if key is not None and not re.fullmatch(r"[a-z0-9][a-z0-9-]*", key):
            raise ValueError("Invalid design slug")
        routes[key] = base + "design/" + key + "/" if key else base
    trial, switch, note = WORDS[lang]
    notes = "preference" in live_kinds() and "wlf" not in base
    for url, current in [(base, default)] + [(u, k) for k, u in routes.items() if k]:
        doc = render(current, url)
        main = re.search(r"<main\b[^>]*>", doc)
        if not main or "</head>" not in doc:
            raise ValueError("Missing page template anchors")
        title = escape(designs[current][0])
        links = []
        for key, (label, description) in designs.items():
            active = ' aria-current="page"' if key == current else ""
            links.append(f'<a href="{routes[key]}" data-design="{key or ""}"{active}>'
                         f'<strong>{escape(label)}</strong><span>{escape(description)}</span></a>')
        if notes:
            query = urlencode(dict(lang=lang, do="preference", on=routes[current]))
            links.append(f'<a href="/say?note&amp;{escape(query)}">{note}</a>')
        label = f"{trial} · {title}" if current else title
        fixed = ' data-fixed-default' if chosen_labels else ''
        page_title = f"{title} · {trial}"
        if chosen_labels and current in chosen_labels:
            label = page_title = escape(chosen_labels[current])
        control = (f'<details class="ob-design" data-base="{base}"{fixed}>'
                   f'<summary><strong>{label}</strong> <span>{switch}</span></summary>'
                   f'<nav class="ob-designs" aria-label="{switch}">{"".join(links)}</nav></details>')
        doc = doc[:main.end()] + control + doc[main.end():]
        if current:
            if 'name="robots" content="noindex"' not in doc:
                doc = doc.replace("</head>", '<meta name="robots" content="noindex">\n</head>', 1)
            doc = doc.replace("</title>", f" · {page_title}</title>", 1)
        yield url, doc
