"""Public people and scoped work lists. No editor or private store access.
AI draft, not reviewed by a person.
"""
import brand
from collections import Counter
from datetime import date
from html import escape as e
import re
from urllib.parse import urlencode

import credit_labels
import items_index as items


def words(lang):
    def t(en, fa=None):
        return fa if lang == "fa" and fa is not None else en
    return t


def roles(person):
    values = person.get("roles") or [person.get("role")]
    return sorted({v.lower().split(" (")[0] for v in values if v and v != "Test account"})


def labels(lang):
    t = words(lang)
    result = dict(active=t("Active this month", "فعال در این ماه"), all=t("All", "همه"),
                reviewers=t("Reviewers and maintainers", "داوران و گردانندگان"), new=t("New", "تازه‌واردها"),
                overview=t("Overview", "نگاه کلی"), accepted=t("Accepted changes", "تغییرهای پذیرفته‌شده"),
                comments=t("Comments", "نظرها"), papers=t("Papers", "مقاله‌ها"), projects=t("Projects", "پروژه‌ها"),
                reviewer=t("Reviewer", "داور"), maintainer=t("Maintainer", "گرداننده"),
                author=t("Co-writer", "هم‌نویسنده"), owner=t("Owner", "مسئول متن"),
                contributor=t("Contributor", "مشارکت‌کننده"), reader=t("Reader", "خواننده"),
                role=t("Role", "نقش"), project=t("Project", "پروژه"), lang=t("Language", "زبان"),
                en=t("English", "انگلیسی"), fa=t("Farsi", "فارسی"), ai=t("AI agent", "عامل هوش مصنوعی"),
                test=t("Test account", "حساب آزمایشی"))
    result["r&d"] = t("R&D", "پژوهش و توسعه")
    return result


def about(person, lang):
    for key in (lang, "en", "fa"):
        text = person.get("about_fa" if key == "fa" else "about")
        if text:
            return text[:600], key
    return "", lang


def identity(person, names):
    name = person["display_name"]
    icon = "test" if person.get("test") else "ai" if person.get("ai") else "person"
    initial = "AI" if icon == "ai" else name[:1].upper()
    marks = [names[icon]] if icon != "person" else []
    if person.get("ai") and person.get("test"):
        marks.append(names["ai"])
    marks.extend(names.get(role, role.upper()) for role in roles(person) if role != "ai")
    return icon, initial, " · ".join(marks)


def marker(icon, initial):
    return f'<span aria-hidden="true" class="initial {icon}">{e(initial)}</span>'


def badge(text):
    return f' <span class="account-badge">{e(text)}</span>' if text else ""


def facts(person, lang, names):
    t = words(lang)
    parts = []
    joined = person.get("joined")
    if joined and re.fullmatch(r"\d{4}-(?:0[1-9]|1[0-2])", joined):
        parts.append(t("Joined ", "تاریخ پیوستن ") + items.number(joined, lang))
    if person.get("active", "")[:7] == str(date.today())[:7]:
        parts.append(names["active"])
    parts.extend(names[k] for k in person.get("languages", []) if k in ("en", "fa"))
    return parts


def directory_rows(people, lang, names):
    month = str(date.today())[:7]
    translations = items.read("site/project-cards.fa.yml") if lang == "fa" else {}
    for person in people:
        name = person["display_name"]
        tabs = ["all"]
        if not person.get("ai") and person.get("active", "")[:7] == month:
            tabs.append("active")
        if not person.get("ai") and person.get("joined", "")[:7] == month:
            tabs.append("new")
        marks = roles(person)
        if not person.get("ai") and {"reviewer", "maintainer"}.intersection(marks):
            tabs.append("reviewers")
        languages = person.get("languages", [])
        projects = {p["slug"]: translations.get(p["slug"], {}).get("title") or items.local(p, "title", lang)
                    for p in person.get("projects", [])}
        icon, initial, mark = identity(person, names)
        summary, language = about(person, lang)
        if language == "fa":
            summary = re.sub(r"\bOSOS\b", lambda _: brand.FA, summary)
        total = person.get("contributions", {}).get("accepted", 0)
        count = items.number(total, lang)+" "+names["accepted"].lower()
        if total == 1 and lang == "en":
            count = "1 accepted change"
        if not total or person.get("ai"):
            count = ""
        meta = facts(person, lang, names) + list(projects.values())[:1]
        yield dict(title=name, url=f'/{lang}/people/{person["id"]}/', icon=icon, initial=initial, badge=mark,
                   meta=" · ".join(meta), count=count, summary=summary, language=language,
                   search=" ".join([name, person.get("about") or "", person.get("about_fa") or ""]),
                   created=person.get("joined", ""), updated=person.get("active", ""), tabs=tabs,
                   facets=dict(lang=languages, project=list(projects), role=[items.slugify(r) for r in marks]))


