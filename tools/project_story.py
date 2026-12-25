#!/usr/bin/env python3
"""The story of a project on its page: site/projects/<slug>/story.yml -> HTML (docs/PLAN-2026-12-11-OSOS-PAGE.md). AI draft.

  project_story.py <slug> [DIST]     print the story HTML of one project (empty when it has no story.yml)

A story is a list of sections, each with a `kind`; this file names kinds, never a project, a page or an idea:
  statement  one large sentence                    contrast  the same steps in rows, lit where a row shows them
  text       a paragraph                           pairs     ask -> answer rows with a state and links
  flow       numbered steps joined by a line       ideas     a tree: vision -> areas -> lead ideas (DIST/api/ideas.json)
  standing   one square per feature, by group, counted from a Markdown table named in the data
  ways       a few ways to take part, one link each
Every section may carry `text`, `quote` (the author's words), `expert` and `sources` (shown only with the page's one switch).
A section whose data is missing is not drawn. Stdlib + PyYAML."""
import html, json, os, re, sys
import yaml
import brand

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E = html.escape
STATES = {"built": "Works", "partial": "Partly", "planned": "Planned", "idea": "Idea"}   # order = order of the key


def load(slug):
    p = os.path.join(ROOT, "site/projects", slug, "story.yml")
    if not os.path.exists(p):
        return None
    d = brand.expand(yaml.safe_load(open(p, encoding="utf-8"))) or {}
    return d if d.get("sections") else None


def link(l, cls=""):
    return '<a%s href="%s">%s</a>' % (' class="%s"' % cls if cls else "", E(l["url"]), E(l["label"]))


def chip(state, note=None):
    if state not in STATES:
        return ""
    return '<span class="st-chip st-%s">%s</span>%s' % (state, STATES[state], ' <span class="st-cn">%s</span>' % E(note) if note else "")


def quote(q, src):
    if not q:
        return ""
    by = "The author" + (", " + E(q["date"]) if q.get("date") else "")
    if src:
        by += ' · from %s, spelling tidied' % link(src)
    return '<blockquote class="st-q"><p>“%s”</p><footer>%s</footer></blockquote>' % (E(q["text"]), by)


def expert(s):
    if not s.get("expert") and not s.get("sources"):
        return ""
    src = ""
    if s.get("sources"):
        src = '<p class="st-src">Sources: ' + " · ".join(link(x) for x in s["sources"]) + "</p>"
    return '<div class="xp st-x">%s%s</div>' % ('<p>%s</p>' % E(s["expert"]) if s.get("expert") else "", src)


# ---- kinds: each returns the inner HTML of its section, or "" when there is nothing to draw

def k_statement(s, ctx):
    return " " if s.get("statement") else ""   # the sentence itself is a shared part: any section may open with one


def k_text(s, ctx):
    return " "   # only the shared parts (text, quote, expert)


def k_contrast(s, ctx):
    steps, rows = s.get("steps") or [], s.get("rows") or []
    if not steps or not rows:
        return ""
    h = ['<div class="st-con" role="group" aria-label="%s">' % E(s["title"])]
    for r in rows:
        on = set(steps) if r.get("shows") == "all" else set(r.get("shows") or [])
        cells = "".join('<li class="%s">%s%s</li>' % ("on" if x in on else "off", E(x), "" if x in on else '<span class="sr"> (not shown)</span>') for x in steps)
        h.append('<div class="st-row"><p class="st-rt"><b>%s</b><span>%d of %d shown</span></p><ol>%s</ol>%s</div>'
                 % (E(r["title"]), len(on & set(steps)), len(steps), cells, '<p class="st-rn">%s</p>' % E(r["note"]) if r.get("note") else ""))
    h.append("</div>")
    if s.get("after"):
        h.append("<p>%s</p>" % E(s["after"]))
    return "".join(h)


