/* Same course keys in both languages. Each topic has a static starting order. */
(function () {
  'use strict';
  var guide = document.querySelector('.lg-guide');
  if (!guide) return;
  var orders = JSON.parse(guide.dataset.orders);
  var topic = document.getElementById('lg-topic'), level = document.getElementById('lg-level');
  var panels = Array.from(guide.querySelectorAll('[data-topic]'));
  function read(key) {
    try { return localStorage.getItem('osos.learn.' + key); } catch (e) { return null; }
  }
  function save(key, value) {
    try { localStorage.setItem('osos.learn.' + key, value); } catch (e) {}
  }
  function show(event) {
    var key = topic ? topic.value : panels[0].dataset.topic;
    if (event || !guide.closest('details')) save('topic', key);
    if (event && event.target === level) save('level.' + key, level.value);
    else {
      level.value = read('level.' + key) || 'new';
      if (!level.value) level.value = 'new';
    }
    guide.querySelectorAll('[data-prompt]').forEach(function (p) {
      p.hidden = p.dataset.prompt !== level.value;
    });
    panels.forEach(function (panel) {
      panel.hidden = panel.dataset.topic !== key;
      if (panel.hidden) return;
      var list = panel.querySelector('ol');
      orders[level.value].forEach(function (kind) {
        var item = list.querySelector('[data-kind="' + kind + '"]');
        if (item) list.appendChild(item);
      });
    });
  }
  if (topic) {
    topic.value = read('topic') || '';
    if (!topic.value) topic.selectedIndex = 0;
  }
  guide.addEventListener('change', show);
  show();
  guide.querySelector('.lg-choices').hidden = false;
})();
