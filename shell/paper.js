/* The paper on a phone (stream F): tap a figure to see it full screen, citations open in place, the place in a chapter is remembered,
   sideways scrolling boxes say so. Works on any .doc chapter the shell has loaded; no wording is changed. */
(function () {
  'use strict';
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
      lb = el('div', { 'class': 'lb', role: 'dialog', 'aria-modal': 'true', 'aria-label': 'Figure, full screen', hidden: '' }, [
        el('div', { 'class': 'lb-bar' }, [el('span', { 'class': 'lb-t', text: 'Pinch or drag to look around' }), close]),
        el('div', { 'class': 'lb-scroll', tabindex: '0' }),
        el('div', { 'class': 'lb-cap' })]);
      close.onclick = closeFigure;
      lb.addEventListener('click', function (e) { if (e.target === lb.querySelector('.lb-scroll')) closeFigure(); });
      document.body.appendChild(lb);
    }
    lastFocus = document.activeElement;
    var sc = lb.querySelector('.lb-scroll'), cap = lb.querySelector('.lb-cap'), fig = img.closest('figure');
    var big = el('img', { src: img.currentSrc || img.src, alt: img.alt || '' });
    sc.textContent = ''; sc.appendChild(big);
    var nat = img.naturalWidth || 1000, vw = document.documentElement.clientWidth;
    var nh = img.naturalHeight || 700, vh = window.innerHeight;
    if (vw < 700) big.style.width = Math.max(vw, Math.min(nat, vw * 2)) + 'px';             // phone: twice the screen width, pan around
    else big.style.width = Math.round(nat * Math.min(1, vw * 0.96 / nat, (vh - 150) / nh)) + 'px';   // desktop: whole picture on screen
    var fc = fig && fig.querySelector('figcaption'); cap.textContent = fc ? fc.textContent.replace(/\s+/g, ' ').trim() : (img.alt || '');
    cap.hidden = !cap.textContent;
    lb.hidden = false; document.body.classList.add('lb-open');
    sc.scrollTop = 0; sc.scrollLeft = Math.max(0, (sc.scrollWidth - sc.clientWidth) / 2);
    lb.querySelector('.lb-close').focus();
  }
  function closeFigure() {
    if (!lb || lb.hidden) return;
    lb.hidden = true; document.body.classList.remove('lb-open');
    if (lastFocus && lastFocus.focus) lastFocus.focus();
  }

  /* ---------- a citation opens in place ---------- */
  var pop = null, popFor = null;
  function closePop() { if (pop) { pop.remove(); pop = null; } if (popFor) { popFor.setAttribute('aria-expanded', 'false'); popFor = null; } }
  function openCite(a) {
    var id = a.getAttribute('href').slice(1), li = document.getElementById(id);
    if (!li) return false;
    closePop();
    var p = el('p'); p.innerHTML = li.innerHTML;
    pop = el('div', { 'class': 'citepop', role: 'note' }, [p, el('div', { 'class': 'cp-act' }, [
      el('a', { 'class': 'cp-go', href: '#' + id, 'data-local': '1', text: 'Show in the list of references' }),
      (function () { var b = el('button', { type: 'button', text: 'Close' }); b.onclick = closePop; return b; })()])]);
    document.body.appendChild(pop);
    popFor = a; a.setAttribute('aria-expanded', 'true');
    var r = a.getBoundingClientRect(), vw = document.documentElement.clientWidth, w = pop.offsetWidth;
    var left = Math.min(Math.max(10, r.left), Math.max(10, vw - w - 10));
    pop.style.left = (left + window.scrollX) + 'px';
    var below = r.bottom + 6 + window.scrollY;
    pop.style.top = below + 'px';
    if (r.bottom + pop.offsetHeight + 16 > window.innerHeight && r.top > pop.offsetHeight + 16) pop.style.top = (r.top - pop.offsetHeight - 6 + window.scrollY) + 'px';
    return true;
  }

  document.addEventListener('click', function (e) {
    var t = e.target; if (!t || !t.closest) return;
    var cite = t.closest('.doc a.cite');
    if (cite && !e.ctrlKey && !e.metaKey && !e.shiftKey) {
      if (popFor === cite) { e.preventDefault(); e.stopPropagation(); closePop(); return; }
      if (openCite(cite)) { e.preventDefault(); e.stopPropagation(); }
      return;
    }
    if (pop && !t.closest('.citepop')) closePop();
    else if (t.closest('.citepop a.cp-go')) { setTimeout(closePop, 0); }
    var img = t.closest('.doc img[data-zoom]');
    if (img && !img.closest('a')) { e.preventDefault(); openFigure(img); }
  }, true);
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') { closeFigure(); closePop(); }
    else if ((e.key === 'Enter' || e.key === ' ') && e.target && e.target.matches && e.target.matches('.doc img[data-zoom]')) { e.preventDefault(); openFigure(e.target); }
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
  window.addEventListener('scroll', function () { clearTimeout(saveT); saveT = setTimeout(remember, 300); }, { passive: true });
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
    if (d.getAttribute('data-paper')) return; d.setAttribute('data-paper', '1');
    Array.prototype.forEach.call(d.querySelectorAll('img'), function (im) {
      if (im.closest('a')) return;
      im.setAttribute('data-zoom', '1'); im.setAttribute('tabindex', '0'); im.setAttribute('role', 'button');
      im.setAttribute('aria-label', 'Enlarge figure' + (im.alt ? ': ' + im.alt.slice(0, 80) : ''));
    });
    Array.prototype.forEach.call(d.querySelectorAll('figure'), function (f) {
      var im = f.querySelector('img[data-zoom]'); if (!im || f.querySelector('.zoomhint')) return;
      var cap = f.querySelector('figcaption'), h = el('p', { 'class': 'zoomhint', text: 'Tap the picture to see it larger' });
      f.insertBefore(h, cap && cap.parentNode === f ? cap : null);
    });
    wide(d);
    offerResume(d);
  }
  function scan() {
    Array.prototype.forEach.call(document.querySelectorAll('.doc[data-id]:not([aria-busy="true"])'), prepare);
  }
  var scanT = null;
  new MutationObserver(function () { clearTimeout(scanT); scanT = setTimeout(scan, 80); }).observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['aria-busy'] });
  var rT = null;
  window.addEventListener('resize', function () { clearTimeout(rT); rT = setTimeout(function () { Array.prototype.forEach.call(document.querySelectorAll('.doc[data-paper]'), wide); }, 200); });
  // sections opened later show tables that were hidden at set-up
  document.addEventListener('toggle', function (e) { var d = e.target && e.target.closest && e.target.closest('.doc[data-paper]'); if (d) wide(d); }, true);
  scan();
})();
