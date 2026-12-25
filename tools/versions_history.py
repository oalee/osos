#!/usr/bin/env python3
"""The History tab of /versions/ (docs/DESIGN-2026-12-12-VERSIONS.md, ticket V10): the Git history of the platform as a line of dots.
Built at build time from `git log --first-parent`: the history is nearly a straight line, so it is one vertical line with a dot for each change;
a merge is a small branch beside the line. No author names or e-mail addresses are read (the log format asks for hash, date, parents and
subject only). Each dot is a card: date, the subject in plain words, the pages it changed (site/pages.yml `sources`), and Try and Compare links
when that moment is kept as a page version. By default only published releases, named versions and merges are shown; "Show every commit"
shows the rest. Words come from site/versions-words.yml. Works on the repository only (no MyST)."""
import html, json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import versions_lib as L
import credit_labels
from study_words import public_subject

E = lambda s: html.escape(str(s), quote=True)
GIT = ["git", "-C", L.ROOT]
# Record numbers, work packages (including ranges) and task labels in commit
# subjects. Preserve the licence and scientific terms that also use capitals.
ID = re.compile(
    r"\b(?!(?:COVID-19|BY-SA|CC-BY-SA|ISCED-F)\b)"
    r"(?:[A-Z][A-Z0-9]*(?:-[A-Z0-9]{2,})+|(?:KI|[A-Z])\d{1,2})\b[:,]?\s*"
)
LOCAL_PATH = re.compile(
    r"(?:(?:/home|/tmp|/srv|/Users|/var/tmp|~)/|"
    r"(?<![\w/])(?:tools|tests|shell|site|editor|deploy|docs)/)[^\s,;)]+"
)
TAIL = re.compile(r"[\s.]*AI drafts?,? (?:not|never) reviewed by a (?:person|native speaker)\.?\s*$", re.I)


def privacy_words():
    try:
        return [w.strip().lower() for w in open(os.path.join(L.ROOT, ".privacy-words.txt"), encoding="utf-8") if w.strip()]
    except OSError:
        return []


def plain(subject, words):
    """a commit subject in plain words: no ids, no paths, no tail, short"""
    s = public_subject(credit_labels.public_subject(subject)).strip()
    s = re.sub(r"^Publish \d{4}-\d{2}-\d{2}(?: \(\d+\))?:\s*", "", s)
    s = re.sub(r"^Live:\s*", "", s)
    s = re.sub(r"\((?:[^()]*merge\+deploy|[^()]*Fable[^()]*)\)", "", s)
    s = s.replace("renamed from OSOS to " + L.brand.PREVIOUS["en"], "updated for a new project name")
    s = re.sub(r"\bOSOS_[A-Z_]+(?:=\d+)?", "the setting", s)
    s = L.brand.prose(TAIL.sub("", s))
    s = LOCAL_PATH.sub("", s)
    s = ID.sub("", s)
    s = re.sub(r"\b[0-9a-f]{7,40}\b", "", s)
    s = re.sub(r"\(\s*(?:to|and|,|\s)*\)", "", s)
    s = re.sub(r"\s+([:;,.])", r"\1", s)
    s = re.sub(r"\s{2,}", " ", s).strip(" :;,-+")
    s = s[:1].upper() + s[1:]
    if len(s) > 170:
        s = s[:170].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    if any(w in s.lower() for w in words):
        return ""
    return s


def commits():
    raw = subprocess.run(GIT + ["log", "--first-parent", "-m", "--no-renames", "--name-only", "--date=short",
                                "--format=%x1e%H%x1f%h%x1f%P%x1f%ad%x1f%s"], capture_output=True, text=True, errors="replace").stdout
    out = []
    for rec in raw.split("\x1e")[1:]:
        head, _, files = rec.partition("\n")
        f = head.split("\x1f")
        if len(f) < 5:
            continue
        out.append({"hash": f[0], "short": f[1], "parents": f[2].split(), "date": f[3], "subject": f[4], "files": [x for x in files.split("\n") if x.strip()]})
    return out


def side_count(c):
    if len(c["parents"]) < 2:
        return 0
    r = subprocess.run(GIT + ["rev-list", "--count", "%s..%s" % (c["parents"][0], c["parents"][1])], capture_output=True, text=True)
    return int(r.stdout.strip() or 0)


