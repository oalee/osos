#!/usr/bin/env python3
"""Write /versions/ (English) and /fa/versions/ (Farsi) and /osos-versions.json into a built site, from site/pages.yml, site/versions.yml,
the stored releases of each page (site/_build/pages/<page>/releases.json) and the whole-site snapshot records. Replaces the old list of
snapshots only (docs/DESIGN-2026-12-12-VERSIONS.md ticket V3). All words come from site/versions-words.yml; nothing is named here.
Usage: versions_page.py SNAPSHOTS_DIR DIST        (called by tools/snapshot.sh)
Per page the groups run: Live, Awaiting approval, open Experiments, Approved, Rejected, Previous. No ids and no counts are printed."""
import html, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import versions_lib as L
import versions_history

E = lambda s: html.escape(str(s), quote=True)
GROUP = {"live": 0, "awaiting": 1, "open": 2, "approved": 3, "rejected": 4, "previous": 5}
MAX_PREVIOUS = 10


def tags_of(e):
    if e["kind"] == "experiment":
        return ["experiment", e["state"]] if e["state"] != "open" else ["experiment"]
    return [e["state"]]


def dashboard_slug(item_id):
    try:
        items = L.yaml.safe_load(open(os.path.join(L.ROOT, "dev/options.yml"), encoding="utf-8")) or []
    except OSError:
        return None
    for it in items:
        if it.get("id") == item_id and it.get("publish") is not False:
            return L.slug(it.get("title"))
    return None


def ladder(page):
    """the page's project status as a step of the ladder (Proposed, Under way, Decided, Built), or None"""
    if not page.get("project"):
        return None
    st = next((p.get("status") for p in L.load("site/map/graph.yml").get("projects") or [] if p["slug"] == page["project"]), None)
    for s in L.load("site/map/views.yml").get("stages") or []:
        if st in (s.get("statuses") or []):
            return s["id"] if s["id"] in ("proposed", "underway", "decided", "built") else None
    return None


def model(W):
    out = []
    ents = L.entries()
    for p in L.pages():
        if p["kind"] == "whole":
            continue
        mine = [e for e in ents if e["page"] == p["key"]]
        rels = L.releases(p["key"])
        items = []
        known = {e["id"] for e in mine}
        if not mine:   # a page with no hand-written entry still has its live version
            items.append({"page": p["key"], "id": "live", "kind": "release", "state": "live", "title": p["title"], "what": None, "changed": None, "by": None, "date": ""})
        for e in mine:
            items.append(dict(e))
        # releases nobody named: the newest is the live page; the rest are listed as Previous
        live_since = rels[-1]["date"] if rels else None
        for r in rels[:-1][::-1]:
            if r["id"] in known:
                continue
            items.append({"page": p["key"], "id": r["id"], "kind": "release", "state": "previous", "date": r["date"], "auto": True,
                          "title": {lg: L.tr(W["release_title"], lg, x=L.tr(p["title"], lg), d=r["date"] + time.strftime(" %H:%M", time.localtime(r["created"]))) for lg in L.LANGS},
                          "what": None, "changed": None, "by": None, "commits": {"tip": r["commit"]}})
        prev = [i for i in items if i["state"] == "previous"]
        for extra in sorted(prev, key=lambda i: str(i["date"]), reverse=True)[MAX_PREVIOUS:]:
            items.remove(extra)
        for i in items:
            i["date"] = str(i["date"])
            i["tags"] = tags_of(i)
            urls = None
            addr = lambda lg: (p["addresses"].get(lg) or p["addresses"].get("en") or [None])[0]
            if i["state"] == "live":
                urls = {lg: addr(lg) for lg in L.LANGS}
                i["since"] = live_since
            elif i.get("stored", True) and os.path.isdir(os.path.join(L.STORE, p["key"], i["id"])) and p["kind"] in ("page", "app"):
                # the live address under the version's folder: /v/<page>/<version>/en/, /v/<page>/<version>/explore/#/people ...
                urls = {lg: "/v/%s/%s%s" % (p["key"], i["id"], addr(lg)) for lg in L.LANGS}
            i["urls"] = urls
            if i.get("decision"):
                i["decision_slug"] = dashboard_slug(i["decision"])
            i.pop("decision", None)
        items.sort(key=lambda i: (GROUP[i["state"]], [-ord(c) for c in i["date"]]))
        out.append({"key": p["key"], "title": p["title"], "addresses": p["addresses"], "kind": p["kind"], "ladder": ladder(p), "items": items})
    return out


def snapshots(snaps):
    vs = []
    for f in os.listdir(snaps):
        if f.endswith(".json"):
            v = json.load(open(os.path.join(snaps, f)))
            v["stored"] = os.path.isdir(os.path.join(snaps, f[:-5]))
            vs.append(v)
    vs.sort(key=lambda v: (v["date"], v["created"]), reverse=True)
    return vs


