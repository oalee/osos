#!/usr/bin/env python3
"""The page of a research project that has a study/ folder (docs/DESIGN-2026-12-12-PROJECTS.md section 4; tickets P7 to P10).

project_pages.home_body calls page(); the module draws a section when its data file exists and names no project.
Plain HTML that works without JavaScript: every block says whose words it is, every finding names its method version and run,
a step that is not done is drawn as not done. Simple / More detail: blocks with class sdetail show only in More detail
(shell/project.js sets .more on the page from the reader's stored setting; with no script everything shows).
Never drawn: a post, an account name, a per-account number, anything from Appendix D (the data files hold none)."""
import html, os, re, sys
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import study as S

E = html.escape
ROOT = S.ROOT
SOURCE_WORDS = ((yaml.safe_load(open(os.path.join(ROOT, "site/map/views.yml"), encoding="utf-8")) or {}).get("source_words") or {}).get("en") or {}   # the words of the links, in data

RELEASE_WORDS = {"private": "Private, never published", "public_totals": "Public totals", "public": "Public"}
RELATES = {"what": "Answers: what the propaganda was", "shape": "Answers: how it seemed to shape the conversation (a link seen in the data, not a proven cause)"}
STATE_CLASS = {"thesis": "st-thesis", "same": "st-same", "changed": "st-changed", "recheck": "st-recheck", "withdrawn": "st-withdrawn"}


def para_link(s, ref):
    """link to a paragraph of the printed paper from its number (5.86 -> chapter 5, paragraph 86)"""
    ch, _, n = str(ref).partition(".")
    return (s["method"].get("paper_link") or "").replace("{ch}", ch).replace("{n}", n)


def chip(text, cls=""):
    return f'<span class="schip {cls}">{E(text)}</span>'


def whose_chip(block):
    """the per-item mark: nothing while the block is an unchecked AI summary (the section says so once, see notice()); a chip when it differs"""
    key, words = S.whose(block)
    return "" if key == "unchecked" else chip(words, "w-" + key)


def notice(blocks, more=""):
    """the section notice: the unchecked-AI sentence once, when any block of the section is unchecked, then the section's own words"""
    if not any(S.whose(b)[0] == "unchecked" for b in blocks):
        return E(more) if more else None
    return f"<b>{E(S.AI_UNCHECKED)}.</b> {E(more)}"


def version_label(s, vid):
    v = next((x for x in s["method"]["versions"] if x["id"] == vid), None)
    return f"{v['title']} (version {vid[1:] if vid[:1] == 'v' and vid[1:].isdigit() else vid})" if v else vid


def run_label(s, rid):
    r = s["runs"].get(rid) or {}
    t = r.get("title") or rid
    return t + ("" if r.get("record_kept") else ", no run record was kept")


def section(sid, title, body, lead=None):
    return (f'<section class="ssec" id="{sid}" aria-labelledby="{sid}-h"><h2 id="{sid}-h">{E(title)}</h2>'
            + (f'<p class="slead">{lead}</p>' if lead else "") + body + "</section>")


# ---- head (4.1) ---------------------------------------------------------------------------------------------------------------

def head(slug, e, s, ctx):
    q = ctx.get("question") or e["title"]
    now = next((x for x in s["journey"]["steps"] if x["state"] == "now"), None)
    unchecked = any(S.whose(b)[0] == "unchecked" for b in (s["findings"] or []))
    out = [f'<p class="crumb"><a href="/en/projects/">‹ Projects</a></p>',
           f'<p class="skick">Case study{(" · " + E(ctx["line"])) if ctx.get("line") else ""}</p>',
           f'<h1>{E(q)}</h1>']
    pills = []
    if now:
        pills.append(chip(now["title"], "pillnow"))
    if unchecked:
        pills.append(chip("AI summaries: not checked by the author", "w-unchecked"))
    meta = ['<span class="pills">' + " ".join(pills) + "</span>"]
    if e.get("last"):
        meta.append(f'<span>Last change <a href="{E(e["last"]["url"])}">{E(e["last"]["date"])}</a></span>')
    if ctx.get("by"):
        meta.append("<span>" + ctx["by"] + "</span>")
    if ctx.get("question_was"):
        out.append(f'<p class="qwas">First wording of the question: \u201c{E(ctx["question_was"])}\u201d (reworded by an AI draft, for the author to check)</p>')
    out.append('<p class="meta">' + " ".join(meta) + "</p>")
    acts = []
    d = {x["id"]: x for x in e["doors"] if x["state"] == "ok"}
    if ctx.get("watch"):
        acts.append(f'<a class="sbtn main" href="{E(ctx["watch"])}">▶ Watch the video</a>')
    if "case" in d:
        acts.append(f'<a class="sbtn" href="{E(d["case"]["url"])}">The story</a>')
    if "read" in d:
        acts.append(f'<a class="sbtn" href="{E(d["read"]["url"])}">The paper</a>')
    if acts:
        out.append('<p class="sacts">' + " ".join(acts) + "</p>")
    ans = ctx.get("answers")
    if ans:
        out.append(f'<p class="sans">Answers: <a href="{E(ans[1])}">{E(ans[0])}</a></p>')
    return "\n".join(out)


