import {decisionForm, spec} from './decision.mjs';
// Keep the original queue order, but always fetch the words and grants afresh.
export function reviewSession({ order, host, api, el, wordParts, back, ui }) {
  const rows = order.map(({fid, tid}) => ({fid, tid, state: 'new'}));
  const line = text => el('p', {dir:'auto'}, text);
  const button = (text, onclick, key, primary = false) => el('button', {
    type:'button', class:primary ? 'btn primary' : 'btn', onclick, 'aria-keyshortcuts':key
  }, text, key ? el('kbd', {'aria-hidden':'true'}, key) : null);
  let index = 0, generation = 0, watch;
  function stopChecking() {
    watch?.abort();
    watch = null;
    host.onkeydown = null;
  }
  function heading(text) {
    const title = el('h3', {tabindex:'-1'}, text);
    host.replaceChildren(title);
    title.focus();
    host.closest?.('dialog')?.scrollTo(0, 0);
  }
  function progress() {
    const count = state => rows.filter(r => r.state === state).length;
    const done = count('done'), skipped = count('skipped');
    const left = rows.length - done - count('closed');
    return ui`${done} done · ${skipped} skipped · ${left} remaining`;
  }
  const exit = () => { stopChecking(); ++generation; return back(); };
  function next() {
    stopChecking();
    ++index;
    if (index < rows.length) return read();
    heading(ui('End of this list') + ' · ' + progress());
    host.append(line(rows.some(row => row.state === 'skipped')
      ? ui('Skipped proposals are still in your inbox.')
      : ui('Review complete. Accepted edits go into the manuscript. Releasing a new version is a separate step.')),
      button(ui('Back to the list'), exit));
  }
  async function read() {
    const row = rows[index], ticket = ++generation;
    const url = 'api/inbox?' + new URLSearchParams({id:row.fid, review:row.tid});
    const dialog = host.closest?.('dialog');
    const active = () => host.isConnected && ticket === generation && (!dialog || dialog.open);
    const skip = () => { row.state = 'skipped'; return next(); };
    const stale = ui('The text or decision changed. Refresh before deciding.');
    function freeze(message) {
      stopChecking();
      ++generation;
      heading(message);
      host.append(button(ui('Refresh this change'), read), button(ui('Skip for now'), skip),
        button(ui('Back to the list'), exit));
    }
    host.replaceChildren(line(ui('Loading…')));
    let item;
    try { item = await api(url); }
    catch {
      if (active()) freeze(ui('This proposal could not be opened.'));
      return;
    }
    if (!active()) return;
    if ('done' in item) {
      row.state = item.done ? 'done' : 'closed';
      return next();
    }
    row.state = 'viewed';
    // The server also checks the exact revision under the save lock.
    watch = new AbortController();
    const {signal} = watch;
    async function checkOnFocus() {
      // A late event from the previous edit must never stop the current watch.
      if (signal.aborted) return;
      if (!active()) return stopChecking();
      try {
        const latest = await api(url);
        if (!signal.aborted && active() && latest.revision !== item.revision) freeze(stale);
      } catch {
        if (!signal.aborted && active()) freeze(ui('This proposal could not be opened.'));
      }
    }
    globalThis.addEventListener?.('focus', checkOnFocus, {signal});
    dialog?.addEventListener('close', stopChecking, {signal});
    // Some browsers support AbortController but ignore the signal option.
    signal.addEventListener('abort', () => {
      globalThis.removeEventListener?.('focus', checkOnFocus);
      dialog?.removeEventListener('close', stopChecking);
    }, {once:true});
    const edits = item.paragraphs.filter(p => p.state === 'open');
    let saving = false;
    async function save(url, data) {
      if (saving || !active() || signal.aborted) return;
      saving = true;
      stopChecking();
      host.replaceChildren(line(ui('Saving…')));
      try {
        await api(url, {id:row.fid, proposal:row.tid, review_revision:item.revision, ...data});
        if (!active()) return;
        if (data.status === 'returned') { row.state = 'done'; return next(); }
        return read();
      } catch (e) {
        if (active()) freeze(e.status === 409 ? stale : e.status === 422 ?
          ui('Check the reason for private details before trying again.') :
          ui('Could not confirm the decision. Refresh before deciding.'));
      }
    }

    function decide(edit, status, reason, sentences) {
      return save('api/changedecide', {status, reason,
        ...(status === 'returned' ? {} : {tids:[edit.id], shown:{[edit.id]:edit.after}}),
        ...(sentences ? {sentences, sentence_revision:item.revision} : {})});
    }

    function show(i) {
      heading(ui`Change ${index + 1} of ${rows.length}` + ' · ' + progress());
      const history = item.previous == null ? ui('History unavailable') :
        item.previous === 0 ? ui('First proposal on this paper') :
        item.previous === 1 ? ui('1 earlier proposal on this paper') :
        ui`${item.previous} earlier proposals on this paper`;
      const target = item.target;
      const meta = el('div', {class:'rq-meta'},
        el('span', {}, el('bdi', {}, row.fid.split('/')[0]), ' · ', ui`Round ${item.sent}`),
        el('span', {class:target?.late ? 'rq-late' : ''}, target ?
          (target.late ? ui('Past target') : ui('Reply by')) + ' ' + target.due + ' · ' + ui`${target.days} days`
          : ui('No response target set')));
      host.append(meta, el('h4', {dir:'auto'}, item.summary),
        el('p', {}, el('bdi', {}, item.author), ' · ', history,
          item.test_account ? ' · ' + ui('Test account') : null, item.ai ? ' · ' + ui('Written with AI') : null));
      if (item.number) host.append(el('a', {target:'_blank', rel:'noopener',
        href:'/edit/en/papers/' + item.slug + '/changes/' + item.number + '/'}, ui('Read the proposal and advice')));
      for (const [number, claim] of item.claims.entries()) {
        host.append(line([claim.state === 'open' ? ui('Unresolved claim') : ui(claim.state), claim.statement,
          claim.evidence === 'needs' ? ui('Evidence needed') : claim.source, claim.source_url, claim.settle]
          .filter(Boolean).join(' · ')));
        for (const edit of claim.edits || []) host.append(line(ui(edit.status) + ' · ' + edit.text));
        if (claim.can_assess) host.append(assessmentForm(el, ui, claim, (verdict, reason) =>
          save('api/claim-assess', {claim:number, verdict, reason})));
      }
      const edit = edits[i];
      const nav = el('div', {class:'rq-nav'}, button(ui('Back to the list'), exit),
        button(ui('Skip for now'), skip, 'S'));
      const actions = el('div', {class:'rq-actions'});
      const keys = {s:skip};
      host.onkeydown = event => {
        if (event.defaultPrevented || event.isComposing || event.repeat || event.ctrlKey || event.metaKey ||
            event.altKey || event.shiftKey || event.target.isContentEditable ||
            event.target.matches('textarea, input, select')) return;
        const run = event.key.length === 1 && keys[event.key.toLowerCase()];
        if (run) { event.preventDefault(); run(); }
      };
      if (!edit) {
        host.append(line(ui('No open edits. Check the unresolved claims before moving on.')), nav);
        return;
      }
      const step = el('div', {class:'rq-step'}, el('strong', {},
        edit.n ? ui`Paragraph ${edit.n}` : ui('Proposed edit'), ' · ', ui`${edits.length} of ${item.paragraphs.length} open`));
      if (edits.length > 1) {
        keys.n = () => show((i + 1) % edits.length);
        step.append(button(ui('Next edit'), keys.n, 'N'));
      }
      host.append(step);
      if (edit.conflict || edit.unplaced) host.append(line(edit.unplaced ? ui('Lost its place.') :
        edit.beside ? ui('Conflict. Accepting adds a paragraph beside the current one.') : ui('Conflict. Compare both wordings.')));
      const before = edit.theirs ?? edit.before, after = edit.mine ?? edit.after;
      const parts = wordParts(before || '', after || '');
      const side = (title, text, cls, type) => el('div', {class:'pside'},
        el('span', {class:'plabel'}, title), text ? el('p', {class:'ptext', dir:'auto'},
          ...parts.map(p => p[type] ? el(p.removed ? 'del' : 'ins', {class:cls}, p.value)
            : p.added || p.removed ? null : p.value)) : line(ui('No text')));
      host.append(el('div', {class:'rq-diff'}, side(ui('Current'), before, 'rm', 'removed'),
        side(ui('Proposed'), after, 'ad', 'added')));
      if (edit.links_before?.length || edit.links_after?.length) {
        host.append(line(ui('Current links') + ' · ' + (edit.links_before?.join(' ') || ui('None'))),
          line(ui('Proposed links') + ' · ' + (edit.links_after?.join(' ') || ui('None'))));
      }

      const form = reviewForm({el, ui, button, edit, decide, canReturn:item.can_return});
      const choice = form.querySelector('select');
      const reason = form.querySelector('textarea');
      function shortcut(key, op) {
        keys[key] = () => {
          choice.value = op;
          choice.onchange();
          reason.focus();
        };
      }
      if (!edit.unplaced) shortcut('a', 'accept');
      if (item.can_return) shortcut('r', 'return');
      shortcut('d', 'decline');
      choice.setAttribute('aria-keyshortcuts', Object.keys(keys).filter(k => 'ard'.includes(k)).join(' ').toUpperCase());
      actions.append(form);
      const navigate = host.onkeydown;
      function bind(current, cancel) {
        host.onkeydown = event => {
          if (event.isComposing || event.repeat || event.defaultPrevented) return;
          if (event.key === 'Escape') { event.preventDefault(); cancel(); }
          else if (event.key === 'Enter' && (event.ctrlKey || event.metaKey)) {
            event.preventDefault();
            current.requestSubmit();
          } else if (current === form && !choice.value && !reason.value) navigate(event);
        };
      }
      bind(form, () => {
        choice.value = reason.value = '';
        choice.onchange();
        form.querySelector('[role=alert]')?.replaceChildren();
        choice.focus();
      });
      if (!edit.unplaced && edit.choices?.length) {
        keys.p = () => {
          const cancel = () => { show(i); host.querySelector('[aria-keyshortcuts="P"]')?.focus(); };
          const part = partialForm({el, ui, button, edit, cancel, decide});
          actions.replaceChildren(part);
          step.querySelector?.('button')?.setAttribute('disabled', '');
          nav.hidden = true;
          bind(part, cancel);
          part.querySelector('input').focus();
        };
        actions.append(button(ui('Accept part'), keys.p, 'P'));
      }
      host.append(actions, nav);
    }
    show(0);
  }
  return read();
}