def tag_html(t, W, lang):
    return '<span class="tag t-%s">%s</span>' % (t, E(L.tr(W["tags"][t], lang)))


def item_html(it, W, lang, here=None):
    P = W["page"]
    g = lambda k: L.tr(it.get(k), lang) if it.get(k) else ""
    s = '<li class="v v-%s" data-tags="%s"><div class="vtags">%s</div><h3>%s</h3>' % (
        it["state"], " ".join(it["tags"]), "".join(tag_html(t, W, lang) for t in it["tags"]), E(g("title")))
    if g("what"):
        s += "<p>%s</p>" % E(g("what"))
    if g("changed") and it["state"] != "live":
        s += '<p class="ch"><b>%s</b> %s</p>' % (E(L.tr(P["changed"], lang)), E(g("changed")))
    meta = []
    if it.get("by") and it.get("date"):
        who = it["by"]["name"]
        who = L.tr(P["by_ai"], lang, x=who) if it["by"].get("kind") == "ai" else who
        meta.append(L.tr(P["made_by"], lang, who=who, d=it["date"]))
    if it.get("decided"):
        d = it["decided"]
        by = L.tr(W["dashboard"]["the_author"], lang) if d.get("by") == "the author" else d.get("by")
        meta.append(L.tr(P["decided"], lang, who=by, d=d.get("date")))
    if meta:
        s += '<p class="meta">%s</p>' % E(" · ".join(meta))
    if it.get("decided") and it["decided"].get("reason"):
        s += '<p class="why"><b>%s</b> %s</p>' % (E(L.tr(P["reason"], lang)), E(L.tr(it["decided"]["reason"], lang)))
    acts = []
    if it.get("urls"):
        acts.append('<a class="btn" href="%s">%s</a>' % (E(it["urls"][lang] or it["urls"]["en"]), E(L.tr(P["page_link"] if it["state"] == "live" else P["try"], lang))))
    elif it["state"] != "live":
        acts.append('<span class="off">%s</span>' % E(L.tr(P["not_stored"], lang)))
    if it.get("urls") and it["state"] != "live" and it.get("page"):
        pre = "/fa" if lang == "fa" else ""
        acts.append('<a href="%s/versions/compare/?page=%s&amp;a=live&amp;b=%s">%s</a>' % (pre, E(it["page"]), E(it["id"]), E(L.tr(P["compare_live"], lang))))
    if it.get("decision_slug"):
        acts.append('<a href="/%s/dashboard/#%s">%s</a>' % (lang, E(it["decision_slug"]), E(L.tr(P["decision_link"], lang))))
    c = it.get("commits") or {}
    if c.get("tip"):
        href = "/git/osos/osos/commit/%s" % c["tip"] if not c.get("from") else "/git/osos/osos/compare/%s%%5E...%s" % (c["from"], c["tip"])
        acts.append('<a href="%s">%s</a>' % (E(href), E(L.tr(P["git"], lang))))
    return s + '<div class="acts">%s</div></li>' % " ".join(acts)


def page_block(pg, W, lang):
    P = W["page"]
    s = '<section class="pgblock" id="p-%s" aria-labelledby="h-%s"><h2 id="h-%s">%s</h2>' % (pg["key"], pg["key"], pg["key"], E(L.tr(pg["title"], lang)))
    if pg.get("ladder"):
        steps = ["proposed", "underway", "decided", "built"]
        s += '<p class="ladder"><b>%s</b> %s</p>' % (E(L.tr(W["ladder"]["label"], lang)), " ".join(
            '<span class="step%s">%s</span>' % (" cur" if st == pg["ladder"] else "", E(L.tr(W["ladder"][st], lang))) for st in steps))
        if any(i["state"] == "awaiting" for i in pg["items"]):
            s += '<p class="ladder">%s</p>' % E(L.tr(W["ladder"]["awaiting"], lang))
    s += "<ul>" + "".join(item_html(i, W, lang) for i in pg["items"]) + "</ul>"
    if len(pg["items"]) <= 1:
        s += '<p class="none">%s</p>' % E(L.tr(P["no_other"], lang))
    return s + "</section>"


def scrub(message):
    """a commit message in plain words: no internal ids, no paths (the same rule as the History tab)"""
    import versions_history
    return versions_history.plain(message, versions_history.privacy_words()) or message.split(":")[0][:60]


