"""English profile projections of the sourced time graph. AI draft, not reviewed by a person."""
from collections import defaultdict
from html import escape as e

if __package__:
    from . import time_view as tv
else:
    import time_view as tv


def sections(d, lang):
    """Return one chronological list per credited person, keeping edge direction and uncertainty."""
    words = d["words"][lang]
    by = {m["id"]: m for m in d["moments"] if lang in tv.languages(m)}
    edges = defaultdict(list)
    for edge in d["links"]:
        if lang in tv.languages(edge):
            edges[edge["from"]].append(edge)
            edges[edge["to"]].append(edge)

    def link(m):
        return f'<a href="/{lang}/{tv.SLUG}/#m-{e(m["id"])}">{e(m["short"][lang])}</a>'

    def relation(m, edge):
        def label(key):
            other = by[edge[key]]
            return e(m["short"][lang]) if other is m else link(other)
        text = e(words["verb_" + edge["kind"]]).format(a=label("from"), b=label("to"))
        if edge.get("disputed"):
            text += f' ({e(words["disputed"])})'
        return f'<li>{text}</li>'

    rows = defaultdict(list)
    for m in sorted(by.values(), key=lambda x: (x["year"] is None, x["year"], x["id"])):
        date = tv.when(lang, words, m) if m["year"] is not None else words["unknown_h"]
        related = "".join(relation(m, edge) for edge in edges[m["id"]])
        sources = [d["sources"][key] for key in m["src"]]
        refs = " · ".join(f'<a href="{e(s["url"])}">{e(s["label"])}</a>' for s in sources)
        for slug in tv.credits(m):
            detail = ""
            if slug in d["profile_names"]:
                who = m["who"][lang]
                credit = "" if who == d["profile_names"][slug][lang] else f'<p><strong>{e(who)}</strong></p>'
                detail = (f'{credit}<p>{e(m["what"][lang])}</p>'
                          f'<p>{e(m["why"][lang])}</p><p class="psrc">{e(words["sources"])} · {refs}</p>')
            rows[slug].append(f'<li><p class="pyear">{e(date)}</p><h3>{link(m)}</h3>{detail}'
                              + (f'<ul>{related}</ul>' if related else '') + '</li>')
    return {slug: f'<section class="psec"><h2>{e(words["title"])}</h2>'
                  f'<ol class="pmoments">{"".join(parts)}</ol></section>'
            for slug, parts in rows.items()}