def nav(sections):
    return ('<nav class="snav" aria-label="On this page">' + "".join(f'<a class="pchip2" href="#{i}">{E(t)}</a>' for i, t in sections) + "</nav>"
            '<p class="sdet"><button type="button" id="pj-detail" class="pchip2" data-simple="Simple" data-more="More detail" aria-pressed="false">More detail</button></p>')


# ---- journey (4.2) ------------------------------------------------------------------------------------------------------------

def journey(s):
    j = s["journey"]
    total, done = S.planned_counts(s)
    items = []
    for x in j["steps"]:
        note = ""
        if x.get("counts") == "planned_changes":
            note = f'<span class="jnote">{total} planned changes, {done} done</span>'
        ev = x.get("evidence")
        evl = f' <a class="jev" href="{E(ev["href"])}">{E(ev["label"])}</a>' if ev else ""
        date = f'<span class="jdate">{E(x["date"])}</span> ' if x.get("date") else ""
        mark = {"done": "Done", "now": "Now", "next": "Not yet"}[x["state"]]
        items.append(f'<li class="j-{x["state"]}"><span class="jmark" aria-hidden="true"></span><span class="jbody"><span class="jt">{date}{E(x["title"])}</span>'
                     f'<span class="sr"> ({mark})</span>{note}{evl}</span></li>')
    body = '<ol class="jny">' + "".join(items) + "</ol>"
    if j.get("sentence"):
        body += f'<p class="jsent">{E(j["sentence"])}</p>'
    qh = j.get("question_history")
    if qh:
        body += f'<p class="jsent">{E(qh["text"])} First wording: \u201c{E(qh["was"])}\u201d</p>'
    return section("journey", "Journey", body)


# ---- the answer so far (4.3) ----------------------------------------------------------------------------------------------------

def findings(slug, s, ctx):
    states = S.finding_states(s)
    cards = []
    for f in s["findings"]:
        key, why = states[f["id"]]
        m = s["method"]
        det = []
        if f.get("caveat"):
            det.append(f'<p class="pc-meta sdetail"><b>Caveat:</b> {E(f["caveat"])}</p>')
        if why:
            det.append(f'<p class="pc-meta sdetail"><b>Why this state:</b> {E(why)}</p>')
        if ctx.get("src"):
            det.append(f'<p class="pc-meta sdetail"><a href="{E(ctx["src"])}/src/branch/main/study/findings.yml">Source (the file in Git)</a></p>')
        prev = f' <span class="sdetail">Before: {E(f["previous_numbers"])}.</span>' if key == "changed" and f.get("previous_numbers") else ""
        stmt = f'<s>{E(f["statement"])}</s>' if key == "withdrawn" else E(f["statement"])
        cards.append(
            f'<li class="pcard fnd" id="f-{E(f["id"])}"><h3 class="pc-t fst">{stmt}</h3>'
            f'<p class="fnum">{E(f["numbers"])}{prev}</p>'
            f'<p class="pc-meta rel">{E(RELATES[f["relates"]])}</p>'
            f'<p class="pc-meta">From the paper, <a href="{E(para_link(s, f["paper"]))}">paragraph {E(f["paper"])} ›</a></p>'
            f'<p class="pc-meta"><b>Method:</b> {E(version_label(s, f["method"]))} · <b>Run:</b> {E(run_label(s, f["run"]))}</p>'
            f'<p class="fchips">{chip(S.STATE_WORDS[key], STATE_CLASS[key])} {whose_chip(f)}</p>'
            + "".join(det) + "</li>")
    lead = notice(s["findings"], "These sentences were written by an AI from the 2023 thesis, and the method is being revised, so they may change. "
                  "Each card says how it relates to the question: what the propaganda was, or how it seemed to shape the conversation.")
    return section("answer", "The answer so far", '<ul class="fgrid">' + "".join(cards) + "</ul>", lead=lead)


