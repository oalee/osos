/* Enhance only the public link summary. Leave the no-script route on failure. */
(() => {
  const links = document.querySelector('[data-record-links] > a');
  if (!links || links.pathname !== '/account/links/' || links.origin !== location.origin) return;
  fetch(links.href, {credentials: 'omit', cache: 'no-store', mode: 'same-origin', redirect: 'error'})
    .then(response => response.ok ? response.text() : '')
    .then(html => {
      const summary = new DOMParser().parseFromString(html, 'text/html').querySelector('[data-link-summary]');
      if (summary) links.after(summary);
    }).catch(() => {});
})();
