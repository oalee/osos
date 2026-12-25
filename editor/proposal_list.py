"""English index of numbered paper proposals. AI draft, not reviewed by a person."""
from editor_brand import brand
from collections import Counter
from datetime import date
from html import escape
import re
from urllib.parse import parse_qs, urlencode

import advice
import features
import plain_texts
import proposal_page as page
import proposals
import wlf
import release_status
import review


ROUTE = re.compile(r"/en/papers/([a-z0-9][a-z0-9-]*)/changes/")
DECIDED = {"accepted", "partial", "declined", "withdrawn"}
STYLE = """
header,.labels,form,.filters{display:flex;align-items:center;flex-wrap:wrap;gap:.5rem 1rem}
header{justify-content:space-between}
.copy{background:#175c60;color:white;border-radius:8px;padding:.5em 1em;text-decoration:none}
.filters{justify-content:space-between;margin:1em 0}
nav,form{margin:0}form{padding:0;border:0;background:transparent;align-items:end}
select{margin:0;max-width:13rem}label{font-size:.9em}
details{display:none}
ol{list-style:none;padding:0}
li{margin:0;border-top:1px solid #879999;padding:1em 0}
.row{display:flex;justify-content:space-between;align-items:baseline;gap:1em}
h2 a{text-decoration:none}h2 a:hover{text-decoration:underline}
h2 a::before{content:"";flex:none;width:.65em;height:.65em;border-radius:50%;background:currentColor;margin-right:.6em}
.decided h2 a::before{background:none;border:2px solid currentColor}
.meta{display:block;font-size:.92em}
.labels{flex-shrink:0;max-width:50%}
@media(max-width:700px){
 .filters{align-items:baseline}details{display:block}
 details:not([open])+form{display:none}
 form{width:100%;padding-block:.5em}label{flex:1 1 9em}select{max-width:100%}
 .row{display:block}.labels{max-width:100%;margin-top:.5em}
}
"""


def visible(store, reader, threads):
    """Match only unambiguous detail URLs. Uninvited readers see accepted work only."""
    changes = [t for t in threads.values() if t["kind"] == "change" and "number" in t]
    numbers = Counter(t["number"] for t in changes)
    for change in changes:
        number = change["number"]
        if type(number) is not int or not 1 <= number <= 9999999999 or numbers[number] != 1:
            continue
        if not reader.member and change["status"] != "decided":
            continue
        role = page.reader_role(store, reader, threads, change)
        if not role:
            continue
        state, accepted, total = proposals.outcome(threads, change)
        if not reader.member and state not in ("accepted", "partial"):
            continue
        yield change, role, state, accepted, total


def reviews(change, role):
    answers = advice.human_answers(change)
    names = {a["name"] for a in answers}
    if role == "author" and change["status"] == "open":
        names.update(r["name"] for r in change.get("requests", [])
                     if r.get("ai") is False and not r.get("answer"))
    yes, needs = advice.counts(answers)
    return names, (f'<span role="img" aria-label="{yes} Looks right, {needs} Needs changes" '
                   f'title="Looks right · Needs changes">✓{yes} ✗{needs}</span>')


def sent(day):
    try:
        when = date.fromisoformat(day)
    except ValueError:
        return "sent " + escape(day)
    month = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()[when.month - 1]
    return f'<time datetime="{day}">sent {when.day} {month}</time>'


