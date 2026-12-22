// Highlight a chosen depth without hiding content or changing native navigation.
(function () {
  function markDepth() {
    var hash = location.hash;
    var target = document.getElementById(hash.slice(1));
    Array.from(document.querySelectorAll('.ds-depth')).forEach(function (nav) {
      var links = Array.from(nav.querySelectorAll('a[href^="#"]'));
      var current = links.find(function (link) { return link.hash === hash; });
      if (!current && target) {
        current = links.find(function (link) {
          var section = document.getElementById(link.hash.slice(1));
          return section && section.contains(target);
        });
      }
      links.forEach(function (link) {
        if (link === (current || links[0])) link.setAttribute('aria-current', 'location');
        else link.removeAttribute('aria-current');
      });
    });
  }
  window.addEventListener('hashchange', markDepth);
  markDepth();
}());
