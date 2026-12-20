#!/usr/bin/env python3
"""Write /versions/ (English) and /fa/versions/ (Farsi) and /osos-versions.json into a built site, from site/pages.yml, site/versions.yml,
the stored releases of each page (site/_build/pages/<page>/releases.json) and the whole-site snapshot records. Replaces the old list of
snapshots only (docs/DESIGN-2026-12-12-VERSIONS.md ticket V3). All words come from site/versions-words.yml; nothing is named here.
Usage: versions_page.py SNAPSHOTS_DIR DIST        (called by tools/snapshot.sh)
Per page the groups run: Live, Awaiting approval, open Experiments, Approved, Rejected, Previous. No ids and no counts are printed."""
import html, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import versions_lib as L
import topbar_nav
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
                # A pre-directory snapshot only has the Explorer bundle.
                prefix = "/v/%s/%s" % (p["key"], i["id"])
                urls = {lg: prefix + addr(lg) for lg in L.LANGS}
                if p.get("directory") and p["directory"] == addr("en"):
                    folder = os.path.join(L.STORE, p["key"], i["id"])
                    if not os.path.isfile(os.path.join(folder, addr("en").strip("/"), "index.html")):
                        urls = {lg: prefix + p["addresses"]["en"][1] for lg in L.LANGS}
            i["urls"] = urls
            if i.get("decision"):
                i["decision_slug"] = dashboard_slug(i["decision"])
            i.pop("decision", None)
        items.sort(key=lambda i: (GROUP[i["state"]], [-ord(c) for c in i["date"]]))
        out.append({"key": p["key"], "title": p["title"], "addresses": p["addresses"], "kind": p["kind"], "ladder": ladder(p), "items": items})
    return out


def snapshots(snaps):
    vs = []
    words = versions_history.privacy_words()
    for f in os.listdir(snaps):
        if f.endswith(".json"):
            with open(os.path.join(snaps, f), encoding="utf-8") as file:
                v = json.load(file)
            # Project public text once for both the list and the JSON used by the bar.
            for field in ("message", "note"):
                v[field] = versions_history.plain(v.get(field) or "", words)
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
        acts.append('<a href="%s">%s</a>' % (E(it["urls"][lang] or it["urls"]["en"]), E(L.tr(P["page_link"] if it["state"] == "live" else P["try"], lang))))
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


def landing_trials(dist, W, lang):
    """Direct links under Landing, outside the stored releases and their comparison tool."""
    if not dist or lang != "en":
        return ""
    routes = {key: f"/en/preview/landing-{key}/" for key in ("a", "b")}
    if not all(os.path.isfile(os.path.join(dist, u.strip("/"), "index.html")) for u in routes.values()):
        return ""
    t = L.load("site/landing-preview.yml")[lang]
    return ('<li class="v v-open" data-tags="experiment">' + tag_html("experiment", W, lang)
            + '<h3>' + E(t["trials"]) + '</h3><div class="acts">'
            + "".join(f'<a href="{routes[k]}">{E(d["label"])} · {E(d["title"])}</a>'
                      for k, d in t["designs"].items())
            + '</div></li>')


def page_block(pg, W, lang, *, dist=None):
    P = W["page"]
    s = '<section class="pgblock" id="p-%s" aria-labelledby="h-%s"><h2 id="h-%s">%s</h2>' % (pg["key"], pg["key"], pg["key"], E(L.tr(pg["title"], lang)))
    if pg.get("ladder"):
        steps = ["proposed", "underway", "decided", "built"]
        s += '<p class="ladder"><b>%s</b> %s</p>' % (E(L.tr(W["ladder"]["label"], lang)), " ".join(
            '<span class="step%s">%s</span>' % (" cur" if st == pg["ladder"] else "", E(L.tr(W["ladder"][st], lang))) for st in steps))
        if any(i["state"] == "awaiting" for i in pg["items"]):
            s += '<p class="ladder">%s</p>' % E(L.tr(W["ladder"]["awaiting"], lang))
    trials = landing_trials(dist, W, lang) if pg["key"] == "landing" else ""
    s += "<ul>" + "".join(item_html(i, W, lang) + (trials if i["state"] == "live" else "")
                          for i in pg["items"]) + "</ul>"
    if not trials and len(pg["items"]) <= 1:
        s += '<p class="none">%s</p>' % E(L.tr(P["no_other"], lang))
    return s + "</section>"