def k_pairs(s, ctx):
    items = s.get("items") or []
    if not items:
        return ""
    h = ['<ol class="st-pairs">']
    for it in items:
        links = "".join(link(l, "st-go") for l in it.get("links") or [])
        h.append('<li><h3>%s</h3>%s<div class="st-pair"><p class="st-ask"><b>%s</b> %s</p><p class="st-here"><b>%s</b> %s</p></div>'
                 '<p class="st-state">%s</p>%s</li>'
                 % (E(it["title"]), '<p class="xp st-term">%s</p>' % E(it["term"]) if it.get("term") else "",
                    E(s.get("left", "Asked")), E(it["asks"]), E(s.get("right", "Here")), E(it["here"]),
                    chip(it.get("state"), it.get("state_note")), '<p class="st-links">%s</p>' % links if links else ""))
    h.append("</ol>")
    return "".join(h)


def k_flow(s, ctx):
    steps = s.get("steps") or []
    if not steps:
        return ""
    h = ['<ol class="st-flow">']
    for st in steps:
        h.append('<li><h3>%s</h3>%s<p>%s</p>%s</li>'
                 % (E(st["title"]), '<p class="xp st-term">%s</p>' % E(st["term"]) if st.get("term") else "", E(st.get("line", "")),
                    '<p class="st-links">%s</p>' % link(st["link"], "st-go") if st.get("link") else ""))
    h.append("</ol>")
    return "".join(h)