def row(store, user, reader, threads, entry, releases, error):
    change, role, state, accepted, total = entry
    number = change["number"]
    decided = state in DECIDED
    words = page.status_words(lambda en, fa=None: en)
    status = words[state]
    labels, reviewers, kind = [], set(), ""
    title = f"Proposal {number}"
    meta = [f"#{number}"]
    day = ""
    if state != "withdrawn":
        title = escape(change["title"])
        author = f'<bdi>{escape(change["author"])}</bdi>'
        paragraphs = len(proposals.parts(threads, change))
        day = change["sent_at"][:10]
        if change.get("test_account"):
            meta.append("Test account")
        if change.get("ai"):
            meta.append("An AI helped write this")
        meta.extend([author, f'{paragraphs} paragraph{"s" if paragraphs != 1 else ""}'])
        if role != "public":
            kind = page.change_kind(change)
            if kind:
                labels.append(page.kind_tag(kind))
            meta.append(f'round {change["sent"]}')
        meta.append(sent(day))
        if state == "returned":
            status = "Returned to " + author
        if state == "partial":
            status += f" {accepted} of {total}"
        if role in ("author", "sender", "reviewer") and advice.enabled(store, reader.fid):
            reviewers, result = reviews(change, role)
            labels.append(result)
        item = page.linked_item(store, user, reader.fid, change, role, error)
        if item:
            label = escape(item["kind"].capitalize())
            labels.append(f'<a href="/edit/?lang=en#paper={reader.paper["slug"]}&amp;fixes={number}">'
                          f'Addresses {label}</a>')
    if decided:
        labels.append(f"<strong>{status}</strong>")
    else:
        meta.append(status)
    if decided and accepted:
        version = releases.get(number) if role != "public" else None
        if not features.enabled(store.cfg, "release_status"):
            version = change.get("released_version")
        if type(version) is int and version > 0:
            meta.append(f'<a href="/en/papers/{reader.paper["slug"]}/versions/#v{version}">version {version}</a>')
    html = (f'<li class="{"decided" if decided else "open"}"><div class="row"><div>'
            f'<h2><a href="{number}/"><bdi>{title}</bdi></a></h2>'
            f'<small class="meta">{" · ".join(meta)}</small></div>'
            f'<div class="labels">{"".join(labels)}</div></div></li>')
    return dict(decided=decided, kind=kind, reviewers=reviewers, order=(day, number), html=html)


def copy_link(store, user, reader):
    slug = reader.paper["slug"]
    invited = reader.member and reader.person.role(reader.paper["label"]) == "reviewer"
    if invited or (reader.account and store.space_for(user, slug)):
        url = "/edit/#fork=" + slug + "&lang=en"
    elif user is None and page.signup_for_copy(store, reader.paper):
        url = "/account/?" + urlencode(dict(lang="en", next=f"/edit/?do=copy&paper={slug}&lang=en"))
    else:
        return ""
    return f'<a class="copy" href="{escape(url)}">Suggest a change</a>'


def select(name, values, current):
    options = "".join(f'<option value="{escape(value)}"{" selected" if value == current else ""}>'
                      f'{escape(value or "All")}</option>' for value in values)
    return f'<label>{name.capitalize()}<select name="{name}">{options}</select></label>'


