// The ordered list is complete on its own. Only enhance wide, motion-enabled views.
(function () {
  'use strict';
  if (!window.CSS || !(CSS.supports('position', 'sticky') || CSS.supports('position', '-webkit-sticky'))) return;
  var demo = document.getElementById('check');
  var steps = demo.querySelectorAll('.steps li');
  var wide = window.matchMedia('(min-width: 1024px)');
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)');
  var observer;

  function update() {
    var index = 0;
    while (index + 1 < steps.length && steps[index].getBoundingClientRect().bottom < window.innerHeight / 2) {
      index++;
    }
    if (Number(demo.dataset.step) === index + 1) return;
    demo.dataset.step = index + 1;
    demo.style.setProperty('--progress', (index + 1) * 100 / steps.length + '%');
    for (var i = 0; i < steps.length; i++) {
      steps[i].classList.toggle('active', i === index);
    }
  }

  function setup() {
    if (observer) observer.disconnect();
    window.removeEventListener('scroll', update);
    if (!wide.matches || reduce.matches) {
      demo.removeAttribute('data-step');
      return;
    }
    if (!demo.dataset.step) demo.dataset.step = '0';
    update();
    if (!window.IntersectionObserver) {
      window.addEventListener('scroll', update, {passive: true});
      return;
    }
    // Root margin percentages use viewport width. Keep a narrow band at mid-height.
    var margin = (2 - Math.floor(window.innerHeight / 2)) + 'px 0px';
    observer = new IntersectionObserver(function (entries, source) {
      if (source === observer && demo.dataset.step) update();
    }, {rootMargin: margin});
    for (var i = 0; i < steps.length; i++) observer.observe(steps[i]);
  }

  reduce.addListener(setup);
  window.addEventListener('resize', setup);
  setup();
}());
