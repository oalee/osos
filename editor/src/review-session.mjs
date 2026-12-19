import { sentenceReview } from './sentence-review.mjs';

// A run owns only the original addresses and progress. Fetch the words afresh.
export function reviewSession({ order, host, api, el, wordMarks, back, ui }) {
  const rows = order.map(({fid, tid}) => ({fid, tid, state: 'new'}));
  const button = (text, onclick) => el('button', { type: 'button', class: 'btn', onclick }, text);
  const line = text => el('p', {dir:'auto'}, text);
  let index = 0, generation = 0, watch;
  function stopChecking() {
    watch?.abort();
    watch = null;
  }
  const heading = text => {
    const title = el('h3', {tabindex:'-1'}, text);
    host.replaceChildren(title);
    title.focus();
  };
  function progress() {
    const count = state => rows.filter(r => r.state === state).length;
    return count('done') + ' done · ' + count('skipped') + ' skipped · ' +
      (rows.length - count('done') - count('closed')) + ' remaining';
  }
  function next() {
    stopChecking();
    ++index;
    if (index < rows.length) return read();
    heading('End of this list · ' + progress());
    host.append(button('Back to the list', () => { stopChecking(); return back(); }));
  }
  function navigation(row) {
    host.append(button('Skip for now', () => { row.state = 'skipped'; return next(); }),
      button('Back to the list', () => { stopChecking(); return back(); }));
  }
  async function read() {
    const row = rows[index], ticket = ++generation;
    const url = 'api/inbox?' + new URLSearchParams({id:row.fid, review:row.tid});
    const active = () => host.isConnected && ticket === generation;
    function freeze(message) {
      stopChecking();
      ++generation;
      heading(message);
      host.append(button('Refresh this change', read));
      navigation(row);
    }
    host.replaceChildren(line('Loading…'));
    let item;
    try { item = await api(url); }
    catch {
      if (active()) freeze('This proposal could not be opened.');
      return;
    }
    if (!active()) return;
    if ('done' in item) {
      row.state = item.done ? 'done' : 'closed';
      return next();
    }
    row.state = 'viewed';
    // Recheck on tab return. The server independently checks every write
    // under the save lock, including edits made while this tab has focus.
    watch = new AbortController();
    const {signal} = watch;
    globalThis.addEventListener?.('focus', async () => {
      if (!active()) return stopChecking();
      try {
        const latest = await api(url);
        if (!signal.aborted && active() && latest.revision !== item.revision)
          freeze('The text or decision changed. Refresh before deciding.');
      } catch {
        if (!signal.aborted && active()) freeze('This proposal could not be opened.');
      }
    }, {signal});
    host.closest?.('dialog')?.addEventListener('close', stopChecking, {signal});
    const edits = item.paragraphs.filter(p => p.state === 'open');
    function show(i) {
      heading('Change ' + (index + 1) + ' of ' + rows.length + ' · ' + progress());
      navigation(row);
      host.append(line(row.fid.split('/')[0] + ' · ' + (item.test_account ? ui('Test account') + ' · ' : '') + item.author + ' · Round ' + item.sent +
        (item.ai ? ' · Written with AI' : '')), line(item.summary));
      if (item.number) host.append(el('a', {target:'_blank', rel:'noopener',
        href:'/edit/en/papers/' + item.slug + '/changes/' + item.number + '/'}, 'Read the proposal and advice'));
      for (const claim of item.claims) {
        host.append(line([claim.state === 'open' ? 'Unresolved claim' : claim.state, claim.statement,
          claim.evidence === 'needs' ? 'Evidence needed' : claim.source, claim.source_url, claim.settle]
          .filter(Boolean).join(' · ')));
      }
      if (!edits.length) {
        host.append(line('No open edits. Check the unresolved claims before moving on.'));
        return;
      }
      const edit = edits[i];
      host.append(el('h4', {}, 'Paragraph ' + edit.n + ' · ' + edits.length + ' open out of ' + item.paragraphs.length));
      if (edit.conflict || edit.unplaced) host.append(line(edit.unplaced ? 'Lost its place.' :
        edit.beside ? 'Conflict. Accepting adds a paragraph beside the current one.' : 'Conflict. Compare both wordings.'));
      const before = edit.theirs ?? edit.before, after = edit.mine ?? edit.after;
      host.append(el('div', {class:'pside before'}, 'Current', wordMarks(before, after, 'rm', 'removed')),
        el('div', {class:'pside after'}, 'Proposed', wordMarks(before, after, 'ad', 'added')));
      if (edit.links_before?.length || edit.links_after?.length) {
        host.append(line('Current links · ' + (edit.links_before?.join(' ') || 'None')),
          line('Proposed links · ' + (edit.links_after?.join(' ') || 'None')));
      }
      const reason = el('textarea', {maxlength:300, dir:'auto', 'aria-label':'Reason for declining'});
      async function decide(status, sentences, reasonText) {
        if (!active()) return;
        const note = reasonText || reason.value.trim();
        if (status === 'rejected' && !note) { reason.focus(); return; }
        stopChecking();
        host.replaceChildren(line('Saving…'));
        try {
          await api('api/changedecide', {id:row.fid, proposal:row.tid, review_revision:item.revision,
            status, tids:[edit.id], shown:{[edit.id]:edit.after}, reason:status === 'accepted' ? undefined : note,
            ...(sentences ? {sentences, sentence_revision:item.revision} : {})});
          if (active()) return read();
        } catch (e) {
          if (active()) freeze(e.status === 409 ? 'The text or decision changed. Refresh before deciding.' :
            'Could not confirm the decision. Refresh before deciding.');
        }
      }
      if (edit.choices) host.append(sentenceReview(el, ui, edit.choices,
        (indices, why) => decide('partial', indices, why)));
      if (!edit.unplaced) host.append(button(edit.beside ? 'Keep both · 1 edit' : 'Accept 1 edit', () => decide('accepted')));
      host.append(el('label', {}, 'Reason for declining', reason), button('Decline 1 edit', () => decide('rejected')));
      if (edits.length > 1) host.append(button('Next difference', () => show((i + 1) % edits.length)));
    }
    show(0);
  }
  return read();
}