def render(slug, rows, copy, query):
    opened = sum(not r["decided"] for r in rows)
    decided = len(rows) - opened
    state = query.get("state", "open" if opened or not decided else "decided")
    kind, reviewer, sort = (query.get(k, "") for k in ("kind", "reviewer", "sort"))
    kinds = {r["kind"] for r in rows if r["kind"]}
    reviewers = {name for r in rows for name in r["reviewers"]}
    # Never echo stale private filter values into refreshed navigation links.
    params = {k: v for k, v in query.items() if k == "sort" or k == "kind" and v in kinds
              or k == "reviewer" and v in reviewers}
    tabs = ""
    for key, count in (("open", opened), ("decided", decided)):
        active = ' aria-current="page"' if key == state else ""
        href = urlencode(dict(params, state=key))
        tabs += f'<a href="?{escape(href)}"{active}>{key.capitalize()} {count}</a>'
    fields = ""
    for name, options, current in (("kind", kinds, kind), ("reviewer", reviewers, reviewer)):
        if options:
            fields += select(name, ["", *sorted(options, key=str.casefold)], current)
    fields += select("sort", ["newest", "oldest"], sort)
    controls = (f'<div class="filters"><nav aria-label="Proposals">{tabs}</nav>'
                f'<details><summary aria-controls="filters">Filter</summary></details><form id="filters" method="get">'
                f'<input type="hidden" name="state" value="{state}">{fields}'
                f'<button>Apply</button></form></div>')
    selected = [r for r in rows if r["decided"] == (state == "decided")
                and (not kind or r["kind"] == kind) and (not reviewer or reviewer in r["reviewers"])]
    selected.sort(key=lambda r: r["order"], reverse=sort != "oldest")
    if not rows:
        body = "<p>No proposals yet.</p>"
    elif not selected:
        body = (f'<p>No matching proposals. <a href="?state={state}">Clear filters</a></p>'
                if kind or reviewer else f'<p>No {state} proposals.</p>')
    else:
        start = (int(query.get("page", 1)) - 1) * 10
        body = '<ol>' + "".join(r["html"] for r in selected[start:start+10]) + '</ol>'
        for offset, text in ((start-10, "Previous"), (start+10, "Next")):
            if 0 <= offset < len(selected):
                url = urlencode(dict(params, state=state, page=offset//10+1))
                body += f' <a href="?{escape(url)}">{text}</a>'
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Proposals · {escape(brand.EN)}</title>
<style>{page.STYLE}{STYLE}</style><main><a href="{wlf.reader(slug)}">Paper</a>
<header><h1>Proposals</h1>{copy}</header>{controls}{body}</main></html>"""


def listing(store, user, slug, count_only, error):
    reader = page.paper_reader(store, user, slug, error, listing=True)
    if reader.paper["kind"] != "paper" or slug == plain_texts.SLUG:
        raise error(404, "Not found")
    if count_only and not reader.member:
        return {"open": 0}
    copy = "" if count_only else copy_link(store, user, reader)
    if not (reader.member or reader.account or features.enabled(store.cfg, "public_copies")):
        return [], copy
    with review._LOCK:
        threads = store.threads.load(reader.fid)
    entries = visible(store, reader, threads)
    if count_only:
        return {"open": sum(state not in DECIDED for _, _, state, _, _ in entries)}
    releases = {}
    if (reader.member or reader.account) and (sp := release_status.paper(store, reader.fid)):
        releases = {r["number"]: r["version"] for r in release_status.listing(sp, threads) if r["version"]}
    return [row(store, user, reader, threads, entry, releases, error) for entry in entries], copy


def handle(handler, store, match, user, error, require_decider):
    slug = match[1]
    try:
        fields = parse_qs(handler.path.partition("?")[2], max_num_fields=5, strict_parsing=True)
    except ValueError:
        raise error(400, "Check the filters.")
    count_only = fields == {"count": ["1"]}
    if not count_only and (fields.keys() - {"state", "kind", "reviewer", "sort", "page"}
                           or not re.fullmatch(r"[1-9][0-9]{0,6}", fields.get("page", ["1"])[0])
                           or any(len(v) != 1 for v in fields.values())
                           or fields.get("state", ["open"])[0] not in ("open", "decided")
                           or fields.get("sort", ["newest"])[0] not in ("newest", "oldest")):
        raise error(400, "Check the filters.")
    with store.lock:
        result = listing(store, user, slug, count_only, error)
        if slug == wlf.SLUG:
            # One private list across sections. Each section rechecks its own grants.
            for key in wlf.SLUGS:
                if key == slug:
                    continue
                try:
                    other = listing(store, user, key, count_only, error)
                except error as exc:
                    if exc.code == 404:
                        continue
                    raise
                if count_only:
                    result["open"] += other["open"]
                else:
                    for entry in other[0]:
                        entry["html"] = entry["html"].replace('href="', f'href="../../{key}/changes/', 1)
                        result[0].append(entry)
    if count_only:
        return handler.send(200, result)
    rows, copy = result
    body = render(slug, rows, copy, {k: v[0] for k, v in fields.items()})
    return handler.send(200, body.encode(), "text/html; charset=utf-8", [
        ("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'; form-action 'self'; base-uri 'none'")])
