export function gitPanel(el, ui, link, request) {
  const result = el('div', { 'aria-live': 'polite' });
  let pending = false;
  const button = (label, run, opener) => el('button', { type: 'button', class: 'btn small', onclick: async e => {
    const target = e.currentTarget;
    if (pending) return;
    pending = true;
    target.setAttribute('aria-disabled', 'true');
    try { await run(target, finish); }
    catch (error) { finish(error.message); }
    finally {
      pending = false;
      target.removeAttribute('aria-disabled');
    }
    function finish(message) {
      if (opener && target === document.activeElement) opener.focus();
      result.replaceChildren(message);
    }
  } }, label);
  const wording = text => el('blockquote', { dir: 'auto' }, text ?? ui('Paragraph removed'));
  const check = source => async opener => {
    result.replaceChildren(ui('Checking your changes…'));
    const plan = await request(source);
    if (!plan.count) return result.replaceChildren(ui('No new changes on main.'));
    result.replaceChildren(el('strong', {}, ui`Commits on main: ${plan.count}`));
    if (plan.paper.length) result.append(el('p', {}, ui('The released paper has changed. Only your edits will be proposed.')));
    for (const row of plan.both) {
      result.append(el('p', {}, ui`You and the paper owner both changed paragraph ${row.n}. Compare the two versions before sending.`),
        el('b', {}, ui('Latest paper')), wording(row.paper), el('b', {}, ui('Your Git version')), wording(row.mine));
    }
    for (const row of plan.mine) {
      result.append(el('b', {}, ui`Paragraph ${row.n} in your Git version`), wording(row.after));
    }
    result.append(button(ui('Bring into my copy and review'), async (_, finish) => {
      const saved = await request(source, plan.preview);
      finish(saved.version ? ui('Saved in your copy') : ui('The branch changed. Check again.'));
    }, opener));
  };
  const remote = el('input', { type: 'url', dir: 'ltr', autocomplete: 'off', placeholder: 'https://…' });
  return el('details', { class: 'git-sync', lang: 'en', dir: 'ltr' },
    el('summary', {}, ui('Work on this outside Open Science')),
    el('ol', {},
      el('li', {}, ui('Clone your private copy.'), el('code', {}, 'git clone ' + link.url)),
      el('li', {}, ui('Edit paper.md. Use this Git name and email for each change, then push to main.'), el('code', {}, link.author)),
      el('li', {}, ui('Check your changes here. Review the wording, explain why and send your proposal. Only the owner can accept it.'))),
    button(ui('Check my Git copy'), check('copy')),
    link.external ? el('div', {},
      el('label', {}, ui('HTTPS clone URL of a repository verified as yours'), ' ', remote),
      button(ui('Link and check this remote'), opener => {
        const url = remote.value.trim();
        if (!/^https:\/\/[a-z0-9.-]+\/[\w-]+\/[\w-]+\.git$/.test(url))
          throw new Error(ui('Enter an HTTPS clone URL ending in .git without credentials.'));
        return check(url)(opener);
      })) : null, result);
}