def stored_versions(pgs):
    """{short hash: [(page key, version id)]} for every stored version of a page that has a commit"""
    out = {}
    live = {}
    for p in pgs:
        if p.get("kind") == "whole":
            continue
        for r in L.releases(p["key"]):
            if os.path.isdir(os.path.join(L.STORE, p["key"], r["id"])) and r.get("commit"):
                out.setdefault(r["commit"][:7], []).append((p["key"], r["id"]))
    for e in L.entries():
        c = (e.get("commits") or {}).get("tip")
        if c and e.get("stored", True) and e.get("state") != "live" and os.path.isdir(os.path.join(L.STORE, e["page"], e["id"])):
            out.setdefault(str(c)[:7], []).append((e["page"], e["id"]))
    return out


def snapshot_commits():
    out = set()
    if os.path.isdir(L.SNAPS):
        for f in os.listdir(L.SNAPS):
            if f.endswith(".json"):
                try:
                    out.add(json.load(open(os.path.join(L.SNAPS, f)))["commit"][:7])
                except (OSError, KeyError, ValueError):
                    pass
    return out


def page_of(path, pgs):
    hit = []
    for p in pgs:
        if any(path.startswith(s) for s in p.get("sources") or []):
            hit.append(p["key"])
    return hit


def model(limit=None):
    pgs = [p for p in L.pages() if p.get("kind") != "whole"]
    sv, snaps, wordsl = stored_versions(pgs), snapshot_commits(), privacy_words()
    labelled = {str(c)[:7] for e in L.entries() for c in (e.get("commits") or {}).values() if c}
    cs = commits()
    out = []
    for c in cs[:limit]:
        keys = []
        for f in c["files"]:
            for k in page_of(f, pgs):
                if k not in keys:
                    keys.append(k)
        merge = len(c["parents"]) > 1
        published = bool(re.match(r"Publish \d{4}-\d{2}-\d{2}|Live:", c["subject"])) or c["short"] in snaps
        out.append({"hash": c["hash"], "short": c["short"], "date": c["date"], "text": plain(c["subject"], wordsl), "merge": merge,
                    "side": side_count(c) if merge else 0, "published": published, "labelled": c["short"] in labelled or c["short"] in sv,
                    "pages": keys, "versions": sv.get(c["short"], [])})
    return out


GRAPH_X = 12


def dot_svg(i, n, c):
    """one row of the line: the line through the row, the dot, and for a merge a small branch beside the line"""
    top = 0 if i else 22
    bot = "100%" if i < n - 1 else "22"
    s = ['<svg class="gr" width="30" height="100%" aria-hidden="true" focusable="false">']
    s.append('<line x1="%d" y1="%s" x2="%d" y2="%s" class="ln"/>' % (GRAPH_X, top, GRAPH_X, bot))
    if c["merge"]:
        s.append('<polyline points="%d,10 24,20 24,46 %d,56" class="br"/><circle cx="24" cy="33" r="3" class="bd"/>' % (GRAPH_X, GRAPH_X))
    cls = "dot pub" if c["published"] else ("dot lab" if c["labelled"] else "dot")
    s.append('<circle cx="%d" cy="22" r="%d" class="%s"/>' % (GRAPH_X, 7 if c["published"] or c["labelled"] else 5, cls))
    return "".join(s) + "</svg>"


def card(i, n, c, W, lang, titles):
    H = W["history"]
    t = lambda k: L.tr(H[k], lang)
    show = c["published"] or c["labelled"] or c["merge"]
    badges = []
    if c["published"]:
        badges.append(t("published"))
    if c["labelled"]:
        badges.append(t("labelled"))
    if c["merge"]:
        badges.append(t("merge"))
    s = '<li class="cm%s" data-core="%d" tabindex="%d" aria-label="%s">%s<div class="cd">' % (
        "" if show else " more", int(show), 0 if i == 0 else -1, E(c["date"] + " " + (c["text"] or t("small_change"))), dot_svg(i, n, c))
    s += '<p class="cdate"><time datetime="%s">%s</time>%s</p>' % (E(c["date"]), E(c["date"]), "".join('<span class="cb">%s</span>' % E(b) for b in badges))
    s += '<p class="ctext" lang="en" dir="ltr">%s</p>' % E(c["text"] or t("small_change"))
    if c["merge"] and c["side"]:
        s += '<p class="cmeta">%s</p>' % E(L.tr(W["history"]["merge"], lang) + " · " + str(c["side"]))
    if c["pages"]:
        s += '<p class="cmeta"><b>%s</b> %s</p>' % (E(t("pages")), E(", ".join(titles[k] for k in c["pages"])))
    acts = []
    pre = "/fa" if lang == "fa" else ""
    if c["versions"]:
        acts.append("<span>%s: %s</span>" % (E(t("try")), " \u00B7 ".join('<a href="/v/%s/%s%s">%s</a>' % (k, vid, E(titles["_a_" + k]), E(titles[k])) for k, vid in c["versions"])))
        acts.append("<span>%s: %s</span>" % (E(t("compare")), " \u00B7 ".join(
            '<a href="%s/versions/compare/?page=%s&amp;a=live&amp;b=%s">%s</a>' % (pre, E(k), E(vid), E(titles[k])) for k, vid in c["versions"])))
    acts.append('<a href="/git/osos/osos/commit/%s">%s</a>' % (E(c["short"]), E(t("git"))))
    return s + '<p class="cacts">%s</p></div></li>' % " ".join(acts)


