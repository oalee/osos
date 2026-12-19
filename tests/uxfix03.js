// Exercise the shipped matcher and menu with an in-memory list.
function check(value) { if (!value) throw Error('Search fixture failed'); }
function el(tag, attrs, kids) {
  return {tag, ...attrs, kids: kids || [], appendChild(kid) { this.kids.push(kid); },
    focus() { focused = this; }};
}
let focused;
const results = {
  set textContent(value) { this.rows = []; },
  appendChild(row) { this.rows.push(row.kids[0].tag === 'a' ? row.kids[0] : row); },
  querySelector() { return this.rows.find(r => r.class === 'ob-first'); }
};
for (var fa of [false, true]) {
  const query = fa ? 'كتاب هاي ١۲' : 'science';
  const title = fa ? 'کتاب‌های 12' : 'Science';
  const index = Array.from({length: 10000}, (_, i) =>
    prepare({url: '/' + i, title: 'Same title', text: title}));
  index.push(prepare({url: '/exact', title, text: ''}));
  const hits = matches(index, query);
  check(hits.length === 10001 && hits[0].row.url === '/exact');
  check(matches([], query).length === 0 && matches(index, 'unknown').length === 0);
  suggestions(hits, 0);
  const seen = [];
  function click(button) { button.onclick({stopPropagation() {}}); }
  for (;;) {
    const [pager, ...links] = results.rows;
    check(pager.class === 'ob-pager' && links.length <= 12 && links.length > 0);
    seen.push(...links.map(a => a.href));
    const next = pager.kids.find(k => k.text === (fa ? 'بعدی' : 'Next'));
    if (!next) break;
    click(next);
    check(focused === results.rows[1]);
  }
  check(seen.length === hits.length && seen[12] === '/11');
  check(seen.slice(1).every((url, i) => url === '/' + i));
  click(results.rows[0].kids[1]);
  check(focused.href === seen[Math.floor((hits.length - 1) / 12) * 12 - 12]);
  suggestions(hits.slice(0, 12), 0);
  check(results.rows.length === 12 && results.rows[0].href === '/exact');
}
