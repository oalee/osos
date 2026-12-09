/* Language switcher: makes the "other language" link in the top navigation point at the SAME page
   in the other language (same tab) and remembers the choice. Pages live at /en/<path>/ and /fa/<path>/. */
(function () {
  var re = /^\/(en|fa)(\/.*)?$/;
  var m = re.exec(location.pathname);
  if (!m) return;
  var other = m[1] === "en" ? "fa" : "en";
  function target() {
    var mm = re.exec(location.pathname);
    return "/" + other + ((mm && mm[2]) || "/") + location.search + location.hash;
  }
  function fix() {
    var links = document.querySelectorAll('a[href$="/' + other + '/"], a[data-lang-switch]');
    for (var i = 0; i < links.length; i++) {
      links[i].setAttribute("href", target());
      links[i].setAttribute("hreflang", other);
      links[i].setAttribute("lang", other);
      links[i].removeAttribute("target");
      links[i].setAttribute("data-lang-switch", "1");
    }
    // header links to our own pages (/en/, /fa/, /explore/) are absolute URLs: open them in the same tab, full page load
    var own = document.querySelectorAll('a[target="_blank"][href*="/en/"], a[target="_blank"][href*="/fa/"], a[target="_blank"][href*="/explore/"]');
    for (var j = 0; j < own.length; j++) {
      var h = own[j].getAttribute("href") || "";
      if (h.indexOf(location.origin + "/") === 0 && /^\/(en|fa|explore)\//.test(h.slice(location.origin.length))) {
        own[j].removeAttribute("target");
        own[j].removeAttribute("rel");
      }
    }
  }
  document.addEventListener("click", function (e) {
    var a = e.target && e.target.closest && e.target.closest("a[data-lang-switch]");
    if (!a || e.button || e.metaKey || e.ctrlKey || e.shiftKey) return;
    e.preventDefault();
    e.stopPropagation();
    try { localStorage.setItem("osos-lang", other); } catch (x) {}
    location.assign(target());
  }, true);
  // the theme re-renders <html> (dark mode, navigation): keep lang and dir right for this page's language
  var dir = m[1] === "fa" ? "rtl" : "ltr";
  function enforce() {
    var h = document.documentElement;
    if (h.getAttribute("lang") !== m[1]) h.setAttribute("lang", m[1]);
    if (h.getAttribute("dir") !== dir) h.setAttribute("dir", dir);
  }
  enforce();
  new MutationObserver(enforce).observe(document.documentElement, { attributes: true, attributeFilter: ["lang", "dir"] });
  function start() {
    fix();
    new MutationObserver(fix).observe(document.body, { childList: true, subtree: true });
  }
  if (document.body) start(); else document.addEventListener("DOMContentLoaded", start);
})();

/* PAGE BAR under the H1 of every page: breadcrumb, project tabs, "Versions" dropdown (Git history of this page's
   source, opening the read-only Forgejo view at that commit), and the Q/P/I/D records about this page.
   Data: /nav.json and /versions.json (written at build time by tools/nav_json.py and tools/versions.py).
   mystmd navigates client-side, so the bar is re-rendered whenever the URL changes or the theme removes it.
   Without JavaScript nothing is added and nothing breaks. */