def whole_site(vs, W, lang):
    P = W["page"]
    rows = ""
    for i, v in enumerate(vs):
        pub = bool(v.get("keep"))
        note = '<span class="note">%s</span>' % E(v["note"]) if v.get("note") else ""
        act = ('<button data-v="%s" data-a="%s" data-b="%s">%s</button>' % (E(v["name"]), E(L.tr(P["viewing_this"], lang)), E(L.tr(P["view_site"], lang)), E(L.tr(P["view_site"], lang)))
               if v["stored"] else '<div class="off">%s<code class="local" hidden>tools/build_version.sh %s</code></div>' % (E(L.tr(P["rebuild"], lang)), E(v["name"])))
        rows += '<li class="v%s" data-pub="%d"><div><span class="tag t-previous">%s</span> <b>%s</b>%s<br><span lang="en" dir="ltr">%s</span>%s</div>%s</li>\n' % (
            "" if pub else " every", int(pub), E(L.tr(W["tags"]["live" if i == 0 else "previous"], lang)), E(v["date"]),
            " <em>%s</em>" % E(L.tr(P["latest"], lang)) if i == 0 else "", E(scrub(v["message"])), note, act)
    return ('<section class="pgblock" id="p-site" aria-labelledby="h-site"><h2 id="h-site">%s</h2><p>%s</p>'
            '<p><button class="chip" id="every" data-a="%s" data-b="%s">%s</button> <a class="btn" href="/%s/" id="today">%s</a></p><ul id="sitelist">\n%s</ul></section>') % (
        E(L.tr(P["whole_h"], lang)), E(L.tr(P["whole_intro"], lang)), E(L.tr(P["show_every"], lang)), E(L.tr(P["hide_every"], lang)),
        E(L.tr(P["show_every"], lang)), lang, E(L.tr(P["stay_today"], lang)), rows)


CSS = versions_history.CSS + """body{font:17px/1.55 system-ui,sans-serif;margin:0;color:#1d2330;background:#fff}
main{max-width:50rem;margin:0 auto;padding:1rem 1.2rem 3rem}h1{margin:.6rem 0}h2{margin:2rem 0 .4rem;border-bottom:1px solid #cfd5df;padding-bottom:.2rem}h3{margin:.3rem 0;font-size:1.05rem}
ul{list-style:none;padding:0}li.v{border:1px solid #cfd5df;border-radius:10px;padding:.7rem 1rem;margin:.6rem 0}li.v p{margin:.25rem 0}
.vtags{display:flex;gap:.4rem;flex-wrap:wrap}.tag{font:600 .78rem/1 system-ui;padding:.25rem .55rem;border-radius:999px;border:1.5px solid currentColor;display:inline-block}
.t-live{color:#0a6b3a}.t-previous{color:#555e6e}.t-experiment{color:#5a3fb0}.t-awaiting{color:#8a4b00}.t-approved{color:#0a6b3a}.t-rejected{color:#a22}
.meta,.note,.none,.off{font-size:.88rem;opacity:.8}.acts{display:flex;gap:.8rem;flex-wrap:wrap;align-items:center;margin-top:.4rem}.acts a{color:#0b6e6e}
code{background:#eef1f5;padding:0 .3rem;border-radius:4px}.ladder{font-size:.92rem;margin:.2rem 0}.step{padding:.1rem .5rem;border:1px solid #cfd5df;border-radius:6px;margin-inline-end:.2rem;opacity:.7}.step.cur{opacity:1;font-weight:700;border-color:#0b6e6e;color:#0b6e6e}
button,.btn{font:inherit;padding:.5rem .9rem;border-radius:8px;border:1px solid #0b6e6e;background:#0b6e6e;color:#fff;cursor:pointer}a.btn{text-decoration:none;display:inline-block;color:#fff!important}
.chips{display:flex;gap:.4rem;flex-wrap:wrap;margin:.8rem 0}.chip{background:transparent;color:inherit;border:1.5px solid #8a93a3;padding:.3rem .8rem;border-radius:999px}.chip[aria-pressed=true]{background:#0b6e6e;color:#fff;border-color:#0b6e6e}
li.every{display:none}#sitelist.all li.every{display:block}#sitelist li.v{display:flex;gap:1rem;align-items:center;justify-content:space-between}
a{color:#0b6e6e}.steward{border-inline-start:4px solid #0b6e6e;padding:.2rem .9rem;margin:1rem 0}
@media(prefers-color-scheme:dark){body{background:#14181f;color:#e6e9ef}li.v,h2{border-color:#333b4a}code{background:#262d3a}.t-live,.t-approved{color:#5fd391}.t-previous{color:#aab2c2}.t-experiment{color:#b9a6ff}.t-awaiting{color:#ffb766}.t-rejected{color:#ff8d8d}.acts a{color:#6fd3d3}.step{border-color:#333b4a}}
@media(max-width:560px){#sitelist li.v{flex-direction:column;align-items:stretch}}"""

