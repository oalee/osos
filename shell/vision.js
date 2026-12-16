/* The vision page (tools/vision_page.py): the tree of science through time. Choosing a moment on the tree shows its text under
   the picture. Without this script every text is shown as a list. */
(function () {
  function init() {
    Array.prototype.forEach.call(document.querySelectorAll('.vz-tree'), function (tree) {
      var nodes = Array.prototype.slice.call(tree.querySelectorAll('.vz-node'));
      function choose(btn) {
        nodes.forEach(function (b) {
          var on = b === btn, li = document.getElementById(b.getAttribute('aria-controls'));
          b.setAttribute('aria-pressed', on ? 'true' : 'false');
          if (li) li.classList.toggle('on', on);
        });
      }
      nodes.forEach(function (b) { b.addEventListener('click', function () { choose(b); }); });
      tree.classList.add('js');
      choose(tree.querySelector('.vz-nd-wegener') || nodes[0]);
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
