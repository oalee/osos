import './style.css';
import { createRich, collectItems, resolveSuggestion, setCommentText, removeComment, addComment } from './rich.js';
import { createSource, renderPreview } from './source.js';
import { findCritic, resolveItem, replyTo, markupFor, splitComment, parseComment, COMMENT_SEP, cleanComment } from './critic.js';
import { ctx as renderCtx } from './render.js';
import { diffWordsWithSpace as diffWords, diffLines } from 'diff';

const $ = (s, r = document) => r.querySelector(s);
const el = (tag, attrs = {}, ...kids) => {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) { if (k === 'class') e.className = v; else if (k.startsWith('on')) e.addEventListener(k.slice(2), v); else if (v !== false && v != null) e.setAttribute(k, v === true ? '' : v); }
  for (const c of kids.flat()) if (c != null) e.append(c.nodeType ? c : document.createTextNode(c));
  return e;
};
const S = {
  files: [], id: null, version: null, saved: '', dirty: false, view: localStorage.getItem('osos-editor-view') || 'rich',
  name: localStorage.getItem('osos-editor-name') || '', baseText: '', suggesting: false, uncommitted: false,
};

async function api(path, body) {
  const opt = body ? { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-OSOS-Editor': '1' }, body: JSON.stringify(body) } : {};
  const r = await fetch(path, opt);
  const j = await r.json().catch(() => ({}));
  if (!r.ok) { const e = new Error(j.error || r.statusText); e.status = r.status; e.data = j; throw e; }
  return j;
}
function toast(msg, kind = '') {
  const t = $('#toast'); t.textContent = msg; t.className = 'show ' + kind;
  clearTimeout(toast.t); toast.t = setTimeout(() => (t.className = ''), 4200);
}
const status = (m) => ($('#status-text').textContent = m);
const fmtDate = (iso) => { try { return new Date(iso).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' }); } catch { return iso; } };

// ---- editors ----------------------------------------------------------------------------------------------
const rich = createRich($('#rich'), { onChange: () => { setDirty(true); queueRichMargin(); }, onSelect: () => { updateToolbar(); queueRichMargin(true); } });
let previewTimer = null;
const source = createSource($('#cm'), {
  onChange: () => { if (!source.silent) setDirty(source.get() !== S.saved); clearTimeout(previewTimer); previewTimer = setTimeout(refreshPreview, 160); },
  onSelect: () => {},
});

function setDirty(d) {
  S.dirty = d;
  $('#btn-save').disabled = !S.id;
  $('#btn-save').textContent = d ? 'Save' : 'Save';
  $('#btn-save').classList.toggle('dirty', d);
  if (S.id) status(d ? 'Unsaved changes' : status.last || 'No changes');
}
const getText = () => (S.view === 'rich' ? rich.commit() : source.get());

// ---- margin ----------------------------------------------------------------------------------------------
function layoutMargin(margin, wrap, entries) {
  margin.replaceChildren();
  const base = wrap.getBoundingClientRect().top;
  let y = 0;
  entries.sort((a, b) => a.top - b.top);
  for (const e of entries) {
    margin.append(e.card);
    const top = Math.max(e.top - base, y);
    e.card.style.top = top + 'px';
    y = top + e.card.offsetHeight + 8;
  }
  wrap.style.minHeight = y + 40 + 'px';
}
function commentCard(text, { onReply, onResolve, onFocus, active }) {
  const parts = splitComment(text).map(parseComment);
  const card = el('div', { class: 'card comment' + (active ? ' active' : ''), onclick: () => onFocus && onFocus() });
  parts.forEach((p, i) => card.append(el('div', { class: 'msg' }, p.who ? el('b', {}, p.who) : null, el('span', {}, p.body))));
  const reply = el('div', { class: 'reply' });
  const input = el('input', { type: 'text', placeholder: 'Reply', 'aria-label': 'Reply' });
  const send = el('button', { class: 'btn small', onclick: (ev) => { ev.stopPropagation(); if (input.value.trim()) onReply(input.value.trim()); } }, 'Reply');
  input.addEventListener('keydown', (e) => { if (e.key === 'Enter' && input.value.trim()) onReply(input.value.trim()); });
  input.addEventListener('click', (e) => e.stopPropagation());
  reply.append(input, send, el('button', { class: 'btn small ghost', title: 'Remove this comment, keep the text', onclick: (ev) => { ev.stopPropagation(); onResolve(); } }, 'Resolve'));
  card.append(reply);
  return card;
}
function suggestCard({ add, del, onAccept, onReject, onFocus }) {
  const card = el('div', { class: 'card suggest', onclick: () => onFocus && onFocus() });
  let head = 'Suggested change';
  const body = el('div', { class: 'sgbody' });
  if (del && add) { head = 'Suggested replacement'; body.append(el('del', {}, del), ' ', el('span', { class: 'arrow' }, 'becomes'), ' ', el('ins', {}, add)); }
  else if (add) { head = 'Suggested addition'; body.append(el('ins', {}, add)); }
  else { head = 'Suggested deletion'; body.append(el('del', {}, del)); }
  card.append(el('div', { class: 'sghead' }, head), body, el('div', { class: 'row' },
    el('button', { class: 'btn small primary', onclick: (e) => { e.stopPropagation(); onAccept(); } }, 'Accept'),
    el('button', { class: 'btn small', onclick: (e) => { e.stopPropagation(); onReject(); } }, 'Reject')));
  return card;
}
const short = (s, n = 140) => (s.length > n ? s.slice(0, n - 1) + '…' : s);

let richRaf = 0;
function queueRichMargin() { cancelAnimationFrame(richRaf); richRaf = requestAnimationFrame(renderRichMargin); }
function renderRichMargin() {
  if (S.view !== 'rich') return;
  const ed = rich.editor, view = ed.view;
  const sel = ed.state.selection;
  const entries = collectItems(ed).map((it) => {
    let top;
    try { top = view.coordsAtPos(it.from).top; } catch { top = 0; }
    const focus = () => ed.chain().focus().setTextSelection(it.point ? it.from : { from: it.from, to: it.to }).run();
    let card;
    if (it.kind === 'comment') {
      const active = sel.from >= it.from && sel.from <= it.to;
      card = commentCard(it.text, {
        active, onFocus: focus,
        onReply: (r) => setCommentText(ed, it, it.text + COMMENT_SEP + cleanComment(S.name + ': ' + r)),
        onResolve: () => removeComment(ed, it),
      });
    } else {
      card = suggestCard({ add: short(it.add), del: short(it.del), onFocus: focus,
        onAccept: () => resolveSuggestion(ed, it, 'accept'), onReject: () => resolveSuggestion(ed, it, 'reject') });
    }
    return { top, card };
  });
  layoutMargin($('#rich-margin'), $('#rich-wrap'), entries);
}
window.addEventListener('resize', () => { queueRichMargin(); queuePreviewMargin(); });
document.addEventListener('load', () => { queueRichMargin(); queuePreviewMargin(); }, true);

function queuePreviewMargin() { requestAnimationFrame(renderPreviewMargin); }
function refreshPreview() {
  if (S.view !== 'source') return;
  $('#preview').innerHTML = renderPreview(source.get());
  renderPreviewMargin();
}
function applySource(newText) {
  const c = source.view.state.selection.main.head;
  source.replace(newText, c);
}
function renderPreviewMargin() {
  if (S.view !== 'source') return;
  const text = source.get();
  const items = findCritic(text);
  const wrap = $('#preview-wrap');
  const entries = [];
  const pos = (i) => { const n = $('#preview').querySelector(`[data-ci="${i}"]`); return n ? n.getBoundingClientRect().top : 0; };
  const nameOf = () => S.name;
  const seenSub = new Set();
  for (const it of items) {
    const top = pos(it.index);
    if (it.type === 'hl' || it.type === 'cmt') {
      const t = it.comments.join(COMMENT_SEP);
      entries.push({ top, card: commentCard(t, {
        onReply: (r) => applySource(replyTo(text, it.index, nameOf() + ': ' + r)),
        onResolve: () => applySource(resolveItem(text, it.index, 'accept')),
        onFocus: () => { source.view.dispatch({ selection: { anchor: it.start }, scrollIntoView: true }); },
      }) });
    } else {
      const add = it.type === 'add' ? it.text : it.type === 'sub' ? it.new : '';
      const del = it.type === 'del' ? it.text : it.type === 'sub' ? it.old : '';
      entries.push({ top, card: suggestCard({ add: short(add), del: short(del),
        onFocus: () => { source.view.dispatch({ selection: { anchor: it.start }, scrollIntoView: true }); },
        onAccept: () => applySource(resolveItem(text, it.index, 'accept')),
        onReject: () => applySource(resolveItem(text, it.index, 'reject')) }) });
    }
  }
  void seenSub;
  layoutMargin($('#preview-margin'), wrap, entries);
}
// keep the preview roughly in step with the editor
$('#cm').addEventListener('scroll', () => {}, true);
(() => {
  const sc = $('#cm .cm-scroller');
  sc && sc.addEventListener('scroll', () => {
    const p = $('#preview-scroll');
    const r = sc.scrollTop / Math.max(1, sc.scrollHeight - sc.clientHeight);
    p.scrollTop = r * (p.scrollHeight - p.clientHeight);
  });
})();

// ---- toolbar ----------------------------------------------------------------------------------------------
function composer({ title, placeholder, submit, value = '', multiline = true }) {
  closeModal();
  const input = multiline ? el('textarea', { rows: 3, placeholder }) : el('input', { type: 'text', placeholder });
  input.value = value;
  const go = () => { const v = input.value.trim(); if (!v) return; closeModal(); submit(v); };
  input.addEventListener('keydown', (e) => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey || !multiline)) { e.preventDefault(); go(); } if (e.key === 'Escape') closeModal(); });
  const box = el('div', { class: 'modal small', role: 'dialog', 'aria-label': title }, el('h3', {}, title), input,
    el('div', { class: 'row end' }, el('button', { class: 'btn ghost', onclick: closeModal }, 'Cancel'), el('button', { class: 'btn primary', onclick: go }, 'Add')));
  showModal(box); input.focus();
}
function showModal(box, wide) {
  const root = $('#modal-root'); root.replaceChildren(el('div', { class: 'overlay', onmousedown: (e) => { if (e.target.classList.contains('overlay') && !box.dataset.sticky) closeModal(); } }, box));
  root.className = 'on';
}
function closeModal() { $('#modal-root').replaceChildren(); $('#modal-root').className = ''; }

