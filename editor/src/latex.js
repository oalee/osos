import './latex.css';
import { createLive, wsUrl } from './live.js';
import { createSource } from './source.js';
import { newId } from './critic.js';

const asset = name => new URL('pdfjs/' + name, document.baseURI).href;
const sourceFile = name => /\.(tex|bib|cls|sty)$/.test(name);
const query = values => new URLSearchParams(values).toString();

export async function latexPaper(file, { api, el }) {
  const box = el('dialog', { id: 'tex', lang: 'en', dir: 'ltr', 'aria-label': file.paperTitle || file.root });
  const $ = selector => box.querySelector(selector);
  const main = file.root + '/' + file.latex;
  const project = await api('api/latex?' + query({ id: main, action: 'tree' }));
  const copy = project.reviewable && new URLSearchParams(location.search).get('suggesting') === '1';
  const shared = !copy && project.writable;
  const overlay = copy ? { draft: 'yes' } : {};
  const post = (action, options) => api('api/latex', { id: main, action, ...overlay, ...options });
  let draft = copy && await post('start'), dirty = false, saving, saveTimer;
  const get = (path, values) => api('api/' + path + '?' + query(values));
  const tree = () => get('latex', { id: main, action: 'tree' });
  let id, live, source, files, timer, serial = 0, pdf, hash, page = 1, drawing = 0;
  let switching = false, running = false, rerun = false, synced = false;
  const name = () => id.slice(file.root.length + 1);
  function warn(e) {
    const notice = $('.tex-dialog[open] [role=alert]') || $('#tex-notice');
    notice.textContent = e.message;
  }
  function guard(fn) {
    return async event => {
      $('#tex-notice').textContent = '';
      try { await fn(event); } catch (e) { warn(e); }
    };
  }
  function button(label, fn, attrs = {}) {
    return el('button', { type: 'button', class: 'btn', ...attrs, onclick: guard(fn) }, label);
  }
  function tab(key) {
    box.dataset.tab = key;
    for (const b of box.querySelectorAll('[data-show]')) b.setAttribute('aria-pressed', b.dataset.show === key);
    if (key === 'source') source?.view.requestMeasure();
  }
  function modal(title, ...items) {
    const d = el('dialog', { class: 'tex-dialog', 'aria-label': title },
      el('div', { class: 'tex-row' }, el('strong', {}, title), button('Close', () => d.close())), ...items);
    d.onclose = () => d.remove();
    box.append(d);
    d.showModal();
    return d;
  }
  async function save() {
    if (!shared) {
      if (saving) await saving;
      while (dirty) {
        const text = source.get();
        saving = post('draft', { version: draft.version, name: name(), text });
        try { draft = await saving; } finally { saving = null; }
        dirty = source.get() !== text;
        if (!dirty) $('#tex-save').textContent = 'Saved in your copy';
      }
      return;
    }
    const room = live;
    if (!room?.synced || !await room.flush() || live !== room || room.pending) {
      throw new Error('Save unconfirmed. Keep this tab open until you reconnect.');
    }
  }
  function go(from, to = from) {
    tab('source');
    source.view.dispatch({ selection: { anchor: from, head: to }, scrollIntoView: true });
    source.focus();
  }
  function line(n) {
    const doc = source.view.state.doc;
    const target = doc.line(Math.max(1, Math.min(doc.lines, n)));
    go(target.from, target.to);
  }
  function people() {
    const names = [...live.awareness.getStates().values()].filter(s => s.user);
    $('#tex-people').replaceChildren(...names.map(({ user }) =>
      el('span', {}, el('i', { style: 'background:' + (/^#[\da-f]{6}$/i.test(user.color) ? user.color : 'var(--accent)') }), user.name)));
  }
  async function open(path, target) {
    if (switching) return;
    if (source && name() === path) return target ? line(target) : tab('source');
    switching = true;
    try {
      if (dirty || live?.pending || live?.synced) await save();
      const next = file.root + '/' + path;
      const info = shared ? await get('collab/auth', { id: next })
        : await get('latex', { id: main, action: 'source', name: path, ...overlay });
      if (live?.pending || dirty) await save();
      source?.view.destroy();
      live?.destroy();
      source = null;
      synced = false;
      id = next;
      $('#tex-filename').textContent = path;
      history.replaceState(null, '', '#' + encodeURIComponent(id));
      $('#tex-save').textContent = 'Connecting…';
      $('#tex-source').replaceChildren();
      tab('source');
      showTree();
      if (!shared) {
        const editable = copy && path.endsWith('.tex');
        $('#tex-save').textContent = editable ? 'Saved in your copy' : 'Read only';
        source = createSource($('#tex-source'), { tex: true, initial: info.text, readOnly: !editable, onChange: () => {
          if (!synced || !editable) return;
          dirty = true;
          $('#tex-save').textContent = 'Saving…';
          clearTimeout(saveTimer);
          saveTimer = setTimeout(guard(save), 600);
          schedule();
        } });
        synced = true;
        if (target) line(target);
        if (!pdf) schedule(0);
        return;
      }
      const room = createLive({ id, url: wsUrl(id, info.port), user: info,
        onState(state) {
          if (live !== room) return;
          if (state === 'synced') {
            if (!source) {
              source = createSource($('#tex-source'), { tex: true, onChange: () => { if (synced) schedule(); } });
              source.bind(room);
              if (target) line(target);
              room.awareness.on('change', people);
              people();
            }
            synced = true;
            $('#tex-save').textContent = 'Live · Saved';
            if (!pdf) schedule(0);
          } else if (state === 'reset') {
            source?.bind(room);
            room.awareness.on('change', people);
            people();
          } else {
            $('#tex-save').textContent = 'Waiting for connection';
          }
        },
        onSave(state) {
          if (live === room) $('#tex-save').textContent = state === 'saved' ? 'Live · Saved' :
            state === 'retry' ? 'Retrying save…' : 'Saving…';
        },
        onMessage(msg) {
          if (live === room && msg.type === 'banner') warn(new Error(msg.text));
        }
      });
      live = room;
    } finally { switching = false; }
  }

  function showTree() {
    const list = $('#tex-tree');
    list.replaceChildren();
    const folders = new Map([['', list]]);
    for (const path of files) {
      const parts = path.split('/');
      const leaf = parts.pop();
      let parent = '', node = list;
      for (const part of parts) {
        parent += part + '/';
        if (!folders.has(parent)) {
          const folder = el('details', { open: true }, el('summary', {}, part));
          node.append(folder);
          folders.set(parent, folder);
        }
        node = folders.get(parent);
      }
      const text = sourceFile(path);
      node.append(el('div', { class: 'tex-file' + (name() === path ? ' selected' : '') },
        text ? button(leaf, () => open(path), { title: path }) : el('span', { title: path }, leaf),
        !shared || path === file.latex ? null : button('✎', () => fileForm(path), { 'aria-label': 'Rename ' + path })));
    }
  }
  function fileForm(old, upload) {
    const action = upload ? 'upload' : old ? 'rename' : 'add';
    const title = upload ? 'Upload image' : old ? 'Rename file' : 'Add file';
    const input = el('input', { type: 'text', 'aria-label': 'File path', value: old || (upload ? 'figures/' + upload.name : ''),
      placeholder: 'sections/method.tex' });
    const error = el('div', { role: 'alert' });
    const submit = button(title, async () => {
      const path = input.value.trim();
      submit.disabled = true;
      try {
        await save();
        const data = upload && await new Promise((resolve, reject) => {
          const reader = new FileReader();
          reader.onload = () => resolve(reader.result.split(',')[1]);
          reader.onerror = reject;
          reader.readAsDataURL(upload);
        });
        await post(action, { name: path, old, data });
        d.close();
        files = (await tree()).files;
        showTree();
        if (old === name()) {
          live.destroy();
          live = null;
        }
        if (sourceFile(path)) await open(path);
        schedule();
      } catch (e) { error.textContent = e.message; if (!d.open) warn(e); }
      finally { submit.disabled = false; }
    }, { class: 'btn primary' });
    const d = modal(title, el('p', {}, upload ? 'PNG or JPEG up to 5 MB.' :
      'Use / to create folders. Choose .tex, .bib, .cls or .sty.'), input, error, submit);
    input.onkeydown = e => { if (e.key === 'Enter') submit.click(); };
    input.focus();
  }

  function schedule(delay = 2400) {
    serial++;
    clearTimeout(timer);
    timer = setTimeout(guard(compile), delay);
  }
  async function compile() {
    if (running) { rerun = true; return; }
    const turn = serial;
    running = true;
    $('#tex-progress').textContent = 'Compiling…';
    try {
      await save();
      const result = await post('compile');
      if (turn !== serial) return;
      if (result.error) {
        const { file, line, message } = result.error;
        $('#tex-error').replaceChildren(el('span', {}, message), button(file + ' · line ' + line, () => open(file, line)));
        $('#tex-progress').textContent = pdf ? 'Previous PDF' : 'Check source';
        hash = result.hash;
        return;
      }
      const pdfjs = await import(asset('pdf.min.mjs'));
      pdfjs.GlobalWorkerOptions.workerSrc = asset('pdf.worker.min.mjs');
      const r = await fetch('api/latex?' + query({ id: main, action: 'pdf', hash: result.hash, ...overlay }));
      if (r.status === 409) { schedule(); return; }
      if (!r.ok) throw new Error('The PDF could not be opened.');
      const next = await pdfjs.getDocument({ data: await r.arrayBuffer(), isEvalSupported: false }).promise;
      if (turn !== serial) { next.destroy(); return; }
      pdf?.destroy();
      pdf = next;
      hash = result.hash;
      $('#tex-error').replaceChildren();
      await render(Math.min(page, pdf.numPages));
      $('#tex-progress').textContent = 'Up to date';
    } catch (e) {
      $('#tex-progress').textContent = 'Retry';
      throw e;
    } finally {
      running = false;
      if (rerun) { rerun = false; schedule(0); }
    }
  }
  async function render(number, spot) {
    if (!pdf || number < 1 || number > pdf.numPages) return;
    const turn = ++drawing;
    const sheet = await pdf.getPage(number);
    const natural = sheet.getViewport({ scale: 1 });
    const viewport = sheet.getViewport({ scale: Math.min(3, 1800 / Math.max(natural.width, natural.height)) });
    const canvas = el('canvas', { width: Math.ceil(viewport.width), height: Math.ceil(viewport.height),
      title: 'Click text to find it in the source', 'aria-label': 'PDF page ' + number });
    await sheet.render({ canvasContext: canvas.getContext('2d'), viewport }).promise;
    if (turn !== drawing) return;
    page = number;
    $('#tex-page').textContent = page + ' / ' + pdf.numPages;
    $('#tex-prev').disabled = page === 1;
    $('#tex-next').disabled = page === pdf.numPages;
    const paper = $('#tex-paper');
    paper.replaceChildren(canvas);
    canvas.onclick = guard(async event => {
      const rect = canvas.getBoundingClientRect();
      const point = await post('sync', { hash, page, x: (event.clientX - rect.left) * natural.width / rect.width,
        y: (event.clientY - rect.top) * natural.height / rect.height });
      if (sourceFile(point.file)) await open(point.file, point.line);
    });
    if (spot) {
      const mark = el('div', { id: 'tex-spot' });
      mark.style.top = spot.y * 100 / natural.height + '%';
      mark.style.left = spot.x * 100 / natural.width + '%';
      paper.append(mark);
      mark.scrollIntoView({ block: 'center' });
      setTimeout(() => mark.remove(), 6000);
    }
  }
  async function findPDF() {
    if (!pdf || $('#tex-error').childElementCount) throw new Error('Compile the paper first.');
    const loc = source.view.state.doc.lineAt(source.selection().from);
    const point = await post('sync', { hash, file: name(), line: loc.number });
    tab('pdf');
    await render(point.page, point);
  }

  async function comments(compose = false) {
    if (!source) throw new Error('Wait for the source to connect.');
    const current = id;
    const range = source.selection();
    const quote = source.get().slice(range.from, range.to);
    const startAt = [...source.get().slice(0, range.from)].length;
    if (compose && !quote) throw new Error('Select text in the source to comment on it.');
    if (compose && [...quote].length > 600) throw new Error('Select up to 600 characters.');
    await save();
    const wrap = el('div', {});
    const d = modal('Comments', el('p', {}, copy && compose ?
      'Send the selected words and your comment to the paper’s authors and reviewers now. The rest of your copy stays private.' :
      'Shared with the paper’s authors and reviewers.'), wrap);
    async function send(data) {
      const result = await api('api/thread', { ...data, id: current });
      paint(result.threads);
    }
    function form(tid) {
      const input = el('textarea', { rows: 3, 'aria-label': tid ? 'Reply' : 'Comment', placeholder: tid ? 'Reply…' : 'Write a comment…' });
      const error = el('div', { role: 'alert' });
      const submit = button(tid ? 'Reply' : copy ? 'Share words and comment' : 'Send comment', async () => {
        submit.disabled = true;
        try {
          await send({ text: input.value, ...(tid ? { action: 'reply', tid } :
            { action: 'new', tid: newId('c'), quote, startAt, draft_version: copy ? draft.version : undefined }) });
        } catch (e) { error.textContent = e.message; submit.disabled = false; }
      }, { class: 'btn primary' });
      return el('div', {}, input, error, submit);
    }
    function paint(threads) {
      wrap.replaceChildren();
      for (const t of threads.filter(t => t.status !== 'withdrawn')) {
        const resolved = t.status === 'resolved';
        const jump = button(t.quote, () => {
          const index = [...source.get()].slice(0, t.startAt).join('').length;
          if (!source.get().startsWith(t.quote, index)) throw new Error('The source has changed. Reopen Comments.');
          d.close();
          go(index, index + t.quote.length);
        }, { class: 'tex-quote', disabled: !t.anchored });
        wrap.append(el('article', {}, jump, t.anchored ? '' : t.shared_quote ? 'From a suggested change' : 'On an earlier version',
          ...t.messages.map(m => el('p', {}, el('b', {}, m.who), ' · ', m.text)),
          resolved ? 'Resolved' : form(t.id),
          resolved || !project.writable ? null : button('Resolve', () => send({ action: 'resolve', tid: t.id }))));
      }
      if (!wrap.childElementCount) wrap.textContent = 'Select source text and choose Comment to start a conversation.';
    }
    if (compose) {
      wrap.append(el('blockquote', {}, quote), form());
      wrap.querySelector('textarea').focus();
    } else paint((await get('poll', { id })).threads);
  }

  async function versions() {
    await save();
    const commits = (await get('history', { id })).commits;
    const select = label => el('select', { 'aria-label': label }, ...commits.map((c, i) =>
      el('option', { value: c.hash }, (commits.length - i) + ' · ' + c.author + ' · ' + new Date(c.date).toLocaleString())));
    const before = select('Earlier save'), after = select('Later save'), result = el('div', {});
    before.selectedIndex = Math.min(1, commits.length - 1);
    async function compare() {
      const { changes } = await get('diff', { id, base: before.value, rev: after.value });
      result.replaceChildren(...changes.flatMap(c => [
        ...(c.before ? [el('pre', { class: 'tex-del' }, '− ' + c.before)] : []),
        ...(c.after ? [el('pre', { class: 'tex-add' }, '+ ' + c.after)] : [])]));
      if (!changes.length) result.textContent = 'No differences.';
    }
    async function blame() {
      const { paragraphs } = await get('blame', { id });
      result.replaceChildren(...paragraphs.map(p => el('article', {}, el('b', {}, p.author), ' · Line ' + p.n + ' · ' + p.date, el('pre', {}, p.text))));
    }
    modal('History · ' + name(), el('label', {}, 'From ', before), el('label', {}, 'To ', after),
      button('Compare', compare), button('Who wrote this?', blame), result);
    await compare();
  }

  function navigateCopy(enabled) {
    const url = new URL(location.href);
    if (enabled) url.searchParams.set('suggesting', '1');
    else url.searchParams.delete('suggesting');
    location.assign(url);
  }
  async function switchMode() {
    await save();
    navigateCopy(!copy);
  }
  function address(slug, number) {
    return 'en/papers/' + slug + '/changes/' + number + '/';
  }
  async function proposals() {
    await save();
    const { slug, items } = await get('latex', { id: main, action: 'proposals' });
    const list = el('div', {});
    const statuses = { open: 'Waiting for review', returned: 'Changes requested', partial: 'Accepted in part',
      accepted: 'Accepted', declined: 'Declined' };
    let count = 0;
    const more = button('Show more', paint);
    function paint() {
      for (const item of items.slice(count, count + 12)) {
        list.append(el('article', {}, el('a', { href: address(slug, item.number) },
          'Proposal ' + item.number + ' · ' + item.title),
          el('div', {}, statuses[item.status] + (item.mine ? ' · Yours' : ''))));
      }
      count += 12;
      more.hidden = count >= items.length;
    }
    paint();
    modal('Proposals', items.length ? list : 'No proposals yet. Choose Suggesting to prepare a change.', more);
  }
  async function sendProposal() {
    await save();
    const title = el('input', { type: 'text', maxlength: 120, 'aria-label': 'Proposal title' });
    const summary = el('textarea', { rows: 4, maxlength: 2000, 'aria-label': 'Why this change helps' });
    const status = el('p', { role: 'status' });
    const submit = button('Send proposal', async () => {
      submit.disabled = true;
      status.textContent = 'Checking privacy, citations and both PDFs…';
      try {
        await save();
        const result = await post('propose', { version: draft.version, title: title.value, summary: summary.value });
        location.assign(address(result.slug, result.number));
      } finally { submit.disabled = false; status.textContent = ''; }
    }, { class: 'btn primary' });
    modal('Propose a change', el('p', {}, 'The author can accept each paragraph separately. Your copy stays private.'),
      el('label', {}, 'Proposal title', title), el('label', {}, 'What changed and why does it help?', summary),
      el('div', { role: 'alert' }), status, submit);
    title.focus();
  }
  const modes = project.reviewable && el('div', { id: 'tex-modes' },
    copy ? el('strong', {}, 'Suggesting') : button('Suggesting', switchMode),
    copy ? button('Shared paper', switchMode) : button(project.hasCopy ? 'Your copy' : 'Make your copy', switchMode),
    button('Proposals', proposals), copy ? button('Propose', sendProposal, { class: 'btn primary' }) : null);
  const upload = el('input', { type: 'file', hidden: true, accept: 'image/png,image/jpeg', onchange: guard(() => {
    const image = upload.files[0];
    upload.value = '';
    if (!image) return;
    if (image.size > 5000000) throw new Error('Choose an image up to 5 MB.');
    fileForm(null, image);
  }) });
  box.append(
    el('header', {}, button('‹ Papers', async () => { if (dirty || live?.pending) await save(); history.replaceState(null, '', './#files'); location.reload(); }),
      el('strong', {}, file.paperTitle || file.root), el('div', { id: 'tex-people' }), el('span', { id: 'tex-save', role: 'status' }),
      button('Comments', () => comments()), button('History', versions), modes || null),
    el('div', { id: 'tex-notice', role: 'alert' }), el('div', { id: 'tex-error', role: 'alert' }),
    el('div', { id: 'tex-grid' },
      el('aside', { id: 'tex-files' }, el('div', { class: 'tex-row' }, el('strong', {}, 'Files'),
        shared ? button('+ Add file', () => fileForm()) : null), el('div', { id: 'tex-tree' }), upload,
        shared ? button('Upload image', () => upload.click()) : null),
      el('section', { id: 'tex-code' },
        el('div', { class: 'tex-row' }, el('strong', {}, 'Source'), el('span', { id: 'tex-filename' }),
          button('Comment', () => comments(true)), button('Find in PDF', findPDF)),
        el('div', { id: 'tex-source' })),
      el('section', { id: 'tex-pdf' },
        el('div', { class: 'tex-row' }, el('strong', {}, 'PDF'),
          button('‹', () => render(page - 1), { id: 'tex-prev', 'aria-label': 'Previous page', disabled: true }),
          el('span', { id: 'tex-page' }), button('›', () => render(page + 1), { id: 'tex-next', 'aria-label': 'Next page', disabled: true }),
          button('Zoom', e => {
            const zoom = $('#tex-paper').classList.toggle('zoom');
            e.currentTarget.textContent = zoom ? 'Fit' : 'Zoom';
          }, { id: 'tex-zoom' }),
          el('span', { id: 'tex-progress', role: 'status' }), button('Compile', () => schedule(0), { class: 'btn primary' })),
        el('div', { id: 'tex-scroll' }, el('div', { id: 'tex-paper' })))),
    el('nav', { 'aria-label': 'Paper views' }, ...['Files', 'Source', 'PDF'].map(title =>
      button(title, () => tab(title.toLowerCase()), { 'data-show': title.toLowerCase() }))));
  box.addEventListener('keydown', e => {
    e.stopPropagation();
    if (e.metaKey || e.ctrlKey) {
      if (e.key === 'Enter') { e.preventDefault(); schedule(0); }
      if (e.key === 's') { e.preventDefault(); guard(save)(); }
    }
  });
  box.oncancel = e => e.preventDefault();
  window.addEventListener('beforeunload', e => { if (dirty || live?.pending) { e.preventDefault(); e.returnValue = ''; } });
  files = project.files;
  if (draft.stale) {
    box.querySelector('header').after(el('div', { class: 'tex-row' },
      'The paper changed. Keep any wording you need before replacing your copy.',
      button('Replace my copy', async () => {
        if (!confirm('Replace your draft with the current paper?')) return;
        await save();
        await post('start', { version: draft.version, reset: true });
        location.reload();
      })));
  }
  document.body.append(box);
  box.showModal();
  await guard(() => open(file.path))();
  // A co-author in another file has a different room. Check the project too.
  setInterval(async () => {
    try {
      if (document.hidden || running || !source || !live?.synced || live.pending || !hash) return;
      const next = await tree();
      if (files.join() !== next.files.join()) { files = next.files; showTree(); }
      if (hash !== next.hash) schedule(0);
    } catch (e) { warn(e); }
  }, 7000);
  return true;
}