def whole_site(vs, W, lang):
    P = W["page"]
    rows = ""
    for i, v in enumerate(vs):
        stored = v["stored"]  # keep is a retention flag, not availability
        note = '<span class="note">%s</span>' % E(v["note"]) if v.get("note") else ""
        act = ('<button data-v="%s" data-a="%s" data-b="%s">%s</button>' % (E(v["name"]), E(L.tr(P["viewing_this"], lang)), E(L.tr(P["view_site"], lang)), E(L.tr(P["view_site"], lang)))
               if stored else '<div class="off">%s</div>' % E(L.tr(P["rebuild"], lang)))
        rows += '<li class="v%s"><div><span class="tag t-previous">%s</span> <b>%s</b>%s<br><span lang="en" dir="ltr">%s</span>%s</div>%s</li>\n' % (
            "" if stored else " every", E(L.tr(W["tags"]["live" if i == 0 else "previous"], lang)), E(v["date"]),
            " <em>%s</em>" % E(L.tr(P["latest"], lang)) if i == 0 else "", E(v["message"] or L.tr(W["history"]["small_change"], lang)), note, act)
    return ('<section class="pgblock" id="p-site" aria-labelledby="h-site"><h2 id="h-site">%s</h2><p>%s</p>'
            '<p class="site-actions"><button type="button" class="chip" id="every" hidden aria-controls="sitelist" aria-expanded="false" data-a="%s" data-b="%s">%s</button> <a href="/%s/" id="today">%s</a></p><ul id="sitelist">\n%s</ul></section>') % (
        E(L.tr(P["whole_h"], lang)), E(L.tr(P["whole_intro"], lang)), E(L.tr(P["show_every"], lang)), E(L.tr(P["hide_every"], lang)),
        E(L.tr(P["show_every"], lang)), lang, E(L.tr(P["stay_today"], lang)), rows)


CSS = versions_history.CSS + """
body{font:17px/1.55 system-ui,sans-serif;margin:0;color:var(--ob-text);background:var(--ob-bg)}
main{max-width:50rem;margin:0 auto;padding:1rem 1.2rem 3rem;overflow-wrap:anywhere}
main h2{margin:2rem 0 .4rem;border-bottom:1px solid var(--ob-line);padding-bottom:.2rem}
main h3{margin:.3rem 0;font-size:1.05rem}
main ul{list-style:none;padding:0}
li.v{border:1px solid var(--ob-line);border-radius:10px;padding:.7rem 1rem;margin:.6rem 0;background:var(--ob-panel)}
li.v p{margin:.25rem 0}
.vtags,.ladder,.acts,.chips,.site-actions{display:flex;align-items:center;gap:.4rem;flex-wrap:wrap}
.tag{font:600 .8rem/1.2 system-ui,sans-serif;padding:.25rem .55rem;border-radius:999px;border:1px solid currentColor;display:inline-block}
.t-live,.t-approved,.step.cur{font-weight:700;color:var(--ol-accent);background:var(--ol-accent-bg);border-color:currentColor}
.meta,.note,.none,.off,.step,.t-previous{color:var(--ob-muted)}
.meta,.note,.none,.off{font-size:.9rem}
.acts,.site-actions{gap:.2rem 1rem;margin-top:.4rem}
.acts a,.site-actions a,.cacts a,.cmp-meta a{display:inline-flex;align-items:center;min-height:44px}
.ladder{font-size:.92rem;margin:.2rem 0}
.step{padding:.1rem .5rem;border:1px solid var(--ob-line);border-radius:6px}
main button{font:inherit;min-height:44px;padding:.4rem .9rem;border-radius:8px;cursor:pointer}
main button,main button[aria-selected=true],main button[aria-pressed=true]{border:1px solid var(--ol-accent);background:var(--ol-accent);color:var(--ol-accent-ink)}
main button:disabled{cursor:default}
main button[aria-selected=false],main .chip{background:transparent;color:inherit;border:1px solid var(--ob-muted)}
.chips{margin:.8rem 0}
main .chip{border-radius:999px}
#sitelist li.v:not([hidden]){display:flex;gap:1rem;align-items:center;justify-content:space-between}
#sitelist li.v>div{flex:1}
main a{color:var(--ol-accent);text-underline-offset:.2em}
.tabs button:focus-visible,.pgblock:focus-visible,#th:focus-visible{outline:3px solid var(--ol-accent);outline-offset:3px}
.pgblock,#th{scroll-margin-block-start:8rem}
.steward{border-inline-start:4px solid var(--ol-accent);padding:.2rem .9rem;margin:1rem 0}
@media(max-width:560px){#sitelist li.v:not([hidden]){flex-direction:column;align-items:stretch}}
"""