def work_rows(person, lang, names):
    """Use a public destination and date. Git subjects and private comment text are never display strings."""
    projects = {p["slug"]: p for p in person.get("projects", [])}
    last = {}
    t = words(lang)
    def search_terms(target, project):
        return " ".join(dict.fromkeys(t for p in (target, project)
                                      for t in (p["title"], p.get("title_fa")) if t))

    for entry in person.get("work", []):
        slug, day, kind = entry["project"], entry["date"], entry["kind"]
        last[slug] = max(last.get(slug, ""), day)
        project = projects[slug]
        target = project.get("paper") or project
        title = items.local(target, "title", lang)
        url = target.get("url", f"/en/projects/{slug}/").replace("/en/", f"/{lang}/", 1)
        label = t("Accepted change", "تغییر پذیرفته‌شده") if kind == "accepted" else t("Comment", "نظر")
        if lang == "en" and entry.get("report"):
            label = t("Reported an error")
        if lang == "en" and entry.get("words"):
            label = (t("Accepted passage · 1 word") if entry["words"] == 1 else
                     t("Accepted passage · {n} words").format(n=entry["words"]))
        if lang == "en" and entry.get("ai"):
            label += " · " + t("AI-assisted")
        yield dict(title=title, url=url, icon="work", initial="✓" if kind == "accepted" else "¶",
                   meta=label + (" · "+items.display_day(day, lang) if day else ""), badge="",
                   search=search_terms(target, project), created=day, updated=day,
                   tabs=[kind], facets={"project": [slug]})
    for slug, project in projects.items():
        for key in ("papers", "projects"):
            target = project.get("paper") if key == "papers" else project
            if not target:
                continue
            url = target.get("url", f"/en/projects/{slug}/").replace("/en/", f"/{lang}/", 1)
            day = last.get(slug, "")
            yield dict(title=items.local(target, "title", lang), url=url, icon="work", initial="§",
                       meta=names[key], badge="", created=day, updated=day, tabs=[key],
                       search=search_terms(target, project), facets={"project": [slug]})


def row(r):
    summary = ""
    if r.get("summary"):
        summary = f'<p class="item-summary pmabout" dir="auto" lang="{r["language"]}">{e(r["summary"])}</p>'
    count = e(r.get("count", ""))
    mobile = f'<span class="mobile"> · {count}</span>' if count else ""
    return (f'<li class="item-row">{marker(r["icon"], r["initial"])}<div><h2>'
            f'<a href="{e(r["url"])}"><bdi>{e(r["title"])}</bdi>{badge(r["badge"])}</a></h2>{summary}'
            f'<div class="item-meta">{e(r["meta"])}{mobile}</div></div><div class="item-counts">{count}</div></li>')


def profile_intro(name, lead, *, marks="", before="", note="", tools="", history=False):
    """Same identity and return path for English profiles, independent of work type."""
    flag = ' data-historical' if history else ''
    return ('<div class="profile-tools crumb"><a href="/en/people/">People</a>' + tools + '</div>'
            f'<header{flag}><h1 class="ol-h1">{before}<bdi>{e(name)}</bdi>{badge(marks)}</h1>'
            + lead + note + '</header>')


def carries(ideas):
    links = []
    for idea in ideas:
        if children := idea.get("further"):
            links.append('<li>' + items.anchor(idea["url"], idea["title"]) + '<ul>' +
                         ''.join('<li>' + items.anchor(c["url"], c["title"]) + '</li>' for c in children) +
                         '</ul></li>')
    if not links:
        return ""
    return ('<section id="further" class="psec"><h2>Ideas that build on this work</h2><ul>' +
            ''.join(links) + '</ul></section>')


