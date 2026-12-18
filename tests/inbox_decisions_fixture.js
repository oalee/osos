(async () => {
  const check = value => { if (!value) throw Error('Fixture failed'); };
  const calls = [];
  const api = async (path, body) => {
    if (path === 'api/inbox') return queue;
    if (path.startsWith('api/inbox?group=')) return review;
    calls.push(body);
    return {};
  };
  const app = forYou({api, el, navigate: () => { throw Error('Opened a paper'); },
    name: 'Dana', fa: false, count: n => check(n === 400)});
  document.body.append(app.trigger);
  const started = performance.now();
  await app.load(true);
  const panel = document.querySelector('dialog');
  const fit = () => check(panel.scrollWidth <= panel.clientWidth &&
    document.documentElement.scrollWidth <= innerWidth && panel.getBoundingClientRect().right <= innerWidth);
  fit();
  check(panel.querySelectorAll('.for-you-row').length === 400);
  check(performance.now() - started < 1000);
  panel.querySelector('.for-you-row').click();
  await Promise.resolve();
  const pane = panel.querySelector('.fy-detail');
  check(pane.querySelector('ins').textContent === 'receive');
  check(pane.querySelector('del').textContent === 'recieve');
  const buttons = pane.querySelectorAll('.fy-controls button');
  buttons[buttons.length - 1].click();
  const confirm = pane.querySelector('select').parentElement.parentElement.querySelector('button');
  check(confirm.disabled);
  const select = pane.querySelector('select');
  select.value = 'already-said';
  select.dispatchEvent(new Event('change'));
  check(!confirm.disabled);
  fit();
  confirm.click();
  check(calls.length === 1 && calls[0].reason === 'already-said' && calls[0].opened === review.opened);
  panel.append(el('div', {style:'position:fixed;inset:0 auto auto 0;width:5px;height:5px;background:#17db78'}));
})();