function reviewForm({el, ui, edit, decide, canReturn}) {
  const actions = {accept:'accepted', return:'returned', decline:'rejected'};
  const message = el('p', {role:'alert'});
  const form = decisionForm(el, ui, {accept:!edit.unplaced, request:!!canReturn,
    submit:(op, why) => decide(edit, actions[op], why)});
  const choice = form.querySelector('select');
  const reason = form.querySelector('textarea');
  const template = el('select', {'aria-label':ui('Reason templates')});
  function update() {
    const suggestions = choice.value === 'return' ? [
      [ui('Source'), ui('Please add a source that supports this claim.')],
      [ui('Clarity'), ui('Please explain this term for a reader new to the topic.')],
      [ui('Scope'), ui('Please send the unrelated change as a separate proposal.')]
    ] : [
      [ui('Evidence'), ui('The cited evidence does not support this wording.')],
      [ui('Clarity'), ui('The current wording makes the distinction clearer.')],
      [ui('Scope'), ui('This goes beyond the scope of this section.')]
    ];
    template.hidden = !['return','decline'].includes(choice.value);
    template.replaceChildren(el('option', {value:''}, ui('Insert a reason…')),
      ...suggestions.map(([name, text]) => el('option', {value:text}, name)));
  }
  choice.onchange = update;
  update();
  template.onchange = () => {
    const value = [reason.value.trim(), template.value].filter(Boolean).join(' ');
    template.value = '';
    if (value.length > 300) message.textContent = ui('Shorten the reason to insert this text.');
    else { reason.value = value; message.textContent = ''; }
    reason.focus();
  };
  form.append(template, message, el('small', {}, ui('The contributor can read this. Leave out private details.')),
    el('small', {class:'rq-hint'}, ui('Ctrl or ⌘ + Enter to confirm · Esc to cancel')));
  return form;
}