def profile_header(person, lang, names):
    t = words(lang)
    icon, initial, mark = identity(person, names)
    name = person["display_name"]
    info = facts(person, lang, names)
    intro = ""
    if person.get("test"):
        intro = '<strong lang="en" dir="ltr">TEST</strong> ' + t(
            "This is a test account. Its work is excluded from public totals.",
            "این حساب آزمایشی است. کارهای آن در آمار عمومی شمرده نمی‌شود.")
    elif person.get("ai"):
        intro = t("This AI agent cannot accept or decline changes, make decisions or invite anyone. "
                  "The person who runs it is responsible for its work.",
                  "این عامل هوش مصنوعی نمی‌تواند تغییری را بپذیرد یا رد کند، تصمیم بگیرد یا کسی را دعوت کند. "
                  "مسئولیت کارش با کسی است که آن را به کار می‌گیرد.")
    if person.get("former"):
        intro = (intro + " " + t(f"Left {e(brand.EN)}", f"از {e(brand.FA)} رفته است") + " " + e(person.get("left", ""))).strip()
    if person.get("model"):
        info.append(t("Model ", "مدل ")+person["model"])
    if person.get("run_by"):
        info.append(t("Run by ", "گرداننده ")+person["run_by"])
    project_facts = []
    for project in person.get("projects", []):
        details = []
        if "hours_estimate" in project:
            details.append(t("Estimated project hours") + " · " + e(str(project["hours_estimate"])))
        if person.get("finances") and project.get("costs"):
            details.append(items.anchor(f'/{lang}/finances/#fin-{project["slug"]}', t("Project finances")))
        if details:
            project_facts.append("<li>" + e(items.local(project, "title", lang)) + " · " + " · ".join(details) + "</li>")
    text, language = about(person, lang)
    if lang == "en":
        back = ""
        if not person.get("ai") and not person.get("former"):
            back += '<a hidden data-profile-edit href="/account/#profile">' + t("Edit profile") + '</a>'

        if person.get("pseudonym"):
            info.insert(0, t("Pen name"))
    project_info = "<ul>" + "".join(project_facts) + "</ul>" if project_facts else ""
    if project_info and lang == "en":
        project_info = '<details><summary>' + t("Project costs and time") + '</summary>' + project_info + '</details>'
    if lang == "en":
        lead = f'<p class="lead bio" lang="{language}" dir="auto">{e(text)}</p>' if text else ""
        note = (f'<p class="item-meta">{e(" · ".join(info))}</p>' if info else "")
        if intro:
            note += f'<p>{intro}</p>'
        if person.get("work") or person.get("projects"):
            note += '<p class="credit-note">Only work credited in the public record appears here.</p>'
        return '<!-- OSOS member profile -->' + profile_intro(
            name, lead, marks=mark, before=marker(icon, initial)+" ", note=note+project_info, tools=back)
    back = (items.anchor(f"/{lang}/people/browse/agents/", t("AI agents", "عامل‌های هوش مصنوعی"))
            if person.get("ai") else items.anchor(f"/{lang}/people/#members", t("People", "افراد")))
    return ('<!-- OSOS member profile -->'+back
            + f'<header><h1 class="ol-h1">{marker(icon, initial)} <bdi>{e(name)}</bdi>{badge(mark)}</h1>'
            + (f"<p>{intro}</p>" if intro else "")
            + f'<p class="item-meta">{e(" · ".join(info))}</p>'
            + (f'<p class="bio" lang="{language}" dir="auto">{e(text)}</p>' if text else "")
            + project_info
            + '<p class="credit-note">' + t("Only work credited in the public record appears here.",
                                          "فقط کارهایی که در سابقهٔ عمومی به این نام ثبت شده‌اند اینجا می‌آیند.")+'</p></header>')


def member_profile(lang, person, emit=None):
    names = labels(lang)
    keys = ("overview", "accepted", "comments", "papers", "projects")
    base = f'/{lang}/people/{person["id"]}/'
    rows = sorted(work_rows(person, lang, names), key=lambda r: r["updated"], reverse=True)
    latest = [r for r in rows if r["tabs"][0] in ("accepted", "comments")][:10]
    ongoing = [] if person.get("former") else [r for r in rows if "projects" in r["tabs"]][:5]
    for r in latest:
        r["tabs"].append("overview")
    t = words(lang)
    overview = ""
    if lang != "en" and ongoing:
        overview = ('<h2>'+t("Working on now", "پروژه‌های کنونی")+'</h2>'
                    + " · ".join(items.anchor(r["url"], r["title"]) for r in ongoing))
    if lang != "en" and latest:
        overview += '<h2>'+t("Latest work", "تازه‌ترین کارها")+'</h2>'
    if lang == "en":
        overview = highlights(person, t)
    choices = {"project": {p["slug"]: items.local(p, "title", lang) for p in person.get("projects", [])}}
    title = person["display_name"]
    if person.get("test") or person.get("ai"):
        title += " · " + names["test" if person.get("test") else "ai"]
    return lists(emit, lang, base, title, profile_header(person, lang, names),
                 rows, keys, "overview", choices, overview=overview,
                 noindex=person.get("test") or person.get("former") or not person.get("listed", True))


