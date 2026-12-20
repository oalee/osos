/* Guided readings of the timeline. AI draft, not reviewed by a person. */
(() => {
  'use strict';
  const reader = document.querySelector('.ts-reader');
  if (!reader) return;
  const find = selector => reader.querySelector(selector);
  const all = (root, selector) => Array.from(root.querySelectorAll(selector));
  const articles = all(reader, '.ts-story');
  const choices = all(reader, '.ts-nav a');
  const toggle = find('.ts-toggle');
  const controls = find('.ts-controls');
  const prev = find('.ts-prev'), next = find('.ts-next'), restart = find('.ts-restart');
  const paths = articles.map(article => ({
    steps: all(article, '.ts-step'),
    stops: all(article, '.ts-stop'),
    lines: all(article, '.ts-link'),
  }));
  let story, index, exit;

  function show(s, i) {
    const path = paths[s];
    if (!path || !path.steps[i]) return;
    const active = document.activeElement;
    const onStop = active && active.closest('.ts-stop');
    const onStep = active && active.closest('.ts-step');
    const onControls = controls.contains(active);
    story = s;
    index = i;
    const step = path.steps[i];
    find('#ts-title').textContent = articles[s].querySelector('h2').textContent;
    articles.forEach((article, j) => {
      article.hidden = j !== s;
      if (j === s) choices[j].setAttribute('aria-current', 'true');
      else choices[j].removeAttribute('aria-current');
    });
    path.steps.forEach((el, j) => {
      el.hidden = j !== i;
      if (j === i) path.stops[j].setAttribute('aria-current', 'step');
      else path.stops[j].removeAttribute('aria-current');
      path.stops[j].classList.toggle('ts-past', j < i);
    });
    path.lines.forEach((line, j) => line.classList.toggle('ts-past', j < i));
    step.querySelector('details').open = false;
    step.querySelector('.ts-actions').appendChild(controls);
    prev.disabled = i === 0;
    next.hidden = i === path.steps.length - 1;
    restart.hidden = !next.hidden;
    exit = step.querySelector('.ts-exit');
    if (onStop) path.stops[i].focus();
    else if (onControls) {
      const target = active === prev && i > 0 ? prev : next.hidden ? restart : next;
      target.focus();
    } else if (onStep) exit.focus();
    find('.ts-status').textContent = ['.ts-meta', 'h3', 'p'].map(sel => step.querySelector(sel).textContent).join('. ');

    // Share the map's public moment fragment. A saved Story preference on
    // the base URL cannot intercept the explicit Lanes destination.
    for (const link of all(document, '.ob-designs a[data-design]')) link.hash = exit.hash;
    try {
      history.replaceState(null, '', location.pathname + location.search + exit.hash);
    } catch (error) {
      if (error.name !== 'SecurityError') throw error;
    }
  }

  function restore() {
    const at = new URLSearchParams(location.hash.slice(1)).get('at');
    for (let s = 0; s < paths.length; s++) {
      if (location.hash === choices[s].hash) return show(s, 0);
      const i = paths[s].steps.findIndex(step => step.querySelector('.ts-exit').hash === '#at=' + at);
      if (i !== -1) return show(s, i);
    }
    show(0, 0);
  }

  paths.forEach((path, s) => {
    const map = articles[s].querySelector('.ts-map');
    let start, swiped;
    map.addEventListener('pointerdown', e => {
      swiped = false;
      start = e.pointerType === 'touch' && e.isPrimary ? e : null;
    });
    map.addEventListener('pointercancel', () => { start = null; });
    map.addEventListener('pointerup', e => {
      if (!start || e.pointerId !== start.pointerId) return;
      const dx = e.clientX - start.clientX, dy = e.clientY - start.clientY;
      start = null;
      if (Math.abs(dx) < Math.max(40, Math.abs(dy) * 1.5)) return;
      swiped = true;
      show(s, index + (dx < 0 ? 1 : -1));
    });
    path.steps.forEach((step, i) => {
      const link = step.querySelector('.ts-exit');
      link.hash = '#at=' + link.hash.slice(3);
      path.stops[i].addEventListener('click', e => {
        if (!swiped || !e.detail) show(s, i);
      });
    });
    choices[s].addEventListener('click', e => {
      if (e.button || e.ctrlKey || e.metaKey || e.altKey || e.shiftKey) return;
      e.preventDefault();
      show(s, 0);
      if (toggle.getAttribute('aria-expanded') === 'true') closeMenu();
    });
  });
  function closeMenu() {
    toggle.setAttribute('aria-expanded', 'false');
    toggle.focus();
  }
  toggle.addEventListener('click', () => {
    toggle.setAttribute('aria-expanded', String(toggle.getAttribute('aria-expanded') !== 'true'));
  });
  prev.addEventListener('click', () => show(story, index - 1));
  next.addEventListener('click', () => show(story, index + 1));
  restart.addEventListener('click', () => show(story, 0));

  document.addEventListener('keydown', e => {
    if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey || e.shiftKey ||
        (e.target !== document.body && !reader.contains(e.target)) ||
        e.target.closest('select, input, textarea, [contenteditable], details')) return;
    const choice = choices.indexOf(e.target);
    if (choice >= 0 && ['ArrowDown', 'ArrowUp', 'Home', 'End'].includes(e.key)) {
      const last = choices.length - 1;
      const to = {ArrowDown: Math.min(last, choice + 1), ArrowUp: Math.max(0, choice - 1),
                  Home: 0, End: last};
      choices[to[e.key]].focus();
    } else if (toggle.getAttribute('aria-expanded') === 'true') {
      if (e.key !== 'Escape') return;
      closeMenu();
    } else if (e.key === 'ArrowRight') show(story, index + 1);
    else if (e.key === 'ArrowLeft') show(story, index - 1);
    else if (e.key === 'Home') show(story, 0);
    else if (e.key === 'End') show(story, paths[story].steps.length - 1);
    else if (e.key === 'Escape') exit.click();
    else return;
    e.preventDefault();
  });
  restore();
  window.addEventListener('hashchange', restore);
  for (const el of all(reader, '.ts-map, .ts-scale, .ts-help, .ts-controls, .ts-toggle')) el.hidden = false;
  reader.classList.add('ts-ready');
})();