function partialForm({el, ui, button, edit, cancel, decide}) {
  const message = el('p', {role:'alert'});
  const form = el('form', {class:'rq-form'}, el('strong', {},
    ui('Check the changes to accept. The others will be declined.')));
  const checks = edit.choices.map(({before, after}) => {
    const input = el('input', {type:'checkbox'});
    form.append(el('label', {class:'rq-choice'}, input, el('span', {},
      before ? el('del', {dir:'auto'}, before) : null, ' ', after ? el('ins', {dir:'auto'}, after) : null)));
    return input;
  });
  const reason = el('textarea', {dir:'auto', maxlength:300, rows:3});
  form.append(el('label', {}, ui(spec.reason), reason),
    el('small', {}, ui('The contributor can read this. Leave out private details.')));
  const submit = el('button', {type:'submit', class:'btn primary', 'aria-keyshortcuts':'Control+Enter Meta+Enter'}, ui(spec.save));
  form.append(message, el('div', {class:'rq-buttons'}, submit, button(ui('Cancel'), cancel)),
    el('small', {class:'rq-hint'}, ui('Ctrl or ⌘ + Enter to confirm · Esc to cancel')));
  form.onsubmit = event => {
    event.preventDefault();
    const indices = checks.flatMap((c, i) => c.checked ? [i] : []);
    if (!indices.length || indices.length === checks.length) {
      message.textContent = ui('Choose some changes to accept and some to decline.');
      checks[0].focus();
      return;
    }
    if (!/[\p{L}\p{N}]/u.test(reason.value)) {
      message.textContent = ui('Give a short reason.');
      reason.focus();
      return;
    }
    submit.disabled = true;
    return decide(edit, 'partial', reason.value.trim(), indices);
  };
  return form;
}

function assessmentForm(el, ui, claim, submit) {
  const choice = el('select', {required:true}, el('option', {value:''}, ui('Choose an evidence verdict')),
    ...(claim.evidence === 'needs'
      ? [el('option', {value:'needs'}, ui('Evidence needed'))]
      : [el('option', {value:'supported'}, ui('The source supports this claim')),
         el('option', {value:'unsupported'}, ui('The source does not support this claim'))]));
  const reason = el('textarea', {dir:'auto', required:true, maxlength:300, rows:3});
  const form = el('form', {class:'rq-form'}, el('label', {}, ui('Evidence'), choice),
    el('label', {}, claim.evidence === 'needs'
      ? ui('What evidence is missing?') : ui('What does the source establish? Include any limits.'), reason),
    el('button', {type:'submit', class:'btn primary'}, ui('Save evidence assessment')));
  form.onsubmit = event => {
    event.preventDefault();
    if (!choice.value) return choice.focus();
    if (!/[\p{L}\p{N}]/u.test(reason.value)) return reason.focus();
    return submit(choice.value, reason.value.trim());
  };
  return form;
}
