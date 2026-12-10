/* OSOS version bar. Included in every page. When the cookie osos_version is set, the whole site is being served from
   a frozen build; this shows which one and a way back. Served from the current build at /osos-version-bar.js. */
(function () {
  var m = document.cookie.match(/(?:^|;\s*)osos_version=([^;]+)/);
  if (!m) return;
  var name = decodeURIComponent(m[1]);
  function back() {
    document.cookie = 'osos_version=; Max-Age=0; Path=/; SameSite=Lax';
    location.href = location.pathname.indexOf('/versions') === 0 ? '/versions/' : location.href;
  }
  function show(label) {
    if (document.getElementById('osos-vbar')) return;
    var b = document.createElement('div');
    b.id = 'osos-vbar'; b.setAttribute('role', 'status');
    b.style.cssText = 'background:#7a3e00;color:#fff;font:600 14px/1.35 system-ui,sans-serif;padding:8px 14px;display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center;justify-content:center;text-align:center;position:relative;z-index:99999';
    var t = document.createElement('span');
    t.textContent = 'You are viewing version ' + label + ' · ';
    var a = document.createElement('a');
    a.href = '/versions/'; a.textContent = 'back to today';
    a.style.cssText = 'color:#fff;text-decoration:underline;background:rgba(255,255,255,.18);padding:3px 10px;border-radius:999px';
    a.addEventListener('click', function (e) { e.preventDefault(); document.cookie = 'osos_version=; Max-Age=0; Path=/; SameSite=Lax'; location.reload(); });
    var l = document.createElement('a');
    l.href = '/versions/'; l.textContent = 'all versions';
    l.style.cssText = 'color:#fff;text-decoration:underline;font-weight:400';
    b.appendChild(t); b.appendChild(a); b.appendChild(l);
    document.body.insertBefore(b, document.body.firstChild);
    // single-page apps (the old MyST interface) may rebuild the body: put the bar back if it disappears
    new MutationObserver(function () { if (!document.getElementById('osos-vbar')) document.body.insertBefore(b, document.body.firstChild); })
      .observe(document.body, { childList: true });
  }
  function go() {
    fetch('/osos-versions.json', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (j) {
      var v = (j.versions || []).filter(function (x) { return x.name === name; })[0];
      show(v ? v.date + (v.commit ? ' (' + v.commit + ')' : '') : name);
    }, function () { show(name); });
  }
  if (document.body) go(); else document.addEventListener('DOMContentLoaded', go);
})();