def k_ideas(s, ctx):
    """vision -> areas -> the ideas people put first; the ideas of this project only (ids '<slug>/...')."""
    try:
        d = json.load(open(os.path.join(ctx["dist"], "api/ideas.json"), encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return ""
    mine = {i["id"]: i for i in d.get("ideas") or [] if i["id"].startswith(ctx["slug"] + "/")}
    people = [p for p in d.get("people") or [] if any(x in mine for x in p.get("lead") or [])]
    lead = [x for p in people for x in p.get("lead") or []]
    if not mine or not lead:
        return ""
    url = s.get("idea_url", "/explore/#/idea/{id}")
    root = next((p["vision"]["title"] for p in people if (p.get("vision") or {}).get("title")), None)
    h = ['<div class="st-tree">']
    if root:
        h.append('<p class="st-root"><b>%s</b></p>' % E(root))
    h.append('<ul class="st-areas">')
    for a in d.get("areas") or []:
        ids = [i for i in a.get("ideas") or [] if i in mine]
        if not ids:
            continue
        shown = [i for i in lead if i in ids]     # an area with no lead idea is drawn as a node with its count only
        lis = "".join('<li><a href="%s"><span class="st-it">%s</span><span class="st-is">%s</span></a></li>'
                      % (E(url.replace("{id}", i)), E(mine[i]["title"]), E(mine[i].get("state") or "")) for i in shown)
        dots = '<span class="st-dots" aria-hidden="true">%s</span>' % "".join('<i class="%s"></i>' % ("on" if i in shown else "") for i in ids)
        count = E(s.get("count", "{n} ideas").replace("{n}", str(len(ids)))) if len(ids) != 1 else E(s.get("count_one", "1 idea"))
        h.append('<li><p class="st-area"><b>%s</b>%s<span class="st-cnt">%s</span><span class="st-as">%s</span></p>%s</li>'
                 % (E(a["title"]), dots, count, E(a.get("sentence", "")), '<ul class="st-ideas">%s</ul>' % lis if lis else ""))
    h.append("</ul></div>")
    foot = []
    if s.get("lead_by") and people:
        foot.append(E(s["lead_by"].replace("{name}", ", ".join(p["name"] for p in people))))
    if s.get("all"):
        foot.append(link(s["all"], "st-go"))
    if foot:
        h.append('<p class="st-links st-foot">%s</p>' % " ".join(foot))
    return "".join(h)


def table_groups(path, name_col, state_col):
    """[(group, [(name, state)])] from the first Markdown table that has both columns; a group is a row with only a bold name."""
    groups, cols = [], None
    try:
        lines = open(os.path.join(ROOT, path), encoding="utf-8").read().split("\n")
    except OSError:
        return []
    for l in lines:
        if not l.startswith("|"):
            if cols and groups:
                break
            cols = None
            continue
        cells = [c.strip() for c in l.strip().strip("|").split("|")]
        if cols is None:
            cols = (cells.index(name_col), cells.index(state_col)) if name_col in cells and state_col in cells else False
            continue
        if not cols or set(l) <= set("|-: ") or max(cols) >= len(cells):
            continue
        name, state = cells[cols[0]], cells[cols[1]]
        m = re.fullmatch(r"\*\*(.+?)\*\*", name)
        if m and not state:
            groups.append((m.group(1), []))
        elif groups and state:
            key = re.split(r"\W", state.lower(), maxsplit=1)[0]
            if key in STATES:
                groups[-1][1].append((re.sub(r"[*`]|[^\x00- ]", "", name).strip(), key))
    return [g for g in groups if g[1]]


def k_standing(s, ctx):
    groups = table_groups(s.get("source", ""), s.get("name_column", ""), s.get("state_column", "")) if s.get("source") else []
    if not groups:
        return ""
    order = list(STATES)
    tot = {k: sum(1 for _, rows in groups for _, st in rows if st == k) for k in order}
    h = ['<p class="st-key">%s</p>' % " ".join('<span><i class="st-sq st-%s"></i>%s <b>%d</b></span>' % (k, STATES[k], tot[k]) for k in order if tot[k])]
    h.append('<ul class="st-stand">')
    for g, rows in groups:
        rows = sorted(rows, key=lambda r: order.index(r[1]))
        n = sum(1 for r in rows if r[1] == order[0])
        sq = "".join('<i class="st-sq st-%s" title="%s: %s"></i>' % (st, E(name), STATES[st].lower()) for name, st in rows)
        h.append('<li><span class="st-g">%s</span><span class="st-sqs" role="img" aria-label="%s">%s</span><span class="st-n">%d of %d work</span></li>'
                 % (E(g), E(", ".join("%s %d" % (STATES[k], sum(1 for r in rows if r[1] == k)) for k in order if any(r[1] == k for r in rows))), sq, n, len(rows)))
    h.append("</ul>")
    if s.get("notes"):
        h.append('<ul class="st-notes">%s</ul>' % "".join("<li>%s</li>" % E(n) for n in s["notes"]))
    if s.get("full"):
        h.append('<p class="st-links">%s</p>' % link(s["full"], "st-go"))
    return "".join(h)


def k_ways(s, ctx):
    items = s.get("items") or []
    if not items:
        return ""
    return '<ul class="st-ways">%s</ul>' % "".join(
        '<li><a href="%s"><span class="st-w">%s</span><span class="st-wt">%s</span><span class="st-wl">%s ›</span></a></li>'
        % (E(i["link"]["url"]), E(i["who"]), E(i["what"]), E(i["link"]["label"])) for i in items)


KINDS = {"statement": k_statement, "text": k_text, "contrast": k_contrast, "pairs": k_pairs, "flow": k_flow,
         "ideas": k_ideas, "standing": k_standing, "ways": k_ways}


def render(slug, dist=None):
    d = load(slug)
    if not d:
        return ""
    ctx = {"slug": slug, "dist": dist}
    made = []
    for s in d["sections"]:
        f = KINDS.get(s.get("kind"))
        body = f(s, ctx) if f else ""
        if body:
            made.append((s, body.strip()))
    if not made:
        return ""
    has_x = any(s.get("expert") or s.get("sources") for s, _ in made)
    h = ['<div class="story" id="story">']
    if has_x and d.get("switch"):   # one quiet switch; a checkbox, so it works without JavaScript
        h.append('<p class="st-sw"><label><input type="checkbox" id="st-xp"> %s</label></p>' % E(d["switch"]))
    h.append('<ol class="st-trail" aria-label="On this page">%s</ol>' % "".join('<li><a href="#%s">%s</a></li>' % (E(s["id"]), E(s["label"])) for s, _ in made))
    for n, (s, body) in enumerate(made, 1):
        h.append('<section class="st-sec st-k-%s" id="%s" aria-labelledby="%s-h"><p class="st-lab"><span>%d</span> %s</p><h2 id="%s-h">%s</h2>'
                 % (E(s["kind"]), E(s["id"]), E(s["id"]), n, E(s["label"]), E(s["id"]), E(s["title"])))
        if s.get("statement"):
            h.append('<p class="st-big">%s</p>' % E(s["statement"]))
        if s.get("text"):
            h.append("<p>%s</p>" % E(s["text"]))
        h.append(body)
        h.append(quote(s.get("quote"), d.get("quote_source")))
        h.append(expert(s))
        h.append("</section>")
    h.append("</div>")
    return "".join(h)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    print(render(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
