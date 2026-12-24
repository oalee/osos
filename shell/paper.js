/* The paper on a phone (stream F): tap a figure to see it full screen, citations open in place, the place in a chapter is remembered,
   sideways scrolling boxes say so. Works on any .doc chapter the shell has loaded; no wording is changed. */
(function () {
  'use strict';
  var words = document.currentScript ? document.currentScript.dataset : {};
  var KEY = 'osos.paper.pos', SKIP_TOP = 150;
  function el(tag, attrs, kids) {
    var e = document.createElement(tag);
    for (var k in (attrs || {})) { if (k === 'text') e.textContent = attrs[k]; else e.setAttribute(k, attrs[k]); }
    (kids || []).forEach(function (c) { e.appendChild(c); });
    return e;
  }

  /* ---------- figures full screen ---------- */
  var lb = null, lastFocus = null;
  function openFigure(img) {
    if (!lb) {
      var close = el('button', { type: 'button', 'class': 'lb-close', text: 'Close' });
      lb = el('dialog', { 'class': 'lb', role: 'dialog', 'aria-modal': 'true', 'aria-label': 'Figure, full screen', hidden: '' }, [
        el('div', { 'class': 'lb-bar' }, [el('span', { 'class': 'lb-t', text: 'Pinch or drag to look around' }), close]),
        el('div', { 'class': 'lb-scroll', tabindex: '0' }),
        el('div', { 'class': 'lb-cap', tabindex: '0' })]);
      close.onclick = closeFigure;
      lb.addEventListener('cancel', closeFigure);
      lb.addEventListener('click', function (e) { if (e.target === lb.querySelector('.lb-scroll')) closeFigure(); });
      document.body.appendChild(lb);
    }
    lastFocus = img;
    var sc = lb.querySelector('.lb-scroll'), cap = lb.querySelector('.lb-cap'), fig = img.closest('figure');
    var big = el('img', { src: img.currentSrc || img.src, alt: img.alt || '' });
    sc.textContent = ''; sc.appendChild(big);
    var nat = img.naturalWidth || 1000, vw = document.documentElement.clientWidth;
    var nh = img.naturalHeight || 700, vh = window.innerHeight;
    if (vw < 700) big.style.width = Math.max(vw, Math.max(img.clientWidth * 1.5, Math.min(nat, vw * 2))) + 'px';             // phone: twice the screen width, pan around
    else big.style.width = Math.round(Math.max(img.clientWidth * 1.5, nat * Math.min(vw * 0.96 / nat, (vh - 150) / nh))) + 'px';   // desktop: whole picture on screen
    var fc = fig && fig.querySelector('figcaption'); cap.textContent = fc ? fc.textContent.replace(/\s+/g, ' ').trim() : (img.alt || '');
    if (img.alt && cap.textContent !== img.alt) cap.textContent += ' — ' + img.alt;
    cap.hidden = !cap.textContent;
    lb.hidden = false;
    if (lb.showModal) lb.showModal();
    document.body.classList.add('lb-open');
    sc.scrollTop = 0; sc.scrollLeft = Math.max(0, (sc.scrollWidth - sc.clientWidth) / 2);
    lb.querySelector('.lb-close').focus();
  }
  function closeFigure() {
    if (!lb || lb.hidden) return;
    if (lb.close) lb.close();
    lb.hidden = true; document.body.classList.remove('lb-open');
    if (lastFocus && lastFocus.focus) lastFocus.focus();
  }

  /* ---------- a citation opens in place ---------- */
  var pop = null, popFor = null;
  function closePop() { if (pop) { pop.remove(); pop = null; } if (popFor) { popFor.setAttribute('aria-expanded', 'false'); popFor = null; } }
  var pinned = false, dismiss;
  function citation(t) {
    var a = t.closest('.doc a[href^="#"], #reading a[href^="#"], main a[role="doc-noteref"], main a[role="doc-biblioref"], main a.cite, main .fnref a');
    if (!a || !/^#./.test(a.getAttribute('href'))) return;
    var target = document.getElementById(a.getAttribute('href').slice(1));
    if (target && (a.matches('.cite,[role="doc-noteref"],[role="doc-biblioref"]') ||
        target.closest('.rp-ref,.footnotes,.refs,[role="doc-footnote"],[role="doc-endnote"]'))) return a;
  }
  function returnToText() {
    var a = popFor;
    closePop();
    if (a) a.focus();
  }
  function openCite(a, pin) {
    clearTimeout(dismiss);
    pinned = pin;
    var id = a.getAttribute('href').slice(1), li = document.getElementById(id);
    if (!li) return false;
    closePop();
    var p = el('p', {text: li.textContent.trim().replace(/↩$/, '')});
    pop = el('div', { 'class': 'citepop', role: 'note', tabindex: '-1' }, [p, el('div', { 'class': 'cp-act' }, [
      el('a', { 'class': 'cp-go', href: '#' + id, 'data-local': '1', text: words.jump || 'Show in context' }),
      (function () { var b = el('button', { type: 'button', text: 'Close' }); b.onclick = returnToText; return b; })()])]);
    if (a.closest('.rp-evidence')) {
      var source = li.querySelector('a[href^="https://"]');
      if (source) pop.lastChild.prepend(el('a', { 'class': 'cp-go', href: source.href, text: 'Open source' }));
    }
    document.body.appendChild(pop);
    popFor = a; a.setAttribute('aria-expanded', 'true');
    var r = a.getBoundingClientRect(), vw = document.documentElement.clientWidth, w = pop.offsetWidth;
    var left = Math.min(Math.max(10, r.left), Math.max(10, vw - w - 10));
    pop.style.left = (left + window.scrollX) + 'px';
    var offset = r.bottom + 6;
    if (offset + pop.offsetHeight + 8 > innerHeight) offset = r.top - pop.offsetHeight - 6;
    offset = Math.max(8, Math.min(offset, innerHeight - pop.offsetHeight - 8));
    pop.style.top = (window.scrollY + offset) + 'px';
    if (pin) pop.focus({preventScroll:true});
    return true;
  }
  document.addEventListener('mouseover', function (e) {
    if (!window.matchMedia('(hover:hover)').matches || (pop && pinned)) return;
    var a = citation(e.target);
    if (a || (pop && pop.contains(e.target))) clearTimeout(dismiss);
    if (a && a !== popFor) openCite(a, false);
  });
  document.addEventListener('mouseout', function () {
    if (pop && !pinned) {
      clearTimeout(dismiss);
      dismiss = setTimeout(closePop, 250);
    }
  });
  document.addEventListener('focusin', function (e) {
    if (pop && pop.contains(e.target)) { clearTimeout(dismiss); pinned = true; }
    if (pop && pinned && !pop.contains(e.target) && e.target !== popFor) closePop();
  });

  document.addEventListener('click', function (e) {
    var t = e.target; if (!t || !t.closest) return;
    Array.prototype.forEach.call(document.querySelectorAll('.read-strip details[open]'), function (menu) {
      if (!menu.contains(t)) menu.open = false;
    });
    var cite = citation(t);
    if (cite && !e.ctrlKey && !e.metaKey && !e.shiftKey) {
      if (pinned && popFor === cite) { e.preventDefault(); e.stopPropagation(); closePop(); return; }
      if (openCite(cite, true)) { e.preventDefault(); e.stopPropagation(); }
      return;
    }
    if (pop && t.closest('.cp-go')) {
      var target = document.getElementById(popFor.getAttribute('href').slice(1));
      var section = target && target.closest('details');
      if (section) section.open = true;
    }
    if (pop && !t.closest('.citepop')) closePop();
    else if (t.closest('.citepop a.cp-go')) { setTimeout(closePop, 0); }
    var img = t.closest('img[data-zoom]');
    if (img && !img.closest('a')) { e.preventDefault(); openFigure(img); }
  }, true);
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') { closeFigure(); if (pop && pinned) returnToText(); else closePop(); }
    else if ((e.key === 'Enter' || e.key === ' ') && e.target && e.target.matches && e.target.matches('img[data-zoom]')) { e.preventDefault(); openFigure(e.target); }
  });

  /* ---------- the place is remembered ---------- */
  function load() { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { return {}; } }
  function save(o) { try { localStorage.setItem(KEY, JSON.stringify(o)); } catch (e) { /* private mode */ } }
  function visibleDoc() {
    var docs = document.querySelectorAll('.doc[data-id]'), best = null;
    Array.prototype.forEach.call(docs, function (d) {
      if (d.getAttribute('aria-busy') === 'true' || !d.offsetParent) return;
      var r = d.getBoundingClientRect(), vw = document.documentElement.clientWidth;
      if (r.bottom > SKIP_TOP && r.top < window.innerHeight && r.right > 0 && r.left < vw) best = d;   // the last one on screen is the one being read
    });
    return best;
  }
  var saveT = null;
  function remember() {
    var d = visibleDoc(); if (!d) return;
    var id = d.getAttribute('data-id'), all = load();
    if (window.scrollY < 400) { if (all[id]) { delete all[id]; save(all); } return; }
    var ps = d.querySelectorAll('p[id]'), hit = null;
    for (var i = 0; i < ps.length; i++) { var r = ps[i].getBoundingClientRect(); if (r.height && r.bottom > SKIP_TOP) { hit = ps[i]; break; } }
    if (!hit) return;
    var open = Array.prototype.map.call(d.querySelectorAll('details.sec[open]'), function (x) { return x.id; });
    all[id] = { p: hit.id, off: Math.round(SKIP_TOP - hit.getBoundingClientRect().top), open: open, t: Date.now() };
    save(all);
  }
  if (!words.sections) window.addEventListener('scroll', function () { clearTimeout(saveT); saveT = setTimeout(remember, 300); }, { passive: true });
  var offered = {};
  function offerResume(d) {
    var id = d.getAttribute('data-id'), pos = load()[id];
    if (!pos || offered[id]) return; offered[id] = 1;
    setTimeout(function () {
      if (window.scrollY > 5 || !d.offsetParent) return;           // the reader (or a link) already moved us
      var target = document.getElementById(pos.p); if (!target) return;
      var title = (d.querySelector('h2') || {}).textContent || 'this chapter';
      var bar = el('div', { 'class': 'resume', role: 'status' }, [el('span', { text: 'Back to where you stopped?' }),
        (function () { var b = el('button', { type: 'button', text: 'Go there' }); b.onclick = function () {
          (pos.open || []).forEach(function (sid) { var s = document.getElementById(sid); if (s) s.open = true; });
          target = document.getElementById(pos.p);
          window.scrollTo(0, target.getBoundingClientRect().top + window.scrollY - SKIP_TOP + (pos.off || 0)); bar.remove(); }; return b; })(),
        (function () { var b = el('button', { type: 'button', text: 'Stay here' }); b.onclick = function () { var a = load(); delete a[id]; save(a); bar.remove(); }; return b; })()]);
      document.body.appendChild(bar); setTimeout(function () { bar.remove(); }, 12000);
    }, 600);
  }

  /* ---------- the paragraph number is a menu: Copy link · Comment · History (docs/CONNECTIONS.md H4) ---------- */
  var SITE = location.origin, doorsP = null, itemsP = null, menu = null, menuBtn = null;
  var CASE = (/^\/en\/case\/([\w-]+)\//.exec(location.pathname) || [])[1] || 'wlf-propaganda';
  function getJSON(u) { return fetch(u).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; }); }
  function doorsOf() { return doorsP || (doorsP = getJSON('/api/doors.json').then(function (d) { return d && d.projects[CASE] ? d.projects[CASE] : null; })); }
  function itemsOf() { return itemsP || (itemsP = getJSON('/en/_app/content.json').then(function (d) { var m = {}; if (d) (d.extras || []).concat(d.case_docs || [], d.items || []).forEach(function (o) { m[o.id] = o; }); return m; })); }
  function doorOk(P, id) { if (!P) return true; var r = false; P.doors.forEach(function (d) { if (d.id === id) r = d.state === 'ok'; }); return r; }
  function closeMenu() { if (menu) { menu.remove(); menu = null; } if (menuBtn) { menuBtn.setAttribute('aria-expanded', 'false'); menuBtn = null; } }
  function copyText(t) {
    if (navigator.clipboard && navigator.clipboard.writeText) return navigator.clipboard.writeText(t);
    return new Promise(function (ok, no) {
      var ta = el('textarea', { 'aria-hidden': 'true' }); ta.value = t; ta.style.cssText = 'position:fixed;left:-999px;top:0'; document.body.appendChild(ta); ta.select();
      try { document.execCommand('copy') ? ok() : no(); } catch (e) { no(e); } ta.remove();
    });
  }
  function openMenu(btn) {
    var p = btn.parentNode, pn = p.getAttribute('data-pn'), d = p.closest('.doc[data-id]'), id = d ? d.getAttribute('data-id') : '';
    if (menuBtn === btn) { closeMenu(); return; }
    closeMenu();
    var url = SITE + '/en/case/' + CASE + '/#' + pn;
    var status = el('p', { 'class': 'pn-status', role: 'status' });
    var copy = el('button', { type: 'button', role: 'menuitem', text: 'Copy link' });
    var say = el('button', { type: 'button', role: 'menuitem', 'aria-expanded': 'false', text: 'Comment' });
    var hist = el('span', { 'class': 'pn-hist' });
    var box = el('div', { 'class': 'pn-say', hidden: '' });
    menu = el('div', { 'class': 'pnmenu', role: 'menu', 'aria-label': 'Paragraph ' + pn }, [el('div', { 'class': 'pn-row' }, [el('b', { text: 'Paragraph ' + pn }), copy, say, hist]), status, box]);
    p.parentNode.insertBefore(menu, p.nextSibling);
    menuBtn = btn; btn.setAttribute('aria-expanded', 'true');
    copy.onclick = function () { copyText(url).then(function () { status.textContent = 'Link copied: ' + url; }, function () { status.textContent = 'Copy this link: ' + url; }); };
    say.onclick = function () {
      var open = box.hidden; box.hidden = !open; say.setAttribute('aria-expanded', open ? 'true' : 'false');
      if (open && !box.firstChild && window.OSOSsay) {
        box.appendChild(el('p', { 'class': 'pn-note', text: 'Comments open soon; for now the author reads every message by hand.' }));
        box.appendChild(window.OSOSsay.form({ project: CASE, part: 'paper', para: true, paraValue: pn }));
      }
    };
    Promise.all([doorsOf(), itemsOf()]).then(function (a) {
      if (!menu || !doorOk(a[0], 'history')) return;   /* a project under blind review shows no Git page: it shows authors */
      var f = a[1][id] && a[1][id].file ? a[1][id].file.split('/').pop() : '';
      var repo = a[0] && a[0].doors.filter(function (x) { return x.id === 'code'; })[0];
      if (!f) return;
      hist.appendChild(el('a', { href: (repo && repo.url ? repo.url : '/git/osos/wlf-propaganda') + '/commits/branch/main/paper/' + f, role: 'menuitem', title: 'Git keeps the history of the chapter file: every change to this chapter, newest first', text: 'History' }));
    });
    copy.focus();
  }
  document.addEventListener('click', function (e) {
    var t = e.target; if (!t || !t.closest) return;
    var b = t.closest('.doc .pnbtn');
    if (b) { e.preventDefault(); e.stopPropagation(); openMenu(b); return; }
    if (menu && !t.closest('.pnmenu')) closeMenu();
  }, true);
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && menu) { var b = menuBtn; closeMenu(); if (b) b.focus(); } });

  /* ---------- per chapter set-up, once its text is in ---------- */
  function hint(box, text) {
    if (box.previousElementSibling && box.previousElementSibling.classList.contains('scrollhint')) return;
    box.parentNode.insertBefore(el('p', { 'class': 'scrollhint', text: text }), box);
  }
  function wide(d) {
    Array.prototype.forEach.call(d.querySelectorAll('.tablewrap, .math'), function (b) {
      var over = b.scrollWidth > b.clientWidth + 1, hp = b.previousElementSibling;
      if (over) {
        b.setAttribute('tabindex', '0'); b.setAttribute('role', 'region');
        b.setAttribute('aria-label', b.classList.contains('math') ? 'Equation, scrolls sideways' : 'Table, scrolls sideways');
        hint(b, b.classList.contains('math') ? 'Equation: swipe sideways' : 'Table: swipe sideways for more columns');
      } else if (hp && hp.classList.contains('scrollhint')) hp.remove();
    });
  }
  function prepare(d) {
    // The case panel inserts its loading placeholder before the chapter arrives.
    if (d.getAttribute('data-paper') || d.querySelector('.ainote:only-child')) return;
    d.setAttribute('data-paper', '1');
    illustrations(d);
    var toc = d.querySelector('.toc');
    if (toc) strip(toc, d);
    paragraphs(d);
    wide(d);
    offerResume(d);
  }
  function illustrations(d) {
    Array.prototype.forEach.call(d.querySelectorAll('figure img, .doc img'), function (im) {
      if (im.closest('a')) return;
      im.setAttribute('data-zoom', '1'); im.setAttribute('tabindex', '0'); im.setAttribute('role', 'button');
      im.setAttribute('aria-label', 'Enlarge figure' + (im.alt ? ': ' + im.alt.slice(0, 80) : ''));
    });
    Array.prototype.forEach.call(d.querySelectorAll('figure'), function (f) {
      var im = f.querySelector('img[data-zoom]'); if (!im || f.querySelector('.zoomhint')) return;
      var cap = f.querySelector('figcaption'), h = el('p', { 'class': 'zoomhint', text: 'Tap the picture to see it larger' });
      f.insertBefore(h, cap && cap.parentNode === f ? cap : null);
    });
  }
  function paragraphs(d) {
    Array.prototype.forEach.call(d.querySelectorAll('p[data-pn]'), function (p) {
      if (p.firstChild && p.firstChild.nodeType === 1 && p.firstChild.classList.contains('pnbtn')) return;
      var pn = p.getAttribute('data-pn');
      p.insertBefore(el('button', { type: 'button', 'class': 'pnbtn', 'data-pn': pn, 'aria-haspopup': 'menu', 'aria-expanded': 'false', 'aria-label': 'Paragraph ' + pn + ': copy link, comment, history' }), p.firstChild);
      p.classList.add('pm');
    });
  }
  function strip(toc, body) {
    var bar = el('nav', {'class':'read-strip', 'aria-label':words.sections || 'Sections'});
    var menu = el('details', {}, [el('summary', {text:words.sections || 'Sections'})]);
    toc.parentNode.insertBefore(bar, toc);
    menu.appendChild(toc);
    bar.appendChild(menu);
    bar.appendChild(el('progress', {max:100, 'aria-label':words.progress || 'Reading progress'}));
    track(bar, body);
  }
  function track(bar, body) {
    var menu = bar.querySelector('details'), meter = bar.querySelector('progress');
    meter.hidden = false;
    menu.addEventListener('click', function (e) {
      if (e.target.closest('a')) menu.open = false;
    });
    menu.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') { menu.open = false; menu.querySelector('summary').focus(); }
    });
    menu.addEventListener('focusout', function (e) {
      if (e.relatedTarget && !menu.contains(e.relatedTarget)) menu.open = false;
    });
    var panel = body.closest('.cpbody');
    bar.updateProgress = function () {
      var rect = body.getBoundingClientRect();
      var top = panel ? panel.getBoundingClientRect().top : 0;
      var height = panel ? panel.clientHeight : innerHeight;
      meter.value = Math.max(0, Math.min(100, 100 * (top - rect.top) / Math.max(1, rect.height - height)));
    };
    if (panel) panel.addEventListener('scroll', progress, {passive:true});
    bar.updateProgress();
  }
  function progress() {
    Array.prototype.forEach.call(document.querySelectorAll('.read-strip'), function (bar) {
      if (bar.updateProgress) bar.updateProgress();
    });
  }
  window.addEventListener('scroll', progress, {passive:true});
  window.addEventListener('resize', progress);
  var reading = document.querySelector('.rp-paper #reading');
  if (reading) {
    var navigation = document.querySelector('.read-strip');
    if (navigation) {
      track(navigation, reading);
      // Keep shortcuts beside the claim, outside the quoted text and sticky controls.
      // Section numbers change between editions. Use the actual linked headings.
      var summary = document.getElementById('paper-summary');
      if (summary && document.documentElement.lang === 'en') {
        Array.prototype.forEach.call(navigation.querySelectorAll('details a[href^="#"]'), function (link) {
          var title = link.textContent.trim(), href = link.getAttribute('href');
          var label = /^Lay summary$/i.test(title) ? 'In short' : /^(?:\d+\.\s*)?Limits\b/i.test(title) ? 'Limits' : '';
          if (label && !summary.querySelector('a[href="' + href + '"]') && reading.contains(document.getElementById(href.slice(1)))) {
            summary.appendChild(el('a', {href:href, text:label, 'class':'rp-shortcut'}));
          }
        });
      }
    }
    illustrations(reading);
  } else if (words.sections) {
    var main = document.querySelector('main');
    var list = el('ol');
    Array.prototype.forEach.call(main.querySelectorAll('h2[id], section[id] > h2'), function (h) {
      if (!h.closest('.rp-hub,#logic-map')) list.appendChild(el('li', {}, [
        el('a', {href:'#' + (h.id || h.parentNode.id), text:h.textContent})]));
    });
    var hub = main.querySelector('.rp-hub');
    if (list.children.length && hub) {
      hub.parentNode.insertBefore(list, hub.nextSibling);
      strip(list, main);
    }
    illustrations(main);
  }
  if (words.sections) {
    Array.prototype.forEach.call(document.querySelectorAll('main .math, main .rp-table, main .katex-display, main math[display="block"]'), function (box) {
      if (!box.parentElement.closest('.math,.katex-display')) box.tabIndex = 0;
    });
  }
  var collapsed = [];
  window.addEventListener('beforeprint', function () {
    collapsed = Array.prototype.slice.call(document.querySelectorAll('.doc details.sec:not([open]),.rp-preface:not([open])'));
    collapsed.forEach(function (section) { section.open = true; });
  });
  window.addEventListener('afterprint', function () {
    collapsed.forEach(function (section) { section.open = false; });
  });
  function scan() {
    Array.prototype.forEach.call(document.querySelectorAll('.doc[data-id]:not([aria-busy="true"])'), prepare);
  }
  // Only the chapter shell loads additional documents after initial render.
  if (words.sections) return;
  var scanT = null;
  new MutationObserver(function () { clearTimeout(scanT); scanT = setTimeout(scan, 80); }).observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['aria-busy'] });
  var rT = null;
  window.addEventListener('resize', function () { clearTimeout(rT); rT = setTimeout(function () { Array.prototype.forEach.call(document.querySelectorAll('.doc[data-paper]'), wide); }, 200); });
  // sections opened later show tables that were hidden at set-up
  document.addEventListener('toggle', function (e) { var d = e.target && e.target.closest && e.target.closest('.doc[data-paper]'); if (d) wide(d); }, true);
  scan();
})();