def publishable_count(n, min_group=10):
    """A per-group count for the page: None (leave it out) below min_group accounts, else rounded to the nearest 5.
    Headline totals and shares are not passed through here: they stay exact."""
    if n is None or n < (min_group or 10):
        return None
    return int(5 * round(n / 5 + 1e-9))


# ---- the dataset card (4.4) -----------------------------------------------------------------------------------------------------

def dataset(s, ctx):
    ds = s["dataset"]
    tiles = "".join(f'<div class="ptile"><b>{E(t["round_words"])}</b><span>{E(t["label"])}</span>'
                    f'<span class="sdetail">exactly {t["exact"]:,}</span></div>' for t in ds["tiles"])
    tl = "".join(f'<li><span class="tmark" aria-hidden="true"></span><span class="twhen">{E(x["when"])}</span><span class="ttxt">{E(x["text"])}</span></li>'
                 for x in ds["timeline"])
    rows = []
    for r in ds["rows"]:
        refs = "".join(f' <a class="rref" href="{E(para_link(s, p))}">paragraph {E(p)}</a>' for p in r.get("paper") or [])
        if r.get("shows"):   # the author has not answered: the words say so, and nothing of ours stands in
            body = f'<span class="notset">{E(r["shows"])}</span>'
            chips = ""
        else:
            body = E(r["simple"])
            if r.get("show_min_group"):
                mg = ds.get("min_group_size")
                body += f' <span class="notset">Minimum group size: {E(str(mg)) if mg else "not set yet"}.</span>'
            if r.get("detail"):
                body += f' <span class="sdetail">{E(r["detail"])}</span>'
            if r.get("link"):
                body += f' <a href="{E(r["link"]["href"])}">{E(r["link"]["label"])} \u203a</a>'
            chips = " " + whose_chip(ds)
        rows.append(f'<div class="drow"><dt>{E(r["title"])}</dt><dd>{body}{chips}{refs}</dd></div>')
    lead = notice([ds], "The dataset is private: no post, no account name and no number about one account is shown here, and nothing from "
                   "the paper's examples of posts. This card summarises chapter 4 and the release policy.")
    body = (f'<div class="dtiles">{tiles}</div><ol class="dtl" aria-label="How it was built">{tl}</ol><dl class="drows">{"".join(rows)}</dl>')
    return section("dataset", "The dataset", body, lead=lead)


# ---- method: the pipeline (4.5) and runs and what is saved (4.6) ------------------------------------------------------------------

def pipeline(s, ctx):
    m = s["method"]
    total, done = S.planned_counts(s)
    vs = m["versions"]
    nxt = next((v for v in vs[1:] if v["state"] == "in_preparation"), None)
    line = f'Method: {E(version_label(s, vs[0]["id"]))}'
    if nxt:
        line += f' \u00b7 {E(nxt["title"])} (version {E(nxt["id"][1:])}) in preparation: {total} planned changes, {done} done'
    if ctx.get("src"):
        line += f' \u00b7 <a href="{E(ctx["src"])}/src/branch/main/study/CHANGELOG.md">Change log</a>'
    changes = {c["n"]: c for c in m["planned_changes"]}
    cards = []
    for i, st in enumerate(m["steps"], 1):
        _, rkey, rwords = S.step_status(st, s)
        q = st["quote"]
        planned = "".join(f'<li><span class="pnum">{n}</span> {E(changes[n]["text"])}'
                          + (' <b>(done)</b>' if changes[n].get("state") == "done" else "") + "</li>" for n in st.get("planned") or [])
        code = (f'<code>{E(st["code"])}</code>' if st.get("code") else "not published yet")
        prod = "".join(f'<li>{E(x["what"])} {chip(RELEASE_WORDS[x["release"]], "rel-" + x["release"])}</li>' for x in st["produces"])
        qlink = f'/en/{E(q["from"])}/#{E(q["anchor"])}'
        cards.append(
            f'<li class="pcard step" id="s-{E(st["id"])}"><span class="snum">{i}</span><h3 class="pc-t">{E(st["title"])}</h3>'
            f'<p class="pc-meta sdetail">{E(st["technical"])}</p>'
            f'<blockquote class="squote">\u201c{E(q["text"])}\u201d<footer><a href="{qlink}">From the method page \u203a</a> {whose_chip(st)}</footer></blockquote>'
            f'<p class="pc-meta"><b>In the thesis:</b> done in 2023</p>'
            f'<p class="pc-meta"><b>In the revision:</b> <span class="rev rev-{rkey}">{E(rwords)}</span></p>'
            + (f'<ul class="plan">{planned}</ul>' if planned else "")
            + f'<p class="pc-meta"><b>Code:</b> {code}</p><ul class="prod">{prod}</ul></li>')
    return section("method", "Method", f'<p class="mline">{line}</p><ol class="pipe">{"".join(cards)}</ol>',
                   lead=notice(m["steps"], "The step names, the grouping into eight steps and which planned change touches which step are a draft by an AI. The quotes are from the method page."))


