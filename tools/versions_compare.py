#!/usr/bin/env python3
"""The compare page: /versions/compare/ and /fa/versions/compare/ (docs/DESIGN-2026-12-12-VERSIONS.md, ticket V6).
  /versions/compare/?page=<key>&a=<version|live>&b=<version>
Two panes (iframes of the stored addresses; the live address for "live"), optionally scrolling together, a swap button, a panel "what changed"
(a line diff of the visible text, with + and - marks as well as colour), and the names, tags, dates and Git link of both versions.
Any two versions can be compared: live, previous, an experiment in any state. On a narrow screen the panes stack behind three tabs
(A, B, What changed). Works on the built HTML only (no MyST). All words come from site/versions-words.yml; nothing is worded here.
Called by tools/versions_page.py main(); the data is read in the browser from /osos-versions.json."""
import html, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import versions_lib as L
import topbar_nav
from versions_history import TAB_KEYS

E = lambda s: html.escape(str(s), quote=True)

CSS = """
.cmp-ctl{display:flex;flex-wrap:wrap;gap:.6rem 1rem;align-items:end;margin:1rem 0}.cmp-ctl label{display:flex;flex-direction:column;font-size:.85rem;gap:.15rem}
.cmp-ctl label{min-width:0}.cmp-ctl select{width:100%;min-width:0;text-overflow:ellipsis;font:inherit;padding:.4rem .5rem;border-radius:8px;border:1px solid var(--ob-muted);background:var(--ob-panel);color:inherit;min-height:44px;max-width:100%}
.cmp-ctl .sync{flex-direction:row;align-items:center;gap:.4rem;font-size:.95rem}
.cmp-metas{display:grid;grid-template-columns:1fr 1fr;gap:.8rem}.cmp-meta{border:1px solid var(--ob-line);border-radius:10px;padding:.6rem .9rem;font-size:.92rem}
.cmp-meta h3{margin:.2rem 0}.cmp-meta p{margin:.2rem 0}.cmp-meta .ab{font:700 .8rem system-ui;letter-spacing:.04em;opacity:.75}
.cmp-tabs{display:none;gap:.4rem;margin:.8rem 0}.cmp-tabs button{flex:1;min-height:44px}
.cmp-tabs button:focus-visible,.cmp-pane:focus-visible,.cmp-diff:focus-visible{outline:3px solid var(--ol-accent);outline-offset:3px}
.cmp-pane,.cmp-diff{scroll-margin-block-start:8rem}
.cmp-panes{display:grid;grid-template-columns:1fr 1fr;gap:.8rem;margin:.8rem 0}.cmp-pane{border:1px solid var(--ob-line);border-radius:10px;overflow:hidden;display:flex;flex-direction:column;min-width:0}
.cmp-pane header{padding:.3rem .7rem;font:700 .85rem system-ui;background:var(--ob-panel)}.cmp-pane iframe{border:0;width:100%;height:70vh;background:var(--ob-bg)}.cmp-pane .off{padding:1rem}
#cmp-main{max-width:none;overflow-x:hidden}
.cmp-diff{margin:1rem 0}.cmp-diff ul{margin:.4rem 0}.cmp-diff li{padding:.15rem .6rem;border-inline-start:4px solid transparent;font-size:.92rem;white-space:pre-wrap;overflow-wrap:anywhere;margin:0}
.cmp-diff li .mk{display:inline-block;width:1.3em;font-weight:800}.cmp-diff li.add{background:var(--ol-accent-bg);border-color:var(--ol-accent)}.cmp-diff li.del{background:var(--ob-panel);border-color:var(--ob-muted);text-decoration:line-through}
.cmp-diff li.ctx{color:var(--ob-muted);font-style:italic}.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
@media(max-width:760px){.cmp-tabs{display:flex}.cmp-metas{grid-template-columns:1fr}
#cmp-main[data-view=a] #meta-b,#cmp-main[data-view=b] #meta-a{display:none}.cmp-panes{grid-template-columns:1fr}
#cmp-main[data-view=a] #pane-b,#cmp-main[data-view=a] #cmp-diff,#cmp-main[data-view=b] #pane-a,#cmp-main[data-view=b] #cmp-diff,#cmp-main[data-view=diff] .cmp-panes{display:none}
.cmp-pane iframe{height:65vh}.cmp-ctl{display:grid;grid-template-columns:minmax(0,1fr)}.cmp-ctl button{width:100%}.cmp-ctl .sync{display:none}}"""