function btn(label, title, fn, cls = '') { return el('button', { class: 'tb ' + cls, title, onmousedown: (e) => e.preventDefault(), onclick: fn }, label); }
function buildToolbar() {
  const tb = $('#toolbar'); tb.replaceChildren();
  if (!S.id) return;
  if (S.view === 'rich') {
    const ed = rich.editor, c = () => ed.chain().focus();
    tb.append(
      btn('B', 'Bold', () => c().toggleBold().run(), 'b'), btn('I', 'Italic', () => c().toggleItalic().run(), 'i'),
      el('span', { class: 'sep' }),
      btn('Heading 1', 'Heading 1', () => c().toggleHeading({ level: 1 }).run()), btn('Heading 2', 'Heading 2', () => c().toggleHeading({ level: 2 }).run()),
      btn('Text', 'Normal paragraph', () => c().setParagraph().run()),
      el('span', { class: 'sep' }),
      btn('Bullets', 'Bulleted list', () => c().toggleBulletList().run()), btn('Numbers', 'Numbered list', () => c().toggleOrderedList().run()), btn('Quote', 'Quote', () => c().toggleBlockquote().run()),
      el('span', { class: 'sep' }),
      btn('Comment', 'Select some text, then add a comment', () => composer({ title: 'Add a comment', placeholder: 'Write your comment', submit: (t) => addComment(ed, S.name + ': ' + t) }), 'accent'),
      el('span', { class: 'grow' }),
      el('div', { class: 'seg mode', id: 'mode-switch', title: 'Editing changes the text. Suggesting records your changes so the author can accept or reject them.' },
        el('button', { 'data-mode': 'edit', class: S.suggesting ? '' : 'on', onclick: () => setSuggesting(false) }, 'Editing'),
        el('button', { 'data-mode': 'suggest', class: S.suggesting ? 'on' : '', onclick: () => setSuggesting(true) }, 'Suggesting')));
  } else {
    const cmSel = () => source.selection();
    const act = (kind, ask) => {
      const { from, to } = cmSel(); const sel = source.get().slice(from, to);
      const apply = (extra) => { source.view.dispatch({ changes: { from, to, insert: markupFor(kind, sel, extra) } }); source.focus(); };
      if (kind === 'delete') return apply();
      if (kind !== 'comment' && kind !== 'insert' && !sel) return toast('Select the text to replace first.');
      composer({ title: ask.title, placeholder: ask.ph, value: kind === 'replace' ? '' : '', submit: (t) => apply(kind === 'comment' ? S.name + ': ' + t : t) });
    };
    tb.append(
      btn('Comment', 'Select text, then comment on it', () => act('comment', { title: 'Add a comment', ph: 'Write your comment' }), 'accent'),
      btn('Suggest deletion', 'Mark the selected text for deletion', () => { const { from, to } = cmSel(); if (from === to) return toast('Select the text to delete first.'); act('delete'); }),
      btn('Suggest replacement', 'Propose new wording for the selected text', () => act('replace', { title: 'Suggest replacement', ph: 'The new wording' })),
      btn('Suggest insertion', 'Propose text to add at the cursor', () => act('insert', { title: 'Suggest an addition', ph: 'The text to add' })),
      el('span', { class: 'grow' }),
      el('span', { class: 'hint' }, 'Comments and suggestions are written into the file as CriticMarkup.'));
  }
}
function updateToolbar() {
  if (S.view !== 'rich') return;
  const ed = rich.editor;
  const map = { B: 'bold', I: 'italic' };
  document.querySelectorAll('#toolbar .tb.b,#toolbar .tb.i').forEach((b) => b.classList.toggle('on', ed.isActive(b.classList.contains('b') ? 'bold' : 'italic')));
}
function setSuggesting(v) {
  S.suggesting = v; rich.setSuggesting(v);
  document.querySelectorAll('#mode-switch button').forEach((b) => b.classList.toggle('on', (b.dataset.mode === 'suggest') === v));
  $('#pane-rich').classList.toggle('suggesting', v);
  status(v ? 'Suggesting: your typing and deleting are recorded as suggestions' : 'Editing');
  rich.editor.commands.focus();
}