(function () {
  var m0 = /^\/(en|fa)(\/.*)?$/.exec(location.pathname);
  if (!m0) return;
  // Farsi UI strings of the bar. AI draft, not yet reviewed by a person (see docs/TRANSLATING.md).
  var UI = {
    en: { home: "Home", versions: "Versions", compare: "Compare with current", none: "No earlier versions recorded yet",
          qd: "Questions & decisions about this page", qdTab: "Questions & decisions", nav: "Page navigation",
          project: "Project pages", current: "current" },
    fa: { home: "خانه", versions: "نسخه‌ها", compare: "مقایسه با نسخه فعلی", none: "هنوز نسخه قدیمی‌تری ثبت نشده است",
          qd: "پرسش‌ها و تصمیم‌ها درباره این صفحه", qdTab: "پرسش‌ها و تصمیم‌ها", nav: "ناوبری صفحه",
          project: "صفحه‌های پروژه", current: "فعلی" }
  };
  var data = null, loading = false, scheduled = false, ready = false;

  function ctx() {
    var m = /^\/(en|fa)(\/.*)?$/.exec(location.pathname);
    if (!m) return null;
    var seg = (m[2] || "/").split("/").filter(Boolean);
    return { lang: m[1], slug: seg.length ? seg[seg.length - 1] : "index" };
  }
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }
  function link(href, text, cls) {
    var a = el("a", cls, text);
    a.setAttribute("href", href);
    return a;
  }
  function load(cb) {
    if (data) return cb();
    if (loading) return;
    loading = true;
    var done = 0, out = {};
    function fin(k, v) {
      out[k] = v || {};
      if (++done === 2) { data = out; loading = false; cb(); }
    }
    function get(k, url) {
      fetch(url).then(function (r) { return r.ok ? r.json() : {}; }).then(function (j) { fin(k, j); }, function () { fin(k, {}); });
    }
    get("nav", "/nav.json");
    get("versions", "/versions.json");
  }

  function build(c) {
    var nav = data.nav[c.slug];
    if (!nav) return null;
    var t = UI[c.lang], base = "/" + c.lang + "/";
    var bar = el("nav", "osos-pagebar");
    bar.setAttribute("aria-label", t.nav);
    bar.setAttribute("data-key", location.pathname);
    // breadcrumb
    var crumbs = (nav.crumbs && nav.crumbs[c.lang]) || [];
    var ol = el("ol", "osos-crumbs");
    var home = el("li"); home.appendChild(link(base, t.home)); ol.appendChild(home);
    crumbs.forEach(function (cr, i) {
      var li = el("li");
      if (cr.slug && i < crumbs.length - 1) li.appendChild(link(base + cr.slug + "/", cr.title));
      else { li.textContent = cr.title; if (i === crumbs.length - 1) li.setAttribute("aria-current", "page"); }
      ol.appendChild(li);
    });
    bar.appendChild(ol);
    // project tabs
    var tabs = (nav.tabs && nav.tabs[c.lang]) || [];
    if (nav.project && tabs.length) {
      var ul = el("ul", "osos-tabs");
      ul.setAttribute("aria-label", t.project);
      var inTrail = {};
      crumbs.forEach(function (cr) { if (cr.slug) inTrail[cr.slug] = 1; });
      tabs.forEach(function (tab) {
        var li = el("li"), a = link(base + tab.slug + "/", tab.title);
        if (inTrail[tab.slug]) { a.className = "osos-tab-current"; a.setAttribute("aria-current", "page"); }
        li.appendChild(a); ul.appendChild(li);
      });
      var q = el("li"); q.appendChild(link(base + "decisions/" + (nav.decisions || ""), t.qdTab));
      ul.appendChild(q);
      bar.appendChild(ul);
    }
    // versions
    var info = data.versions[nav.path];
    var vs = (info && info.versions) || [];
    var det = el("details", "osos-menu osos-versions");
    det.appendChild(el("summary", null, t.versions + " (" + vs.length + ") ▾"));
    var list = el("ul");
    if (!vs.length) list.appendChild(el("li", "osos-empty", t.none));
    vs.forEach(function (v, i) {
      var li = el("li"), a = link(v.view, "", "osos-version");
      a.appendChild(el("time", null, (v.date || "").slice(0, 10)));
      a.appendChild(el("span", null, " " + v.subject));
      a.lastChild.setAttribute("dir", "auto");
      if (i === 0) a.appendChild(el("em", null, " (" + t.current + ")"));
      li.appendChild(a); list.appendChild(li);
    });
    if (vs.length) {
      var cl = el("li", "osos-compare"); cl.appendChild(link(vs[0].compare, t.compare));   // newest recorded version against main
      list.appendChild(cl);
    }
    det.appendChild(list);
    bar.appendChild(det);
    // records
    var recs = nav.records || [];
    var qd = el("details", "osos-menu osos-records");
    qd.appendChild(el("summary", null, t.qd + " (" + recs.length + ") ▾"));
    var rl = el("ul");
    recs.forEach(function (r) {
      var li = el("li"), a = link(base + "decisions/#" + r.anchor, "");
      a.appendChild(el("strong", null, r.id));
      a.appendChild(el("span", null, " " + ((r.title && (r.title[c.lang] || r.title.en)) || "")));
      a.lastChild.setAttribute("dir", "auto");
      li.appendChild(a); rl.appendChild(li);
    });
    var all = el("li", "osos-compare"); all.appendChild(link(base + "decisions/", t.qdTab));
    rl.appendChild(all);
    qd.appendChild(rl);
    bar.appendChild(qd);
    return bar;
  }

  function render() {
    scheduled = false;
    if (!ready) return;   // wait until React has hydrated, otherwise the extra node causes a hydration mismatch (error 418)
    var c = ctx();
    if (!c) return;
    var h1 = document.querySelector("article h1, main h1");
    var old = document.querySelector(".osos-pagebar");
    if (!h1) { if (old) old.remove(); return; }
    var anchor = h1.closest(".myst-fm-block") || h1;
    if (old && old.getAttribute("data-key") === location.pathname && old.previousElementSibling === anchor) return;
    if (old) old.remove();
    load(function () {
      var c2 = ctx();
      if (!c2 || document.querySelector(".osos-pagebar")) return;
      var h = document.querySelector("article h1, main h1");
      if (!h) return;
      var a = h.closest(".myst-fm-block") || h;
      var bar = build(c2);
      if (bar) {   // Wikipedia-style language button at the end of the page bar, next to the title
        var lb = el("a", "osos-lang");
        lb.setAttribute("data-lang-switch", "1");
        lb.setAttribute("href", "/" + (c2.lang === "en" ? "fa" : "en") + location.pathname.slice(3) + location.search + location.hash);
        lb.setAttribute("hreflang", c2.lang === "en" ? "fa" : "en");
        lb.textContent = c2.lang === "en" ? "\u6587A  فارسی" : "\u6587A  English";
        bar.appendChild(lb);
        var hs = document.querySelectorAll("a[data-lang-switch]");   // the header copy stays only as the no-JS fallback
        for (var k = 0; k < hs.length; k++) if (!bar.contains(hs[k])) hs[k].style.display = "none";
      }
      if (bar && a.parentNode) a.parentNode.insertBefore(bar, a.nextSibling);
    });
  }
  function schedule() {
    if (scheduled) return;
    scheduled = true;
    (window.requestAnimationFrame || setTimeout)(render);
  }
  ["pushState", "replaceState"].forEach(function (k) {
    var orig = history[k];
    history[k] = function () { var r = orig.apply(this, arguments); schedule(); return r; };
  });
  window.addEventListener("popstate", schedule);
  document.addEventListener("click", function (e) {   // close an open dropdown when clicking elsewhere
    var open = document.querySelectorAll(".osos-pagebar details[open]");
    for (var i = 0; i < open.length; i++) if (!open[i].contains(e.target)) open[i].removeAttribute("open");
  });
  function start() {
    var go = function () { setTimeout(function () { ready = true; schedule(); }, 1500); };
    if (document.readyState === "complete") go(); else window.addEventListener("load", go);
    new MutationObserver(schedule).observe(document.body, { childList: true, subtree: true });
  }
  if (document.body) start(); else document.addEventListener("DOMContentLoaded", start);
})();

