/* The series player of the ladder (tools/ladder.py): one player, a list of videos; choosing a row plays it, its words show under the player.
   Also the single players. No autoplay; captions stay on. No video stem is written here: rows carry their own data. */
(function () {
  function wire(box) {
    var v = box.querySelector('video'), b = box.querySelector('.lad-play');
    if (!v || !b) return;
    b.onclick = function () { v.controls = true; b.hidden = true; var p = v.play(); if (p && p.catch) p.catch(function () {}); };
    var s = v.querySelector('source');
    function gone() { var host = box.closest('.lad-video,.lad-stage'); if (host) host.hidden = true; }
    if (s) s.addEventListener('error', gone);
  }
  function init() {
    Array.prototype.forEach.call(document.querySelectorAll('.lad-player'), wire);
    Array.prototype.forEach.call(document.querySelectorAll('.lad-series'), function (ser) {
      var stage = ser.querySelector('.lad-stage'); if (!stage) return;
      var v = stage.querySelector('video'), name = stage.querySelector('.lad-playing'), words = stage.querySelector('.lad-words'), btn = stage.querySelector('.lad-play');
      Array.prototype.forEach.call(ser.querySelectorAll('.lad-row'), function (row) {
        row.onclick = function () {
          var stem = row.getAttribute('data-stem');
          Array.prototype.forEach.call(ser.querySelectorAll('.lad-row'), function (r) { r.classList.toggle('on', r === row); r.removeAttribute('aria-current'); });
          row.setAttribute('aria-current', 'true');
          v.pause(); v.innerHTML = '<source src="/variants/video/' + stem + '.mp4" type="video/mp4"><track kind="captions" src="/variants/video/' + stem + '.vtt" srclang="en" label="English">';
          v.poster = '/variants/video/' + stem + '.jpg'; v.controls = true; v.load();
          if (btn) btn.hidden = true;
          if (name) name.textContent = row.getAttribute('data-title');
          if (words) words.textContent = row.getAttribute('data-words') || '';
          var p = v.play(); if (p && p.catch) p.catch(function () {});
        };
      });
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