// ---- views ------------------------------------------------------------------------------------------------
function showPane(name) {
  document.querySelectorAll('.pane').forEach((p) => p.classList.toggle('on', p.id === 'pane-' + name));
}
function enterView(v, text) {
  S.view = v; localStorage.setItem('osos-editor-view', v);
  document.querySelectorAll('#view-switch button').forEach((b) => b.classList.toggle('on', b.dataset.view === v));
  if (!S.id) { showPane('empty'); return; }
  if (v === 'rich') {
    showPane('rich');
    const ok = rich.load(text);
    if (!ok) toast('This file has unusual structure. Rich text may reformat parts you change; Source is safest.', 'warn');
    $('#status-hint').textContent = 'Rich text keeps front matter, equations and MyST blocks exactly as written.';
    queueRichMargin();
  } else {
    showPane('source');
    source.silent = true; source.set(text); source.silent = false;
    $('#status-hint').textContent = 'Source view: edit Markdown on the left, live preview on the right.';
    refreshPreview();
  }
  buildToolbar();
}
function switchView(v) {
  if (v === S.view && $('#pane-' + v).classList.contains('on')) return;
  if (!S.id) { S.view = v; document.querySelectorAll('#view-switch button').forEach((b) => b.classList.toggle('on', b.dataset.view === v)); return; }
  const text = S.view && $('#pane-history').classList.contains('on') ? S.pending : getText();
  const changed = text !== S.saved;
  enterView(v, text);
  setDirty(changed);
}
document.querySelectorAll('#view-switch button').forEach((b) => b.addEventListener('click', () => switchView(b.dataset.view)));