def document(lang, title, url, body, noindex=False):
    mirror = ("/fa/" if lang == "en" else "/en/")+url[4:]
    head = '<link rel="stylesheet" href="/assets/osos-people.css">'
    if noindex:
        head += '<meta name="robots" content="noindex">'
    return items.document(lang, title, '<!-- OSOS scoped list -->'+body, mirror).replace(
        "</head>", head+"</head>").replace('class="items"', 'class="items directory"')


def directory(emit, lang, members, science, timeline):
    if lang == "en":
        import people_pages
        return people_pages.directory(emit, people_pages.projection(members, science, {}))
    t = words(lang)
    names = labels(lang)
    base = f"/{lang}/people/"
    agent_url = base+"browse/agents/"
    visible = [p for p in members if p.get("listed", True) and not p.get("former")]
    regular = [p for p in visible if not credit_labels.is_test(p)]
    people = [p for p in regular if not p.get("ai")]
    agents = [p for p in regular if p.get("ai")]
    kinds = [(base+"#members", t("People active here", "افراد فعال اینجا"), len(people)),
             (agent_url, t("AI agents", "عامل‌های هوش مصنوعی"), len(agents)),
             (base+"#science", t("People of science (history)", "دانشمندان در تاریخ"), len(science["people"]))]
    def switch(selected):
        links = []
        for i, (url, title, count) in enumerate(kinds):
            current = ' aria-current="page"' if i == selected else ''
            links.append(f'<a href="{url}"{current}>{e(title)} {items.number(count, lang)}</a>')
        return f'<nav class="item-nav" aria-label="{e(items.label(lang,"Browse"))}">' + "".join(links)+"</nav>"

    for group, url, selected in ((people, base, 0), (agents, agent_url, 1)):
        rows = list(directory_rows(group, lang, names))
        choices = {k: {} for k in ("lang", "project", "role")}
        for p, r in zip(group, rows):
            choices["lang"].update({k: names[k] for k in r["facets"]["lang"]})
            choices["role"].update({items.slugify(k): names.get(k, k.upper()) for k in roles(p)})
            choices["project"].update({q["slug"]: items.local(q, "title", lang) for q in p.get("projects", [])})
        heading = switch(selected)+f'<h1 class="ol-h1">{e(kinds[selected][1])}</h1>'
        page_head = ""
        title = kinds[selected][1]
        keys = ("active", "reviewers", "new", "all") if not selected else ("all",)
        active = len(rows) >= 13 and any("active" in r["tabs"] for r in rows)
        lists(emit, lang, url, title, heading, rows, keys,
              "active" if active else "all", choices, page_head=page_head,
              timeline="" if selected else timeline)


