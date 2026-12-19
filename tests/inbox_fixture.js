// Synchronous file fixture with local responses. Green marker only after every check.
const el = (tag, attrs = {}, ...kids) => {
  const e = document.createElement(tag);
  for (const [k,v] of Object.entries(attrs)) {
    if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else if (v !== false && v != null) e.setAttribute(k, v);
  }
  e.append(...kids);
  return e;
};
(async () => {
  const fa = document.documentElement.lang === 'fa';
  const check = value => { if (!value) throw Error('Fixture failed'); };
  const proposal = {kind:'change', paper:'One', fid:'One/paper.md', tid:'c1', actor:'Rowan', test:true,
    count:3, at:1700000000, summary:'Check this ' + 'x'.repeat(150)};
  const calls = [];
  const api = async (path, body) => {
    calls.push(path);
    if (path === 'api/inbox/read') return {reason:'More evidence needed'};
    if (path === 'api/inbox') return {
      waiting: [...Array(100).fill(proposal), {kind:'note', ai_model:'Model 2.5', at:1700000000}],
      yours: [{kind:'suggestion', state:'rejected', event:'first', read:false, at:1700000000, paper:'One'}],
      errors:['reports']
    };
    return {summary:'Oldest', paragraphs:[{state:'open', n:1, before:'Old words', after:'Submitted words'}]};
  };
  const app = forYou({api, el, navigate: () => { throw Error('Opened a paper'); },
    name:'Dana', fa, count:n => check(n === null)});
  document.body.append(app.trigger);
  await app.load(true);
  const panel = document.querySelector('dialog');
  const fit = () => check(innerWidth === 375 && panel.scrollWidth <= panel.clientWidth &&
    document.documentElement.scrollWidth <= innerWidth && panel.getBoundingClientRect().right <= innerWidth);
  check(panel.dir === (fa ? 'rtl' : 'ltr'));
  check(panel.textContent.includes(fa ? 'تلاش دوباره' : 'Retry') && (fa || panel.textContent.includes('Test account')));
  check(panel.querySelector('article.for-you-row').textContent.includes('Model 2.5'));
  check(!panel.querySelector('nav').textContent.includes('(0)'));
  fit();
  panel.querySelector('.for-you-row').click();
  await Promise.resolve();
  check(calls.length === 2 && calls[1].endsWith('proposal=c1') && panel.textContent.includes('Submitted words'));
  fit();
  panel.querySelector('nav button:last-child').click();
  check(!calls.includes('api/inbox/read'));
  panel.querySelector('.for-you-row').click();
  await Promise.resolve();
  check(calls.includes('api/inbox/read') && panel.textContent.includes('More evidence needed'));
  fit();
  panel.querySelector('nav button').click();
  panel.append(el('div', {style:'position:fixed;inset:0 auto auto 0;width:5px;height:5px;background:#17db78'}));
})();