def runs(s, ctx):
    cards = []
    for rid, r in sorted(s["runs"].items(), key=lambda kv: str(kv[1].get("date")), reverse=True):
        rows = [("Method", version_label(s, r["method"])),
                ("Steps", ", ".join(next((x["title"] for x in s["method"]["steps"] if x["id"] == sid), sid) for sid in r.get("steps") or [])),
                ("Code", r.get("code") or "not recorded"), ("Environment", r.get("environment") or "not recorded"),
                ("Produced", ", ".join(o.get("path") or "a private output" for o in r.get("outputs") or []) or "nothing recorded"),
                ("Run by", r.get("ran_by") or "not recorded")]
        kept = "" if r.get("record_kept") else f'<p class="norec"><b>No run record was kept.</b> {E((r.get("notes") or "").replace("No run record was kept. ", ""))}</p>'
        cards.append(f'<li class="pcard run"><h3 class="pc-t">{E(r.get("title") or rid)}</h3><p class="pc-meta">{E(str(r.get("date") or ""))}</p>{kept}'
                     '<dl class="rdl sdetail">' + "".join(f"<dt>{E(k)}</dt><dd>{E(v)}</dd>" for k, v in rows) + "</dl></li>")
    shelf = "".join(f'<li class="ptile shelf"><b>{E(x["title"])}</b><span>{E(x["there"])}</span><span class="notset">{E(x["missing"])}</span></li>'
                    for x in s["method"]["shelf"])
    steps = "".join(f'<li class="{"lit" if x.get("reached") else "unlit"}"><b>{E(x["title"])}</b><span>{E(x["means"])}</span>'
                    f'<span class="rstate">{"Reached" if x.get("reached") else "Not yet"}</span></li>' for x in s["method"]["reproducibility"])
    body = (f'<h3 class="sub">Runs, newest first</h3><ul class="runlist">{"".join(cards)}</ul>'
            f'<h3 class="sub">What is saved</h3><ul class="shelfgrid">{shelf}</ul>'
            f'<h3 class="sub">How far the study can be reproduced</h3><ol class="repro">{steps}</ol>'
            '<p class="pc-meta">No badge pictures: a badge is given by reviewers.</p>')
    return section("runs", "Runs and what is saved", body)


# ---- the page -----------------------------------------------------------------------------------------------------------------

# ---- paper, explained, help, money, sources (4.7 to 4.9, 3.6) ----------------------------------------------------------------------

CHAPTER_STATE = {"as_converted": "As converted from the thesis", "being_revised": "Being revised", "revised_v1": "Revised for version 1"}


def paper(s, ctx):
    pp = s["paper"]
    chips = []
    for c in pp["chapters"]:
        links = []
        if c.get("linked") is False:
            links.append('<span class="pc-meta">The link is held back until the author has decided what the appendices show.</span>')
        else:
            links.append(f'<a href="/en/{E(c["page"])}/">Read</a>')
            if ctx.get("src"):
                links.append(f'<a href="{E(ctx["src"])}/commits/branch/main/paper/{E(c["page"])}.md">History</a>')
            links.append(f'<a href="/edit/#{E("WLF%20paper/" + c["page"] + ".md")}" rel="noopener" title="Only for invited reviewers">Comment in the editor</a>')
        chips.append(f'<li class="pcard chap"><h3 class="pc-t">{c["n"]}. {E(c["title"])}</h3>{chip(CHAPTER_STATE[c["state"]])}'
                     f'<p class="clinks pc-meta">{" \u00b7 ".join(links)}</p></li>')
    body = f'<ol class="chapgrid">{"".join(chips)}</ol><p class="pc-meta">{E(pp.get("latex_sentence") or "")}</p>'
    return section("paper", "The paper", body, lead=E("From the paper: the author's text, as converted from the 2023 thesis."))