JS = """var cur=(document.cookie.match(/(?:^|;\\s*)osos_version=([^;]+)/)||[])[1];
if(['localhost','127.0.0.1','::1','[::1]'].indexOf(location.hostname)>-1)document.querySelectorAll('.local').forEach(function(e){e.hidden=false});
document.querySelectorAll('button[data-v]').forEach(function(b){if(b.dataset.v===cur){b.textContent=b.dataset.a;b.disabled=true}
 b.addEventListener('click',function(){document.cookie='osos_version='+b.dataset.v+'; Path=/; Max-Age=31536000; SameSite=Lax';location.href=LANGROOT})});
var t=document.getElementById('today');if(t)t.addEventListener('click',function(){document.cookie='osos_version=; Max-Age=0; Path=/; SameSite=Lax'});
var ev=document.getElementById('every');if(ev)ev.addEventListener('click',function(){var l=document.getElementById('sitelist'),on=l.classList.toggle('all');ev.textContent=on?ev.dataset.b:ev.dataset.a});
var chips=document.querySelectorAll('.chips button');chips.forEach(function(c){c.addEventListener('click',function(){
 chips.forEach(function(x){x.setAttribute('aria-pressed',x===c?'true':'false')});var k=c.dataset.t;
 document.querySelectorAll('li.v[data-tags]').forEach(function(li){li.hidden=k!=='*'&&(' '+li.dataset.tags+' ').indexOf(' '+k+' ')<0});
 document.querySelectorAll('.pgblock').forEach(function(s){var li=s.querySelectorAll('li.v[data-tags]');if(li.length)s.hidden=!Array.prototype.some.call(li,function(x){return!x.hidden})})})});"""


def render(lang, W, pgs, vs, history=""):
    P = W["page"]
    other = "fa" if lang == "en" else "en"
    used = [t for t in W["tags"] if any(t in i["tags"] for pg in pgs for i in pg["items"])]
    chips = '<button class="chip" data-t="*" aria-pressed="true">%s</button>' % E(L.tr(P["all_tags"], lang)) + "".join(
        '<button class="chip" data-t="%s" aria-pressed="false">%s</button>' % (t, E(L.tr(W["tags"][t], lang))) for t in used)
    base = "" if lang == "en" else "/fa"
    return ('<!doctype html><html lang="%s" dir="%s"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            '<meta name="robots" content="noindex"><meta name="color-scheme" content="light dark"><title>%s</title>'
            '<link rel="alternate" hreflang="en" href="/versions/"><link rel="alternate" hreflang="fa" href="/fa/versions/">'
            '<link rel="stylesheet" href="/assets/osos-topbar.css"><script src="/assets/osos-topbar.js"></script>'
            '<link rel="stylesheet" href="/assets/osos-doors.css"><script src="/assets/osos-doors.js"></script><style>%s</style></head><body><main>'
            '<h1>%s</h1><p>%s</p><div class="steward"><p>%s <a href="/%s/dashboard/">%s</a></p></div>'
            '<div class="tabs" role="tablist"><button type="button" role="tab" data-tab="list" aria-selected="true">%s</button><button type="button" role="tab" data-tab="history" aria-selected="false">%s</button></div>'
            '<section id="tab-list"><div class="chips" role="group" aria-label="%s">%s</div>%s%s</section>%s'
            '<script>var LANGROOT="/%s/";%s</script><script>%s</script><script src="/osos-version-bar.js" defer></script></main></body></html>') % (
        lang, "rtl" if lang == "fa" else "ltr", E(L.tr(P["title"], lang)), CSS, E(L.tr(P["h1"], lang)), E(L.tr(P["intro"], lang)),
        E(L.tr(P["steward_line"], lang)), lang, E(L.tr(P["dashboard_link"], lang)), E(L.tr(P["tab_list"], lang)), E(L.tr(P["tab_history"], lang)),
        E(L.tr(P["filter"], lang)), chips,
        "".join(page_block(pg, W, lang) for pg in pgs), whole_site(vs, W, lang), history, lang, JS, versions_history.JS)


def main(snaps, dist):
    W = L.words()
    pgs = model(W)
    vs = snapshots(snaps)
    for lang, rel in (("en", "versions"), ("fa", "fa/versions")):
        os.makedirs(os.path.join(dist, rel), exist_ok=True)
        open(os.path.join(dist, rel, "index.html"), "w", encoding="utf-8").write(render(lang, W, pgs, vs, versions_history.panel(W, lang)))
    import versions_compare
    versions_compare.write(dist, W, CSS)
    data = {"versions": vs, "pages": pgs, "words": {k: W[k] for k in ("tags", "bar", "control", "title_prefix", "timeline")}}
    json.dump(data, open(os.path.join(dist, "osos-versions.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False, default=str)
    # Both staging and the release snapshot now have their public release list.
    if os.path.isfile(os.path.join(dist, "api/papers.json")):
        import feeds
        feeds.build(dist, vs)
    print("versions page: %d pages, %d whole-site versions (%d stored)" % (len(pgs), len(vs), sum(v["stored"] for v in vs)))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
