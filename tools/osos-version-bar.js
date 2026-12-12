/* OSOS version bar. Included in every page; served from the current build at /osos-version-bar.js.
   It shows a bar on every view that is not the live site, and the bar cannot be dismissed:
   1. the cookie osos_version is set: the whole site is served from a frozen build ("Whole site as of <date>");
   2. the address is /v/<page>/<version>/...: one page is served from the page store (a previous version or an experiment).
   Words (tags, "You are viewing", "Back to live") come from /osos-versions.json, which tools/versions_page.py writes from
   site/versions-words.yml; nothing is worded here. */
(function () {
  var lang = document.documentElement.lang === 'fa' ? 'fa' : 'en';
  var m = document.cookie.match(/(?:^|;\s*)osos_version=([^;]+)/);
  var pm = location.pathname.match(/^\/v\/([^/]+)\/([^/]+)\//);
  if (!m && !pm) return;
  function W(node, fill) {
    var s = (node && (node[lang] || node.en)) || '';
    for (var k in (fill || {})) s = s.replace('{' + k + '}', fill[k]);
    return s;
  }
  function el(tag, css, text) { var e = document.createElement(tag); if (css) e.style.cssText = css; if (text) e.textContent = text; return e; }
  var LINK = 'color:#fff;text-decoration:underline;';
  var BTN = LINK + 'background:rgba(255,255,255,.18);padding:3px 10px;border-radius:999px;';
  function show(text, back, bg) {
    if (document.getElementById('osos-vbar')) return;
    var b = el('div', 'background:' + (bg || '#7a3e00') + ';color:#fff;font:600 14px/1.35 system-ui,sans-serif;padding:8px 14px;display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center;justify-content:center;text-align:center;position:relative;z-index:99999');
    b.id = 'osos-vbar'; b.setAttribute('role', 'status'); b.dir = lang === 'fa' ? 'rtl' : 'ltr';
    b.appendChild(el('span', '', text));
    var a = el('a', BTN, W(words.bar && words.bar.back)); a.href = back.href;
    if (back.fn) a.addEventListener('click', function (e) { e.preventDefault(); back.fn(); });
    var l = el('a', LINK + 'font-weight:400', W(words.bar && words.bar.all)); l.href = (lang === 'fa' ? '/fa' : '') + '/versions/';
    b.appendChild(a); b.appendChild(l);
    document.body.insertBefore(b, document.body.firstChild);
    // single-page apps may rebuild the body: put the bar back if it disappears
    new MutationObserver(function () { if (!document.getElementById('osos-vbar')) document.body.insertBefore(b, document.body.firstChild); })
      .observe(document.body, { childList: true });
  }
  var words = {};
  function whole(data) {
    var name = decodeURIComponent(m[1]);
    var v = ((data && data.versions) || []).filter(function (x) { return x.name === name; })[0];
    show(W(words.bar && words.bar.viewing) + ' ' + W(words.bar && words.bar.whole_site, { x: v ? v.date : name }) + ' · ' + W(words.bar && words.bar.not_live),
      { href: '/', fn: function () { document.cookie = 'osos_version=; Max-Age=0; Path=/; SameSite=Lax'; location.href = '/' + lang + '/'; } });
  }
  function onepage(data) {
    var pg = ((data && data.pages) || []).filter(function (p) { return p.key === pm[1]; })[0];
    var it = pg && pg.items.filter(function (i) { return i.id === pm[2]; })[0];
    var live = (pg && pg.addresses && (pg.addresses[lang] || pg.addresses.en || [])[0]) || '/' + lang + '/';
    var tags = it ? it.tags.filter(function (t) { return t !== 'experiment' && t !== 'previous'; }).map(function (t) { return W(words.tags && words.tags[t]); }).join(' · ') : '';   /* the title prefix already says Experiment or Previous version */
    var title = it ? W(it.title) : pm[2];
    var pre = it && it.kind === 'experiment' ? W(words.title_prefix && words.title_prefix.experiment) : W(words.title_prefix && words.title_prefix.previous);
    show(W(words.bar && words.bar.viewing) + ' ' + pre + title + (tags ? ' · ' + tags : '') + ' · ' + W(words.bar && words.bar.not_live),
      { href: live.split('#')[0] }, it && it.kind === 'experiment' ? '#4b2fa0' : '#7a3e00');
  }
  function go() {
    fetch('/osos-versions.json', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (j) {
      words = j.words || {}; m ? whole(j) : onepage(j);
    }, function () { m ? whole(null) : onepage(null); });
  }
  if (document.body) go(); else document.addEventListener('DOMContentLoaded', go);
})();