def explained(s, ctx):
    st = S.finding_states(s)
    tiles = []
    for t in ctx.get("explained") or []:
        used = t.get("findings") or []
        extra = []
        if any(st.get(i, ("",))[0] == "recheck" for i in used):
            extra.append(chip("Rests on findings that are being re-checked", "st-recheck"))
        elif used and all(st.get(i, ("",))[0] == "thesis" for i in used):
            extra.append(chip("Made from the 2023 thesis"))
        tiles.append(f'<li class="pcard xt"><h3 class="pc-t"><a href="{E(t["href"])}">{E(t["title"])}</a></h3><p class="pc-meta">{E(t["note"])}</p>'
                     f'<p class="fchips">{"".join(extra)}</p></li>')
    if not tiles:
        return ""
    return section("explained", "The study explained", f'<ul class="fgrid">{"".join(tiles)}</ul>', lead=f"<b>{E(S.AI_UNCHECKED)}.</b> These were made by an AI from the 2023 thesis.")


def help_(s, ctx):
    cards = []
    for c in s["help"]["cards"]:
        links = "".join(f'<a href="{E(l["href"])}">{E(l["label"])}</a> ' for l in c.get("links") or [])
        cards.append(f'<li class="pcard hc"><h3 class="pc-t">{E(c["who"])}</h3><p class="pc-one">{E(c["ask"])}</p>'
                     f'<p class="pc-meta sdetail">Where this comes from: {E(c["source"])}</p><p class="pc-meta">{links}</p>'
                     f'<p><a class="sbtn hbtn" href="#saybox" data-kind="{E(c["kind"])}" data-part="help-{E(c["id"])}">Tell the author</a></p></li>')
    return section("help", "How to help", f'<ul class="fgrid">{"".join(cards)}</ul>', lead=notice([s["help"]], "The asks are taken from the method page, the paper and the two proposals."))


CHECK_KIND_WORDS = {"context": "Context, nothing to settle", "error": "Known wrong", "possible-error": "Suspected error", "proof-needed": "Needs proof"}


def forge_link(ctx, lt):
    """the thesis source place as a link to the forge file at that commit: /git/osos/wlf-propaganda/src/commit/<hash>/<file>#L<a>-L<b>"""
    base = (ctx.get("src") or "/git/osos/wlf-propaganda").rstrip("/")
    a, _, b = str(lt["lines"]).partition("-")
    frag = f"#L{a}-L{b}" if b else f"#L{a}"
    return f'<a href="{E(base)}/src/commit/{E(lt["commit"])}/{E(lt["file"])}{frag}">{E(lt["file"])}, lines {E(str(lt["lines"]))} (commit {E(lt["commit"])})</a>'


def checks(s, ctx):
    ck = s.get("checks")
    if not ck or not ck.get("checks"):
        return ""
    cards = []
    for c in ck["checks"]:
        fixed = f'<p class="pc-meta">Fixed by commit {E(c["fixed_by"])}</p>' if c.get("fixed_by") else ""
        cards.append(f'<li class="pcard" id="check-{E(c["id"])}"><h3 class="pc-t">{chip(CHECK_KIND_WORDS[c["kind"]])} {chip(c["state"].capitalize())}</h3>'
                     f'<p class="pc-one">{E(c["text"])}</p>'
                     f'<p class="pc-meta">Where it appears: {E(c["appears"])}</p>'
                     f'<p class="pc-meta">What would settle it: {E(c["settle"])}</p>'
                     f'<p class="pc-meta">Raised by: {E(c["source"])}</p>' +
                     (f'<p class="pc-meta">Thesis source: {forge_link(ctx, c["latex"])}</p>' if c.get("latex") else "") + f'{fixed}</li>')
    co = ck.get("coming") or {}
    coming = f'<h3 class="sub">{E(co["title"])}</h3><p class="pc-meta">{E(co["text"])}</p>' if co.get("title") else ""
    return section("checks", "To correct or prove", f'<ul class="fgrid">{"".join(cards)}</ul>' + coming,
                   lead=notice([ck], "What the author or the AI found that must be corrected, or proven, before the paper. Where the converted chapters and the LaTeX disagree, the LaTeX is the source."))