JS = "(function(){" + TAB_KEYS + r"""
var Q=new URLSearchParams(location.search),LANG=document documentElement_LANG,D=null,A=null,B=null,ig=null,sync=false,done={a:false,b:false},lines={a:[],b:[]};
function $(i){return document.getElementById(i)}
function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e}
function tx(o){return o?(o[LANG]||o.en||''):''}
function fill(s,m){for(var k in m)s=s.replace('{'+k+'}',m[k]);return s}
var main=$('cmp-main');
function key(){return Q.get('page')||'landing'}
function page(){return (D.pages||[]).filter(function(p){return p.key===key()})[0]}
function item(id){var p=page();return p&&p.items.filter(function(i){return i.id===id})[0]}
function urlOf(i){return i&&i.urls&&(i.urls[LANG]||i.urls.en)}
function idOf(v){if(v==='live'){var p=page();var l=p&&p.items.filter(function(i){return i.state==='live'})[0];return l?l.id:'live'}return v}
function name(i){return tx(i.title)}
function tags(i){return i.tags.map(function(t){return W.tags[t]}).join(' · ')}
function opts(sel,val){sel.textContent='';page().items.forEach(function(i){var o=el('option','',name(i)+' ('+tags(i)+')');o.value=i.state==='live'?'live':i.id;if(!urlOf(i))o.disabled=true;sel.appendChild(o)});sel.value=val}
function meta(box,ab,i){box.textContent='';box.appendChild(el('span','ab',W.ab[ab]));box.appendChild(el('h3','',name(i)));
 var t=el('p');i.tags.forEach(function(g){t.appendChild(el('span','tag t-'+g,W.tags[g]));t.appendChild(document.createTextNode(' '))});box.appendChild(t);
 if(i.date){box.appendChild(el('p','',W.date+': '+i.date))}
 if(i.changed&&i.state!=='live')box.appendChild(el('p','',tx(i.changed)));
 var l=el('p');var u=urlOf(i);if(u){var a=el('a','',W.open);a.href=u;l.appendChild(a);l.appendChild(document.createTextNode(' '))}
 var c=i.commits&&i.commits.tip;if(c){var g=el('a','',W.git);g.href='/git/osos/osos/commit/'+encodeURIComponent(c);l.appendChild(g)}box.appendChild(l)}
function pane(id,ab,i){var h=$(id);h.textContent='';h.appendChild(el('header','',W.ab[ab]+': '+name(i)));var u=urlOf(i);
 if(!u){h.appendChild(el('p','off',W.not_stored));return null}
 var f=document.createElement('iframe');f.title=W.ab[ab]+': '+name(i);f.src=u;h.appendChild(f);return f}
function textOf(doc){var out=[];if(!doc||!doc.body)return out;
 Array.prototype.forEach.call(doc.body.children,function(c){var id=c.id||'',cl=String(c.className||'');
  if(/^(SCRIPT|STYLE|NOSCRIPT)$/.test(c.tagName)||id==='osos-bar'||id==='osos-vbar'||id==='ob-versheet'||/ob-foot|ob-dock/.test(cl))return;
  (c.innerText||'').split('\n').forEach(function(s){s=s.replace(/\s+/g,' ').trim();if(s)out.push(s)})});return out}
function diff(a,b){var s=0;while(s<a.length&&s<b.length&&a[s]===b[s])s++;var ea=a.length,eb=b.length;while(ea>s&&eb>s&&a[ea-1]===b[eb-1]){ea--;eb--}
 var x=a.slice(s,ea),y=b.slice(s,eb),n=x.length,m=y.length,T=new Uint16Array((n+1)*(m+1)),w=m+1,i,j;
 for(i=n-1;i>=0;i--)for(j=m-1;j>=0;j--)T[i*w+j]=x[i]===y[j]?T[(i+1)*w+j+1]+1:Math.max(T[(i+1)*w+j],T[i*w+j+1]);
 var ops=[],k;for(k=0;k<s;k++)ops.push([' ',a[k]]);i=0;j=0;
 while(i<n&&j<m){if(x[i]===y[j]){ops.push([' ',x[i]]);i++;j++}else if(T[(i+1)*w+j]>=T[i*w+j+1]){ops.push(['-',x[i]]);i++}else{ops.push(['+',y[j]]);j++}}
 while(i<n)ops.push(['-',x[i++]]);while(j<m)ops.push(['+',y[j++]]);for(k=ea;k<a.length;k++)ops.push([' ',a[k]]);return ops}
function render(){var box=$('cmp-diff');box.textContent='';box.appendChild(el('h2','',W.changed_h));box.appendChild(el('p','',W.changed_intro));
 var a=lines.a.slice(0,1500),b=lines.b.slice(0,1500),ops=diff(a,b),add=0,del=0;
 ops.forEach(function(o){if(o[0]==='+')add++;if(o[0]==='-')del++});
 box.appendChild(el('p','',fill(W.lines_added,{x:add})+' · '+fill(W.lines_removed,{x:del})));
 if(lines.a.length>1500||lines.b.length>1500)box.appendChild(el('p','',W.too_long));
 if(!add&&!del){box.appendChild(el('p','',W.no_change));return}
 var ul=el('ul'),gap=0;
 function flush(){if(gap>0){var li=el('li','ctx','… '+W.same+' ('+gap+')');ul.appendChild(li)}gap=0}
 ops.forEach(function(o,k){if(o[0]===' '){var near=(ops[k-1]&&ops[k-1][0]!==' ')||(ops[k+1]&&ops[k+1][0]!==' ');if(near){flush();var li=el('li','ctx');li.appendChild(el('span','mk',' '));li.appendChild(el('span','',o[1]));li.lastChild.dir='auto';ul.appendChild(li)}else gap++}
  else{flush();var l=el('li',o[0]==='+'?'add':'del');var m=el('span','mk',o[0]==='+'?'+':'−');m.setAttribute('aria-hidden','true');l.appendChild(m);l.appendChild(el('span','sr',(o[0]==='+'?W.added:W.removed)+': '));var t=el('span','',o[1]);t.dir='auto';l.appendChild(t);ul.appendChild(l)}});
 flush();box.appendChild(ul)}
function ready(w,f){lines[w]=textOf(f.contentDocument);done[w]=true;if(done.a&&done.b)render()}
function hook(f,w){f.addEventListener('load',function(){var d,win;try{d=f.contentDocument;win=f.contentWindow;if(!d.body)throw 0}catch(e){done[w]=true;return}
 var st=d.createElement('style');st.textContent='#osos-vbar{display:none!important}';d.head.appendChild(st);
 win.addEventListener('scroll',function(){if(!sync||window.matchMedia('(max-width:760px)').matches)return;if(ig===w){ig=null;return}
  var o=w==='a'?$('pane-b').querySelector('iframe'):$('pane-a').querySelector('iframe');if(!o||!o.contentDocument)return;
  var se=d.scrollingElement||d.documentElement,oe=o.contentDocument.scrollingElement||o.contentDocument.documentElement;
  var r=win.pageYOffset/Math.max(1,se.scrollHeight-se.clientHeight);
  ig=w==='a'?'b':'a';o.contentWindow.scrollTo(0,r*(oe.scrollHeight-oe.clientHeight))},{passive:true});
 var tries=0;(function wait(){var n=textOf(d).join('').length;if(n>0||tries++>10){ready(w,f)}else setTimeout(wait,300)})()})}
function go(){var p=page();if(!p){main.appendChild(el('p','',W.not_found));return}
 var a=Q.get('a')||'live',b=Q.get('b')||(p.items.filter(function(i){return i.state!=='live'&&urlOf(i)})[0]||{id:'live'}).id;
 var ia=item(idOf(a)),ib=item(idOf(b));if(a==='live'&&p.items[0]&&p.items[0].state==='live')ia=p.items[0];if(b==='live')ib=p.items[0];
 if(!ia||!ib){main.appendChild(el('p','',W.not_found));return}
 A=ia;B=ib;done={a:false,b:false};lines={a:[],b:[]};$('cmp-diff').textContent=el('p','',W.loading).textContent;
 meta($('meta-a'),'a',ia);meta($('meta-b'),'b',ib);
 var fa=pane('pane-a','a',ia),fb=pane('pane-b','b',ib);if(fa)hook(fa,'a');else{done.a=true}if(fb)hook(fb,'b');else{done.b=true}
 if(done.a&&done.b)render();
 document.title=W.title+': '+name(ia)+' / '+name(ib)}
function url(){var q=new URLSearchParams();q.set('page',key());q.set('a',$('sel-a').value);q.set('b',$('sel-b').value);history.replaceState(null,'','?'+q.toString());Q=q}
function init(){var sp=$('sel-page');sp.textContent='';D.pages.forEach(function(p){if(p.kind==='whole'||p.items.length<2)return;var o=el('option','',tx(p.title));o.value=p.key;sp.appendChild(o)});sp.value=key();
 if(!page()){go();return}var p=page();var a=Q.get('a')||'live',b=Q.get('b')||(p.items.filter(function(i){return i.state!=='live'&&urlOf(i)})[0]||{id:'live'}).id;
 opts($('sel-a'),a);opts($('sel-b'),b);
 sp.onchange=function(){Q=new URLSearchParams();Q.set('page',sp.value);history.replaceState(null,'','?page='+sp.value);init()};
 $('sel-a').onchange=$('sel-b').onchange=function(){url();go()};
 $('swap').onclick=function(){var x=$('sel-a').value;$('sel-a').value=$('sel-b').value;$('sel-b').value=x;url();go()};
 $('sync').onchange=function(){ig=null;sync=this.checked};
 go()}
var tabs=document.querySelectorAll('.cmp-tabs button');
tabKeys(tabs);
function select(t){
 main.dataset.view=t.dataset.v;
 tabs.forEach(function(x){
  x.tabIndex=x===t?0:-1;
  x.setAttribute('aria-selected',String(x===t));
 });
}
tabs.forEach(function(t){t.addEventListener('click',function(){select(t)})});
function fragment(){
 var id=location.hash.slice(1);
 tabs.forEach(function(t){
  if(t.getAttribute('aria-controls')===id){select(t);$(id).focus();$(id).scrollIntoView()}
 });
}
window.addEventListener('hashchange',fragment);
fragment();
fetch('/osos-versions.json',{cache:'no-store'}).then(function(r){return r.json()}).then(function(d){D=d;init()},function(){main.appendChild(el('p','',W.not_found))});
})();"""