// ---- files ------------------------------------------------------------------------------------------------
async function loadFiles() {
  const j = await api('/api/files');
  S.files = j.files; renderFiles();
}
function renderFiles() {
  const q = $('#file-q').value.trim().toLowerCase();
  const box = $('#file-list'); box.replaceChildren();
  const roots = {};
  S.files.filter((f) => !q || f.id.toLowerCase().includes(q)).forEach((f) => (roots[f.root] ||= []).push(f));
  for (const [root, fs] of Object.entries(roots)) {
    box.append(el('div', { class: 'root' }, root));
    for (const f of fs) {
      const parts = f.path.split('/'); const name = parts.pop();
      box.append(el('button', { class: 'file' + (f.id === S.id ? ' on' : ''), title: f.path, onclick: () => openFile(f.id) },
        el('span', { class: 'fname' }, name), parts.length ? el('span', { class: 'fdir' }, parts.join('/')) : null));
    }
  }
  if (!Object.keys(roots).length) box.append(el('div', { class: 'none' }, 'No files found.'));
}
$('#file-q').addEventListener('input', renderFiles);
$('#btn-files').addEventListener('click', () => document.body.classList.toggle('nofiles'));

async function openFile(id) {
  if (S.dirty && !confirm('You have unsaved changes. Open another file anyway?')) return;
  try {
    const f = await api('/api/file?id=' + encodeURIComponent(id));
    renderCtx.fileId = id;
    try { const b = await api('/api/bib?id=' + encodeURIComponent(id)); renderCtx.bib = b.entries; renderCtx.bibFiles = b.files; } catch { renderCtx.bib = {}; renderCtx.bibFiles = []; }
    S.id = id; S.version = f.version; S.saved = f.text; S.baseText = f.text; S.uncommitted = f.uncommitted;
    const parts = id.split('/');
    $('#title-name').textContent = parts[parts.length - 1];
    $('#title-path').textContent = parts.slice(0, -1).join(' / ') + (f.repo ? '  ·  Git: ' + f.repo : '  ·  not in Git');
    $('#btn-history').disabled = !f.git;
    status.last = f.last ? `Last saved by ${f.last.author}, ${fmtDate(f.last.date)}` : 'Opened';
    enterView(S.view, f.text);
    setDirty(false); status(status.last);
    if (f.uncommitted) toast('This file already had changes in Git that are not committed. Saving will include them.', 'warn');
    renderFiles();
    if (history.replaceState) history.replaceState(null, '', '#' + encodeURIComponent(id));
  } catch (e) { toast(e.message, 'err'); }
}

