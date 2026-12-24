/* Shared OSOS navigation. Search loads the language index on demand. */
(function () {
  'use strict';
  if (document.getElementById('osos-bar')) return;
  var ROOT = document.documentElement.lang === 'fa' ? '/fa' : '/en';   /* the Farsi pages (H5) link to their own mirror */
  function el(tag, attrs, kids) {
    var e = document.createElement(tag);
    for (var k in (attrs || {})) { if (k === 'text') e.textContent = attrs[k]; else if (k === 'class') e.className = attrs[k]; else e.setAttribute(k, attrs[k]); }
    (kids || []).forEach(function (c) { e.appendChild(typeof c === 'string' ? document.createTextNode(c) : c); });
    return e;
  }
  var root = document.documentElement;
  /* Share one doors request across the bar, project and case pages. */
  if (!window.__doorsOnce) {
    window.__doorsOnce = true;
    var nf = window.fetch, dj = null;
    window.fetch = function (u, o) {
      if (typeof u === 'string' && u === '/api/doors.json' && !o) { dj = dj || nf.call(window, u); return dj.then(function (r) { return r.clone(); }); }
      return nf.apply(this, arguments);
    };
  }
  /* Words of the bar on the Farsi pages. AI draft (claude-sonnet-5-5), not reviewed by a native speaker. */
  var FAW = { brand: 'BrandNameFa', search: 'جستجو در BrandNameFa', theme: 'تغییر میان روشن و تاریک', themeBtn: 'پوسته', home: 'BrandNameFa، صفحهٔ اصلی', doors: 'بخش‌های BrandNameFa', parts: 'همهٔ بخش‌ها', partsLabel: 'همهٔ بخش‌های BrandNameFa', light: 'روشن', dark: 'تاریک', searchBtn: 'جستجو', source: 'متن در گیت', versions: 'نسخه‌ها', more: 'بیشتر' };
  /* Footer sections contain a heading, URL and bilingual links. */
  var GROUPS = [
    ['Learn', '/en/learn/', 'یادگیری', [['Basics', '/en/what-is-science/', 'مبانی'], ['Wiki', '/en/wiki/', 'ویکی'], ['Videos', '/en/video/', 'ویدیوها'], ['Knowledge', '/explore/#/knowledge', 'دانش'], ['People of science', '/en/people/#science', 'دانشمندان']]],
    ['Research', '/en/projects/', 'پژوهش', [['Projects', '/en/projects/', 'پروژه‌ها'], ['Cases and videos', '/en/case/', 'پرونده‌ها و ویدیوها']]],
    ['Papers', '/en/papers/', 'مقاله‌ها', [['All papers', '/en/papers/', 'همهٔ مقاله‌ها']]],
    ['Ideas', '/en/ideas/', 'ایده‌ها', [['All ideas', '/en/ideas/', 'همهٔ ایده‌ها']]],
    ['Problems', '/en/problems/', 'مسئله‌ها', [['Problems and questions', '/en/problems/', 'مسئله‌ها و پرسش‌ها']]],
    ['About', '/en/about/', 'درباره', [['Vision', '/en/vision/', 'چشم‌انداز'], ['How it works', '/en/how-it-works/', 'BrandNameFa چگونه کار می‌کند'], ['Decisions', '/en/decisions/', 'تصمیم‌ها'], ['Costs', '/en/finances/', 'هزینه‌ها'], ['Who made what', '/en/provenance/', 'چه کسی چه ساخته'], ['Versions', '/versions/', 'نسخه‌ها'], ['Write and review', '/edit/', 'نوشتن و بازبینی'], ['Dashboard', '/en/dashboard/', 'داشبورد'], ['For programs', '/llms.txt', 'برای برنامه‌ها']]]
  ];
  function W(k, d) { return ROOT === '/fa' ? FAW[k] : d; }

  /* ---------- the bar ---------- */
  var input = el('input', { type: 'search', maxlength: '120', 'aria-controls': 'ob-results', placeholder: W('search', 'Search BrandNameEn'), 'aria-label': W('search', 'Search BrandNameEn'), autocomplete: 'off', id: 'ob-q' });
  var results = el('ul', { 'class': 'ob-results', id: 'ob-results', 'aria-live': 'polite', hidden: 'hidden' });
  var themeWord = el('span', { 'class': 'ob-tx', text: W('themeBtn', 'Theme') });
  var themeBtn = el('button', { 'class': 'ob-btn ob-themebtn', type: 'button', 'aria-label': W('theme', 'Switch between light and dark'), id: 'ob-theme' }, [el('span', { 'class': 'ob-ic', 'aria-hidden': 'true', text: '\u25D0' }), themeWord]);
  var searchBtn = el('button', { 'class': 'ob-btn ob-searchbtn', type: 'button', id: 'ob-searchbtn', title: W('searchBtn', 'Search'), 'aria-label': W('searchBtn', 'Search'), 'aria-expanded': 'false', 'aria-controls': 'ob-q' });
  searchBtn.innerHTML = '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5 21 21"/></svg>';
  searchBtn.appendChild(el('span', { 'class': 'ob-action', text: W('searchBtn', 'Search') }));
  /* the other language, by its own name: only where the page names its mirror (link rel=alternate hreflang) */
  var OTHER = ROOT === '/fa' ? 'en' : 'fa', langBtn = null;
  (function () {
    var l = document.querySelector('link[rel="alternate"][hreflang="' + OTHER + '"]'); if (!l) return;
    var h = l.getAttribute('href') || ''; try { h = new URL(h, location.href).pathname; } catch (e) {}
    langBtn = el('a', { 'class': 'ob-btn ob-lang', id: 'ob-lang', href: h, hreflang: OTHER, lang: OTHER, dir: OTHER === 'fa' ? 'rtl' : 'ltr', rel: 'alternate', text: OTHER === 'fa' ? '\u0641\u0627\u0631\u0633\u06CC' : 'English' });
  })();
  var brand = el('a', { 'class': 'ob-brand', href: ROOT + '/', id: 'ob-brand', 'aria-label': W('home', 'BrandNameEn, home'), text: W('brand', 'BrandNameEn') });
  /* tools/inject_topbar.py supplies doors from site/map/views.yml. */
  var EXFA = location.pathname.indexOf('/explore') === 0 && /[?&]lang=fa/.test(location.search);   /* the Explorer's own ?lang=fa: door words in Farsi */
  var NAV = window.OSOS_NAV || { doors: [], add: null, status: null };
  function here(m) {   /* an address prefix: "/path/" or "/path/#/hash" */
    var h = m.indexOf('#'), path = h < 0 ? m : m.slice(0, h), hash = h < 0 ? '' : m.slice(h);
    var lp = location.pathname.replace(/^\/(en|fa)\//, '/en/'); if (lp.slice(-1) !== '/' && !/\.\w+$/.test(lp)) lp += '/';
    if (lp.indexOf(path) !== 0) return false;
    return !hash || location.hash.indexOf(hash.replace(/^#/, '#')) === 0;
  }
  function doorLinks(cls) {   /* Keep access notes in the accessible name. */
    return NAV.doors.map(function (d) {
      var a = el('a', { 'class': cls, href: d.target, 'data-door': d.id }, [el('span', { 'class': 'ob-dw', text: EXFA && d.label_fa ? d.label_fa : d.label })].concat(d.note ? [el('span', { 'class': 'ob-dn', text: d.note })] : []));
      if (d.note) a.setAttribute('aria-label', d.label + ', ' + d.note);
      a._m = d.match || [d.target]; return a;
    });
  }
  var topDoors = doorLinks('ob-door'), dockDoors = doorLinks('ob-dockdoor');
  var addTop = NAV.add ? el('a', { 'class': 'ob-btn ob-add', href: NAV.add.target, id: 'ob-add', 'aria-label': NAV.add.label }, [el('span', { 'aria-hidden': 'true', text: '+ ' }), el('span', { 'class': 'ob-addtx', text: NAV.add.label })]) : null;
  var addDock = NAV.add ? el('a', { 'class': 'ob-dockadd', href: NAV.add.target, id: 'ob-dockadd', 'aria-label': NAV.add.label }, [el('span', { 'aria-hidden': 'true', text: '+' })]) : null;
  function mark() {   /* Prefer the longest matching route. */
    var best = -1, bestLen = 0;
    topDoors.forEach(function (a, i) { a._m.forEach(function (m) { if (here(m) && m.length > bestLen) { best = i; bestLen = m.length; } }); });
    // The phone link either lives inside About or stands beside the section strip.
    var takingPart = contribute && here(contribute.pathname.replace(/^\/fa\//, '/en/'));
    [topDoors, dockDoors].forEach(function (list) {
      list.forEach(function (a, i) {
        if (i !== best || (takingPart && (list === topDoors || pinned))) a.removeAttribute('aria-current');
        else a.setAttribute('aria-current', takingPart ? 'location' : 'page');
      });
    });
    [contribute, sheetContribute].forEach(function (a) {
      if (!a) return;
      if (takingPart) a.setAttribute('aria-current', 'page');
      else a.removeAttribute('aria-current');
    });
    var cur = dockDoors[best];   /* the current platform is in view in the strips that scroll */
    if (cur && cur.scrollIntoView) { try { cur.scrollIntoView({ block: 'nearest', inline: 'center' }); } catch (e) {} }
  }
  window.addEventListener('hashchange', mark); window.addEventListener('osos-route', mark);
  var doorNav = el('nav', { 'class': 'ob-doors', 'aria-label': W('doors', 'Sections of BrandNameEn') }, topDoors);
  /* phone: the platforms are a strip at the bottom that scrolls sideways; Add is pinned at its end */
  var dock = el('nav', { 'class': 'ob-dock', id: 'ob-dock', 'aria-label': W('doors', 'Sections of BrandNameEn') },
    [el('div', { 'class': 'ob-dockrow' }, dockDoors)].concat(addDock ? [addDock] : []));
  /* Load /osos-versions.json on demand. Keep a plain Versions link. */
  var versionsLabel = /^\/(en|fa)\/(papers|osos-paper|wlf-paper)\//.test(location.pathname)
    ? (ROOT === '/fa' ? 'نسخه‌های سایت' : 'Site versions') : W('versions', 'Versions');
  var versBtn = el('a', { 'class': 'ob-btn ob-vers', id: 'ob-vers', 'aria-label': versionsLabel, title: versionsLabel, href: (ROOT === '/fa' ? '/fa' : '') + '/versions/', 'aria-expanded': 'false', 'aria-controls': 'ob-versheet' },
    [el('span', { 'class': 'ob-ic', 'aria-hidden': 'true', text: '\u29D6' }), el('span', { 'class': 'ob-tx', text: versionsLabel })]);
  var versSheet = el('div', { id: 'ob-versheet', 'class': 'ob-versheet', role: 'region', 'aria-label': versionsLabel, hidden: 'hidden' });
  var versData = null;
  // Use the very same links in Versions and in the native, script-free disclosure.
  // Keep them available even if the historical versions request fails.
  function showDesigns() {
    var menu = document.querySelector('details.ob-design .ob-designs');
    if (!menu) return;
    versSheet.appendChild(el('strong', { text: menu.getAttribute('aria-label') }));
    versSheet.appendChild(menu.cloneNode(true));
  }
  document.addEventListener('DOMContentLoaded', function () {
    var menu = document.querySelector('details.ob-design');
    if (!menu || menu.hasAttribute('data-fixed-default')) return;
    var base = menu.dataset.base, key = 'osos.design.' + base.slice(ROOT.length);
    try {
      if (location.pathname === base) {
        var savedDesign = localStorage.getItem(key);
        // Only a link in this build can be a destination. Ignore retired designs.
        var savedLink = Array.from(menu.querySelectorAll('a[data-design]')).find(function (a) {
          return a.dataset.design === savedDesign && !a.hasAttribute('aria-current');
        });
        if (savedLink) location.replace(savedLink.pathname + location.search + location.hash);
      }
    } catch (e) { /* Storage is optional. */ }
    document.addEventListener('click', function (e) {
      var link = e.target.closest('.ob-designs a[data-design]');
      if (!link || e.ctrlKey || e.metaKey || e.shiftKey || e.button) return;
      try {
        if (link.dataset.design) localStorage.setItem(key, link.dataset.design);
        else localStorage.removeItem(key);
      } catch (error) { /* The ordinary link still works. */ }
    });
  });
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
    var trial = document.querySelector('details.ob-design');
    if (trial) lp = trial.dataset.base;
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
    showDesigns();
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
  function closeVers(back) { versSheet.hidden = true; versBtn.setAttribute('aria-expanded', 'false'); if (back) (versBtn.offsetWidth ? versBtn : moreBtn).focus(); }
  versSheet.addEventListener('click', function (e) {
    // A link to another section of this page leaves the sheet in the DOM.
    if (e.target.closest('a[href]') && !e.ctrlKey && !e.metaKey && !e.shiftKey) closeVers();
  });
  versBtn.addEventListener('click', function (e) {
    if (e.ctrlKey || e.metaKey || e.shiftKey || e.button) return;
    e.preventDefault();
    if (!versSheet.hidden) { closeVers(); return; }
    versSheet.hidden = false; versBtn.setAttribute('aria-expanded', 'true');
    if (versData) { drawVers(); return; }
    var fa = ROOT === '/fa';
    versSheet.textContent = '';
    var status = el('p', { role: 'status', text: fa ? 'در حال دریافت نسخه‌ها…' : 'Loading versions…' });
    showDesigns();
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
        showDesigns();
        throw error;
      }
    }).catch(function () {
      status.textContent = fa ? 'دریافت نسخه‌ها ممکن نشد.' : 'Could not load versions.';
    }).finally(function () { clearTimeout(timeout); });
  });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !versSheet.hidden) closeVers(true); });
  document.addEventListener('click', function (e) { if (!versSheet.hidden && !versSheet.contains(e.target) && !versBtn.contains(e.target)) closeVers(); });
  /* Compact screens put Versions and theme in More. */
  var moreBtn = el('button', { 'class': 'ob-btn ob-morebtn', type: 'button', id: 'ob-more', title: W('more', 'More'), 'aria-label': W('more', 'More'), 'aria-expanded': 'false', 'aria-controls': 'ob-extra' }, [el('span', { 'aria-hidden': 'true', text: '\u22EF' })]);
  moreBtn.appendChild(el('span', { 'class': 'ob-action', text: W('more', 'More') }));
  var extra = el('div', { 'class': 'ob-extra', id: 'ob-extra' }, [versBtn, themeBtn]);
  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape' || !extra.classList.contains('ob-open')) return;
    moreBtn.click();
    moreBtn.focus();
  });
  moreBtn.onclick = function () { var o = !extra.classList.contains('ob-open'); extra.classList.toggle('ob-open', o); moreBtn.setAttribute('aria-expanded', o ? 'true' : 'false'); };
  document.addEventListener('click', function (e) { if (extra.classList.contains('ob-open') && !extra.contains(e.target) && !moreBtn.contains(e.target)) { extra.classList.remove('ob-open'); moreBtn.setAttribute('aria-expanded', 'false'); } });
  versBtn.addEventListener('click', function () { extra.classList.remove('ob-open'); moreBtn.setAttribute('aria-expanded', 'false'); });
  var bar = el('header', { id: 'osos-bar', role: 'banner' }, [brand, doorNav, searchBtn,
    el('div', { 'class': 'ob-search', role: 'search' }, [input, results])].concat(addTop ? [addTop] : [], langBtn ? [langBtn] : [], [moreBtn, extra, versSheet]));
  var accountLang = ROOT === '/fa' ? '?lang=fa' : '';
  function accountWord(en, fa) { return ROOT === '/fa' && fa ? fa : en; }
  var signIn = el('a', { 'class': 'ob-btn ob-signin', href: '/account/login/' + accountLang + (accountLang ? '&' : '?') + 'next=' + encodeURIComponent(location.pathname),
    text: accountWord('Sign in', 'ورود') });
  var account = el('div', { 'class': 'ob-account' }, [signIn]);
  bar.insertBefore(account, versSheet);
  var profilePath = location.pathname.match(/^\/en\/people\/([a-z][a-z0-9-]*)\/(?:browse\/.*)?$/);
  var profileEdit = profilePath && document.querySelector('[data-profile-edit]');
  var profileLive = profilePath && document.querySelector('.profile-live');
  var accountRequest = 0;
  function refreshProfile(me, request) {
    if (!profilePath || !me) return;
    var own = me.signed_in === true && me.handle === profilePath[1];
    if (profileEdit) profileEdit.hidden = !own;
    if (!profileLive || !me.features || !me.features.profile_credits) return;
    fetch('/edit/api/profile-credits?handle=' + profilePath[1],
      {cache:'no-store', credentials:'same-origin', redirect:'error'})
      .then(function (r) { return r.ok && r.json(); })
      .then(function (result) {
        if (request !== accountRequest || !result || !Array.isArray(result.credits)) return;
        var list = el('ul');
        result.credits.forEach(function (row) {
          if (!row || (row.private !== false && !own) || typeof row.text !== 'string') return;
          var review = own && row.private === true && row.url === '/account/#reviews';
          var moderation = row.private === false && row.url === '/account/moderation/';
          if (!review && !moderation && !/^\/(?:edit\/)?en\/papers\/[a-z0-9-]+\/(?:changes\/[1-9][0-9]*\/|#p-[a-z0-9-]+)?$/.test(row.url)) return;
          list.appendChild(el('li', {}, [el('a', {href:row.url, text:row.text})]));
        });
        if (list.firstChild) {
          profileLive.replaceChildren(el('strong', {text:accountWord('Current credit')}), list);
          profileLive.hidden = false;
        }
      }).catch(function () { /* Keep the released record. */ });
  }
  function applyAccountTheme() {
    if (!window.OSOS_NAV?.accountTheme || accountLang || !['light','dark'].includes(saved)) return;
    for (const link of account.querySelectorAll('a[href^="/account/login/"],a[href^="/account/signup/"]')) {
      const url = new URL(link.href);
      url.searchParams.set('theme', saved);
      link.href = url.pathname + url.search;
    }
  }
  function refreshAccount() {
    var request = ++accountRequest;
    if (profileEdit) profileEdit.hidden = true;
    if (profileLive) { profileLive.hidden = true; profileLive.replaceChildren(); }
    account.replaceChildren(signIn);
    applyAccountTheme();
    fetch('/api/me', { cache: 'no-store', credentials: 'same-origin', redirect: 'error' })
      .then(function (r) { return r.ok && r.json(); })
      .then(function (me) {
        if (request !== accountRequest) return;
        refreshProfile(me, request);
        if (me && me.features && me.features.discuss && ROOT === '/en' && !/wlf/i.test(location.pathname)) {
          const slot = document.querySelector('[data-member-discussion]');
          const path = location.pathname;
          function discussion(at) {
            return el('a', {text:at ? accountWord('Discuss') : accountWord('Discussion'),
              href:'/account/discuss/?on=' + encodeURIComponent(path) + at});
          }
          if (slot) slot.replaceChildren(discussion(''));
          else if ((/^\/en\/projects\/[a-z0-9-]+\/$/.test(path) || me.features.discuss.includes(path))
                   && !document.querySelector('[data-discuss-link]')) {
            const heading = document.querySelector('main h1');
            if (heading) heading.after(el('p', {'data-discuss-link':''}, [discussion('')]));
            if (me.features.discuss.includes(path)) document.querySelectorAll('#reading p[id^="p-"]').forEach((p,i) => {
              const action = discussion('&at=' + encodeURIComponent(p.id));
              action.setAttribute('aria-label', accountWord('Discuss paragraph {n}').replace('{n}', i+1));
              const note = p.nextElementSibling;
              if (note?.matches('.rp-note')) note.insertBefore(action, note.querySelector('.rp-options'));
              else { action.className = 'pb-jump'; p.after(action); }
            });
          }
        }
        if (me && me.signed_in === false && me.signup === 'open') {
          const back = /^\/(en|fa)\/(?:[a-zA-Z0-9._-]+\/)*$/.test(location.pathname)
            ? (accountLang ? '&' : '?') + 'next=' + encodeURIComponent(location.pathname) : '';
          var joinLabel = accountWord('Join BrandNameEn', 'پیوستن به BrandNameFa');
          var joinWords = [el('span', { 'class': 'ob-join-full', text: joinLabel })];
          joinWords.push(el('span', { 'class': 'ob-join-short', text: accountWord('Join', 'پیوستن') }));
          account.appendChild(el('a', { 'class': 'ob-btn', href: '/account/signup/' + accountLang + back,
            'aria-label': joinLabel }, joinWords));
          applyAccountTheme();
        }
        if (!me || !me.signed_in || !/^[a-z][a-z0-9-]+$/.test(me.handle)) return;
        var name = me.display_name;
        var logout = el('form', { method: 'post', action: '/account/logout/' + accountLang }, [
          el('input', { type: 'hidden', name: 'csrf', value: me.logout_csrf }),
          el('input', { type: 'hidden', name: 'next', value: location.pathname }),
          el('button', { type: 'submit', 'class': 'ob-btn', text: accountWord('Sign out', 'خروج') })
        ]);
        var menu = el('details', {}, [
          el('summary', { 'class': 'ob-btn', 'aria-label': accountWord('Account', 'حساب') + ' · ' + name,
            text: Array.from(name)[0] }),
          el('div', { 'class': 'ob-account-links' }, [
            el('bdi', { text: name }),
            el('a', { href: '/account/' + accountLang, text: accountWord('Account settings', 'تنظیمات حساب') }),
            logout
          ])
        ]);
        var links = menu.lastChild;
        if (Number.isInteger(me.moderation)) logout.before(el('a', { href: '/account/inbox/' + accountLang,
          text: accountWord('First look', 'صندوق مشارکت‌ها') + ' · ' + me.moderation }));
        if (me.can_edit) logout.before(el('a', { href: '/edit/', text: accountWord('Open editor', 'ویرایشگر') }));
        if (!me.profile_ready && ROOT === '/en' && me.features && me.features.profile_credits)
          links.firstChild.after(el('a', {href:'/account/#credits', text:accountWord('Your credit')}));
        if (me.profile_ready) links.firstChild.after(el('a', { href: ROOT + '/people/' + me.handle + '/',
          text: accountWord('Your profile', 'نمایهٔ شما') }));
        menu.firstChild.firstChild.replaceWith(el('span', { 'aria-hidden': 'true', 'class': 'ob-initial', text: Array.from(name)[0] }));
        var caption = el('bdi', { 'class': 'ob-account-name', text: name });
        menu.firstChild.appendChild(caption);
        var summary = menu.firstChild;
        var waiting = Number.isInteger(me.waiting) ? (me.waiting ? ' · ' + me.waiting : '') :
          ' · ' + accountWord('Count unavailable');
        if (me.for_you || me.follow_inbox || Number.isInteger(me.waiting)) {
          if (me.waiting > 0 && !(ROOT === '/en' && me.unread > 0)) summary.appendChild(el('span', { text: String(me.waiting) }));
          links.firstChild.after(el('a', { href: '/account/for-you/' + accountLang,
            text: accountWord('For you', 'برای شما') + waiting }));
          if (me.dashboard) logout.before(el('a', { href: '/edit/inbox/' + accountLang,
            text: accountWord('Dashboard · decisions') + waiting }));
        }
        if (me.following) {
          links.firstChild.after(el('a', {href:'/account/following/', text:me.record_watch && !me.for_you ? accountWord('For you') : accountWord('Following')}));
        }
        if (me.invitations) logout.before(el('a', { href: '/account/invitations/' + accountLang,
          text: accountWord('Paper invitations') }));
        const followPage = /^\/(en|fa)\/(?:(?:people|papers|projects|ideas|problems)\/[a-z0-9-]+|[a-z0-9-]+-paper)\/$/.test(location.pathname);
        const watching = me.following && me.record_watch && ROOT === '/en';
        const record = watching && document.querySelector('[data-record-version]');
        const question = watching && /^\/en\/questions\/(?:[a-z0-9-]+\/)+$/.test(location.pathname);
        if ((me.following ? (followPage || record || question) : me.follow_inbox) && !document.querySelector("[data-historical]")) {
          const endpoint = me.following ? '/edit/api/following' : '/edit/api/follow';
          const url = location.pathname;
          const control = el('button', { type:'button', 'class':'ob-btn' });
          async function post(data) {
            const response = await fetch(endpoint, {method:'POST', credentials:'same-origin', redirect:'error',
              headers:{'X-OSOS-Editor':'1','Content-Type':'application/json'}, body:JSON.stringify({url, ...data})});
            if (!response.ok) throw Error();
            return response.json();
          }
          function display(result) {
            if (record) {
              import('/en/_app/record-watch.js').then(m => m.showRecordWatch(record, result.watch,
                version => post({action:'seen', version}), el, accountWord)).catch(() => {});
            }
            control.disabled = false;
            control.setAttribute('aria-pressed', String(result.following));
            control.textContent = result.following ? accountWord('Unfollow') :
              (me.following ? accountWord('Follow') : accountWord('Follow in For you'));
            control.onclick = async function () {
              control.disabled = true;
              try {
                display(await post({action:result.following ? 'unfollow' : 'follow'}));
              } catch {
                control.disabled = false;
                control.textContent = accountWord('Try again');
              }
            };
          }
          fetch(endpoint + '?url=' + encodeURIComponent(url), {cache:'no-store', credentials:'same-origin', redirect:'error'})
            .then(r => r.ok && r.json()).then(result => {
              if (result && typeof result.following === 'boolean') { display(result); logout.before(control); }
            }).catch(function () {});
        }
        if (me.test_account) menu.className = 'ob-test';
        if (me.test_account) menu.lastChild.prepend(el('strong', { text: accountWord('Test account', 'حساب آزمایشی') }));
        if (me.test_account) caption.textContent = accountWord('Test account') + ' · ' + name;
        var notice = '';
        if (ROOT === '/en' && (Number.isInteger(me.unread) || me.unread === null)) {
          notice = accountWord('Notifications') + ' · ' + (me.unread === null ?
            accountWord('Count unavailable') : me.unread + ' ' + accountWord('unread'));
          links.firstChild.after(el('a', {href:'/account/notifications/', text:notice}));
          if (me.unread > 0) summary.appendChild(el('span', {'class':'ob-unread', 'aria-hidden':'true',
            text:me.unread > 99 ? '99+' : String(me.unread)}));
        }
        summary.setAttribute('aria-label', caption.textContent + (me.for_you ? waiting : '') +
          (notice ? ' · ' + notice : ''));
        summary.setAttribute('aria-expanded', 'false');
        menu.addEventListener('toggle', function () {
          summary.setAttribute('aria-expanded', String(menu.open));
        });
        account.replaceChildren(menu);
        if (notice) {
          var status = el('span', {'class':'ob-notice-status', role:'status'});
          account.appendChild(status);
          status.textContent = notice;
        }
      }).catch(function () { /* Reading also works offline. */ });
  }
  refreshAccount();
  window.addEventListener('pageshow', function (e) { if (e.persisted) refreshAccount(); });
  document.addEventListener('click', function (e) {
    if (!account.contains(e.target) && account.firstChild.open) account.firstChild.open = false;
  });
  account.addEventListener('keydown', function (e) {
    if (['ArrowDown', 'ArrowUp'].includes(e.key) && account.querySelector('summary')) {
      e.preventDefault();
      account.firstChild.open = true;
      var options = Array.from(account.querySelectorAll('.ob-account-links a, .ob-account-links button:not(:disabled)'));
      var index = options.indexOf(document.activeElement);
      if (e.key === 'ArrowUp' && index < 0) index = 0;
      options[(index + (e.key === 'ArrowUp' ? -1 : 1) + options.length) % options.length].focus();
    }
    if (e.key === 'Escape' && account.firstChild.open) {
      account.firstChild.open = false;
      account.querySelector('summary').focus();
    }
  });
  var contribute, sheetContribute, pinned;
  if (NAV.contribute) {
    pinned = NAV.pinContribute && !EXFA;
    contribute = el('a', { 'class': 'ob-contribute', href: EXFA ? '/fa/contribute/' : NAV.contribute.target,
      text: EXFA ? NAV.contribute.label_fa : NAV.contribute.label });
    doorNav.after(contribute);
    var about = dock.querySelector('[data-door="about"]');
    if (pinned) {
      sheetContribute = contribute.cloneNode(true);
      dock.appendChild(sheetContribute);
    } else if (about && window.HTMLDialogElement && HTMLDialogElement.prototype.showModal) {
      sheetContribute = contribute.cloneNode(true);
      var sheet = el('dialog', { 'class': 'ob-about', 'aria-label': about.textContent },
        [sheetContribute, el('a', { href: about.href, text: about.textContent }),
         el('button', { type: 'button', text: '×', 'aria-label': ROOT === '/fa' ? 'بستن' : 'Close' })]);
      bar.appendChild(sheet);
      about.setAttribute('aria-haspopup', 'dialog');
      about.onclick = function (e) { e.preventDefault(); sheet.showModal(); };
      sheet.onclick = function (e) { if (e.target === sheet || e.target.tagName === 'BUTTON') sheet.close(); };
    }
  }
  mark();
  var foot = el('footer', { 'class': 'ob-foot', 'aria-label': W('parts', 'All parts') });
  /* Open the full footer on demand. */
  var fdet = el('details', { 'class': 'ob-footdet' }, [el('summary', { 'class': 'ob-footh', text: W('parts', 'All parts') })]);
  foot.appendChild(fdet);
  var FAPAGES = /^\/en\/(learn|video|what-is-science|wiki|people|projects|papers|problems|dashboard|vision|how-it-works|roadmap|decisions|finances|provenance|contribute|about)\//;
  function fhref(h) { return ROOT === '/fa' && FAPAGES.test(h) ? '/fa/' + h.slice(4) : h; }   /* Farsi pages link to the Farsi mirror where the page has one */
  var fgrid = el('div', { 'class': 'ob-footgrid' });
  if (ROOT === '/en' && NAV.standaloneIndexes) {
    var people = NAV.doors.find(function (door) { return door.id === 'people'; });
    if (people) {
      var learn = GROUPS.find(function (g) { return g[1] === '/en/learn/'; });
      var science = learn[3].filter(function (p) { return p[1] === '/en/people/#science'; });
      learn[3] = learn[3].filter(function (p) { return p[1] !== '/en/people/#science'; });
      GROUPS.splice(GROUPS.length - 1, 0, [people.label, people.target, '', science]);
    }
  }
  var codeLinks = [['Code and history', '/git/osos/osos', 'کد و تاریخچه']];
  if (ROOT === '/fa' || !/^\/(?:en\/?)?(?:index\.html)?$/.test(location.pathname)) {
    codeLinks.push(['Roadmap', '/en/roadmap/', 'نقشهٔ راه']);
  }
  GROUPS.push(['Code', '/git/osos', 'کد', codeLinks]);
  GROUPS.forEach(function (g) {
    var fa = ROOT === '/fa', ul = el('ul', {});
    g[3].forEach(function (p) { ul.appendChild(el('li', {}, [el('a', { href: fa ? fhref(p[1]) : p[1], text: fa ? p[2] : p[0] })])); });
    if (g[0] === 'About' && NAV.status) ul.appendChild(el('li', {}, [el('a', { href: NAV.status.target, text: NAV.status.label })]));
    fgrid.appendChild(el('section', { 'class': 'ob-footcol' }, [el('h2', { 'class': 'ob-footgh' }, [el('a', { href: fa ? fhref(g[1]) : g[1], text: fa ? g[2] : g[0] })]), ul]));
  });
  if (NAV.contribute) fgrid.appendChild(el('section', { 'class': 'ob-footcol' }, [
    el('h2', { 'class': 'ob-footgh', text: ROOT === '/fa' ? 'همکاری' : 'Take part' }),
    el('ul', {}, [el('li', {}, [contribute.cloneNode(true)])])
  ]));
  fdet.appendChild(fgrid);
  searchBtn.onclick = function () {
    var open = !bar.classList.contains('ob-searching');
    bar.classList.toggle('ob-searching', open); searchBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
    if (open) input.focus(); else close();
  };
  var skip = el('a', { id: 'ob-skip', href: '#main', text: ROOT === '/fa' ? 'پرش به محتوا' : 'Skip to content' });
  function put() {
    document.body.prepend(skip, bar);
    mark();
  }
  function putEnd() {
    var main = document.querySelector('main, [role="main"]');
    if (main) {
      if (!main.id) main.id = 'main';
      skip.hash = main.id;
      main.tabIndex = -1;
      // Preserve the Explorer's hash route.
      skip.onclick = function (event) {
        event.preventDefault();
        main.focus({ preventScroll: true });
        main.scrollIntoView({ block: 'start' });
      };
      // The standalone reader supplies its own fallback before the shared bar loads.
      var fallback = document.querySelector('a.skip[href="#main"]');
      if (fallback) fallback.hidden = true;
    }
    document.body.append(foot, dock);
    var row = dock.querySelector('.ob-dockrow');
    function edges() {
      var x = Math.abs(row.scrollLeft), rtl = getComputedStyle(row).direction === 'rtl';
      var start = x > 1, end = x + row.clientWidth < row.scrollWidth - 1;
      row.classList.toggle('more-left', rtl ? end : start);
      row.classList.toggle('more-right', rtl ? start : end);
    }
    row.addEventListener('scroll', edges, {passive:true});
    function measure() {
      edges();
      root.style.setProperty('--ob-top', bar.offsetHeight + 'px');
      root.style.setProperty('--ob-bottom', (getComputedStyle(dock).position === 'fixed' ? dock.offsetHeight : 0) + 'px');
    }
    measure();
    var observer = new ResizeObserver(measure);
    observer.observe(bar);
    observer.observe(dock);
    observer.observe(row);
    dockDoors.forEach(function (item) { observer.observe(item); });
    window.addEventListener('resize', measure);
    focusFragment();
  }

  function focusFragment() {
    if (!location.hash) return;
    var id;
    try { id = decodeURIComponent(location.hash.slice(1)); } catch (e) { return; }
    var target = document.getElementById(id);
    if (!target || !target.focus) return;
    if (target.tabIndex < 0) target.setAttribute('tabindex', '-1');
    target.focus({ preventScroll: true });
    target.scrollIntoView({ block: 'start' });
  }
  window.addEventListener('hashchange', focusFragment);
  // Following the same fragment twice does not fire hashchange.
  document.addEventListener('click', function (e) {
    var link = e.target.closest('a[href]');
    if (link && link.hash && link.href === location.href && !e.defaultPrevented &&
        !e.ctrlKey && !e.metaKey && !e.shiftKey && !e.altKey) requestAnimationFrame(focusFragment);
  });
  document.addEventListener('focusin', function (e) {
    var item = e.target;
    if (bar.contains(item) || dock.contains(item) || item === skip) return;
    requestAnimationFrame(function () {
      if (document.activeElement !== item) return;
      var rect = item.getBoundingClientRect();
      var top = bar.getBoundingClientRect().bottom + 5;
      var bottom = innerHeight - parseFloat(getComputedStyle(root).scrollPaddingBottom) - 5;
      if (rect.top < top || rect.top >= bottom || (rect.bottom > bottom && rect.height <= bottom - top)) {
        item.scrollIntoView({ block: rect.height > bottom - top ? 'start' : 'center', inline: 'nearest' });
      }
    });
  });
  if (document.body) put(); else document.addEventListener('DOMContentLoaded', put);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', putEnd); else putEnd();

  /* ---------- theme ---------- */
  var systemDark = matchMedia('(prefers-color-scheme: dark)');
  var saved = null;
  try { saved = localStorage.getItem('osos.theme'); } catch (e) {}
  function applyTheme() {
    var theme = saved === 'light' || saved === 'dark' ? saved : (systemDark.matches ? 'dark' : 'light');
    root.setAttribute('data-theme', theme);
    themeWord.textContent = theme === 'dark' ? W('light', 'Light') : W('dark', 'Dark');
    themeBtn.title = W('theme', 'Switch between light and dark');
    themeBtn.setAttribute('aria-label', themeWord.textContent + ' · ' + themeBtn.title);
    applyAccountTheme();
  }
  applyTheme();
  systemDark.addEventListener('change', applyTheme);
  themeBtn.onclick = function () {
    saved = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
    applyTheme();
    try { localStorage.setItem('osos.theme', saved); localStorage.setItem('osos-theme', saved); } catch (e) {}
    window.dispatchEvent(new Event('osos-theme'));
  };

  document.addEventListener('DOMContentLoaded', function () {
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

  brand.addEventListener('click', function (e) { if (window.ososShell && !e.ctrlKey && !e.metaKey && !e.shiftKey) { e.preventDefault(); window.ososShell.open('osos'); } });

  /* ---------- search ---------- */
  function normalize(value) {
    return value.normalize('NFKC').toLowerCase().replace(/ي|ى/g, 'ی').replace(/ك/g, 'ک')
      .replace(/[٠-٩۰-۹]/g, function (d) { return String(d.charCodeAt(0) & 15); })
      .replace(/[\u0640\u064b-\u065f\u0670\u200c\u200d]/g, '')
      .replace(/آ/g, 'ا')
      .trim().replace(/\s+/g, ' ');
  }
  function prepare(row) {
    var title = normalize(row.title);
    var words = normalize(row.title + ' ' + row.text + ' ' + (row.aliases || ''));
    return {row: row, title: title, words: words, joined: words.replace(/\s/g, '')};
  }
  function matches(index, query) {
    var q = normalize(query);
    if (!q) return [];
    var terms = q.split(' '), compact = q.replace(/\s/g, ''), hits = [];
    index.forEach(function (item) {
      var title = item.title.replace(/\s/g, '');
      var score = title === compact ? 4 : title.includes(compact) ? 3 :
        item.joined.includes(compact) ? 2 : 0;
      if (!score && !terms.every(function (t) { return item.title.includes(t) || item.words.includes(t); })) return;
      hits.push({row: item.row, score: score});
    });
    // Stable sort preserves public index order within each score.
    return hits.sort(function (a, b) { return b.score - a.score; });
  }

  var fa = ROOT === '/fa', loading, seq = 0, pending = Promise.resolve();
  function loadIndex() {
    if (!loading) loading = fetch(ROOT + '/search.json').then(function (response) {
      if (!response.ok) throw Error('Search unavailable');
      return response.json();
    }).then(function (rows) { return rows.map(prepare); }).catch(function () {
      loading = null;
      return null;
    });
    return loading;
  }
  if (fa && document.getElementById('all-results')) {
    window.ososResults = {loadIndex: loadIndex, matches: matches};
  }
  var previewTimer;
  function close() {
    clearTimeout(previewTimer);
    seq++;
    results.hidden = true;
    results.textContent = '';
  }
  function dismiss() {
    close();
    if (bar.classList.contains('ob-searching')) {
      bar.classList.remove('ob-searching');
      searchBtn.setAttribute('aria-expanded', 'false');
      searchBtn.focus();
    } else { input.focus(); close(); }
  }
  function suggestions(hits, start) {
    var size = 12, end = Math.min(start + size, hits.length);
    results.textContent = '';
    if (hits.length > size) {
      function number(n) { return n.toLocaleString(fa ? 'fa' : 'en'); }
      var range = number(start + 1) + '–' + number(end) + (fa ? ' از ' : ' of ') + number(hits.length);
      var pager = el('li', {'class': 'ob-pager'}, [el('span', {role: 'status', text: range})]);
      function move(label, offset) {
        var button = el('button', {type: 'button', text: label});
        button.onclick = function (event) {
          // Replacing the list detaches the clicked button before the outside click handler.
          event.stopPropagation();
          suggestions(hits, offset);
          results.querySelector('.ob-first').focus({preventScroll: true});
        };
        pager.appendChild(button);
      }
      if (start) move(fa ? 'قبلی' : 'Previous', start - size);
      if (end < hits.length) move(fa ? 'بعدی' : 'Next', end);
      results.appendChild(pager);
    }
    hits.slice(start, end).forEach(function (hit, i) {
      var row = hit.row;
      var title = el('span', {'class': 'ob-t'}, [el('bdi', {text: row.title})]);
      if (row.label) title.appendChild(el('span', {'class': 'ob-w', text: row.label}));
      var link = el('a', {href: row.url, 'class': i ? '' : 'ob-first'}, [
        title, el('span', {'class': 'ob-s', dir: 'auto', text: row.text.slice(0, 135)})
      ]);
      results.appendChild(el('li', {}, [link]));
    });
    results.scrollTop = 0;
  }
  function search() {
    close();
    var q = input.value.trim(), request = seq;
    if (!q) return;
    if (!fa) {
      pending = new Promise(function (resolve) {
        previewTimer = setTimeout(resolve, 120);
      }).then(function () {
        if (window.ososSearch) return window.ososSearch;
        return import('/en/_app/search.js').then(function () { return window.ososSearch; });
      }).then(function (engine) {
        return engine.preview(q);
      }).catch(function () {
        return el('li', {'class':'ob-head', text:W('unavailable','Search unavailable')});
      }).then(function (list) {
        if (request !== seq) return;
        results.appendChild(list);
        results.scrollTop = 0;
        results.hidden = false;
      });
      return;
    }
    pending = loadIndex().then(function (index) {
      if (request !== seq) return;
      var hits = index ? matches(index, q) : [];
      results.hidden = false;
      results.scrollTop = 0;
      if (!hits.length) {
        var msg = index ? (fa ? 'نتیجه‌ای پیدا نشد' : 'No results found') :
          (fa ? 'جستجو در دسترس نیست' : 'Search unavailable');
        results.appendChild(el('li', {'class': 'ob-head', text: msg}));
      } else suggestions(hits, 0);
    });
  }
  input.addEventListener('focus', function () { if (fa) loadIndex(); if (results.hidden) search(); });
  input.addEventListener('input', search);
  input.addEventListener('keydown', function (e) {
    if (e.isComposing) return;
    if (e.key === 'Escape') { e.preventDefault(); dismiss(); return; }
    if (e.key !== 'Enter' && e.key !== 'ArrowDown') return;
    e.preventDefault();
    if (!fa && e.key === 'Enter') {
      var path = location.protocol === 'file:' ? 'index.html?' : '/en/search/?';
      if (input.value.trim()) location.assign(path + new URLSearchParams({q:input.value.trim()}));
      return;
    }
    if (fa && results.hidden) search();
    var request = seq;
    pending.then(function () {
      var first = results.querySelector('.ob-first');
      if (request === seq && first) {
        if (e.key === 'Enter') first.click(); else first.focus();
      }
    });
  });
  results.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') { e.preventDefault(); dismiss(); return; }
    if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return;
    var links = Array.from(results.querySelectorAll('a,button')), i = links.indexOf(document.activeElement);
    var next = links[i + (e.key === 'ArrowDown' ? 1 : -1)];
    e.preventDefault();
    if (next) next.focus(); else if (e.key === 'ArrowUp') input.focus();
  });
  function outside(e) {
    if (!input.parentNode.contains(e.target) && !searchBtn.contains(e.target)) {
      close();
      bar.classList.remove('ob-searching');
      searchBtn.setAttribute('aria-expanded', 'false');
    }
  }
  document.addEventListener('focusin', outside);
  document.addEventListener('click', outside);
})();