def words_for(W, lang):
    C = W["compare"]
    out = {k: L.tr(v, lang) for k, v in C.items()}
    out["tags"] = {k: L.tr(v, lang) for k, v in W["tags"].items()}
    out["ab"] = {"a": L.tr(C["pane_a"], lang), "b": L.tr(C["pane_b"], lang)}
    return out


def render(lang, W, css, *, dist=None):
    C = W["compare"]
    t = lambda k: E(L.tr(C[k], lang))
    ws = words_for(W, lang)
    other = "fa" if lang == "en" else "en"
    js = JS.replace("document documentElement_LANG", json.dumps(lang))
    return ('<!doctype html><html lang="%s" dir="%s"><head><meta charset="utf-8">' + topbar_nav.THEME +
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<meta name="robots" content="noindex"><meta name="color-scheme" content="light dark"><title>%s</title>'
            '<link rel="alternate" hreflang="en" href="/versions/compare/"><link rel="alternate" hreflang="fa" href="/fa/versions/compare/">'
            '%s<style>%s%s</style></head>'
            '<body>%s<main id="cmp-main" data-view="a"><h1 class="ol-h1">%s</h1><p class="ol-lead">%s</p>'
            '<noscript><p>%s</p></noscript>'
            '<div class="cmp-ctl"><label>%s<select id="sel-page"></select></label><label>%s<select id="sel-a"></select></label>'
            '<button type="button" id="swap">%s</button><label>%s<select id="sel-b"></select></label>'
            '<label class="sync"><input type="checkbox" id="sync"> %s</label></div>'
            '<div class="cmp-metas"><div class="cmp-meta" id="meta-a"></div><div class="cmp-meta" id="meta-b"></div></div>'
            '<div class="cmp-tabs" role="tablist"><button type="button" role="tab" id="choose-a" aria-controls="pane-a" data-v="a" aria-selected="true">%s</button>'
            '<button type="button" role="tab" id="choose-b" aria-controls="pane-b" data-v="b" tabindex="-1" aria-selected="false">%s</button>'
            '<button type="button" role="tab" id="choose-diff" aria-controls="cmp-diff" data-v="diff" tabindex="-1" aria-selected="false">%s</button></div>'
            '<div class="cmp-panes"><section class="cmp-pane" id="pane-a" role="tabpanel" tabindex="0" aria-labelledby="choose-a"></section><section class="cmp-pane" id="pane-b" role="tabpanel" tabindex="0" aria-labelledby="choose-b"></section></div>'
            '<section class="cmp-diff" id="cmp-diff" role="tabpanel" tabindex="0" aria-labelledby="choose-diff" aria-live="polite"></section>'
            '<p><a href="%s/versions/">%s</a></p>'
            '<script>var W=%s;%s</script><script src="/osos-version-bar.js" defer></script></main></body></html>') % (
        lang, "rtl" if lang == "fa" else "ltr", t("title"),
        topbar_nav.nav(lang, dist) + topbar_nav.TAG + topbar_nav.DOORS_TAG, css, CSS, topbar_nav.fallback(lang),
        t("h1"), t("intro"), t("need_js"),
        t("page"), t("version_a"), t("swap"), t("version_b"), t("sync"), t("pane_a"), t("pane_b"), t("diff_tab"),
        "" if lang == "en" else "/fa", t("back"), json.dumps(ws, ensure_ascii=False), js)


def write(dist, W, css):
    for lang, rel in (("en", "versions/compare"), ("fa", "fa/versions/compare")):
        os.makedirs(os.path.join(dist, rel), exist_ok=True)
        open(os.path.join(dist, rel, "index.html"), "w", encoding="utf-8").write(render(lang, W, css, dist=dist))
