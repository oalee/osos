/* The one OSOS top bar: logo, All parts, search, Projects, Problems, Map, theme. Loaded by the shell, the reader pages, the Explorer,
   the history pages and the 404 page, so the whole site has one header. Plain JS, no dependencies.
   Search: the shell's own items and paper chapters first (with the matched words marked), then every page of the site
   (Pagefind excerpt with the word marked). Enter opens the first result. Where an item exists in the shell, the hit opens there.
   /api/doors.json (tools/doors.py) adds projects, cases, problems and the paper's paragraph numbers ("5.86" opens that paragraph), names
   the project and door of a hit, and on a page of a project searches "In <Project>" first with one tap to "All of OSOS". */
(function () {
  'use strict';
  if (document.getElementById('osos-bar')) return;
  var APP = '/en/_app/';
  var ROOT = document.documentElement.lang === 'fa' ? '/fa' : '/en';   /* the Farsi pages (H5) link to their own mirror */
  function el(tag, attrs, kids) {
    var e = document.createElement(tag);
    for (var k in (attrs || {})) { if (k === 'text') e.textContent = attrs[k]; else if (k === 'class') e.className = attrs[k]; else e.setAttribute(k, attrs[k]); }
    (kids || []).forEach(function (c) { e.appendChild(typeof c === 'string' ? document.createTextNode(c) : c); });
    return e;
  }
  var root = document.documentElement;
  /* /api/doors.json is asked for by this bar, by the project strip and by the case page: ask the network once per page */
  if (!window.__doorsOnce) {
    window.__doorsOnce = true;
    var nf = window.fetch, dj = null;
    window.fetch = function (u, o) {
      if (typeof u === 'string' && u === '/api/doors.json' && !o) { dj = dj || nf.call(window, u); return dj.then(function (r) { return r.clone(); }); }
      return nf.apply(this, arguments);
    };
  }
  /* Words of the bar on the Farsi pages. AI draft (claude-sonnet-5-5), not reviewed by a native speaker. */
  var FAW = { search: 'جستجوی ایده‌ها و پروژه‌ها', theme: 'تغییر میان روشن و تاریک', themeBtn: 'پوسته', home: 'اوسوس، صفحهٔ اصلی', doors: 'بخش‌های اوسوس', parts: 'همهٔ بخش‌ها', partsLabel: 'همهٔ بخش‌های اوسوس', light: 'روشن', dark: 'تاریک', searchBtn: 'جستجو', source: 'متن در گیت', versions: 'نسخه‌ها', more: 'بیشتر' };
  /* The foot of every page: the parts of the site grouped under the six doors of the bar (docs/SYSTEM-REDESIGN-2026-12-17.md slice 2).
     [heading, its address, [[label, address, Farsi label], ...]] */
  var GROUPS = [
    ['Learn', '/en/learn/', 'یادگیری', [['Basics', '/en/what-is-science/', 'مبانی'], ['Wiki', '/en/wiki/', 'ویکی'], ['Videos', '/en/video/', 'ویدیوها'], ['Knowledge', '/explore/#/knowledge', 'دانش'], ['People of science', '/en/people/', 'دانشمندان']]],
    ['Research', '/en/projects/', 'پژوهش', [['Projects', '/en/projects/', 'پروژه‌ها'], ['Cases and videos', '/en/case/', 'پرونده‌ها و ویدیوها']]],
    ['Papers', '/en/papers/', 'مقاله‌ها', [['All papers', '/en/papers/', 'همهٔ مقاله‌ها']]],
    ['Ideas', '/explore/#/ideas', 'ایده‌ها', [['All ideas', '/explore/#/ideas', 'همهٔ ایده‌ها']]],
    ['Problems', '/en/problems/', 'مسئله‌ها', [['Problems and questions', '/en/problems/', 'مسئله‌ها و پرسش‌ها']]],
    ['About', '/en/about/', 'درباره', [['Vision', '/en/vision/', 'چشم‌انداز'], ['How OSOS works', '/en/how-it-works/', 'اوسوس چگونه کار می‌کند'], ['Roadmap', '/en/roadmap/', 'نقشهٔ راه'], ['Decisions', '/en/decisions/', 'تصمیم‌ها'], ['Costs', '/en/finances/', 'هزینه‌ها'], ['Who made what', '/en/provenance/', 'چه کسی چه ساخته'], ['Versions', '/versions/', 'نسخه‌ها'], ['Take part', '/en/contribute/', 'مشارکت'], ['Write and review', '/edit/', 'نوشتن و بازبینی'], ['Code and history', '/git/osos/osos', 'کد و تاریخچه'], ['Dashboard', '/en/dashboard/', 'داشبورد'], ['For programs', '/llms.txt', 'برای برنامه‌ها']]]
  ];
  function W(k, d) { return ROOT === '/fa' ? FAW[k] : d; }

  /* ---------- the bar ---------- */
  var input = el('input', { type: 'search', placeholder: W('search', 'Search ideas and projects'), 'aria-label': W('search', 'Search ideas and projects'), autocomplete: 'off', id: 'ob-q' });
  var results = el('ul', { 'class': 'ob-results', id: 'ob-results', hidden: 'hidden' });
  var themeWord = el('span', { 'class': 'ob-tx', text: W('themeBtn', 'Theme') });
  var themeBtn = el('button', { 'class': 'ob-btn ob-themebtn', type: 'button', 'aria-label': W('theme', 'Switch between light and dark'), id: 'ob-theme' }, [el('span', { 'class': 'ob-ic', 'aria-hidden': 'true', text: '\u25D0' }), themeWord]);
  /* phone: search is an icon that opens the box (one 52 px row, docs/PLAN-2026-12-11-LANDING-V2.md) */
  var searchBtn = el('button', { 'class': 'ob-btn ob-searchbtn', type: 'button', id: 'ob-searchbtn', 'aria-label': W('searchBtn', 'Search'), 'aria-expanded': 'false', 'aria-controls': 'ob-q' });
  searchBtn.innerHTML = '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5 21 21"/></svg>';
  /* the other language, by its own name: only where the page names its mirror (link rel=alternate hreflang) */
  var OTHER = ROOT === '/fa' ? 'en' : 'fa', langBtn = null;
  (function () {
    var l = document.querySelector('link[rel="alternate"][hreflang="' + OTHER + '"]'); if (!l) return;
    var h = l.getAttribute('href') || ''; try { h = new URL(h, location.href).pathname; } catch (e) {}
    langBtn = el('a', { 'class': 'ob-btn ob-lang', id: 'ob-lang', href: h, hreflang: OTHER, lang: OTHER, dir: OTHER === 'fa' ? 'rtl' : 'ltr', rel: 'alternate', text: OTHER === 'fa' ? '\u0641\u0627\u0631\u0633\u06CC' : 'English' });
  })();
  var brand = el('a', { 'class': 'ob-brand', href: ROOT + '/', id: 'ob-brand', 'aria-label': W('home', 'OSOS, home'), text: 'OSOS' });
  /* The doors (docs/UX-DESIGN.md section 2): People, Platform, Projects, Knowledge, then Add. The list, the words and the targets come from
     window.OSOS_NAV, which tools/inject_topbar.py writes into each page from `doors:` in site/map/views.yml. Nothing is named here. */
  var EXFA = location.pathname.indexOf('/explore') === 0 && /[?&]lang=fa/.test(location.search);   /* the Explorer's own ?lang=fa: door words in Farsi */
  var NAV = window.OSOS_NAV || { doors: [], add: null, status: null };
  function here(m) {   /* an address prefix: "/path/" or "/path/#/hash" */
    var h = m.indexOf('#'), path = h < 0 ? m : m.slice(0, h), hash = h < 0 ? '' : m.slice(h);
    var lp = location.pathname.replace(/^\/(en|fa)\//, '/en/'); if (lp.slice(-1) !== '/' && !/\.\w+$/.test(lp)) lp += '/';
    if (lp.indexOf(path) !== 0) return false;
    return !hash || location.hash.indexOf(hash.replace(/^#/, '#')) === 0;
  }
  function doorLinks(cls) {   /* the word, and under it the small honest note (basics, invite, English): in the link's name too, never colour alone */
    return NAV.doors.map(function (d) {
      var a = el('a', { 'class': cls, href: d.target, 'data-door': d.id }, [el('span', { 'class': 'ob-dw', text: EXFA && d.label_fa ? d.label_fa : d.label })].concat(d.note ? [el('span', { 'class': 'ob-dn', text: d.note })] : []));
      if (d.note) a.setAttribute('aria-label', d.label + ', ' + d.note);
      a._m = d.match || [d.target]; return a;
    });
  }
  var topDoors = doorLinks('ob-door'), dockDoors = doorLinks('ob-dockdoor');
  var addTop = NAV.add ? el('a', { 'class': 'ob-btn ob-add', href: NAV.add.target, id: 'ob-add', 'aria-label': NAV.add.label }, [el('span', { 'aria-hidden': 'true', text: '+ ' }), el('span', { 'class': 'ob-addtx', text: NAV.add.label })]) : null;
  var addDock = NAV.add ? el('a', { 'class': 'ob-dockadd', href: NAV.add.target, id: 'ob-dockadd', 'aria-label': NAV.add.label }, [el('span', { 'aria-hidden': 'true', text: '+' })]) : null;
  function mark() {   /* the door whose address the page is under; the longest match wins, so a project page is not the Projects door when it is the Platform's */
    var best = -1, bestLen = 0;
    topDoors.forEach(function (a, i) { a._m.forEach(function (m) { if (here(m) && m.length > bestLen) { best = i; bestLen = m.length; } }); });
    [topDoors, dockDoors].forEach(function (list) { list.forEach(function (a, i) { if (i === best) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current'); }); });
    var cur = dockDoors[best];   /* the current platform is in view in the strips that scroll */
    if (cur && cur.scrollIntoView) { try { cur.scrollIntoView({ block: 'nearest', inline: 'center' }); } catch (e) {} }
  }
  window.addEventListener('hashchange', mark); window.addEventListener('osos-route', mark);
  var doorNav = el('nav', { 'class': 'ob-doors', 'aria-label': W('doors', 'Sections of OSOS') }, topDoors);
  /* phone: the platforms are a strip at the bottom that scrolls sideways; Add is pinned at its end */
  var dock = el('nav', { 'class': 'ob-dock', id: 'ob-dock', 'aria-label': W('doors', 'Sections of OSOS') },
    [el('div', { 'class': 'ob-dockrow' }, dockDoors)].concat(addDock ? [addDock] : []));
  /* Versions (docs/DESIGN-2026-12-12-VERSIONS.md section 3): the versions of THIS page, read from /osos-versions.json when the control is
     opened. Without JavaScript it is a plain link to the Versions page. The words come from the data (site/versions-words.yml). */
  var versionsLabel = /^\/(en|fa)\/(papers|osos-paper|wlf-paper)\//.test(location.pathname)
    ? (ROOT === '/fa' ? 'نسخه‌های سایت' : 'Site versions') : W('versions', 'Versions');
  var versBtn = el('a', { 'class': 'ob-btn ob-vers', id: 'ob-vers', href: (ROOT === '/fa' ? '/fa' : '') + '/versions/', 'aria-expanded': 'false', 'aria-controls': 'ob-versheet' },
    [el('span', { 'class': 'ob-ic', 'aria-hidden': 'true', text: '\u29D6' }), el('span', { 'class': 'ob-tx', text: versionsLabel })]);
  var versSheet = el('div', { id: 'ob-versheet', 'class': 'ob-versheet', role: 'region', 'aria-label': versionsLabel, hidden: 'hidden' });
  var versData = null;
  function vw(path, fill) {   /* a word of the versions data, in this page's language */
    var n = versData && versData.words, k = path.split('.');
    for (var i = 0; n && i < k.length; i++) n = n[k[i]];
    var t = (n && (n[ROOT.slice(1)] || n.en)) || '';
    for (var f in (fill || {})) t = t.replace('{' + f + '}', fill[f]);
    return t;
  }
  function versPage() {   /* which page of site/pages.yml this address is, and which of its versions this is */
    var m = location.pathname.match(/^\/v\/([^/]+)\/([^/]+)\//), best = null, bl = -1;
    if (m) return { key: m[1], id: m[2] };
    var lp = location.pathname.slice(-1) === '/' || /\.\w+$/.test(location.pathname) ? location.pathname : location.pathname + '/';
    (versData.pages || []).forEach(function (p) {
      ['en', 'fa'].forEach(function (lg) {
        (p.addresses[lg] || []).forEach(function (a) {
          var h = a.indexOf('#'), path = h < 0 ? a : a.slice(0, h), hash = h < 0 ? '' : a.slice(h);
          if (path === lp && (!hash || location.hash.indexOf(hash) === 0) && a.length > bl && p.kind !== 'whole') { best = p.key; bl = a.length; }
        });
      });
    });
    return best ? { key: best, id: 'live' } : null;
  }
  function drawVers() {
    versSheet.textContent = '';
    var at = versPage(), pg = at && (versData.pages || []).filter(function (p) { return p.key === at.key; })[0];
    var lg = ROOT.slice(1), pre = lg === 'fa' ? '/fa' : '';
    var close = el('button', { 'class': 'ob-vclose', type: 'button', text: vw('control.close') });
    close.onclick = function () { closeVers(true); };
    versSheet.appendChild(close);
    if (!pg) versSheet.appendChild(el('p', { text: lg === 'fa' ? 'هنوز نسخه‌ای برای این صفحه ثبت نشده است.' : 'No versions recorded for this page yet.' }));
    if (pg) {
      versSheet.appendChild(el('p', { 'class': 'ob-vh', text: vw('control.of_page', { x: pg.title[lg] || pg.title.en }) }));
      var ul = el('ul', { 'class': 'ob-vlist' });
      pg.items.forEach(function (it) {
        var here = it.id === at.id, u = it.urls && (it.urls[lg] || it.urls.en);
        var tags = it.tags.map(function (t) { return vw('tags.' + t); }).join(' \u00B7 ');
        var inner = [el('span', { 'class': 'ob-vdot', 'aria-hidden': 'true', text: here ? '\u25CF' : '\u25CB' }),
          el('span', { 'class': 'ob-vt', text: (it.title[lg] || it.title.en) }), el('span', { 'class': 'ob-vtag', text: tags })];
        if (here) inner.push(el('span', { 'class': 'ob-vhere', text: vw('control.here') }));
        var node = u && !here ? el('a', { href: u }, inner) : el('span', here ? { 'aria-current': 'page' } : {}, inner);
        var row = [node];
        if (u && !here) {   /* Compare: this version against the one you are looking at (live on a live page) */
          var qa = at.id === 'live' || (pg.items.filter(function (x) { return x.id === at.id; })[0] || {}).state === 'live' ? 'live' : at.id;
          var qb = it.state === 'live' ? 'live' : it.id;
          row.push(el('a', { 'class': 'ob-vcmp', href: pre + '/versions/compare/?page=' + encodeURIComponent(pg.key) + '&a=' + encodeURIComponent(qa) + '&b=' + encodeURIComponent(qb), text: vw('bar.compare') }));
        }
        ul.appendChild(el('li', {}, row));
      });
      versSheet.appendChild(ul);
      if (pg.items.length <= 1) versSheet.appendChild(el('p', { 'class': 'ob-vnone', text: vw('control.none') }));
    }
    versSheet.appendChild(el('p', { 'class': 'ob-vlinks' }, [
      el('a', { href: pre + '/versions/#p-site', text: vw('control.whole_site') }), el('a', { href: pre + '/versions/', text: vw('control.all') + ' \u2192' })]));
  }
  function closeVers(back) { versSheet.hidden = true; versBtn.setAttribute('aria-expanded', 'false'); if (back) versBtn.focus(); }
  versBtn.addEventListener('click', function (e) {
    if (e.ctrlKey || e.metaKey || e.shiftKey || e.button) return;
    e.preventDefault();
    if (!versSheet.hidden) { closeVers(); return; }
    versSheet.hidden = false; versBtn.setAttribute('aria-expanded', 'true');
    if (versData) { drawVers(); return; }
    var fa = ROOT === '/fa';
    versSheet.textContent = '';
    var status = el('p', { role: 'status', text: fa ? 'در حال دریافت نسخه‌ها…' : 'Loading versions…' });
    versSheet.appendChild(status);
    var fallback = el('a', { href: versBtn.href, text: fa ? 'همهٔ نسخه‌های سایت' : 'All site versions' });
    versSheet.appendChild(fallback);
    var controller = new AbortController();
    var timeout = setTimeout(function () { controller.abort(); }, 8000);
    fetch('/osos-versions.json', { cache: 'no-store', signal: controller.signal }).then(function (r) {
      if (!r.ok) throw Error();
      return r.json();
    }).then(function (d) {
      if (!status.parentNode) return;
      if (!d.words || !d.words.control || !Array.isArray(d.pages)) throw Error();
      versData = d;
      try { drawVers(); }
      catch (error) {
        versData = null;
        versSheet.replaceChildren(status, fallback);
        throw error;
      }
    }).catch(function () {
      status.textContent = fa ? 'دریافت نسخه‌ها ممکن نشد.' : 'Could not load versions.';
    }).finally(function () { clearTimeout(timeout); });
  });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !versSheet.hidden) closeVers(true); });
  document.addEventListener('click', function (e) { if (!versSheet.hidden && !versSheet.contains(e.target) && !versBtn.contains(e.target)) closeVers(); });
  /* between 761 and 1279 px Versions and the theme sit in a "more" menu; elsewhere the box is transparent (display: contents) */
  var moreBtn = el('button', { 'class': 'ob-btn ob-morebtn', type: 'button', id: 'ob-more', 'aria-label': W('more', 'More'), 'aria-expanded': 'false', 'aria-controls': 'ob-extra' }, [el('span', { 'aria-hidden': 'true', text: '\u22EF' })]);
  var extra = el('div', { 'class': 'ob-extra', id: 'ob-extra' }, [versBtn, themeBtn]);
  moreBtn.onclick = function () { var o = !extra.classList.contains('ob-open'); extra.classList.toggle('ob-open', o); moreBtn.setAttribute('aria-expanded', o ? 'true' : 'false'); };
  document.addEventListener('click', function (e) { if (extra.classList.contains('ob-open') && !extra.contains(e.target) && !moreBtn.contains(e.target)) { extra.classList.remove('ob-open'); moreBtn.setAttribute('aria-expanded', 'false'); } });
  versBtn.addEventListener('click', function () { extra.classList.remove('ob-open'); moreBtn.setAttribute('aria-expanded', 'false'); });
  var bar = el('header', { id: 'osos-bar', role: 'banner' }, [brand, doorNav, searchBtn,
    el('div', { 'class': 'ob-search', role: 'search' }, [input, results])].concat(addTop ? [addTop] : [], langBtn ? [langBtn] : [], [moreBtn, extra, versSheet]));
  mark();
  /* the foot of every page: the other parts of the site and the Explorer's Status page */
  var foot = el('footer', { 'class': 'ob-foot', 'aria-label': W('parts', 'All parts') });
  /* closed by default (2026-12-18, the author found the long list too heavy): one line "All parts", opened on demand */
  var fdet = el('details', { 'class': 'ob-footdet' }, [el('summary', { 'class': 'ob-footh', text: W('parts', 'All parts') })]);
  foot.appendChild(fdet);
  var FAPAGES = /^\/en\/(learn|video|what-is-science|wiki|people|projects|papers|problems|dashboard|vision|how-it-works|roadmap|decisions|finances|provenance|contribute|about)\//;
  function fhref(h) { return ROOT === '/fa' && FAPAGES.test(h) ? '/fa/' + h.slice(4) : h; }   /* Farsi pages link to the Farsi mirror where the page has one */
  var fgrid = el('div', { 'class': 'ob-footgrid' });
  GROUPS.forEach(function (g) {
    var fa = ROOT === '/fa', ul = el('ul', {});
    g[3].forEach(function (p) { ul.appendChild(el('li', {}, [el('a', { href: fa ? fhref(p[1]) : p[1], text: fa ? p[2] : p[0] })])); });
    if (g[0] === 'About' && NAV.status) ul.appendChild(el('li', {}, [el('a', { href: NAV.status.target, text: NAV.status.label })]));
    fgrid.appendChild(el('section', { 'class': 'ob-footcol' }, [el('h2', { 'class': 'ob-footgh' }, [el('a', { href: fa ? fhref(g[1]) : g[1], text: fa ? g[2] : g[0] })]), ul]));
  });
  fdet.appendChild(fgrid);
  searchBtn.onclick = function () {
    var open = !bar.classList.contains('ob-searching');
    bar.classList.toggle('ob-searching', open); searchBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
    if (open) input.focus(); else close();
  };
  function put() { document.body.insertBefore(bar, document.body.firstChild); mark(); }
  function putEnd() { document.body.appendChild(foot); document.body.appendChild(dock); }   /* after the page has been read: the foot is the last thing on it */
  if (document.body) put(); else document.addEventListener('DOMContentLoaded', put);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', putEnd); else putEnd();

  /* ---------- theme ---------- */
  function effective() { var t = root.getAttribute('data-theme'); return t === 'dark' || t === 'light' ? t : (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'); }
  function label() { themeWord.textContent = effective() === 'dark' ? W('light', 'Light') : W('dark', 'Dark'); }
  function setTheme(t) {
    root.setAttribute('data-theme', t); label();
    try { localStorage.setItem('osos.theme', t); localStorage.setItem('osos-theme', t); } catch (e) {}
    try { window.dispatchEvent(new Event('osos-theme')); } catch (e) {}
  }
  var saved = null; try { saved = localStorage.getItem('osos.theme'); } catch (e) {}
  if (saved === 'light' || saved === 'dark') root.setAttribute('data-theme', saved);
  label();
  themeBtn.onclick = function () { setTheme(effective() === 'dark' ? 'light' : 'dark'); };

  /* the old section row (Start here, Explore, Progress, Records, Take part) is gone: the bar replaces it; its links are in the foot */
  document.addEventListener('DOMContentLoaded', function () {
    /* reader view: no "Changes (N)" menu with dates and "Compare with current" (the author, 2026-12-11: two versions, plain and expert,
       not a list of changes). One quiet link to the page's source stays. Pages built after the reader change carry the link themselves. */
    var pb = document.querySelector('.pagebar');
    if (pb && !pb.querySelector('.srclink')) {
      var gone = false;
      Array.prototype.forEach.call(pb.querySelectorAll('details.menu'), function (d) { if (d.querySelector('time')) { d.remove(); gone = true; } });
      var hm = document.querySelector('[data-pagefind-meta^="hist:"]'), hh = hm && hm.getAttribute('data-pagefind-meta').slice(5);
      if (gone && hh) pb.appendChild(el('a', { 'class': 'srclink', href: hh, text: W('source', 'Source in Git') }));
    }
    var mo = new MutationObserver(function () {              /* the history pages draw their header with a script */
      var ai = document.querySelector('header.top .ai');
      if (ai) { mo.disconnect(); bar.parentNode.insertBefore(el('p', { 'class': 'osos-note', text: 'History of ideas. ' + ai.textContent }), bar.nextSibling); }
    });
    if (/^\/en\/history\//.test(location.pathname)) { mo.observe(document.body, { childList: true }); setTimeout(function () { mo.disconnect(); }, 5000); }
  });

  /* ---------- shell hooks: inside the shell, a hit or the logo does not reload the page ---------- */
  function openItem(id) {
    if (window.ososShell) { window.ososShell.open(id); return; }
    location.href = ROOT + '/#/' + (id === 'osos' ? '' : 'osos/' + id);
  }
  brand.addEventListener('click', function (e) { if (window.ososShell && !e.ctrlKey && !e.metaKey && !e.shiftKey) { e.preventDefault(); window.ososShell.open('osos'); } });

  /* ---------- search ---------- */
  var pf = null, pfLoading = null, data = null, dataLoading = null, seq = 0, byPath = {}, sorry = false;
  function loadPf() {
    return pfLoading || (pfLoading = import('/pagefind/pagefind.js').then(function (m) { return m.options({ baseUrl: '/' }).then(function () { return m.init(); }).then(function () { pf = m; }); }).catch(function () { pfLoading = null; sorry = true; }));
  }
  function loadData() {
    return dataLoading || (dataLoading = fetch(APP + 'content.json').then(function (r) { return r.json(); }).then(function (d) {
      data = d; var all = d.items.concat(d.extras || []);
      all.forEach(function (o) {
        if (!o.site_url) return;
        var p = o.site_url.replace(/^https?:\/\/[^/]+/, '');
        if (/^\/en\/[^#?]+\/$/.test(p) && o.kind !== 'explainer' && !byPath[p]) byPath[p] = o.id;
      });
      byPath['/en/osos-overview/'] = 'osos';
    }).catch(function () { dataLoading = null; }));
  }
  var doors = null, doorsLoading = null, scopeOff = false;
  try { scopeOff = sessionStorage.getItem('osos.scope') === 'all'; } catch (e) {}
  function loadDoors() { return doorsLoading || (doorsLoading = fetch('/api/doors.json').then(function (r) { return r.json(); }).then(function (d) { doors = d; }).catch(function () { doorsLoading = null; })); }
  function normPath(p) { p = p.replace(/index\.html$/, ''); return p.slice(-1) === '/' ? p : p + '/'; }
  function scopeSlug() { return doors && doors.index[normPath(location.pathname)] || null; }
  function doorName(path) { if (!doors) return ''; var s = doors.index[path]; if (!s || !doors.projects[s]) return ''; var d = doors.door_of[path] || 'read', lab = ''; doors.doors.forEach(function (x) { if (x.id === d) lab = x.label; }); return doors.projects[s].title + ' · ' + lab; }
  input.addEventListener('focus', function () { loadPf(); loadData(); loadDoors(); });

  function esc(s) { return s.replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function terms(q) { return q.toLowerCase().split(/\s+/).filter(function (t) { return t.length > 1 || /\d/.test(t) || q.trim().length === 1; }); }
  function markText(text, ts) {   /* escape, then wrap the matched words */
    if (!ts.length) return esc(text);
    var re = new RegExp('(' + ts.map(function (t) { return t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }).join('|') + ')', 'gi');
    return esc(text).replace(re, '<mark>$1</mark>');
  }
  function snippet(text, ts) {    /* about 150 characters around the first matched word, cut at word borders */
    text = text.replace(/\s+/g, ' ').replace(/[#*_`>|]/g, '').trim();
    var low = text.toLowerCase(), at = -1, i;
    for (i = 0; i < ts.length; i++) { var k = low.indexOf(ts[i]); if (k >= 0 && (at < 0 || k < at)) at = k; }
    if (at < 0) return null;
    var a = Math.max(0, at - 60), b = Math.min(text.length, at + 100);
    if (a > 0) { var s = text.indexOf(' ', a); a = s >= 0 && s < at ? s + 1 : a; }
    if (b < text.length) { var e = text.lastIndexOf(' ', b); b = e > at ? e : b; }
    return (a > 0 ? '… ' : '') + text.slice(a, b) + (b < text.length ? ' …' : '');
  }
  function row(href, titleHtml, snipHtml, onclick, kind) {
    var a = el('a', { href: href });
    var t = el('span', { 'class': 'ob-t' }); t.innerHTML = titleHtml;
    if (kind) t.appendChild(el('span', { 'class': 'ob-w', text: kind }));
    a.appendChild(t);
    if (snipHtml) { var s = el('span', { 'class': 'ob-s' }); s.innerHTML = snipHtml; a.appendChild(s); }
    if (onclick) a.addEventListener('click', function (e) { if (e.ctrlKey || e.metaKey || e.shiftKey || e.button) return; e.preventDefault(); onclick(); });
    return el('li', {}, [a]);
  }
  function close() { results.hidden = true; }
  function markFirst() {
    Array.prototype.forEach.call(results.querySelectorAll('.ob-first'), function (x) { x.classList.remove('ob-first'); });
    var a = results.querySelector('a'); if (a) a.classList.add('ob-first');
  }
  var KIND = { project: 'project', proposal: 'proposal', idea: 'idea', problem: 'problem', explainer: 'explainer', paper: 'paper', finances: 'costs', 'case': 'case' };
  var lastDone = Promise.resolve();

  input.addEventListener('input', function () {
    var q = input.value.trim(), my = ++seq, ts = terms(q);
    results.textContent = '';
    if (!q) { close(); lastDone = Promise.resolve(); return; }
    results.hidden = false;
    var shownIds = {};
    var work = Promise.all([loadData(), loadDoors()]).then(function () {
      if (my !== seq || !data) return;
      var scope = doors && !scopeOff ? scopeSlug() : null, sp = scope && doors.projects[scope];
      if (sp) {       /* "In <Project>" first, one tap to all of OSOS */
        var tog = el('button', { type: 'button', 'class': 'ob-all', text: 'All of OSOS' });
        tog.onclick = function () { scopeOff = true; try { sessionStorage.setItem('osos.scope', 'all'); } catch (e) {} input.dispatchEvent(new Event('input')); input.focus(); };
        results.appendChild(el('li', { 'class': 'ob-head ob-scope' }, ['In ' + sp.title + ' first. ', tog]));
      }
      if (doors) {    /* a paragraph number, then projects, cases and problems from doors.json */
        var pm = /^([A\d])\.(\d{1,3})$/.exec(q);
        if (pm) Object.keys(doors.paragraphs || {}).forEach(function (sl) {
          if ((doors.paragraphs[sl] || []).indexOf(q) < 0) return;
          var cu = '/en/case/' + sl + '/#' + q;
          results.appendChild(row(cu, markText('Paragraph ' + q, [q]), 'In the paper of ' + doors.projects[sl].title + '. Opens the paragraph in the case.', null, doors.projects[sl].title + ' · Read'));
        });
        var dh = [], STOP = /^(about|the|and|for|how|what|who|why|are|can|with|from|this|that|not|is|in|of|to|on|a|i)$/;
        var ks = ts.filter(function (w) { return !STOP.test(w); });
        if (ks.length) doors.search.forEach(function (e) {
          var t = (e.t || '').toLowerCase(), x = (e.x || '').toLowerCase(), nt = 0, nx = 0;
          ks.forEach(function (w) { if (t.indexOf(w) >= 0) nt++; else if (x.indexOf(w) >= 0) nx++; });
          var need = ks.length === 1 ? 1 : Math.ceil(ks.length / 2);
          if (nt + nx < need) return;
          dh.push({ e: e, score: nt * 3 + nx * 2 + (scope && e.p === scope ? 5 : 0) + (e.k === 'problem' ? 1 : 0) });
        });
        dh.sort(function (a, b) { return b.score - a.score; });
        dh.slice(0, 4).forEach(function (h) {
          var e = h.e, pn = doors.projects[e.p] ? doors.projects[e.p].title : '', door = e.k === 'project' || e.k === 'person' ? '' : ' · ' + (e.k === 'case' ? 'Case' : 'Problems');
          results.appendChild(row(e.u, markText(e.t, ts), markText(e.x || '', ts), null, (e.k === 'person' ? 'Person of science' : e.k + (e.k === 'project' ? '' : ' · ' + pn + door))));
        });
      }
      var all = data.items.concat(data.extras || []), hits = [];
      all.forEach(function (o) {
        var title = o.title.toLowerCase(), body = [o.sentence || '', o.paragraph || '', o.doc || ''].concat((o.sections || []).map(function (s) { return s.text; })).join(' ');
        var inTitle = ts.every(function (t) { return title.indexOf(t) >= 0; }), inBody = ts.some(function (t) { return body.toLowerCase().indexOf(t) >= 0; });
        if (!inTitle && !inBody) return;
        var mine = scope && (o.projects || []).some(function (pp) { return pp.id === scope && pp.distance === 0; });
        hits.push({ o: o, score: (title.indexOf(q.toLowerCase()) >= 0 ? 4 : 0) + (inTitle ? 2 : 0) + (o.kind === 'paper' ? 0 : 1) + (mine ? 5 : 0) });
      });
      hits.sort(function (a, b) { return b.score - a.score; });
      hits.slice(0, 4).forEach(function (h) {
        var o = h.o, body = [o.sentence || '', o.paragraph || ''].concat((o.sections || []).map(function (s) { return s.text; })).concat([o.doc || '']).join(' ');
        var sn = snippet(body, ts) || (o.sentence || '').slice(0, 140);
        shownIds[o.id] = 1;
        results.appendChild(row(ROOT + '/#/' + (o.id === 'osos' ? '' : 'osos/' + o.id), markText(o.title, ts), markText(sn, ts), function () { close(); input.value = ''; openItem(o.id); }, KIND[o.kind] || ''));
      });
      markFirst();
    });
    var head = el('li', { 'class': 'ob-head', text: 'Elsewhere on the site' });
    var more = work.then(function () { if (my === seq) results.appendChild(head); return loadPf(); }).then(function () {
      if (my !== seq) return;
      if (!pf) { head.textContent = 'Search of the whole site is not available now.'; return; }
      return pf.search(q).then(function (r) { return Promise.all(r.results.slice(0, 40).map(function (x) { return x.data(); })); }).then(function (rs) {
        if (my !== seq) return;
        var seen = {}, n = 0;
        rs.forEach(function (d) {
          if (n >= 6 || !/^\/en\//.test(d.url) || d.url === '/en/' || /^\/en\/(print|history\/data)/.test(d.url)) return;
          var path = d.url.replace(/[#?].*$/, ''), id = byPath[path];
          if (id && shownIds[id]) return;
          if (seen[path]) return; seen[path] = 1; n++;
          var title = (d.meta && d.meta.title) || d.url;
          var ex = d.excerpt || '';
          var href = id ? ROOT + '/#/' + (id === 'osos' ? '' : 'osos/' + id) : d.url;
          if (/<mark>/.test(ex) === false) { var s2 = snippet(d.content || '', ts); ex = s2 ? markText(s2, ts) : ex; }
          var dn = doorName(path);
          results.appendChild(row(href, markText(title, ts), ex, id ? function () { close(); input.value = ''; openItem(id); } : null, dn || (id ? 'opens in the reader' : '')));
        });
        if (!n) head.textContent = 'Nothing else found for this word.';
        if (!results.querySelector('a')) head.textContent = 'Nothing found for “' + q + '”. Try a shorter word.';
        markFirst();
      });
    });
    lastDone = more;
  });
  input.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') { close(); return; }
    if (e.key === 'ArrowDown') { var a = results.querySelector('a'); if (a) { e.preventDefault(); a.focus(); } return; }
    if (e.key === 'Enter') {
      e.preventDefault();
      var go = function () { var a = results.querySelector('a'); if (a) a.click(); };
      if (results.querySelector('a')) go(); else lastDone.then(go);
    }
  });
  results.addEventListener('keydown', function (e) {
    var cur = document.activeElement;
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      var all = Array.prototype.slice.call(results.querySelectorAll('a')), i = all.indexOf(cur), n = all[i + (e.key === 'ArrowDown' ? 1 : -1)];
      e.preventDefault(); if (n) n.focus(); else if (e.key === 'ArrowUp') input.focus();
    } else if (e.key === 'Escape') { close(); input.focus(); }
  });
  document.addEventListener('click', function (e) { if (!e.target.closest || !e.target.closest('.ob-search')) close(); });
})();