// ---- save + merge -----------------------------------------------------------------------------------------
async function save(force = false, textOverride = null) {
  if (!S.id) return;
  if (!S.name) return askName(() => save(force, textOverride));
  const text = textOverride ?? getText();
  try {
    const r = await api('/api/save', { id: S.id, text, base_version: S.version, author: S.name, message: $('#msg').value, force });
    S.version = r.version; S.saved = text; S.baseText = text; $('#msg').value = '';
    if (S.view === 'source' && source.get() !== text) { source.silent = true; source.set(text); source.silent = false; }
    if (r.unchanged) { status.last = 'No changes to save'; toast('Nothing changed, so nothing was saved.'); }
    else if (r.commit) { status.last = `Saved by ${r.commit.author} at ${fmtDate(r.commit.date)} (commit ${r.commit.short})`; toast(`Saved as commit ${r.commit.short} by ${r.commit.author}`, 'ok'); }
    else { status.last = 'Saved (file is not in Git)'; toast('Saved. This file is not in a Git repository, so no commit was made.', 'warn'); }
    setDirty(false); status(status.last); closeModal();
  } catch (e) {
    if (e.status === 409) return mergeDialog(text, e.data.current);
    toast(e.message, 'err');
  }
}
$('#btn-save').addEventListener('click', () => save());
document.addEventListener('keydown', (e) => { if ((e.ctrlKey || e.metaKey) && e.key === 's') { e.preventDefault(); save(); } });
window.addEventListener('beforeunload', (e) => { if (S.dirty) { e.preventDefault(); e.returnValue = ''; } });

