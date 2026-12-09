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