def lists(emit, lang, base, title, heading, rows, keys, default, choices, *,
          extra="", timeline="", overview="", noindex=False, page_head=""):
    """Static tab, page and single-filter URLs plus the ITEMS-02 client for combined queries."""
    names = labels(lang)
    t = words(lang)
    profile = default == "overview"
    browse = base+"browse/filters/"
    def tr(key):
        return names.get(key) or items.label(lang, key)

    def number(n):
        return items.number(n, lang)

    rows.sort(key=lambda r: r["title"].casefold())
    for i, r in enumerate(rows):
        r["nameOrder"] = i
    rows.sort(key=lambda r: r["updated"], reverse=True)
    by_tab = {k: [r for r in rows if k in r["tabs"]] for k in keys}
    urls = {k: base if k == default else base+f"browse/tab/{k}/" for k in keys}
    tabs = {k: names[k] for k in keys}
    choices = {k: opts for k, opts in choices.items() if opts}
    sort = dict(active=items.label(lang, "Recently active"), name=t("Name", "نام"), new=items.label(lang, "Newest"))
    if profile:
        sort["old"] = items.label(lang, "Oldest")
    empty = {k: t("Nothing here yet.", "هنوز موردی نیست.") for k in keys}
    if profile and lang == "en":
        empty.update(overview=t("No public changes or comments yet.") if rows else t("No work in this edition yet. Help check a claim or suggest a correction."), accepted=t("No accepted changes yet."),
                     comments=t("No public comments yet."), projects=t("No public projects yet."),
                     papers=t("No public papers yet."))
    elif lang == "en":
        empty.update(active=t("No listed members have been active this month."),
                     reviewers=t("No reviewers or maintainers have a public profile here yet."),
                     new=t("No listed members joined this month."),
                     all=t("No public member profiles yet.") if page_head else t("No AI agents are listed yet."))
    elif profile:
        empty["overview"] = t("No recent changes or comments.", "تغییر یا نظر تازه‌ای نیست.")
    ui = ["Filter", "More filters", "Show results", "Sort", "Search", "Clear filters", "See all", "Copied",
          "Nothing matches these filters.", "{n} matches in {tab}", "{a} to {b} of {n}", "Previous", "Next",
          "Try browsing without search.", *choices]
    facets = {tab: {k: Counter(v for r in group for v in r["facets"][k]) for k in choices}
              for tab, group in by_tab.items()}
    cfg = dict(scoped=True, defaultTab=default, tabs=tabs, choices=choices, sort=sort, browse=browse,
               empty=empty, words={k: tr(k) for k in ui}, totals={k: len(v) for k,v in by_tab.items()}, facets=facets)
    search = t("Search this work", "جست‌وجو در کارها") if profile else t(
        "Search names and profile texts", "جست‌وجو در نام‌ها و متن نمایه‌ها")
    controls = items.filter_controls(search, browse, tr, lang) if rows else ""
    if emit and rows:
        emit(base+"labels.json", items.dump(cfg))
        emit(base+"rows.json", items.dump(rows))
    markup = {r["nameOrder"]: row(r) for r in rows}

    def pages(group, url, tab, filters=None, caption=""):
        total = len(group)
        params = dict(filters or {})
        if tab != default:
            params["tab"] = tab
        navigation = ""
        for key in keys:
            if page_head and not by_tab[key] and key != tab:
                continue
            count = "" if key == "overview" or not by_tab[key] else f" <span>{number(len(by_tab[key]))}</span>"
            current = ' aria-current="page"' if key == tab else ""
            navigation += f'<a data-tab="{key}" href="{urls[key]}"{current}>{tabs[key]}{count}</a>'
        top = heading
        if overview and lang == "en":
            top += '<div data-overview'+(' hidden' if tab != "overview" else '')+'>'+overview+'</div>'
        if rows or (not page_head and (not profile or lang != "en" or tab != "overview")):
            top += f'<nav class="item-tabs" aria-label="{e(title)}">{navigation}</nav>'+controls
        if caption:
            top += '<p class="selection">'+e(caption)+" "+items.anchor(urls[tab], tr("Clear filters"))+"</p>"
        if overview and lang != "en":
            top += '<div data-search-ignore data-overview'+(' hidden' if tab != "overview" else '')+'>'+overview+'</div>'
        def page(n):
            return url if n == 1 else url+f"page/{n}/"
        for start in range(0, max(1, total), items.SIZE):
            n = start//items.SIZE+1
            query = urlencode(dict(params, **({"page": n} if n>1 else {})))
            chunk = "".join(markup[r["nameOrder"]] for r in group[start:start+items.SIZE])
            shown = tr("{a} to {b} of {n}").format(a=number(start+1), b=number(min(start+items.SIZE, total)),
                                                    n=number(total)) if total else empty[tab]
            if profile and lang == "en" and not total:
                shown += " " + items.anchor("/en/contribute/", t("Find a way to contribute"))
                if not rows:
                    shown = '<span class="profile-empty">' + shown + '</span>'
            copy = f'<button hidden class="copy">{tr("Copy link to this view")}</button>'
            nav = items.pages_nav(n, (total+items.SIZE-1)//items.SIZE, page, lang)
            attrs = f'data-base="{base}" data-query="{e(query)}" data-scoped' if rows else ""
            body = (f'<div id="members" {attrs}>{top}<div class="item-total" data-search-ignore><span role="status" tabindex="-1">{shown}</span>'
                    f'{extra}{copy}</div><ol class="item-list" data-search-ignore start="{start+1}">{chunk}</ol>'
                    f'<div id="paging">{nav}</div></div>')
            if profile and lang == "en" and not rows and tab == "overview":
                body = f'<div id="members">{top}</div>'
            if timeline and page(n) == base:
                body += f'<div class="people science" id="science">{timeline}</div>'
            html = document(lang, title, page(n), page_head + body, noindex or page(n) != base)
            if not emit:
                return html
            emit(page(n), html)

    if not emit:
        return pages(by_tab[default], base, default)
    if profile and lang == "en" and not rows:
        return pages([], base, default)
    for tab in keys:
        pages(by_tab[tab], urls[tab], tab)
    if not rows:
        return
    links = page_head+heading+items.anchor(base, tr("Clear filters"))
    for key, options in {**choices, "sort": sort}.items():
        if not options:
            continue
        links += f'<h2>{e(tr(key))}</h2>'
        for value, label in options.items():
            if not re.fullmatch("[a-z0-9][a-z0-9-]*", value):
                raise ValueError("Invalid public filter")
            group = rows if key == "sort" else [r for r in rows if value in r["facets"][key]]
            groups = keys[1:] if profile else ["all"]
            for tab in groups:
                subset = [r for r in group if tab in r["tabs"]]
                if not subset:
                    continue
                if len(subset) == len(by_tab[tab]) and (key != "sort" or len(subset) == 1 or value == "active"):
                    links += items.anchor(urls[tab], label+(" · "+tabs[tab] if profile else ""))+" "
                    continue
                dest = base+f"browse/{key}/{value}/{tab}/"
                if key == "sort":
                    if value == "name":
                        subset.sort(key=lambda r: r["nameOrder"])
                    if value in ("new", "old"):
                        subset.sort(key=lambda r: r["created"] or ("9999" if value == "old" else ""), reverse=value=="new")
                caption = label+(" · "+tabs[tab] if profile else "")
                links += items.anchor(dest, caption+" ("+number(len(subset))+")")+" "
                pages(subset, dest, tab, {key: value}, caption)
    emit(browse, document(lang, title, browse, links, True))


def highlights(person, t):
    """Three small reading paths before the existing filterable archive."""
    def link(row, label):
        note = label + (" · " + t("AI-assisted") if row.get("ai") else "")
        return (f'<li><a href="{e(row["url"])}"><bdi>{e(row["title"])}</bdi>'
                f'<span>{e(note)}</span></a></li>')

    def group(title, links):
        if not links:
            return ""
        body = '<ul>' + ''.join(links[:3]) + '</ul>'
        if len(links) > 3:
            body += ('<details><summary>' + t("Show {n} more").format(n=len(links)-3) +
                     '</summary><ul>' + ''.join(links[3:]) + '</ul></details>')
        return '<section><h2>' + title + '</h2>' + body + '</section>'

    brought = [link(i, t("Idea")) for i in person.get("ideas", [])]
    checked = [link(i, t("Reviewed version {version}").format(**i)) for i in person.get("reviews", [])]
    reports = Counter(w["project"] for w in person.get("work", []) if w.get("report"))
    carried = []
    accepted = Counter(w["project"] for w in person.get("work", []) if w["kind"] == "accepted")
    assisted = {w["project"] for w in person.get("work", []) if w["kind"] == "accepted" and w.get("ai")}
    for p in person.get("projects", []):
        target = p.get("paper") or dict(title=p["title"], url=f'/en/projects/{p["slug"]}/')
        count = reports[p["slug"]]
        if count:
            checked.append(link(target, t("Reported an error") if count == 1 else t("{n} error reports").format(n=count)))
        n = accepted[p["slug"]]
        if n:
            detail = t("1 accepted change") if n == 1 else t("{n} accepted changes").format(n=n)
            if p.get("paper") and target["url"].startswith("/en/papers/"):
                target = dict(target, url=target["url"]+"#paper-changes")
            carried.append(link(dict(target, ai=p["slug"] in assisted), detail))
        else:
            carried.append(link(target, t("Listed paper") if p.get("paper") else t("Listed project")))
    live = ('<div class="profile-live" role="status" hidden></div>'
            if person.get("profile_work") and not person.get("ai") and not person.get("former") else "")
    if not (brought or checked or carried):
        return live
    return (live + '<div class="profile-paths">' + group(t("Brought"), brought) +
            group(t("Checked"), checked) + group(t("Carried on"), carried) + '</div>' +
            carries(person.get("ideas", [])) +
            ('<h2 class="profile-archive">Work here</h2>' if person.get("projects") else ""))