CSS = """#hist-pages[hidden],#hist .cm[hidden]{display:none}#hist-pages button{min-height:44px}.hist{margin:0;padding:0;list-style:none}.cm{position:relative;display:flex;gap:.2rem;min-height:64px;outline-offset:-2px;border-radius:8px}.cm.more{display:none}.hist.all .cm.more{display:flex}
.cm:focus-visible,.cm:focus-within{background:var(--ol-accent-bg)}.gr{flex:0 0 30px;align-self:stretch;overflow:visible}.ln{stroke:var(--ob-muted);stroke-width:2}.br{stroke:var(--ob-muted);stroke-width:2;fill:none}.bd{fill:var(--ob-muted)}
.dot{fill:var(--ob-panel);stroke:var(--ob-muted);stroke-width:2}.dot.pub{fill:var(--ol-accent);stroke:var(--ol-accent)}.dot.lab{fill:var(--ob-text);stroke:var(--ob-text)}
.cd{padding:.35rem .2rem .7rem;min-width:0;flex:1}.cd p{margin:.15rem 0}.cdate{font-size:.85rem;color:var(--ob-muted);display:flex;gap:.5rem;flex-wrap:wrap;align-items:center}
.cb{font:600 .72rem/1 system-ui;border:1.5px solid currentColor;border-radius:999px;padding:.2rem .5rem}.ctext{font-size:1rem}.cmeta{font-size:.88rem;color:var(--ob-muted)}.cacts{display:flex;gap:.3rem 1rem;flex-wrap:wrap;font-size:.9rem}
.htools{display:flex;gap:1rem;align-items:center;flex-wrap:wrap;margin:.6rem 0}.tabs{display:flex;gap:.4rem;margin:1rem 0 .4rem}"""

# Shared arrow-key navigation for both Versions and the phone comparison.
TAB_KEYS = """function tabKeys(tabs){
 tabs.forEach(function(tab,i){
  tab.addEventListener('keydown',function(e){
   var next,dir=document.documentElement.dir==='rtl'?-1:1;
   if(e.key==='Home')next=0;
   else if(e.key==='End')next=tabs.length-1;
   else if(e.key==='ArrowRight')next=i+dir;
   else if(e.key==='ArrowLeft')next=i-dir;
   else return;
   e.preventDefault();
   var target=tabs[(next+tabs.length)%tabs.length];
   target.click();target.focus();
  });
 });
}
"""

