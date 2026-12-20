// The release list works offline. On return from the editor, check again
// even when the browser restores the previous document from its cache.
(() => {
  const list = document.getElementById('first-contributions');
  if (!list) return;
  async function refresh() {
    try {
      const response = await fetch('/edit/api/first-contributions', {credentials: 'omit', cache: 'no-store'});
      if (!response.ok) return;
      const {available} = await response.json();
      if (!Array.isArray(available)) return;
      for (const row of list.querySelectorAll('li')) {
        const anchor = row.querySelector('a').hash.slice(1);
        if (!available.includes(anchor)) row.remove();
      }
      if (!list.querySelector('li')) list.remove();
    } catch {
      // The public history filter still applies when the editor is offline.
    }
  }
  window.addEventListener('pageshow', refresh);
})();