def money(s, ctx):
    m = ctx.get("money")
    if not m:
        return ""
    body = (f'<div class="dtiles m3"><div class="ptile"><b>{m["spent"]}</b><span>Spent on OSOS so far</span></div>'
            f'<div class="ptile"><b>{m["asked"]}</b><span>Asked, by the two proposals</span></div>'
            f'<div class="ptile"><b>{m["funded"]}</b><span>Funded</span></div></div>'
            '<p class="thesisnot"><b>The 2023 thesis work is not counted.</b> This is the time spent on this project on OSOS since December 2026.</p>')
    return section("money", "Money and time", body)


def sources(e, s, ctx):
    src = ctx.get("src")
    li = []
    if src:
        li += [f'<li><a href="{E(src)}">The repository</a></li>', f'<li><a href="{E(src)}/commits/branch/main">History of every change</a></li>',
               f'<li><a href="{E(src)}/src/branch/main/LICENSE">Licences</a></li>', f'<li><a href="{E(src)}/src/branch/main/PROVENANCE.md">What an AI made, what a person wrote</a></li>',
               f'<li><a href="{E(src)}/src/branch/main/LOG.md">The process log</a></li>']
    if s["journey"].get("doi"):
        li.append(f'<li><b>How to cite:</b> <a href="https://doi.org/{E(s["journey"]["doi"])}">{E(s["journey"]["doi"])}</a></li>')
    def row(title, items, none):
        c = "".join(f'<li class="pcard"><h3 class="pc-t"><a href="{E(x["url"])}">{E(x["title"])}</a></h3></li>' for x in items)
        return f'<h3 class="sub">{title}</h3>' + (f'<ul class="fgrid">{c}</ul>' if c else f'<p class="pc-meta">{none}</p>')
    body = (f'<ul class="plain srcs">{"".join(li)}</ul>'
            + row("Knowledge this project added", ctx.get("topics") or [], "None yet. The sources this project rests on will be listed here as knowledge topics.")
            + row("Ideas it came from", ctx.get("ideas") or [], "None recorded yet."))
    return section("sources", "Sources", body)


def review_line(slug, dist):
    """G9: 'Review: 7 open, 4 answered, 2 accepted': numbers only, from api/review-totals.json (tools/review_totals.py); nothing a reviewer wrote"""
    try:
        import json
        t = json.load(open(os.path.join(dist, "api/review-totals.json"), encoding="utf-8"))["projects"].get(slug)
    except Exception:
        return ""
    if not t or not sum(t.values()):
        return ""
    parts = [f"{t[k]} {w}" for k, w in (("open", "open"), ("answered", "answered"), ("accepted", "accepted"), ("declined", "declined"), ("closed", "closed")) if t.get(k)]
    return '<p class="aid2 review-line">Review: ' + ", ".join(parts) + '. What reviewers wrote is private while the review is blind.</p>'


def page(slug, e, all_, dist, s, ctx):
    secs = [("journey", "Journey", journey(s)), ("answer", "The answer so far", findings(slug, s, ctx)), ("dataset", "Dataset", dataset(s, ctx)),
            ("method", "Method", pipeline(s, ctx)), ("runs", "Runs", runs(s, ctx)), ("paper", "Paper", paper(s, ctx)),
            ("explained", "Explained", explained(s, ctx)), ("help", "Help", help_(s, ctx)), ("checks", "To correct or prove", checks(s, ctx)), ("money", "Money", money(s, ctx)),
            ("sources", "Sources", sources(e, s, ctx))]
    secs = [x for x in secs if x[2]]
    b = [head(slug, e, s, ctx), nav([(i, t) for i, t, _ in secs])] + [x for _, _, x in secs]
    rl = review_line(slug, dist) if dist else ""
    if rl:
        b.append(rl)
    b.append(f'<p class="aid2"><a href="/explore/#/map?focus={E(slug)}">See what this is connected to</a></p>')
    b.append(f'<p class="aid2"><a href="/explore/#/r/{E(slug)}">{E(SOURCE_WORDS.get("connections", ""))}</a></p>')
    b.append('<h2>Say something about this project</h2><div id="saybox"><p class="ainote">Writing to the author opens soon; for now the author reads every message by hand.</p></div>')
    return '<div class="pcx study">' + "\n".join(b) + "</div>"