JS = "(function(){" + TAB_KEYS + """var tl=document.querySelectorAll('.tabs button'),pn={list:document.getElementById('tab-list'),history:document.getElementById('tab-history')};
function open(k){
 tl.forEach(function(b){b.tabIndex=b.dataset.tab===k?0:-1;b.setAttribute('aria-selected',String(b.dataset.tab===k))});
 for(var x in pn)if(pn[x])pn[x].hidden=x!==k;
}
tabKeys(tl);
tl.forEach(function(b){b.addEventListener('click',function(){
 open(b.dataset.tab);
 history.replaceState(null,'',b.dataset.tab==='history'?'#history':location.pathname+location.search);
})});
function fromHash(){
 // Reveal the list before the shared bar focuses a link such as #p-site.
 if(location.hash==='#history')open('history');
 else if(!location.hash||location.hash.indexOf('#p-')===0)open('list');
 var id=location.hash.slice(1);
 var target=document.getElementById(id==='history'?'th':id);
 if(target&&(id==='history'||id.indexOf('p-')===0)){
  if(target.hidden)document.querySelector('.chips button[data-t="*"]').click();
  target.tabIndex=-1;target.focus();target.scrollIntoView();
 }
}
fromHash();
window.addEventListener('hashchange',fromHash);
var h=document.getElementById('hist'),eb=document.getElementById('hist-every');
if(!h)return;
var pager=document.getElementById('hist-pages'),start=0,size=10;
function showPage(offset){
 if(!pager)return;
 var rows=h.querySelectorAll('li.cm'),count=0,all=h.classList.contains('all');
 start=offset;
 rows.forEach(function(row){
  var include=all||row.dataset.core==='1';
  row.hidden=!include||count<start||count>=start+size;
  row.tabIndex=include&&count===start?0:-1;
  if(include)count++;
 });
 pager.hidden=count<=size;
 pager.firstElementChild.disabled=start===0;
 pager.lastElementChild.disabled=start+size>=count;
 pager.querySelector('output').textContent=(count?start+1:0)+'–'+Math.min(start+size,count)+' / '+count;
}
if(pager){
 pager.firstElementChild.onclick=function(){showPage(start-size);if(this.disabled)pager.lastElementChild.focus()};
 pager.lastElementChild.onclick=function(){showPage(start+size);if(this.disabled)pager.firstElementChild.focus()};
 showPage(0);
}
if(eb)eb.addEventListener('click',function(){
 var on=h.classList.toggle('all');
 eb.setAttribute('aria-pressed',on?'true':'false');
 eb.textContent=on?eb.dataset.b:eb.dataset.a;
 showPage(0);
});
function vis(){return Array.prototype.filter.call(h.querySelectorAll('li.cm'),function(l){return l.offsetParent!==null})}
h.addEventListener('keydown',function(e){var li=e.target.closest&&e.target.closest('li.cm');if(!li||!/^(ArrowDown|ArrowUp|Home|End)$/.test(e.key)||e.target!==li)return;
 var v=vis(),i=v.indexOf(li),n=e.key==='ArrowDown'?v[i+1]:e.key==='ArrowUp'?v[i-1]:e.key==='Home'?v[0]:v[v.length-1];if(!n)return;e.preventDefault();
 v.forEach(function(x){x.tabIndex=-1});n.tabIndex=0;n.focus()});
h.addEventListener('focusin',function(e){var li=e.target.closest('li.cm');if(li){vis().forEach(function(x){x.tabIndex=-1});li.tabIndex=0}})})();"""


def panel(W, lang, limit=None):
    H = W["history"]
    pgs = [p for p in L.pages() if p.get("kind") != "whole"]
    titles = {p["key"]: L.tr(p["title"], lang) for p in pgs}
    for p in pgs:   # the address of a page inside a stored version: the live address under /v/<page>/<version>
        titles["_a_" + p["key"]] = ((p["addresses"].get(lang) or p["addresses"].get("en") or ["/"])[0])
    cs = model(limit)
    s = '<section id="tab-history" role="tabpanel" aria-labelledby="th" hidden><h2 id="th">%s</h2><p>%s</p><p class="none">%s</p>' % (
        E(L.tr(H["h"], lang)), E(L.tr(H["intro"], lang)), E(L.tr(H["keys"], lang)))
    s += '<div class="htools"><button type="button" class="chip" id="hist-every" aria-pressed="false" aria-controls="hist" data-a="%s" data-b="%s">%s</button></div>' % (
        E(L.tr(H["every"], lang)), E(L.tr(H["fewer"], lang)), E(L.tr(H["every"], lang)))
    if lang == "en" and len(cs) > 10:
        s += ('<div class="htools" id="hist-pages" hidden>'
              '<button type="button" class="chip" aria-controls="hist">%s</button>'
              '<output aria-live="polite"></output>'
              '<button type="button" class="chip" aria-controls="hist">%s</button></div>'
              % (E(L.tr(H["newer"], lang)), E(L.tr(H["older"], lang))))
    s += '<ol class="hist" id="hist" aria-label="%s">%s</ol></section>' % (
        E(L.tr(H["graph_label"], lang)), "".join(card(i, len(cs), c, W, lang, titles) for i, c in enumerate(cs)))
    return s


if __name__ == "__main__":   # a quick look: the first rows as text
    for c in model(int(sys.argv[1]) if len(sys.argv) > 1 else 12):
        print(c["date"], "P" if c["published"] else "-", "L" if c["labelled"] else "-", "M%d" % c["side"] if c["merge"] else "  ", c["pages"], c["versions"], c["text"][:90])
