export function showRecordWatch(box, watch, save, el, accountWord) {
  if (box.onWatchOpen) document.removeEventListener('visibilitychange', box.onWatchOpen);
  box.hidden = true;
  box.replaceChildren();
  if (!watch || Number(box.dataset.recordVersion) !== watch.version) return;
  let pending;
  function remember() {
    if (!pending) pending = save(watch.version).catch(() => { pending = null; return false; });
    return pending;
  }
  // A background tab has not yet been read. Never acknowledge a different release.
  function opened() {
    if (document.visibilityState !== 'visible') return;
    document.removeEventListener('visibilitychange', opened);
    if (document.contains(box)) remember();
  }
  if (document.visibilityState === 'visible') opened();
  else {
    box.onWatchOpen = opened;
    document.addEventListener('visibilitychange', opened);
  }
  if (!watch.previous) return;
  const days = watch.days === 1 ? accountWord('1 day') : accountWord('%d days').replace('%d', watch.days);
  const range = watch.previous === watch.version ? 'v' + watch.version : 'v' + watch.previous + ' → v' + watch.version;
  const title = accountWord('Since you last looked');
  box.setAttribute('role', 'region');
  box.setAttribute('aria-label', title);
  box.appendChild(el('strong', {text:title + ' (' + range + ', ' + days + ')'}));
  const parts = {title:accountWord('Title changed'), summary:accountWord('Summary rewritten'),
    body:accountWord('Body changed'), needs:accountWord('Needs changed')};
  for (const part of Object.keys(watch.parts)) {
    const credit = watch.parts[part];
    const row = el('p', {text:parts[part]});
    if (credit.by) row.append(' · ', el('bdi', {text:credit.by}));
    if (credit.accepted) row.append(' · ' + accountWord('Accepted by') + ' ', el('bdi', {text:credit.accepted}));
    box.appendChild(row);
  }
  if (watch.addresses) box.appendChild(el('p', {text:watch.addresses === 1 ?
    accountWord('1 idea now addresses this') : accountWord('%d ideas now address this').replace('%d', watch.addresses)}));
  for (const name of watch.merged) box.appendChild(el('p', {}, [accountWord('Merged with'), ' “', el('bdi', {text:name}), '”']));
  if (watch.waiting) box.appendChild(el('p', {text:watch.waiting === 1 ?
    accountWord('1 proposal waiting') : accountWord('%d proposals waiting').replace('%d', watch.waiting)}));
  const link = el('a', {href:'#record-history', text:accountWord('See changes')});
  link.onclick = () => {
    const history = document.getElementById('record-history');
    history.open = true;
    const comparisons = history.querySelectorAll('details');
    for (let i = 0; i < Math.min(watch.version - watch.previous, comparisons.length); i++)
      comparisons[i].open = true;
    history.querySelector('summary').focus();
  };
  const seen = el('button', {type:'button', text:accountWord('Mark as seen')});
  seen.onclick = () => {
    seen.disabled = true;
    remember().then(ok => {
      if (!box.contains(seen)) return;
      if (!ok) {
        seen.disabled = false;
        seen.textContent = accountWord('Try again');
        seen.focus();
        return;
      }
      box.tabIndex = -1;
      box.replaceChildren(el('span', {role:'status', text:accountWord('Marked as seen')}));
      box.focus();
    });
  };
  box.append(link, seen);
  box.hidden = false;
}