async function mergeDialog(mine, current) {
  let merged = null;
  try { merged = await api('/api/merge', { id: S.id, base: S.baseText, mine }); } catch {}
  const theirs = diffBlock(S.baseText, current.text, 'Changed on disk since you opened the file');
  const yours = diffBlock(S.baseText, mine, 'Your changes');
  const last = current.last ? `Last saved by ${current.last.author}, ${fmtDate(current.last.date)}.` : '';
  const clean = merged && merged.conflicts === 0;
  const row = el('div', { class: 'row end wrap' },
    el('button', { class: 'btn ghost', onclick: closeModal }, 'Keep editing'),
    el('button', { class: 'btn', title: 'Throw away your changes and show the file as it is now', onclick: () => { closeModal(); reloadFrom(current); } }, 'Use the version on disk'),
    el('button', { class: 'btn', title: 'Replace the disk version with yours', onclick: () => save(true, mine) }, 'Replace it with mine'),
    clean ? el('button', { class: 'btn primary', onclick: () => { closeModal(); S.version = merged.version; S.baseText = current.text; reloadText(merged.merged, true); toast('Both sets of changes were combined. Look it over, then Save.', 'ok'); } }, 'Combine both') : null);
  const box = el('div', { class: 'modal wide', role: 'dialog', 'aria-label': 'The file changed' },
    el('h3', {}, 'Someone else changed this file'),
    el('p', {}, `The file was changed after you opened it, so your save was held back and nothing was overwritten. ${last}`),
    el('p', { class: clean ? 'ok-note' : 'warn-note' }, clean ? 'The two sets of changes do not overlap, so they can be combined automatically.' : 'Some changes overlap, so they cannot be combined automatically. Choose which version to keep, or copy your text first.'),
    el('div', { class: 'two' }, theirs, yours), row);
  box.dataset.sticky = '1';
  showModal(box);
}
function reloadFrom(cur) { S.version = cur.version; S.saved = cur.text; S.baseText = cur.text; reloadText(cur.text, false); }
function reloadText(text, dirty) {
  if (!dirty) S.saved = text;
  enterView(S.view, text); setDirty(dirty);
}

