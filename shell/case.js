/* The case page: one scrolling story of seven parts, read from case.yml (via content.json). Depth (a paper paragraph,
   a chapter, the plain explanation, the cost) opens in ONE panel beside the story (desktop) or as a full-screen sheet
   with "Back" (phone), and never moves the story. Plain JS, no dependencies. docs/CORE-EXPERIENCE.md section 3. */
(function () {
  'use strict';
  var SITE = 'https://ososcience.duckdns.org', APP = '/en/_app/', FORGE = SITE + '/git/osos/wlf-propaganda';
  /* api/doors.json (tools/doors.py) says where this project's repository, costs and writing space are, and whether a door is grey
     (a project under blind review shows no History or Code link: the Git pages show authors). Fallbacks keep the page working without it. */
  var DP = null;
  function door(id) { var r = null; if (DP) DP.doors.forEach(function (d) { if (d.id === id) r = d; }); return r; }
  /* a door is drawn only once doors.json has answered (or failed): a project under blind review shows no History or Source link, not even for a moment */
  function doorOn(id) { var d = door(id); return !!(SETTLED && DP && d && d.state === 'ok');   /* fail closed: no doors.json entry, no History/Source/Write */ }
  var wide = window.matchMedia('(min-width:1280px)');
  var ADDR = /^\/(en|fa)\/case\/([\w-]+)\/?/.exec(location.pathname) || [], LANG = ADDR[1] || 'en', SLUG = ADDR[2] || '';
  var AUDS = [['plain', 'Simple'], ['standard', 'Standard'], ['expert', 'Expert']], AUD = 'plain';
  try { var sv = localStorage.getItem('osos.explain'); if (sv === 'standard' || sv === 'expert') AUD = sv; } catch (e) {}
  var UI = {};   /* a case.fa.yml may carry "ui:" with the page's own words in its language */
  var FA = { simpler: 'ساده‌تر', more: 'جزئیات بیشتر', found: 'یافته‌ها', metoo: 'من هم', youmetoo: 'گفتید من هم', metoodone: 'دریافت شد. یک انسان آن را تأیید می‌کند و شمار پس از ساخت بعدی تغییر می‌کند.', lvl_plain: 'ساده', lvl_standard: 'استاندارد', lvl_expert: 'تخصصی', lvl: 'سطح خواندن:', first: 'اولین نفر باشید', say: 'درباره این چیزی بگویید', build: 'روی این بنا کنید', help: 'می‌توانم کمک کنم', remark: 'یک نکته بگویید', wrong: 'اشتباهی هست', back: 'بازگشت به پرونده', close: 'بستن', of: 'از',
    draft: 'پیش‌نویس هوش مصنوعی؛ هنوز هیچ انسانی آن را بررسی نکرده است.', loading: 'در حال بارگذاری…', nopanel: 'بارگذاری نشد. صفحه را دوباره باز کنید.' };   /* AI-written defaults for the page's own words; a case.fa.yml "ui:" overrides them */
  function T(k, d) { return UI[k] || (LANG === 'fa' && FA[k]) || d; }
  var ORD = ['First', 'Second', 'Third', 'Fourth', 'Fifth', 'Sixth', 'Seventh', 'Eighth', 'Ninth', 'Tenth'], caseNo = 0;
  var data, C, items = {}, parts = [], current = 0, pushed = false, docCache = {}, katex = false;
  /* The story is drawn from the case's own data inside the page (script#case-data, written by tools/variant_data.py --case-pages);
     case-panel.json and doors.json come afterwards and only feed the panel, the doors and the links. */
  var META = {}, VIDEO = null, SETTLED = false, READY = false, pending = null, later = [];
  function defer(fn) { if (READY) fn(); else later.push(fn); }
  var $ = function (id) { return document.getElementById(id); };
  function el(tag, attrs, kids) {
    var e = document.createElement(tag);
    for (var k in (attrs || {})) {
      if (k === 'text') e.textContent = attrs[k];
      else if (k === 'class') e.className = attrs[k];
      else e.setAttribute(k, attrs[k]);
    }
    (kids || []).forEach(function (c) { if (c) e.appendChild(typeof c === 'string' ? document.createTextNode(c) : c); });
    return e;
  }
  function esc(s) { return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;'); }
  function slug(s) { return s.toLowerCase().replace(/[^\w\s-]/g, '').trim().replace(/\s+/g, '-'); }

  /* what a door or a "more" link opens: an item of content.json, or the chapter list */
  var DOC = { 'wlf-overview': 'wlf-propaganda', 'wlf-explainer': 'wlf-explainer', 'wlf-method': 'wlf-method', 'wlf-data': 'wlf-data', 'wlf-paper': 'chapters' };

  /* ---------- the video ---------- */
  /* the captions are already burned into the picture; the <track> stays for tools but is never drawn, or they show twice */
  function holdTrack(vid) { var tt = vid.textTracks; function hide() { for (var i = 0; i < tt.length; i++) if (tt[i].mode === 'showing') tt[i].mode = 'hidden'; } hide(); if (tt.addEventListener) { tt.addEventListener('addtrack', hide); tt.addEventListener('change', hide); } vid.addEventListener('loadedmetadata', hide); vid.addEventListener('play', hide); }
  function player(v) {
    var vid = el('video', { preload: 'none', playsinline: 'playsinline', 'aria-label': v.title });
    defer(function () { vid.poster = v.poster; });   /* the picture waits until the data are in, so it does not slow the first draw */
    vid.appendChild(el('source', { src: v.src, type: 'video/mp4' }));
    vid.appendChild(el('track', { kind: 'captions', src: v.vtt, srclang: 'en', label: 'English' }));
    holdTrack(vid);
    var btn = el('button', { type: 'button', 'class': 'playbtn', 'aria-label': T('play', 'Play the video, about 2 minutes, with captions') }, [el('span', { 'aria-hidden': 'true' })]);
    btn.onclick = function () { vid.controls = true; btn.hidden = true; var p = vid.play(); if (p && p.catch) p.catch(function () {}); };
    return el('div', { 'class': 'player' }, [vid, btn]);
  }

  /* ---------- the text of a part: [words](#5.86) opens that paper paragraph, [words](finances:x) the cost ---------- */
  function richText(t) {
    var out = [], re = /\[([^\]]+)\]\(([^)]+)\)/g, last = 0, m;
    while ((m = re.exec(t))) {
      if (m.index > last) out.push(t.slice(last, m.index));
      var u = m[2], a;
      if (u.charAt(0) === '#') a = el('a', { href: '#' + u.slice(1), 'class': 'num', title: 'Open paragraph ' + u.slice(1) + ' of the paper beside', text: m[1] });
      else if (u.indexOf('src:') === 0) a = el('a', { href: '#doc:' + u.slice(4), 'class': 'num', title: 'Open the source page beside', text: m[1] });
      else if (u.indexOf('finances:') === 0) a = el('a', { href: '#cost', 'class': 'num', title: 'Open the cost beside', text: m[1] });
      else a = el('a', { href: u, text: m[1] });
      out.push(a); last = re.lastIndex;
    }
    if (last < t.length) out.push(t.slice(last));
    return out;
  }

  /* the three audience versions of a part: plain (p.text), standard and expert (p.standard, p.expert: text, findings) */
  function ver(p) { var v = (AUD !== 'plain' && p[AUD]) || {}; return { text: v.text || p.text, findings: v.findings || p.findings, invite: v.invite || p.invite }; }
  function hasVersions() { return parts.some(function (p) { return p.standard || p.expert; }); }
  var COUNTWORD = { 3: 'three', 4: 'four', 5: 'five', 6: 'six', 7: 'seven' };
  var ORDER = ['plain', 'standard', 'expert'];
  /* a part offers "Simpler · More detail" only when its versions really differ; one stored value (osos.explain) for the whole page */
  function differs(p) { var a = JSON.stringify([p.text, p.findings || null]); return ORDER.slice(1).some(function (k) { return p[k] && JSON.stringify([p[k].text || p.text, p[k].findings || p.findings || null]) !== a; }); }
  function detailBar(p) {
    if (!differs(p)) return null;
    var i = ORDER.indexOf(AUD), bar = el('p', { 'class': 'detail' });
    function btn(label, to, ok) {
      if (!ok) return el('span', { 'class': 'off', text: label });
      var b = el('button', { type: 'button', text: label }); b.onclick = function () { setAud(to, p); }; return b;
    }
    bar.appendChild(btn(T('simpler', 'Simpler'), ORDER[i - 1], i > 0));
    bar.appendChild(el('span', { 'aria-hidden': 'true', text: ' · ' }));
    bar.appendChild(btn(T('more', 'More detail'), ORDER[i + 1], i < 2 && !!p[ORDER[i + 1]]));
    bar.appendChild(el('span', { 'class': 'lvl', text: '  ' + T('lvl', 'Reading level:') + ' ' + T('lvl_' + AUD, { plain: 'Simple', standard: 'Standard', expert: 'Expert' }[AUD]) }));
    return bar;
  }
  function setAud(a, from) {
    if (a === AUD) return;
    AUD = a; try { localStorage.setItem('osos.explain', a); } catch (e) {}
    var at = from || parts[current], y0 = document.getElementById(at.id).getBoundingClientRect().top;   /* the part you are reading stays where it is */
    parts.forEach(function (p, i) {
      var old = document.getElementById(p.id), nu = partEl(p, i);
      var keep = old.querySelector('.say-box, form'); if (keep) nu.insertBefore(keep, nu.querySelector('.pfoot'));
      old.parentNode.replaceChild(nu, old);
    });
    window.scrollBy(0, document.getElementById(at.id).getBoundingClientRect().top - y0);
    var f = document.querySelector('#' + at.id + ' .detail button'); if (f) f.focus({ preventScroll: true });
    spy();
  }

  /* ---------- the page ---------- */
  function build() {
    var story = $('story'); story.textContent = '';
    var ai = (C.made_by || '').replace(/^AI:\s*/, '');
    var label = C.label || (LANG === 'en' ? ORD[caseNo] + ' case' : '');
    var other = !!META.other;
    story.appendChild(el('p', { 'class': 'cmeta' }, [label ? label + ' · ' : '', C.human_reviewed ? T('checked', 'Checked by a person.') : T('draft', 'AI draft by ' + ai + '; no person has checked it yet.'),
      other ? ' · ' : null, other ? (LANG === 'fa' ? el('a', { href: '/en/case/' + SLUG + '/', lang: 'en', dir: 'ltr', text: 'English' }) : el('a', { href: '/fa/case/' + SLUG + '/', lang: 'fa', dir: 'rtl', text: 'فارسی' })) : null]));
    story.appendChild(el('h1', { text: C.question }));
    parts.forEach(function (p, i) { story.appendChild(partEl(p, i)); });
    $('crail').setAttribute('aria-label', (UI.railLabel && UI.railLabel.replace('{n}', parts.length)) || ('The ' + (COUNTWORD[parts.length] || parts.length) + ' parts of the case'));
    var rail = $('crail'), ol = el('ol');
    parts.forEach(function (p, i) {
      var a = el('a', { href: '#' + p.id }, [el('span', { 'class': 'dot', 'aria-hidden': 'true' }), el('span', { text: p.title })]);
      a.onclick = function (e) { e.preventDefault(); goPart(i); };
      ol.appendChild(el('li', {}, [a]));
    });
    rail.appendChild(ol);
    buildBar();
  }
  function hasVideo(p) { return p.video === 'wlf-propaganda-en' && VIDEO; }
  var CLOSED = null;   /* true once /say has said it is closed: then only Me too and one notice at the end invite a message */
  function quiet(sec, i) {
    if (!CLOSED) return;
    var last = i === parts.length - 1;
    Array.prototype.forEach.call(sec.querySelectorAll('.pfoot button.say:not(.metoo)'), function (b) { b.hidden = true; });
    if (last && !sec.querySelector('.sayoff')) sec.insertBefore(el('p', { 'class': 'sayoff', role: 'status', text: window.OSOSsay.off() }), sec.querySelector('.pfoot'));
  }
  function partEl(p, i) {
    var sec = el('section', { 'class': 'part', id: p.id, 'aria-labelledby': 'h-' + p.id });
    sec.appendChild(el('h2', { id: 'h-' + p.id }, [el('span', { 'class': 'pn', text: String(i + 1) }), p.title]));
    var V = ver(p);
    var vp = i === 0 && parts.filter(function (q) { return q.video && hasVideo(q); })[0];
    if (vp && vp !== p) {
      var wl = el('a', { href: '#' + vp.id, 'class': 'watchlink', text: '\u25B6 ' + T('watchnow', 'Watch the 2-minute video') });
      wl.onclick = function (e) {
        var t = document.getElementById(vp.id), b = t && t.querySelector('.playbtn'); if (!t) return;
        e.preventDefault(); t.scrollIntoView({ block: 'start' }); if (b && !b.hidden) b.click();
      };
      sec.appendChild(el('p', { 'class': 'plain' }, [wl]));
    }
    var db = detailBar(p); if (db) sec.appendChild(db);
    if (p.findings && hasVideo(p)) sec.appendChild(el('p', { 'class': 'ainote vidnote' }, richText(V.text)));
    if (p.video) {
      var v = hasVideo(p);
      if (v) {
        sec.appendChild(player(v));
        var tr = el('details', { 'class': 'transcript' }, [el('summary', { text: T('transcript', 'Read the transcript') })]);
        v.transcript.split(/\n\s*\n/).forEach(function (t) { tr.appendChild(el('p', { text: t })); });
        sec.appendChild(tr);
      }
    }
    if (p.findings) {
      var fh = T('found', 'What it found');   // skip when the part's own title already says it
      if (String(p.title || '').trim().toLowerCase() !== fh.toLowerCase()) sec.appendChild(el('h3', { 'class': 'found', text: fh }));
      var fo = el('ol', { 'class': 'findings' });
      V.findings.forEach(function (f) { fo.appendChild(el('li', {}, richText(f))); });
      sec.appendChild(fo);
    }
    var txt = V.text, q = /^"([^"]+)"\s*([\s\S]*)$/.exec(txt);
    if (q) { sec.appendChild(el('blockquote', { 'class': 'lead', text: '“' + q[1] + '”' })); txt = q[2]; }
    if (!p.findings) sec.appendChild(el('p', { 'class': 'ptext' }, richText(txt)));
    if (p.more) {
      var ul = el('ul', { 'class': 'doors' });
      p.more.forEach(function (d) { ul.appendChild(doorLi(d.label, d.doc, d.anchor, d.url)); });
      sec.appendChild(ul);
    }
    if (p.doors) {
      var dl = el('ul', { 'class': 'doors' });
      p.doors.forEach(function (d) { dl.appendChild(doorLi(d.label, d.doc, null, d.url)); });
      sec.appendChild(dl);
    }
    if (p.ledger) {
      var cb = el('a', { href: '#cost', 'class': 'doorb', text: T('costlink', 'See what the cost is made of') });
      sec.appendChild(el('p', { 'class': 'plain' }, [cb]));
    }
    var foot = el('div', { 'class': 'pfoot' });
    var box = null, btns = [];
    var inv = null;   /* the invitation sentence ("Tell us ... the author reads every message") shows only while the box is open */
    function openBox(kind, btn) {
      if (!box) {
        box = window.OSOSsay.form({ project: C.project, part: p.id, label: p.title, kind: kind }); box._kind = kind;
        if (V.invite) { inv = el('p', { 'class': 'ainote invite' }, richText(V.invite)); sec.insertBefore(inv, foot); }
        sec.insertBefore(box, foot);
      }
      else if (!box.hidden && box._kind === kind) { box.hidden = true; }
      else { box.hidden = false; box._kind = kind; if (box.setKind) box.setKind(kind); }
      if (inv) inv.hidden = box.hidden;
      btns.forEach(function (b) { b.setAttribute('aria-expanded', !box.hidden && b === btn ? 'true' : 'false'); });
    }
    var ACT = { 'me-too': ['remark', T('metoo', 'Me too')], 'build-on': ['build', T('build', 'Build on this')], 'i-can-help': ['build', T('help', 'I can help')], 'remark': ['remark', T('remark', 'Make a remark')], 'something-wrong': ['wrong', T('wrong', 'Something is wrong')] };
    var acts = (p.actions || []).filter(function (a) { return ACT[a]; });
    var three = acts.length >= 3;
    if (!three) acts.push('');   // the general button, last
    acts.forEach(function (a) {
      if (a === 'me-too' && p.problem) { btns.push(meToo(p.problem, sec)); return; }   /* the problem page has the one counter; this button counts the same way */
      var kind = a ? ACT[a][0] : 'remark', label = a ? ACT[a][1] : T('say', 'Say something about this');
      var b = el('button', { type: 'button', 'class': 'say' + (three ? ' act' : ''), 'aria-expanded': 'false', text: label });
      b.onclick = function () { openBox(kind, b); };
      btns.push(b);
    });
    var ms = (C.messages || []).filter(function (m) { return m.part === p.id; });
    if (ms.length) {
      var ul = el('ul', { 'class': 'msgs', 'aria-label': T('msgs', 'Messages from readers') });
      ms.forEach(function (m) { ul.appendChild(el('li', {}, [el('span', { 'class': 'mwho', text: (m.name || T('reader', 'A reader')) + ' · ' + m.date + ' · ' + ({ wrong: T('wrong', 'Something is wrong'), build: T('wantbuild', 'Wants to build on this') }[m.kind] || T('aremark', 'A remark')) }), m.text])); });
      sec.appendChild(ul);
    }
    btns.forEach(function (b) { foot.appendChild(b); });
    plinks(foot);
    sec.appendChild(foot);
    quiet(sec, i);
    return sec;
  }
  function plinks(foot) {   /* History and Source: drawn once doors.json is known (doorOn), added to the parts already on the page by settle() */
    if (!doorOn('history') || foot.querySelector('.plinks')) return;
    foot.appendChild(el('span', { 'class': 'plinks' }, [
      el('a', { href: caseRepo('commits'), target: '_blank', rel: 'noopener', text: T('history', 'History') }), ' · ',
      el('a', { href: caseRepo('src'), target: '_blank', rel: 'noopener', text: T('source', 'Source') })]));
  }
  function meToo(id, sec) {
    /* the same state and words as the problem page's own button ("Me too · be the first", "Me too · 3", "You said me too"),
       and it does not leave the case: it sends the one message the problem page sends, or says the box is closed */
    var key = 'osos.metoo.' + id, done = false; try { done = localStorage.getItem(key) === '1'; } catch (e) {}
    var lab = el('span', { text: T('metoo', 'Me too') }), cnt = el('span', { 'class': 'cnt' });
    var b = el('button', { type: 'button', 'class': 'say act metoo', 'aria-pressed': 'false' }, [lab, cnt]);
    var note = null;
    function say(t, cls) {
      if (!note) { note = el('p', { 'class': cls, role: 'status' }); sec.insertBefore(note, sec.querySelector('.pfoot')); }
      note.className = cls; note.textContent = t;
    }
    function mark() { b.setAttribute('aria-pressed', 'true'); b.disabled = true; lab.textContent = T('youmetoo', 'You said me too'); cnt.textContent = ''; cnt.hidden = true; }
    if (done) mark();
    else defer(function () {   /* the count is fetched after the first draw */
      if (b.disabled) return;
      fetch('/en/problems/' + id + '/').then(function (r) { return r.text(); }).then(function (t) {
        var m = /data-count="(\d+)"/.exec(t); if (m && !b.disabled) cnt.textContent = ' \u00b7 ' + (+m[1] ? m[1] : T('first', 'be the first'));   /* never after a tap: "You said me too" stands alone */
      }).catch(function () {});
    });
    b.onclick = function () {
      window.OSOSsay.probe(function (on) {
        if (!on) { say(window.OSOSsay.off(), 'sayoff'); return; }
        b.disabled = true;
        fetch('/say', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ project: 'problems', part: id, kind: 'metoo', text: '' }) })
          .then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { return [r.status, j]; }); })
          .then(function (a) {
            if (a[0] === 200 && a[1].ok) { try { localStorage.setItem(key, '1'); } catch (e) {} mark(); say(T('metoodone', 'Received. A person approves it, and the count changes after the next build.'), 'ainote'); }
            else { b.disabled = false; say(a[1].error || window.OSOSsay.fail(), 'sayoff'); }
          }).catch(function () { b.disabled = false; say(window.OSOSsay.fail(), 'sayoff'); });
      });
    };
    return b;
  }
  function caseRepo(kind) {   /* the first case keeps its file in the paper's own repository, the others in the OSOS repository */
    return C.project === 'wlf-propaganda' ? FORGE + '/' + kind + '/branch/main/paper/case' + (LANG === 'fa' ? '.fa' : '') + '.yml' : SITE + '/git/osos/osos/' + kind + '/branch/main/' + C.file;
  }
  function doorLi(label, doc, anchor, url) {
    if (url) return el('li', {}, [el('a', { href: url, 'class': 'doorb' }, [el('span', { text: label }), el('span', { 'class': 'chev', 'aria-hidden': 'true', text: '›' })])]);
    var h = '#doc:' + (DOC[doc] || doc) + (anchor ? ':' + anchor : '');
    return el('li', {}, [el('a', { href: h, 'class': 'doorb' }, [el('span', { text: label }), el('span', { 'class': 'chev', 'aria-hidden': 'true', text: '›' })])]);
  }

  /* ---------- the phone bar "2 of 7 · Watch" ---------- */
  function buildBar() {
    var bar = $('cbar'); bar.hidden = false; bar.textContent = '';
    var b = el('button', { type: 'button', id: 'cbtn', 'aria-expanded': 'false', 'aria-controls': 'clist' });
    var list = el('ol', { id: 'clist', hidden: 'hidden' });
    parts.forEach(function (p, i) {
      var a = el('a', { href: '#' + p.id, text: (i + 1) + '  ' + p.title });
      a.onclick = function (e) { e.preventDefault(); list.hidden = true; b.setAttribute('aria-expanded', 'false'); goPart(i); };
      list.appendChild(el('li', {}, [a]));
    });
    b.onclick = function () { list.hidden = !list.hidden; b.setAttribute('aria-expanded', list.hidden ? 'false' : 'true'); };
    bar.appendChild(b); bar.appendChild(list);
    setCurrent(0);
  }
  function setCurrent(i) {
    current = i;
    $('cbtn').textContent = (i + 1) + ' ' + T('of', 'of') + ' ' + parts.length + ' · ' + parts[i].title + ' ▾';
    Array.prototype.forEach.call($('crail').querySelectorAll('a'), function (a, k) { if (k === i) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current'); });
  }
  function spy() {
    var k = 0, y = innerHeight * 0.35;
    parts.forEach(function (p, i) { if (document.getElementById(p.id).getBoundingClientRect().top <= y) k = i; });
    if (window.innerHeight + window.pageYOffset >= document.documentElement.scrollHeight - 160) k = parts.length - 1;   /* near the page end: the last part, even if it is short */
    if (k !== current) setCurrent(k);
  }
  var ticking = false;
  window.addEventListener('scroll', function () { if (!ticking) { ticking = true; requestAnimationFrame(function () { ticking = false; spy(); }); } }, { passive: true });
  function goPart(i) {
    closePanel(true);
    history.replaceState(null, '', '#' + parts[i].id);
    document.getElementById(parts[i].id).scrollIntoView({ block: 'start' });
  }

  /* ---------- the depth panel ---------- */
  var want = null;   /* the number text just clicked: only its sentence is highlighted */
  var panel, pbody, ptitle, lastFocus = null;
  function buildPanel() {
    panel = $('cpanel');
    var back = el('button', { type: 'button', 'class': 'cback' }, [el('span', { 'class': 'cb-m', text: (LANG === 'fa' ? '› ' : '‹ ') + T('back', 'Back to the case') }), el('span', { 'class': 'cb-d', text: T('close', 'Close') })]);
    back.onclick = function () { closePanel(false); };
    ptitle = el('h2', { 'class': 'cptitle' });
    pbody = el('div', { 'class': 'cpbody', tabindex: '-1' });
    panel.appendChild(el('div', { 'class': 'cphead' }, [back, ptitle]));
    panel.appendChild(pbody);
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !panel.hidden) closePanel(false); });
  }
  function openUI(title) {
    ptitle.textContent = title; panel.hidden = false;
    document.body.classList.add('panel-open');
    pbody.scrollTop = 0; pbody.textContent = ''; pbody.classList.remove('rtlsheet'); ptitle.classList.remove('rtlsheet');
    if (!lastFocus) lastFocus = document.activeElement;
  }
  function closePanel(silent) {
    if (panel.hidden) return;
    panel.hidden = true; document.body.classList.remove('panel-open');
    if (!silent) {
      if (pushed) { pushed = false; history.back(); } else history.replaceState(null, '', location.pathname + location.search);
    } else pushed = false;
    if (lastFocus && lastFocus.focus) lastFocus.focus({ preventScroll: true });
    lastFocus = null;
  }
  /* go to a depth address (#5.86, #doc:wlf-explainer:anchor, #cost, #say:part); push a history entry so Back closes it */
  function nav(h) {
    if (panel.hidden && !wide.matches) { history.pushState({ depth: 1 }, '', '#' + h); pushed = true; }
    else history.replaceState(panel.hidden ? null : history.state, '', '#' + h);
    show(h);
  }
  window.addEventListener('popstate', function () { pushed = false; show(location.hash.slice(1)); });
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[href^="#"]');
    if (!a || e.defaultPrevented || e.ctrlKey || e.metaKey || e.shiftKey || a.closest('#clist,#crail')) return;
    var h = a.getAttribute('href').slice(1);
    want = a.classList.contains('num') && (/^(\d|A)\.\d+$/.test(h) || /^doc:/.test(h)) ? a.textContent : null;
    if (isDepth(h)) { e.preventDefault(); nav(h); }
  });
  function isDepth(h) { return /^(\d|A)\.\d+$/.test(h) || /^(doc:|cost$)/.test(h); }

  function show(h) {
    if (!h) { closePanel(true); return; }
    if (!READY && isDepth(h)) { openUI(T('loading', 'Loading…')); pending = h; return; }   /* the data are still on the way: the panel opens when they are in */
    var m;
    if ((m = /^(\d|A)\.(\d+)$/.exec(h))) { showPaper(m[1] === 'A' ? 'wlf-paper-8' : 'wlf-paper-' + m[1], 'd-' + (m[1] === 'A' ? 'wlf-paper-8' : 'wlf-paper-' + m[1]) + '-p' + m[2], 'Paper, paragraph ' + h); }
    else if (h === 'cost') showCost();
    else if ((m = /^doc:([\w-]+)(?::(.+))?$/.exec(h))) showDoc(m[1], m[2]);
    else {
      closePanel(true);
      var t = document.getElementById(h); if (t) t.scrollIntoView({ block: 'start' });
    }
  }
  function links(it) {
    var b = el('div', { 'class': 'btns cpfoot' });
    b.appendChild(el('a', { href: it.site_url, text: T('openalone', 'Open this page on its own') }));
    if (doorOn('history')) b.appendChild(el('a', { href: (/^wlf-(paper|method|data)/.test(it.id) ? FORGE : SITE + '/git/osos/osos') + '/commits/branch/main/' + (/^wlf-(paper|method|data)/.test(it.id) ? 'paper/' + it.file.split('/').pop() : it.file), target: '_blank', rel: 'noopener', text: 'History' }));
    return b;
  }

  function rel(u) { return String(u || '').replace(/^https?:\/\/[^\/]+(?=\/)/, ''); }   /* same site, same host: a link on staging stays on staging */
  function showCost() {
    var f = items.finances && items.finances.finance;
    openUI(T('costtitle', 'What it cost'));
    if (LANG === 'fa' && UI.costtitle) { pbody.classList.add('rtlsheet'); ptitle.classList.add('rtlsheet'); }
    if (!f) { pbody.appendChild(el('p', { text: T('costfail', 'The cost figures could not be loaded.') })); return; }
    pbody.appendChild(el('p', { 'class': 'bignum' }, [f.total_amount.toFixed(2) + ' ' + f.currency]));
    pbody.appendChild(el('p', { text: UI.costcount ? UI.costcount.replace('{h}', f.total_hours.toFixed(1)) : 'Counted on this platform since December 2026, for this project only: ' + f.total_hours.toFixed(1) + ' hours of the author and AI agents. The 2023 thesis work is not counted.' }));
    var dl = el('dl', { 'class': 'fin' });
    [[T('paidby', 'Paid by'), UI.payers || f.payers.join('; ')], [T('notgiven', 'Not given yet'), UI.unknown ? UI.unknown.replace('{n}', f.unknown) : f.unknown + ' cost' + (f.unknown === 1 ? '' : 's') + ', never guessed']].forEach(function (r) { dl.appendChild(el('dt', { text: r[0] })); dl.appendChild(el('dd', { text: r[1] })); });
    pbody.appendChild(dl);
    if (f.ai_covered_amount != null && (LANG !== 'fa' || UI.aicovered)) pbody.appendChild(el('p', { 'class': 'ainote aicover', text: UI.aicovered ? UI.aicovered.replace('{v}', f.ai_covered_amount.toFixed(2)).replace('{fee}', f.subscription_month || '') : 'AI: paid by one flat subscription' + (f.subscription_month ? ' (' + f.subscription_month + ' ' + f.currency + ' a month for the whole platform, counted once there)' : '') + '. The AI tokens of this project are worth ' + f.ai_covered_amount.toFixed(2) + ' ' + f.currency + ' at API prices. That is not extra money and is not in the number above.' }));
    pbody.appendChild(el('p', { 'class': 'ainote', text: (UI.estimate || f.estimate_note) + ' ' + T('dataof', 'Data of') + ' ' + '\u2066' + f.generated_at.slice(0, 10) + '\u2069.' }));
    pbody.appendChild(el('div', { 'class': 'btns' }, [el('a', { href: rel((door('costs') && door('costs').url) || f.ledger_url), text: T('costsof', 'Costs of this project') }), el('a', { href: rel(f.per_task_url), text: T('pertask', 'Cost per task') }), DP ? el('a', { href: rel(DP.home), text: T('projhome', 'Project home') }) : null]));
  }

  function loadKatex() {
    if (katex) return; katex = true;
    document.head.appendChild(el('link', { rel: 'stylesheet', href: APP + 'katex/katex.min.css' }));
  }
  function revealAnchor(root, id, flash) {
    var t = document.getElementById(id); if (!t || !root.contains(t)) return false;
    for (var p = t.parentElement; p && p !== root; p = p.parentElement) if (p.tagName === 'DETAILS') p.open = true;
    if (t.tagName === 'DETAILS') t.open = true;
    pbody.scrollTop = Math.max(0, t.getBoundingClientRect().top - pbody.getBoundingClientRect().top + pbody.scrollTop - 12);
    if (flash) { t.classList.add('hit'); }
    return true;
  }
  function chapterNav(box, id) {
    var ci = ['wlf-paper-1', 'wlf-paper-2', 'wlf-paper-3', 'wlf-paper-4', 'wlf-paper-5', 'wlf-paper-6', 'wlf-paper-7', 'wlf-paper-8'].indexOf(id);
    if (ci < 0) return;
    var all = ['wlf-paper-1', 'wlf-paper-2', 'wlf-paper-3', 'wlf-paper-4', 'wlf-paper-5', 'wlf-paper-6', 'wlf-paper-7', 'wlf-paper-8'];
    var nav = el('nav', { 'class': 'chapnav', 'aria-label': 'Chapters' });
    function btn(k, cls, lead) {
      var b = el('button', { type: 'button', 'class': cls }, [el('small', { text: lead }), el('strong', { text: items[all[k]].title.split(':')[0] })]);
      b.onclick = function () { nav_(all[k]); }; return b;
    }
    if (ci > 0) nav.appendChild(btn(ci - 1, 'prev', '‹ Previous chapter'));
    if (ci < all.length - 1) nav.appendChild(btn(ci + 1, 'next', 'Next chapter ›'));
    box.appendChild(nav);
  }
  function nav_(id, anchor) { nav('doc:' + id + (anchor ? ':' + anchor : '')); }

  function docHtml(it) {
    if (docCache[it.id]) return Promise.resolve(docCache[it.id]);
    return fetch(APP + 'doc/' + it.id + '.html').then(function (r) { if (!r.ok) throw 0; return r.text(); }).then(function (t) { return (docCache[it.id] = t); });
  }
  function showPaper(id, anchorId, title) {
    var it = items[id]; if (!it) return;
    var num = want; want = null;
    openUI(title || it.title.split(':')[0]);
    var box = el('div', { 'class': 'doc nums', 'data-id': id }, [el('p', { 'class': 'ainote', text: 'Loading the chapter…' })]);
    pbody.appendChild(box); loadKatex();
    docHtml(it).then(function (html) {
      if (!box.isConnected) return;
      box.innerHTML = html;
      Array.prototype.forEach.call(box.querySelectorAll('img'), function (m) { m.loading = 'lazy'; });
      chapterNav(box, id);
      box.appendChild(links(it));
      if (/^wlf-paper/.test(id) && doorOn('write')) box.lastChild.appendChild(el('span', { 'class': 'edwho' }, [editorLink(it, null)]));
      wireDoc(box, id);
      if (anchorId) setTimeout(function () { if (!paragraphIn(box, id, it, anchorId, num) && !revealAnchor(box, anchorId, true)) revealAnchor(box, 'd-' + id + '-' + anchorId); }, 30);
    }).catch(function () { box.textContent = 'The chapter could not be loaded. Open it on its own page: ' + it.site_url; });
  }
  /* a paper paragraph asked for by number: one plain line above it, and only the sentence with the number marked */
  function paragraphIn(box, id, it, anchorId, num) {
    var p = document.getElementById(anchorId);
    if (!p || !box.contains(p) || !p.hasAttribute('data-pn')) return false;
    var pn = p.getAttribute('data-pn'), ch = pn.split('.')[0];
    var marked = num && markSentence(p, num);
    revealAnchor(box, anchorId, false);
    if (!marked) p.classList.add('hit');
    var line = el('p', { 'class': 'pfrom' }, [el('span', { text: 'From the paper, ' + (ch === 'A' ? 'appendices' : 'chapter ' + ch) + ', paragraph ' + pn }), doorOn('write') ? ' · ' : null, doorOn('write') ? editorLink(it, blocks[pn], p.textContent) : null, doorOn('history') ? ' · ' : null, doorOn('history') ? historyLink(it) : null]);
    p.parentNode.insertBefore(line, p);
    pbody.scrollTop = Math.max(0, line.getBoundingClientRect().top - pbody.getBoundingClientRect().top + pbody.scrollTop - 12);
    return true;
  }
  function markSentence(p, num) {
    var text = p.textContent, at = text.indexOf(num); if (at < 0) return false;
    var start = 0, end = text.length, re = /[.!?]+["”’')\]]*\s+(?=[^a-z\s])/g, m;
    while ((m = re.exec(text))) {
      var cut = m.index + m[0].replace(/\s+$/, '').length;
      if (cut <= at) start = m.index + m[0].length; else { end = cut; break; }
    }
    var w = document.createTreeWalker(p, NodeFilter.SHOW_TEXT), nodes = [], pos = 0, n;
    while ((n = w.nextNode())) { var len = n.nodeValue.length; if (pos + len > start && pos < end) nodes.push([n, Math.max(0, start - pos), Math.min(len, end - pos)]); pos += len; }
    nodes.forEach(function (x) {
      var t = x[0], a = x[1], b = x[2];
      if (b <= a) return;
      var mid = a > 0 ? t.splitText(a) : t;
      if (b - a < mid.nodeValue.length) mid.splitText(b - a);
      var mk = el('mark', { 'class': 'sent' }); mid.parentNode.insertBefore(mk, mid); mk.appendChild(mid);
    });
    return true;
  }
  /* the editor opens a file by "#<file id>&p=<block>"; the block number of each paragraph is in paper-blocks.json (tools/paper_blocks.py) */
  var blocks = {};
  /* Git keeps the history of a file, not of one paragraph: the link opens the commits of this chapter's file */
  function historyLink(it) {
    return el('a', { href: FORGE + '/commits/branch/main/paper/' + (it.file ? it.file.split('/').pop() : ''), 'class': 'edlink', title: 'Git keeps the history of the chapter file; every change to this chapter, newest first', text: 'History of this chapter' });
  }
  function editorLink(it, idx, text) {
    var f = it.file ? it.file.split('/').pop() : '';
    /* q = the paragraph's opening words: the editor finds the paragraph by its text (block numbers can differ) */
    var q = text ? text.replace(/\s+/g, ' ').trim().split(' ').slice(0, 10).join(' ') : '';
    return el('a', { href: SITE + '/edit/#' + encodeURIComponent('WLF paper/' + f) + (idx != null ? '&p=' + idx : '') + (q ? '&q=' + encodeURIComponent(q) : ''), target: '_blank', rel: 'noopener', 'class': 'edlink', title: 'Only for invited reviewers: you need a personal invite link. Everyone else can use the Say something box.', text: 'Suggest a change (invited reviewers)' });
  }
  function wireDoc(box, id) {
    box.addEventListener('click', function (e) {
      var b = e.target.closest && e.target.closest('button[data-all]');
      if (b) { Array.prototype.forEach.call(box.querySelectorAll('details.sec'), function (d) { d.open = b.getAttribute('data-all') === 'open'; }); return; }
      var a = e.target.closest && e.target.closest('a');
      if (!a || e.defaultPrevented || e.ctrlKey || e.metaKey || e.shiftKey) return;
      if (a.hasAttribute('data-local')) { e.preventDefault(); revealAnchor(box, a.getAttribute('href').slice(1)); }
      else if (a.hasAttribute('data-col')) {
        e.preventDefault(); var to = a.getAttribute('data-col'), an = a.getAttribute('data-anchor');
        if (to === id) { if (an) revealAnchor(box, 'd-' + id + '-' + an); } else nav_(to, an);
      }
    });
  }

  /* idea pages written in Markdown (the plain explanation, the overview): read from the source file */
  function inline(s) {
    s = esc(s).replace(/`([^`]+)`/g, '<code>$1</code>').replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>').replace(/(^|[\s(])\*([^*]+)\*/g, '$1<em>$2</em>');
    return s.replace(/\[([^\]]+)\]\(([^)]+)\)/g, function (_, t, u) {
      var base = u.replace(/#.*$/, '').split('/').pop().replace(/\.md$/, ''), tgt = DOC[base];
      if (/^https?:/.test(u)) return '<a href="' + u + '" target="_blank" rel="noopener">' + t + '</a>';
      if (tgt && items[tgt] || tgt === 'chapters') return '<a href="#doc:' + tgt + '">' + t + '</a>';
      return '<a href="/en/' + base + '/">' + t + '</a>';
    });
  }
  function mdBox(src) {
    var box = el('div', { 'class': 'md' });
    src = src.replace(/^---[\s\S]*?\n---\n/, '').replace(/<!--[\s\S]*?-->/g, '').replace(/^:::[\s\S]*?^:::\s*$/gm, '').replace(/^\([\w:.-]+\)=\s*$/gm, '');
    var para = [], list = null;
    function flush() {
      if (para.length) { box.appendChild(el('p')).innerHTML = inline(para.join(' ')); para = []; }
      list = null;
    }
    src.split('\n').forEach(function (l) {
      var h = /^(#{1,6})\s+(.*)$/.exec(l), li = /^(\s*)(- |\d+\. )(.*)$/.exec(l);
      if (h) { flush(); if (h[1].length > 1) { var e = el('h3', { id: 'md-' + slug(h[2]), text: h[2] }); box.appendChild(e); } }
      else if (li) {
        if (para.length) flush();
        if (!list) { list = el(/^\d/.test(li[2]) ? 'ol' : 'ul'); box.appendChild(list); }
        list.appendChild(el('li')).innerHTML = inline(li[3]);
      } else if (!l.trim()) flush();
      else { if (list) flush(); para.push(l.trim()); }
    });
    flush();
    Array.prototype.forEach.call(box.querySelectorAll('p'), function (p) { if (/^<strong>Next:/.test(p.innerHTML)) p.remove(); });
    return box;
  }
  function showDoc(id, anchor) {
    if (id === 'chapters') {
      openUI('The full paper, eight chapters');
      var ul = el('ul', { 'class': 'doors' });
      for (var n = 1; n <= 8; n++) (function (k) {
        var it = items['wlf-paper-' + k];
        ul.appendChild(el('li', {}, [el('a', { href: '#doc:wlf-paper-' + k, 'class': 'doorb' }, [el('span', { text: it.title }), el('span', { 'class': 'chev', 'aria-hidden': 'true', text: '›' })])]));
      })(n);
      pbody.appendChild(ul);
      pbody.appendChild(el('p', { 'class': 'ainote', text: 'Tip: in every chapter, each paragraph has a number such as 5.86. The same numbers are in the printed paper.' }));
      pbody.appendChild(el('p', { 'class': 'ainote' }, [el('a', { href: '/en/print/', text: 'Print the paper' })]));
      return;
    }
    var it = items[id]; if (!it) { closePanel(true); return; }
    if (it.doc) { showPaper(id, anchor ? 'd-' + id + '-' + anchor : null, it.title.split(':')[0]); return; }
    var num = want; want = null;
    openUI(id === 'wlf-explainer' ? 'Plain explanation' : id === 'wlf-propaganda' ? 'Overview' : it.title);
    var box = el('div', { 'class': 'doc' }, [el('p', { 'class': 'ainote', text: 'Loading…' })]);
    pbody.appendChild(box);
    fetch(APP + 'src/' + id + '.txt').then(function (r) { if (!r.ok) throw 0; return r.text(); }).then(function (t) {
      if (!box.isConnected) return;
      box.textContent = ''; box.appendChild(mdBox(t)); box.appendChild(links(it));
      if (anchor) setTimeout(function () { revealAnchor(box, 'md-' + anchor, true); }, 30);
      else if (num) setTimeout(function () {   /* a number clicked in the case: mark the sentence that has it */
        var hit = Array.prototype.filter.call(box.querySelectorAll('p,li'), function (n) { return n.textContent.indexOf(num) >= 0; })[0];
        if (hit && markSentence(hit, num)) pbody.scrollTop = Math.max(0, hit.getBoundingClientRect().top - pbody.getBoundingClientRect().top + pbody.scrollTop - 12);
      }, 30);
    }).catch(function () { box.textContent = 'This page could not be loaded. Open it on its own page: ' + it.site_url; });
  }

  /* ---------- /en/case/: the list of cases ---------- */
  function listPage(d) {
    var story = $('story'); story.textContent = '';
    $('crail').hidden = true; document.body.classList.add('caselist');
    story.appendChild(el('p', { 'class': 'cmeta', text: 'AI drafts, not reviewed by a person' }));
    story.appendChild(el('h1', { text: 'Cases' }));
    story.appendChild(el('p', { 'class': 'ptext', text: 'Each case is one real study or question, told in short parts: the problem, what was found, how we know, what comes next, what it cost.' }));
    var ul = el('ul', { 'class': 'caselist-items' });
    d.cases.forEach(function (c, i) {
      var a = el('a', { href: '/en/case/' + c.project + '/', 'class': 'doorb' }, [el('span', {}, [el('small', { text: ORD[i] + ' case · ' + (c.n || c.parts.length) + ' parts' }), el('strong', { text: c.question })]), el('span', { 'class': 'chev', 'aria-hidden': 'true', text: '›' })]);
      ul.appendChild(el('li', {}, [a]));
    });
    story.appendChild(ul);
  }

  /* The project strip (assets/osos-doors.js) draws the project's title from /api/doors.json, which has only the English one.
     Until doors.json carries a Farsi title, the Farsi case swaps it for the case file's own "project_title" (AI draft). */
  function nameStrip(from, to) {
    function swap() {
      var any = false;
      Array.prototype.forEach.call(document.querySelectorAll('.os-name, .os-sheetbtn b, #os-sheet a'), function (n) {
        if (n.textContent.indexOf(from) >= 0) { n.textContent = n.textContent.split(from).join(to); any = true; }
      });
      return any;
    }
    swap();
    var mo = new MutationObserver(function () { swap(); });
    mo.observe(document.body, { childList: true, subtree: true, characterData: true });
    setTimeout(function () { mo.disconnect(); }, 8000);
  }

  /* ---------- start ---------- */
  /* 1. draw the case from its own data (inline in the page, or built from content.json when a page has none)
     2. after the first paint, fetch doors.json, case-panel.json, paper-blocks.json and the message box state
     3. settle(): the panel, the doors, History/Source links and the Farsi project name get what they need */
  function metaFrom(d) {
    if (!SLUG) return { list: d.cases.map(function (c) { return { project: c.project, question: c.question, n: c.parts.length }; }) };
    var ci = Math.max(0, d.cases.findIndex(function (c) { return c.project === SLUG; })), vid = null;
    (d.extras || []).concat(d.items || []).forEach(function (o) { if (o.id === 'wlf-explainer' && o.video) vid = o.video; });
    return { caseNo: ci, other: LANG === 'fa' ? d.cases.some(function (c) { return c.project === SLUG; }) : !!(d.cases_fa || {})[SLUG],
      video: vid, 'case': LANG === 'fa' ? (d.cases_fa || {})[SLUG] : d.cases[ci] };
  }
  function draw(m) {
    META = m;
    if (m.list) { listPage({ cases: m.list }); return true; }
    C = m['case']; VIDEO = m.video || null; caseNo = m.caseNo || 0;
    if (!C) { $('story').textContent = 'This case does not exist.'; return false; }
    UI = C.ui || {};
    parts = C.parts.filter(function (p) { return p.findings || !p.video || hasVideo(p); });   /* a part that only promises a video is left out where there is none; one with findings stays, without player */
    build(); buildPanel();
    var h = location.hash.slice(1);
    if (h && !isDepth(h)) setTimeout(function () { var t = document.getElementById(h); if (t) t.scrollIntoView({ block: 'start' }); spy(); }, 50);
    spy();
    return true;
  }
  function settle(d, dj, ok) {
    SETTLED = true;
    if (dj && SLUG && dj.projects[SLUG]) { DP = dj.projects[SLUG]; var c = door('code'); if (c && c.state === 'ok') FORGE = SITE + c.url; }
    if (ok) {
      data = d;
      (d.extras || []).concat(d.case_docs || []).forEach(function (o) { items[o.id] = o; });
      d.items.forEach(function (o) { items[o.id] = o; });
      READY = true;
    }
    if (C) {
      Array.prototype.forEach.call(document.querySelectorAll('#story .pfoot'), plinks);
      if (LANG === 'fa' && C.project_title && DP && DP.title) nameStrip(DP.title, C.project_title);
    }
    if (ok) {
      var q = later; later = []; q.forEach(function (f) { f(); });
      var h = pending || (isDepth(location.hash.slice(1)) ? location.hash.slice(1) : null); pending = null;
      if (h && C) show(h);
    } else if (pending && panel && !panel.hidden) { ptitle.textContent = ''; pbody.textContent = T('nopanel', 'This could not be loaded. Reload the page.'); }
  }
  function json(u) { return fetch(u).then(function (r) { if (!r.ok) throw 0; return r.json(); }); }
  function afterPaint(fn) { requestAnimationFrame(function () { setTimeout(fn, 0); }); }
  function fetchAll() {
    if (SLUG && window.OSOSsay) window.OSOSsay.probe(function (on) { if (!on) { CLOSED = true; parts.forEach(function (p, i) { quiet(document.getElementById(p.id), i); }); } });
    var doorsP = json('/api/doors.json').catch(function () { return null; });
    json(APP + 'paper-blocks.json').then(function (j) { blocks = j; }).catch(function () {});
    return json(APP + 'case-panel.json').catch(function () { return json(APP + 'content.json'); })
      .then(function (d) { return doorsP.then(function (dj) { settle(d, dj, true); }); })
      .catch(function () { return doorsP.then(function (dj) { settle(null, dj, false); }); });
  }
  var node = $('case-data'), inline = null;
  try { inline = node && JSON.parse(node.textContent); } catch (e) {}
  if (inline) { if (draw(inline) && SLUG) afterPaint(fetchAll); }
  else {   /* a page without its own data (an old build): wait for content.json as before */
    json(APP + 'content.json').then(function (d) { if (draw(metaFrom(d))) fetchAll(); })
      .catch(function () { $('story').textContent = 'The case could not be loaded. The same study is on the project page: /en/wlf-overview/.'; });
  }
})();