/* Idea map: the page carries the SVG as an <img> (with alt text and caption) so it works without scripts.
   Links inside an <img> are not clickable, so here the same SVG is fetched and shown inline next to it (the <img>
   is hidden, never removed, because the page framework owns it). projects.svg fits the column; the other maps scroll
   sideways inside their own frame. See tools/idea_map.py. */
(function () {
  var timer = null;
  function inline() {
    var imgs = document.querySelectorAll('img[data-canonical-url^="idea-map/"]:not([data-inlined])');
    Array.prototype.forEach.call(imgs, function (img) {
      var name = img.getAttribute("data-canonical-url").replace(/^idea-map\//, "");
      if (!/^[\w.-]+\.svg$/.test(name)) return;
      img.setAttribute("data-inlined", "1");
      fetch("/idea-map/" + name).then(function (r) { return r.ok ? r.text() : Promise.reject(); }).then(function (txt) {
        var box = document.createElement("div");
        var fit = name === "projects.svg";
        box.className = fit ? "ideamap-fit" : "ideamap-frame";
        if (!fit) { box.setAttribute("tabindex", "0"); box.setAttribute("role", "region"); box.setAttribute("aria-label", "Idea map; scrolls sideways"); }
        box.innerHTML = txt;
        img.insertAdjacentElement("afterend", box);
        img.setAttribute("hidden", "");
      }).catch(function () { img.removeAttribute("data-inlined"); });
    });
  }
  function schedule() { clearTimeout(timer); timer = setTimeout(inline, 200); }
  function start() { schedule(); new MutationObserver(schedule).observe(document.body, { childList: true, subtree: true }); }
  if (document.body) start(); else document.addEventListener("DOMContentLoaded", start);
})();