// ---- diff rendering ---------------------------------------------------------------------------------------
function pairLines(dels, adds) {
  const out = [];
  const n = Math.max(dels.length, adds.length);
  for (let i = 0; i < n; i++) out.push(wordDiffRow(dels[i], adds[i]));
  return out.flat();
}
function wordDiffRow(d, a) {
  if (d !== undefined && a !== undefined) {
    const parts = diffWords(d, a);
    const dl = el('div', { class: 'dl del' }, el('span', { class: 'sign' }, '-'));
    const al = el('div', { class: 'dl add' }, el('span', { class: 'sign' }, '+'));
    parts.forEach((p) => {
      if (p.added) al.append(el('mark', {}, p.value)); else if (p.removed) dl.append(el('mark', {}, p.value));
      else { dl.append(p.value); al.append(p.value); }
    });
    return [dl, al];
  }
  if (d !== undefined) return [el('div', { class: 'dl del' }, el('span', { class: 'sign' }, '-'), d)];
  return [el('div', { class: 'dl add' }, el('span', { class: 'sign' }, '+'), a)];
}
function diffBlock(a, b, title) {
  const wrap = el('div', { class: 'diffbox' }, el('div', { class: 'dtitle' }, title));
  if (a === b) { wrap.append(el('div', { class: 'dnone' }, 'No changes.')); return wrap; }
  const parts = diffLines(a, b);
  const body = el('div', { class: 'diff' });
  const ctx = (l) => el('div', { class: 'dl ctx' }, el('span', { class: 'sign' }, ' '), l);
  const lines = (p) => p.value.replace(/\n$/, '').split('\n');
  for (let i = 0; i < parts.length; i++) {
    const p = parts[i];
    if (p.removed || p.added) {
      const dels = [], adds = [];
      while (i < parts.length && (parts[i].removed || parts[i].added)) { (parts[i].removed ? dels : adds).push(...lines(parts[i])); i++; }
      i--; pairLines(dels, adds).forEach((r) => body.append(r));
    } else {
      const ls = lines(p);
      if (i > 0) body.append(ctx(ls[0]));
      if (i > 0 && i < parts.length - 1 && ls.length > 2) body.append(el('div', { class: 'dl hunk' }, '\u2026'));
      if (i < parts.length - 1 && ls.length > 1) body.append(ctx(ls[ls.length - 1]));
    }
  }
  wrap.append(body); return wrap;
}
function renderPatch(patch) {
  const out = el('div', { class: 'diff' });
  const lines = patch.split('\n');
  let dels = [], adds = [];
  const flush = () => { pairLines(dels, adds).forEach((r) => out.append(r)); dels = []; adds = []; };
  for (const l of lines) {
    if (l.startsWith('@@')) { flush(); out.append(el('div', { class: 'dl hunk' }, l.replace(/^(@@[^@]*@@).*/, '$1'))); }
    else if (l.startsWith('-')) dels.push(l.slice(1));
    else if (l.startsWith('+')) adds.push(l.slice(1));
    else if (l.startsWith('\\')) continue;
    else { flush(); if (l !== '' ) out.append(el('div', { class: 'dl ctx' }, el('span', { class: 'sign' }, ' '), l.slice(1))); }
  }
  flush();
  return out;
}

