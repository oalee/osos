#!/usr/bin/env python3
"""Audit the paper chapters in the site shell on a phone and a desktop viewport.
Usage: python3 tools/paper_audit.py [--base URL] [--out DIR] [--tag before|after]
Runs Playwright in docker (needs `sg docker`), writes DIR/audit.json (or audit-<tag>.json) and one shot per fault kind (DIR/fault-<kind>-<vp>.png).
Counts per chapter and viewport: sideways page scroll, tables / equations wider than their box and not scrollable inside it,
figures that fail to load or are shown too small to read and cannot be tapped open (paper.js), same-page section links and cross-chapter / citation links whose target is missing."""
import argparse, json, os, shutil, subprocess, sys, tempfile

JS = r"""
const { chromium } = require('playwright');
const fs = require('fs');
const BASE = process.env.BASE, OUT = '/out', TAG = process.env.TAG;
const VPS = { m: { width: 375, height: 667 }, d: { width: 1366, height: 768 } };
const CH = [1,2,3,4,5,6,7,8].map(n => 'wlf-paper-' + n);
(async () => {
  const b = await chromium.launch();
  const res = { base: BASE, tag: TAG, chapters: {}, totals: {} };
  const shotKinds = {};
  const html = {};
  for (const id of CH) { html[id] = await (await fetch(BASE + '/en/_app/doc/' + id + '.html')).text(); }
  for (const [vp, size] of Object.entries(VPS)) {
    const ctx = await b.newContext({ viewport: size, deviceScaleFactor: 1 });
    const page = await ctx.newPage();
    for (const id of CH) {
      await page.goto(BASE + '/en/#/osos/' + id, { waitUntil: 'networkidle' });
      await page.waitForSelector('.doc[data-id="' + id + '"]:not([aria-busy])', { timeout: 20000 }).catch(() => {});
      const wired = await page.evaluate(() => !!document.querySelector('script[src*="paper.js"]'));
      if (!wired) { await page.addStyleTag({ url: BASE + '/en/_app/paper.css' }); await page.addScriptTag({ url: BASE + '/en/_app/paper.js' }); res.wired = false; } else res.wired = true;   // not yet loaded by the shell page: the audit loads it itself and says so
      await page.evaluate((id) => { const d = document.querySelector('.doc[data-id="' + id + '"]'); if (d) d.querySelectorAll('details.sec').forEach(x => x.open = true); d && d.querySelectorAll('img').forEach(i => { i.loading = 'eager'; }); }, id);
      await page.waitForTimeout(600);
      await page.evaluate(async () => { for (let y = 0; y < document.body.scrollHeight; y += 600) { window.scrollTo(0, y); await new Promise(r => setTimeout(r, 40)); } window.scrollTo(0, 0); });
      await page.waitForTimeout(500);
      const r = await page.evaluate((id) => {
        const doc = document.querySelector('.doc[data-id="' + id + '"]');
        const out = { sideways: 0, tableWide: [], mathWide: [], figBroken: [], figSmall: [], figZoomable: 0, linkBadLocal: [], loaded: !!doc };
        if (!doc) return out;
        const vw = document.documentElement.clientWidth;
        out.pageScrollWidth = document.documentElement.scrollWidth; out.vw = vw;
        if (document.documentElement.scrollWidth > vw + 1 || document.body.scrollWidth > vw + 1) out.sideways = 1;
        const tag = (el, i) => { el.setAttribute('data-audit', i); return i; };
        // tables: wider than the doc column and not inside a scroll box
        doc.querySelectorAll('table').forEach((t, i) => {
          const box = t.closest('.tablewrap'); const dw = doc.clientWidth;
          const tw = t.getBoundingClientRect().width;
          const scrolls = box && getComputedStyle(box).overflowX !== 'visible' && box.scrollWidth > box.clientWidth + 1;
          if (tw > dw + 1 && !(box && getComputedStyle(box).overflowX !== 'visible')) out.tableWide.push({ i, w: Math.round(tw), box: dw, wrapped: !!box });
          if (scrolls) out.tablesScrollingInBox = (out.tablesScrollingInBox || 0) + 1;
          t.setAttribute('data-audit-t', i);
        });
        doc.querySelectorAll('.math, .katex-display, .katex').forEach((m, i) => {
          if (m.closest('.math') && m !== m.closest('.math')) return;
          const host = m.closest('.math') || m; const ov = getComputedStyle(host).overflowX;
          const w = m.scrollWidth; const dw = doc.clientWidth;
          if (w > dw + 1 && ov === 'visible') out.mathWide.push({ i, w, box: dw });
          else if (w > host.clientWidth + 1) out.mathScrollingInBox = (out.mathScrollingInBox || 0) + 1;
        });
        doc.querySelectorAll('img').forEach((im, i) => {
          const rect = im.getBoundingClientRect();
          if (im.complete && im.naturalWidth === 0) out.figBroken.push({ i, src: im.getAttribute('src') });
          else if (im.naturalWidth) { const ratio = rect.width / im.naturalWidth; if (rect.width > 0 && ratio < 0.45 && im.naturalWidth > 700 && !im.hasAttribute('data-zoom')) out.figSmall.push({ i, src: im.getAttribute('src'), shown: Math.round(rect.width), natural: im.naturalWidth, ratio: +ratio.toFixed(2) }); }
        });
        out.figZoomable = doc.querySelectorAll('img[data-zoom]').length; out.images = doc.querySelectorAll('img').length; out.tables = doc.querySelectorAll('table').length; out.maths = doc.querySelectorAll('.math').length;
        doc.querySelectorAll('a[data-local]').forEach(a => { const t = document.getElementById(a.getAttribute('href').slice(1)); if (!t) out.linkBadLocal.push(a.getAttribute('href')); });
        return out;
      }, id);
      // cross-chapter and citation links, checked against the chapter HTML
      const h = html[id]; const bad = [];
      const ids = (x) => new Set([...x.matchAll(/ id="([^"]+)"/g)].map(m => m[1]));
      const own = ids(h);
      for (const m of h.matchAll(/ href="#([^"]+)" data-local="1"/g)) if (!own.has(m[1])) bad.push('#' + m[1]);
      for (const m of h.matchAll(/ data-col="([^"]+)" data-anchor="([^"]*)"/g)) { if (m[2] && !(html[m[1]] && ids(html[m[1]]).has('d-' + m[1] + '-' + m[2]))) bad.push(m[1] + '#' + m[2]); if (!html[m[1]] && !/wlf-(method|data)/.test(m[1])) bad.push(m[1]); }
      r.linkBad = bad; r.linkBadLocalCount = r.linkBadLocal.length;
      r.citations = (h.match(/class="cite"/g) || []).length;
      res.chapters[id + ':' + vp] = r;
      // one shot per fault kind (first chapter showing it)
      const take = async (kind, sel) => {
        const key = kind + '-' + vp; if (shotKinds[key]) return; shotKinds[key] = 1;
        if (sel) { const el = await page.$(sel); if (el) await el.scrollIntoViewIfNeeded(); }
        await page.waitForTimeout(150);
        await page.screenshot({ path: OUT + '/fault-' + kind + '-' + vp + (TAG ? '-' + TAG : '') + '.png' });
      };
      if (r.sideways) await take('sideways', null);
      if (r.tableWide.length) await take('table', '[data-audit-t="' + r.tableWide[0].i + '"]');
      if (r.mathWide.length) await take('math', null);
      if (r.figBroken.length) await take('figure-broken', '.doc[data-id="' + id + '"] img');
      if (r.figSmall.length) await take('figure-small', '.doc[data-id="' + id + '"] img[src="' + r.figSmall[0].src + '"]');
      if (r.tablesScrollingInBox && !r.tableWide.length) await take('table-ok-scrolls', '.doc[data-id="' + id + '"] .tablewrap');
    }
    await ctx.close();
  }
  const tot = { sideways: 0, tableWide: 0, mathWide: 0, figBroken: 0, figSmall: 0, linkBad: 0, notLoaded: 0 };
  for (const [k, r] of Object.entries(res.chapters)) { tot.sideways += r.sideways; tot.tableWide += r.tableWide.length; tot.mathWide += r.mathWide.length; tot.figBroken += r.figBroken.length; tot.figSmall += r.figSmall.length; tot.linkBad += (k.endsWith(':m') ? r.linkBad.length + r.linkBadLocal.length : 0); tot.notLoaded += r.loaded ? 0 : 1; }
  res.totals = tot;
  fs.writeFileSync(OUT + '/audit' + (TAG ? '-' + TAG : '') + '.json', JSON.stringify(res, null, 1));
  console.log(JSON.stringify(tot));
  await b.close();
})();
"""
ap = argparse.ArgumentParser()
ap.add_argument('--base', default='https://ososcience.duckdns.org')
ap.add_argument('--out', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dev/shots/2026-12-11/paper'))
ap.add_argument('--tag', default='')
a = ap.parse_args()
out = os.path.abspath(a.out); os.makedirs(out, exist_ok=True)
js = os.path.join(out, 'x.js'); open(js, 'w').write(JS)
cmd = f"docker run --rm --network host -e BASE={a.base} -e TAG={a.tag} -v {out}:/out -w /tmp mcr.microsoft.com/playwright:v1.49.0-noble sh -c 'npm i -s playwright@1.49.0 >/dev/null 2>&1 && cp /out/x.js . && node x.js'"
r = subprocess.run(['sg', 'docker', '-c', cmd], capture_output=True, text=True)
os.remove(js)
print(r.stdout, r.stderr[-1500:])
sys.exit(r.returncode)