JS = """var cur=(document.cookie.match(/(?:^|;\\s*)osos_version=([^;]+)/)||[])[1];
document.querySelectorAll('button[data-v]').forEach(function(b){if(b.dataset.v===cur){b.textContent=b.dataset.a;b.disabled=true}
 b.addEventListener('click',function(){document.cookie='osos_version='+b.dataset.v+'; Path=/; Max-Age=31536000; SameSite=Lax';location.href=LANGROOT})});
var t=document.getElementById('today');if(t)t.addEventListener('click',function(){document.cookie='osos_version=; Max-Age=0; Path=/; SameSite=Lax'});
var ev=document.getElementById('every'), missing=document.querySelectorAll('#sitelist .every');
if(ev && missing.length && missing.length < document.querySelectorAll('#sitelist li').length){
 function expand(all){
  missing.forEach(function(row){row.hidden=!all});
  ev.setAttribute('aria-expanded',String(all));
  ev.textContent=all?ev.dataset.b:ev.dataset.a;
 }
 expand(false);
 ev.hidden=false;
 ev.addEventListener('click',function(){expand(ev.getAttribute('aria-expanded')!=='true')});
}
var chips=document.querySelectorAll('.chips button');chips.forEach(function(c){c.addEventListener('click',function(){
 chips.forEach(function(x){x.setAttribute('aria-pressed',x===c?'true':'false')});var k=c.dataset.t;
 document.querySelectorAll('li.v[data-tags]').forEach(function(li){li.hidden=k!=='*'&&(' '+li.dataset.tags+' ').indexOf(' '+k+' ')<0});
 document.querySelectorAll('.pgblock').forEach(function(s){var li=s.querySelectorAll('li.v[data-tags]');if(li.length)s.hidden=!Array.prototype.some.call(li,function(x){return!x.hidden})})})});"""


def render(lang, W, pgs, vs, history="", *, dist=None):
    P = W["page"]
    used = [t for t in W["tags"] if any(t in i["tags"] for pg in pgs for i in pg["items"])]
    chips = '<button class="chip" data-t="*" aria-pressed="true">%s</button>' % E(L.tr(P["all_tags"], lang)) + "".join(
        '<button class="chip" data-t="%s" aria-pressed="false">%s</button>' % (t, E(L.tr(W["tags"][t], lang))) for t in used)
    return ('<!doctype html><html lang="%s" dir="%s"><head><meta charset="utf-8">' + topbar_nav.THEME +
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<meta name="robots" content="noindex"><meta name="color-scheme" content="light dark"><title>%s</title>'
            '<link rel="alternate" hreflang="en" href="/versions/"><link rel="alternate" hreflang="fa" href="/fa/versions/">'
            '%s<style>%s</style></head><body>%s<main>'
            '<h1 class="ol-h1">%s</h1><p class="ol-lead">%s <a href="#p-site">%s</a></p><div class="steward"><p>%s <a href="/%s/dashboard/">%s</a></p></div>'
            '<div class="tabs" role="tablist"><button type="button" role="tab" id="list-tab" aria-controls="tab-list" data-tab="list" aria-selected="true">%s</button><button type="button" role="tab" aria-controls="tab-history" data-tab="history" aria-selected="false">%s</button></div>'
            '<section id="tab-list" role="tabpanel" aria-labelledby="list-tab"><div class="chips" role="group" aria-label="%s">%s</div>%s%s</section>%s'
            '<script>var LANGROOT="/%s/";%s</script><script>%s</script><script src="/osos-version-bar.js" defer></script></main></body></html>') % (
        lang, "rtl" if lang == "fa" else "ltr", E(L.tr(P["title"], lang)),
        topbar_nav.nav(lang, dist) + topbar_nav.TAG + topbar_nav.DOORS_TAG, CSS, topbar_nav.fallback(lang),
        E(L.tr(P["h1"], lang)), E(L.tr(P["intro"], lang)), E(L.tr(W["control"]["whole_site"], lang)),
        E(L.tr(P["steward_line"], lang)), lang, E(L.tr(P["dashboard_link"], lang)), E(L.tr(P["tab_list"], lang)), E(L.tr(P["tab_history"], lang)),
        E(L.tr(P["filter"], lang)), chips,
        "".join(page_block(pg, W, lang, dist=dist) for pg in pgs), whole_site(vs, W, lang), history, lang, JS, versions_history.JS)


def main(snaps, dist):
    W = L.words()
    pgs = model(W)
    vs = snapshots(snaps)
    for lang, rel in (("en", "versions"), ("fa", "fa/versions")):
        os.makedirs(os.path.join(dist, rel), exist_ok=True)
        open(os.path.join(dist, rel, "index.html"), "w", encoding="utf-8").write(render(lang, W, pgs, vs, versions_history.panel(W, lang), dist=dist))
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
