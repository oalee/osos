(() => {
  const box = document.querySelector('#matches');
  const input = document.querySelector('textarea[name=text]');
  if (!box || !input) return;
  const normalize = s => s.normalize('NFKC').toLowerCase().replace(/[يى]/g,'ی').replace(/ك/g,'ک')
    .replace(/[\u200c\p{P}\s]+/gu,' ').trim();
  const links = Array.from(box.querySelectorAll('a'));
  input.addEventListener('input', () => {
    const query = normalize(input.value);
    const words = query.split(' ').filter(x => x.length > 1);
    const score = a => {
      const title = normalize(a.textContent);
      return !query ? 0 : title === query ? 100 : title.includes(query) ? 50 :
        words.filter(w => title.includes(w)).length;
    };
    const best = links.filter(a => score(a)).sort((a,b) => score(b)-score(a)).slice(0,3);
    links.forEach(a => { a.hidden = !best.includes(a); });
    box.hidden = !best.length;
  });
})();
