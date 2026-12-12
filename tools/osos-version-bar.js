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
  function show(text, back, bg, extra, cmp) {
    if (document.getElementById('osos-vbar')) return;
    var b = el('div', 'background:' + (bg || '#7a3e00') + ';color:#fff;font:600 14px/1.35 system-ui,sans-serif;padding:8px 14px;display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center;justify-content:center;text-align:center;position:relative;z-index:99999');
    b.id = 'osos-vbar'; b.setAttribute('role', 'status'); b.dir = lang === 'fa' ? 'rtl' : 'ltr';
    b.appendChild(el('span', '', text));
    var a = el('a', BTN, W(words.bar && words.bar.back)); a.href = back.href;
    if (back.fn) a.addEventListener('click', function (e) { e.preventDefault(); back.fn(); });
    var l = el('a', LINK + 'font-weight:400', W(words.bar && words.bar.all)); l.href = (lang === 'fa' ? '/fa' : '') + '/versions/';
    b.appendChild(a);
    if (cmp) { var c = el('a', LINK, W(words.bar && words.bar.compare)); c.href = cmp; b.appendChild(c); }
    b.appendChild(l);
    if (extra) b.appendChild(extra);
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
  /* the history bar: this page's versions as dots on a line, oldest to newest. Click opens one; shift-click, or the button "Pick two to
     compare", takes two and opens the compare page. The current version is the large dot. Words: words.timeline. */
  function timeline(pg, cur) {
    var key = pg.key, tw = words.timeline || {};
    var its = pg.items.filter(function (i) { return i.urls && (i.urls[lang] || i.urls.en); });
    if (its.length < 2) return null;
    its.sort(function (x, y) { return (x.state === 'live') - (y.state === 'live') || String(x.date).localeCompare(String(y.date)); });
    var pre = lang === 'fa' ? '/fa' : '', picked = [], picking = false;
    var wrap = el('nav', 'flex:1 0 100%;min-width:0;max-width:100%;display:flex;flex-wrap:wrap;gap:4px 12px;align-items:center;justify-content:center;font-weight:400;font-size:13px');
    wrap.setAttribute('aria-label', W(tw.label));
    var track = el('ol', 'list-style:none;margin:0;padding:6px 4px;display:flex;gap:0;align-items:flex-start;overflow-x:auto;max-width:100%');
    var btn = el('button', 'font:inherit;color:#fff;background:rgba(255,255,255,.18);border:1px solid rgba(255,255,255,.6);border-radius:999px;padding:3px 10px;cursor:pointer', W(tw.pick));
    btn.type = 'button'; btn.setAttribute('aria-pressed', 'false');
    var hint = el('span', 'opacity:.85', ''); hint.setAttribute('aria-live', 'polite');
    function paint() {
      dots.forEach(function (d) { var on = picked.indexOf(d.id) > -1; d.el.style.boxShadow = on ? '0 0 0 3px #ffd166' : 'none'; d.el.setAttribute('aria-pressed', on ? 'true' : 'false'); });
      btn.textContent = picking ? W(tw.cancel) : W(tw.pick); btn.setAttribute('aria-pressed', picking ? 'true' : 'false');
      hint.textContent = picking ? (picked.length ? W(tw.picking) : W(tw.pick)) : '';
    }
    function pick(id) {
      if (picked.indexOf(id) > -1) picked.splice(picked.indexOf(id), 1); else picked.push(id);
      if (picked.length === 2) {
        var v = function (i) { return i === its[its.length - 1].id && its[its.length - 1].state === 'live' ? 'live' : i; };
        location.href = pre + '/versions/compare/?page=' + encodeURIComponent(key) + '&a=' + encodeURIComponent(v(picked[0])) + '&b=' + encodeURIComponent(v(picked[1]));
        return;
      }
      paint();
    }
    var dots = [];
    its.forEach(function (i, n) {
      var here = i.id === cur, u = i.urls[lang] || i.urls.en;
      var tags = i.tags.map(function (t) { return W(words.tags && words.tags[t]); }).join(' \u00B7 ');
      var label = W(i.title) + ', ' + tags + (i.date ? ', ' + i.date : '') + (here ? ', ' + W(tw.here) : '');
      var li = el('li', 'display:flex;flex-direction:column;align-items:center;min-width:64px;position:relative');
      if (n) li.appendChild(el('span', 'position:absolute;pointer-events:none;top:15px;' + (lang === 'fa' ? 'right' : 'left') + ':-50%;width:100%;height:2px;background:rgba(255,255,255,.55)'));
      var a = el('a', 'position:relative;z-index:1;display:block;box-sizing:border-box;border-radius:50%;border:2px solid #fff;background:' + (here ? '#fff' : (i.kind === 'experiment' ? 'repeating-linear-gradient(45deg,#fff 0 2px,transparent 2px 4px)' : 'transparent')) + ';width:' + (here ? 20 : 14) + 'px;height:' + (here ? 20 : 14) + 'px;margin:' + (here ? 5 : 8) + 'px 0 0');
      a.href = u; a.title = label; a.setAttribute('aria-label', label); a.setAttribute('role', 'button'); if (here) a.setAttribute('aria-current', 'page');
      a.addEventListener('click', function (e) {
        if (e.shiftKey || picking) { e.preventDefault(); pick(i.id); return; }
        if (here) e.preventDefault();
      });
      a.addEventListener('keydown', function (e) { if (e.key === ' ') { e.preventDefault(); a.click(); } });
      dots.push({ id: i.id, el: a }); li.appendChild(a);
      li.appendChild(el('span', 'font-size:11px;margin-top:3px;white-space:nowrap;opacity:' + (here ? 1 : .8) + (here ? ';font-weight:700' : ''), (i.date ? String(i.date).slice(5) : '') + (i.state === 'live' ? ' \u00B7 ' + W(words.tags && words.tags.live) : '')));
      track.appendChild(li);
    });
    btn.addEventListener('click', function () { picking = !picking; picked = []; paint(); });
    wrap.appendChild(track); wrap.appendChild(btn); wrap.appendChild(hint); paint();
    var tip = el('span', 'flex:1 0 100%;text-align:center;font-size:12px;opacity:.8', W(tw.hint)); wrap.appendChild(tip);
    return wrap;
  }
  function onepage(data) {
    var pg = ((data && data.pages) || []).filter(function (p) { return p.key === pm[1]; })[0];
    var it = pg && pg.items.filter(function (i) { return i.id === pm[2]; })[0];
    var live = (pg && pg.addresses && (pg.addresses[lang] || pg.addresses.en || [])[0]) || '/' + lang + '/';
    var tags = it ? it.tags.filter(function (t) { return t !== 'experiment' && t !== 'previous'; }).map(function (t) { return W(words.tags && words.tags[t]); }).join(' · ') : '';   /* the title prefix already says Experiment or Previous version */
    var title = it ? W(it.title) : pm[2];
    var pre = it && it.kind === 'experiment' ? W(words.title_prefix && words.title_prefix.experiment) : W(words.title_prefix && words.title_prefix.previous);
    show(W(words.bar && words.bar.viewing) + ' ' + pre + title + (tags ? ' · ' + tags : '') + ' · ' + W(words.bar && words.bar.not_live),
      { href: live }, it && it.kind === 'experiment' ? '#4b2fa0' : '#7a3e00', pg && timeline(pg, pm[2]),
      '/' + (lang === 'fa' ? 'fa/' : '') + 'versions/compare/?page=' + encodeURIComponent(pm[1]) + '&a=live&b=' + encodeURIComponent(pm[2]));
  }
  function go() {
    fetch('/osos-versions.json', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (j) {
      words = j.words || {}; m ? whole(j) : onepage(j);
    }, function () { m ? whole(null) : onepage(null); });
  }
  if (document.body) go(); else document.addEventListener('DOMContentLoaded', go);
})();