// ---- history ----------------------------------------------------------------------------------------------
async function openHistory() {
  if (!S.id) return;
  S.pending = getText();
  S.beforeHistory = S.view;
  const pane = $('#pane-history'); pane.replaceChildren(el('div', { class: 'empty' }, 'Loading history'));
  showPane('history'); $('#toolbar').replaceChildren();
  try {
    const h = await api('/api/history?id=' + encodeURIComponent(S.id));
    const list = el('div', { class: 'hlist' }), detail = el('div', { class: 'hdetail scroll' }, el('div', { class: 'empty' }, h.commits.length ? 'Pick a save on the left to see what changed.' : 'No saves in Git yet.'));
    const rows = [];
    async function show(c, row) {
      rows.forEach((r) => r.classList.remove('on')); row.classList.add('on');
      detail.replaceChildren(el('div', { class: 'empty' }, 'Loading'));
      try {
        const d = await api(`/api/diff?id=${encodeURIComponent(S.id)}&rev=${c.hash}`);
        detail.replaceChildren(
          el('div', { class: 'dhead' }, el('h3', {}, d.message.split('\n')[0] || c.subject), el('div', { class: 'meta' }, `${d.author}  ·  ${fmtDate(d.date)}  ·  commit ${c.short}`)),
          d.patch ? renderPatch(d.patch) : el('div', { class: 'dnone' }, 'No text changes in this save.'),
          el('div', { class: 'row' }, el('button', { class: 'btn', title: 'Load this older version into the editor. Nothing is saved until you press Save.', onclick: () => restore(c) }, 'Bring this version back into the editor')));
      } catch (e) { detail.replaceChildren(el('div', { class: 'empty' }, e.message)); }
    }
    h.commits.forEach((c) => {
      const row = el('button', { class: 'hrow', onclick: () => show(c, row) }, el('div', { class: 'hsub' }, c.subject || '(no message)'), el('div', { class: 'hmeta' }, el('b', {}, c.author), '  ' + fmtDate(c.date)));
      rows.push(row); list.append(row);
    });
    pane.replaceChildren(el('div', { class: 'hwrap' }, el('div', { class: 'hside' },
      el('div', { class: 'hbar' }, el('button', { class: 'btn', onclick: closeHistory }, 'Back to writing'), el('b', {}, 'History')), list), detail));
    if (rows[0]) rows[0].click();
  } catch (e) { pane.replaceChildren(el('div', { class: 'empty' }, e.message)); }
}
function closeHistory() { const t = S.pending; enterView(S.beforeHistory, t); setDirty(t !== S.saved); }
async function restore(c) {
  const f = await api(`/api/file?id=${encodeURIComponent(S.id)}&rev=${c.hash}`);
  S.pending = f.text; closeHistory(); enterView(S.view, f.text); setDirty(f.text !== S.saved);
  toast(`Version ${c.short} is in the editor. Press Save to keep it.`, 'ok');
}
$('#btn-history').addEventListener('click', openHistory);

// ---- name, theme ------------------------------------------------------------------------------------------
function showName() { $('#btn-name').textContent = S.name ? 'Writing as ' + S.name : 'Enter your name'; }
function askName(after) {
  const input = el('input', { type: 'text', placeholder: 'Your name', maxlength: 60, value: S.name, 'aria-label': 'Your name' });
  const go = () => { const v = input.value.replace(/[<>]/g, '').trim(); if (!v) return; S.name = v; localStorage.setItem('osos-editor-name', v); showName(); closeModal(); after && after(); };
  input.addEventListener('keydown', (e) => { if (e.key === 'Enter') go(); });
  const box = el('div', { class: 'modal small', role: 'dialog', 'aria-label': 'Your name' }, el('h3', {}, 'Who is writing?'),
    el('p', {}, 'Your name is stored with every save, so the history shows who changed what. There is no login yet.'), input,
    el('div', { class: 'row end' }, S.name ? el('button', { class: 'btn ghost', onclick: closeModal }, 'Cancel') : null, el('button', { class: 'btn primary', onclick: go }, 'Continue')));
  box.dataset.sticky = '1'; showModal(box); input.focus(); input.select();
}
$('#btn-name').addEventListener('click', () => askName());
function applyTheme(t) { document.documentElement.dataset.theme = t; $('#btn-theme').textContent = t === 'dark' ? 'Light' : 'Dark'; }
$('#btn-theme').addEventListener('click', () => { const t = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark'; localStorage.setItem('osos-editor-theme', t); applyTheme(t); });
applyTheme(document.documentElement.dataset.theme);

// ---- start ------------------------------------------------------------------------------------------------
document.querySelectorAll('#view-switch button').forEach((b) => b.classList.toggle('on', b.dataset.view === S.view));
showName();
loadFiles().then(() => {
  const h = decodeURIComponent(location.hash.slice(1));
  if (h && S.files.some((f) => f.id === h)) openFile(h);
}).catch((e) => toast(e.message, 'err'));
if (!S.name) askName();
window.__osos = { S, rich, source };
