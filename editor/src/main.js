import { decisionForm, spec as decision } from './decision.mjs';
import { mappedQuote, quoteRange } from './thread-quotes.js';
import { reviewPanel, paperThreads, reviewRows } from './review-list.mjs';
import { renderProseDiff, wordParts } from './prose-diff.mjs';
import './prose-diff.css';
import { lang, ui, localizeShell, errorText } from './i18n.js';
import writerWords from '../writer.yml';
import { matchParagraph } from './anchor.mjs';
import { updateNotice, updateDialog } from './copy-update.mjs';
import { gitPanel } from './git-sync.mjs';
import './style.css';
import { latexPaper } from './latex.js';
import { writingPage } from './writing.js';
import './inbox.css';
import { sentenceReview, sentenceResults } from './sentence-review.mjs';
import { reviewSession } from './review-session.mjs';
import { forYou } from './inbox.mjs';
import { paperTasks } from './paper-tasks.mjs';
import { destination, resumeState, publishedParagraph, focusParagraph } from './paper-work.mjs';
import { mentionPicker, commentPaper, sharedPaper, selection, openComments } from './comments.js';
import { drawCarets } from './rich-carets.js';
import { createRich, collectItems, resolveSuggestion, removeComment, removeThread, ensureSuggestionIds, findQuote, commentTarget, markComment, textAround } from './rich.js';
import { createSource, renderPreview } from './source.js';
import { findCritic, resolveItem, markupFor, splitComment, parseComment, COMMENT_SEP, cleanComment, ensureIds, newId, addCommentMark, ID_RE, removeThreadMark } from './critic.js';
import { ctx as renderCtx } from './render.js';
import { createLive, wsUrl, prefixSuffix, mapThrough } from './live.js';
import { diffLines } from 'diff';
import { paragraphButtons } from './suggest.js';

localizeShell(document);
const $ = (s, r = document) => r.querySelector(s);
const el = (tag, attrs = {}, ...kids) => {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) { if (k === 'class') e.className = v; else if (k.startsWith('on')) e.addEventListener(k.slice(2), v); else if (v !== false && v != null) e.setAttribute(k, v === true ? '' : v); }
  for (const c of kids.flat()) if (c != null) e.append(c.nodeType ? c : document.createTextNode(c));
  return e;
};
const S = {
  me: null, reviewer: false, files: [], id: null, version: null, saved: '', dirty: false, view: localStorage.getItem('osos-editor-view') || 'rich',
  baseText: '', suggesting: false, threads: {}, threadSig: '', presence: [], draft: null, drafts: {}, since: null, highlight: [], sheet: false, panel: false,
};
// G3: the kinds of thing a person raises from the text. The word is always shown beside the sign, so colour is never the only signal.
const TYPES = { comment: { sign: '\u201c', word: ui('Comment'), one: ui('Comments') }, question: { sign: '?', word: ui('Question'), one: ui('Questions') }, error: { sign: '\u00d7', word: ui('Error'), one: ui('Errors') },
  claim: { sign: '!', word: ui('Needs evidence'), one: ui('Needs evidence') }, idea: { sign: '*', word: ui('Idea'), one: ui('Ideas') }, suggestion: { sign: '~', word: ui('Suggestion'), one: ui('Suggestions') } };
const RAISE = [['question', ui('Ask a question')], ['error', ui('Report an error')], ['claim', ui('Needs evidence')], ['idea', ui('Propose an idea')]];
const draftHelp = (ty) => { const h = DRAFT_HELP[ty] || DRAFT_HELP.comment; return PHONE() || (S.me && Object.values(S.threads).some((x) => x.uid === S.me.handle)) ? h.split('  (')[0] : h; };   // K9: the hint goes on a phone and once a comment was sent
const DRAFT_HELP = { comment: ui('Comment\u2026  (Enter to send, Esc to cancel)'), question: ui('Your question\u2026  (Enter to send, Esc to cancel)'), error: ui('What is wrong?  (Enter to send, Esc to cancel)'),
  claim: ui('Why does this need evidence?  (Enter to send, Esc to cancel)'), idea: ui('Your idea\u2026  (Enter to send, Esc to cancel)') };
const PUBLISHABLE = { question: ui('Publish as a question\u2026'), idea: ui('Publish as an idea\u2026'), error: ui('Publish as an error\u2026'), claim: ui('Publish as a claim\u2026') };
const EXTRA_LABEL = { error: ui('What it should say'), claim: ui('What would show it') };
const typeOf = (t) => t.type || (t.kind === 'suggestion' ? 'suggestion' : 'comment');
const WIDE = () => window.innerWidth >= 1100;
const PHONE = () => window.innerWidth < 700;

// paths are relative so the editor works at / (local) and at /edit/ (behind the site's proxy)
async function api(path, body) {
  const opt = body ? { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-OSOS-Editor': '1' }, body: JSON.stringify(body) } : {};
  const r = await fetch(path.replace(/^\//, ''), opt).catch(error => {
    if (lang === 'fa') throw new Error(ui('Connection lost. Please try again.'));
    throw error;
  });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) { const e = new Error(errorText(j.error || r.statusText, r.status)); e.status = r.status; e.data = j; throw e; }
  return j;
}
function toast(msg, kind = '', action) {
  const t = $('#toast'); t.replaceChildren(msg);
  if (action) t.append(' ', el('button', { class: 'toast-act', onclick: () => { t.className = ''; action.fn(); } }, action.label));
  t.className = 'show ' + kind; t.style.pointerEvents = action ? 'auto' : 'none';
  clearTimeout(toast.t); toast.t = setTimeout(() => (t.className = ''), action ? 6000 : 4200);
}
function status(message, warning = false) {
  const box = $('#status-text');
  if (box.textContent !== message) box.textContent = message;
  $('#status').classList.toggle('unsaved', warning);
}
const offlineText = () => ui('Offline. Keep this tab open while we reconnect.');
const localTime = { hour: 'numeric', minute: '2-digit', timeZoneName: 'short' };
function fmtDate(iso, short = false) {
  // Review timestamps use +HHMM, while Git uses the ISO +HH:MM offset.
  const d = new Date(typeof iso === 'string' ? iso.replace(/([+-]\d{2})(\d{2})$/, '$1:$2') : iso);
  if (Number.isNaN(d.getTime())) return iso;
  const today = short && d.toDateString() === new Date().toDateString();
  const date = today ? {} : { day: 'numeric', month: 'short', year: 'numeric' };
  return d.toLocaleString(lang, { ...date, ...localTime });
}
const fmtShort = iso => fmtDate(iso, true);
const initials = (n) => (n || '?').split(/\s+/).map((w) => w[0]).join('').slice(0, 2).toUpperCase();
const PALETTE = ['#d9480f', '#1c7ed6', '#2f9e44', '#ae3ec9', '#e8590c', '#0c8599', '#c2255c', '#5f3dc4'];
const colorFor = (uid) => { const p = S.presence.find((x) => x.id === uid); if (p) return p.color; if (S.me && S.me.handle === uid) return S.me.color; let h = 0; for (const c of uid || '') h = (h * 31 + c.charCodeAt(0)) >>> 0; return PALETTE[h % PALETTE.length]; };
const avatar = (name, uid, cls = '') => el('span', { class: 'av ' + cls, style: `background:${colorFor(uid)}`, title: name }, initials(name));
/** J7: a small word beside the name of the author (the role only, never a name that is not her pen name). */
const roleTag = (role) => (role === 'author' ? el('span', { class: 'role-tag', title: ui('The author of the paper') }, ui('author')) : null);

// ---- editors ----------------------------------------------------------------------------------------------
const rich = createRich($('#rich'), { mine: id => th(id)?.uid === S.me.handle, warn: msg => toast(msg, 'warn'), reviewer: () => S.reviewer, onChange: () => { setDirty(true); queueMargin(); }, onSelect: () => { updateToolbar(); queueMargin(true); updateChip(); } });
let previewTimer = null;
const source = createSource($('#cm'), {
  onChange: () => { if (!source.silent) setDirty(source.get() !== S.saved); if (!previewTimer) previewTimer = setTimeout(() => { previewTimer = null; refreshPreview(); }, S.live ? 400 : 160); },
  onSelect: () => updateChip(),
});

function setDirty(d) {
  S.dirty = d;
  if (d && !S.live) {
    if (!S.offline && !S.refused) status(ui('Saving…'));
    scheduleSave();
  }
}
const getText = () => (S.live ? S.live.ytext.toString() : S.view === 'rich' ? rich.commit() : source.get());

// ---- live typing (docs/COLLAB-UX.md stage 2): Source and Rich share Markdown. ----
async function startLive(id) {
  if (S.reviewer) return false;
  let info;
  try { info = await api('api/collab/auth?id=' + encodeURIComponent(id)); } catch { return false; }
  const user = S.me.features?.rich_carets ? { name: info.name, color: info.color } : { name: myByline(), color: S.me.color };
  const ok = await new Promise((resolve) => {
    const L = createLive({ id, url: wsUrl(id, info.port), user,
      onSave: (state) => {
        if (S.live !== L) return;
        if (state === 'saved') markSaved();
        else if (state === 'retry') status(ui('Save unconfirmed. Keep this tab open. Retrying…'), true);
        else status(ui('Saving…'));
      },
      onState: (st) => {
        if (st === 'reset') { if (S.live === L) watchPeople(L); if (S.live === L && S.view === 'rich') bindRich(L); if (S.live === L && S.view === 'source') { source.silent = true; source.bind(L); source.silent = false; } }
        else if (st === 'synced') { if (S.live === L) status(L.pending ? ui('Saving…') : ui('Reconnected · Autosave on')); else resolve(L); liveIndicator(); }
        else if (S.live === L && st === 'offline') { status(offlineText(), true); liveIndicator(); }
        else if (st === 'failed' && S.live !== L) { clearTimeout(L.giveUp); L.destroy(); resolve(null); }
      },
      onMessage: (m) => {
        if (m.type === 'saved' && S.live === L) cursorTick();
        if (m.type === 'banner') banner(m.text.startsWith('Changed by ') ? ui`Changed by ${m.text.slice(11, -1)}.` : ui(m.text));
      } });
    L.giveUp = setTimeout(() => { if (S.live !== L) { L.destroy(); resolve(null); } }, 6000);
  });
  if (!ok || S.id !== id || S.dirty || S.saving || S.live || $('#pane-history').classList.contains('on')) { if (ok) ok.destroy(); return false; }
  clearTimeout(ok.giveUp);
  S.live = ok;
  watchPeople(ok);
  renderPeople();
  liveIndicator();
  return true;
}
function watchPeople(live) {
  live.awareness.on('change', ({ added, removed }) => {
    if (S.live === live && (added.length || removed.length)) renderPeople();
  });
}
function liveIndicator() {
  const i = $('#live-ind'); if (!i) return;
  const showing = S.id && !S.reviewer && (S.view === 'source' || S.live);
  i.hidden = !showing;
  if (!showing) return;
  const L = S.live;
  i.className = L?.synced ? 'on' : 'off';
  i.textContent = L ? (L.synced ? ui('Live') : ui('Offline')) : ui('Autosave');
  i.title = L ? (L.synced ? ui('Changes are shared as you type') : offlineText()) : ui('Live typing could not start, changes are saved when you pause');
}
setInterval(liveIndicator, 2000);
const savedWord = () => (typeof isCopy === 'function' && isCopy() ? ui('Saved in your copy') : ui('All changes saved'));   // (the count of changed paragraphs follows below)
function markSaved() { status.last = savedWord() + ' ' + fmtShort(Date.now()); status(status.last); S.dirty = false; }
function bindRich(live) {
  rich.bind(live.ytext, S.me.features?.rich_carets && live.awareness, renderBars);
}
function stopLive() { rich.bind(null); if (!S.live) return; $('#bars').replaceChildren(); try { source.bind(null); } catch {} S.live.destroy(); S.live = null; liveIndicator(); }
/** Resolves to true only when the live service acknowledged that it holds everything (false: offline, or no answer in 3 seconds). */
function liveFlush() {
  return S.live ? S.live.flush() : Promise.resolve(true);
}
/** Put a whole new text (restore, accept all) into the shared text as one small change. */
function liveSetText(text) {
  const L = S.live, cur = L.ytext.toString(); if (cur === text) return;
  const [p, sfx] = prefixSuffix(cur, text);
  L.ydoc.transact(() => { L.ytext.delete(p, cur.length - p - sfx); L.ytext.insert(p, text.slice(p, text.length - sfx)); }, 'set-text');
}

// ---- autosave: no Save button. Every change is sent 1.5 s after typing stops; the server merges with others' changes ----
let saveTimer = null;
function scheduleSave(ms = 1500) { clearTimeout(saveTimer); saveTimer = setTimeout(() => autosave(), ms); }
function textForSave() {
  // While History is open a poll can advance the document without refreshing
  // the hidden editor. Do not write that older buffer back over the new save.
  if (!S.dirty && $('#pane-history').classList.contains('on')) return S.pending;
  if (S.view === 'rich') { ensureSuggestionIds(rich.editor); return rich.commit(); }
  const t = source.get(), t2 = ensureIds(t);
  if (t2 !== t) { source.silent = true; source.replace(t2, source.view.state.selection.main.head); source.silent = false; }
  return t2;
}
function showVersion(commit) {
  if (!commit) return toast(ui('Version not saved. Keep this tab open and try again after saving.'), 'err');
  const label = isCopy() ? ui('Version named in your copy. Nothing sent. ') : ui('Version saved: ');
  toast(label + commit.subject.replace(/^Version: /, ''), 'ok');
}
/** Saves the open document. Resolves to true when everything is acknowledged by the server (or nothing needed saving), false when it failed or is waiting. */
async function autosave(opts = {}) {
  if (!S.id) return true;
  if (S.live) {
    if (opts.named) {
      const live = S.live, id = S.id;
      if (!await liveFlush() || id !== S.id || live !== S.live || live.pending) {
        toast(ui('Version not saved. Keep this tab open and try again after saving.'), 'err');
        return false;
      }
      try {
        const r = await api('api/save', { id, text: live.ytext.toString(), base_version: null, base: null, named: true, message: opts.message, force: true });
        showVersion(r.commit);
      } catch (e) { toast(e.message, 'err'); return false; }
    }
    return true;
  }
  if (S.saving) { S.again = true; return S.saving; }
  const text = textForSave();
  if (text === S.saved && !opts.named) {
    if (S.dirty || S.offline) status(status.last || ui('Ready'));
    S.dirty = S.offline = false;
    return true;
  }
  const docId = S.id;   // a save belongs to the document it was made in
  S.saving = (async () => {
    let ok = false;
    status(ui('Saving…'));
    try {
      const r = await api('api/save', { id: docId, text, base_version: S.version, base: S.baseText, named: !!opts.named, message: opts.message, force: !!opts.force });
      S.refused = false; ok = true;
      if (r.merged && r.text) {
        if (getText() === text) { adopt(r.text, r.version, ui('We combined your edits with the latest changes from others.')); }
        else { setTimeout(() => scheduleSave(300), 0); }
      } else { S.version = r.version; S.saved = S.baseText = text; S.dirty = getText() !== text; }
      status.last = savedWord() + ' ' + fmtShort(Date.now());
      status(S.dirty ? ui('Saving…') : status.last);
      if (typeof isCopy === 'function' && isCopy()) refreshCopyState();   // the count of changed paragraphs follows the acknowledged save
      if (opts.named) showVersion(r.commit);
      S.offline = false;
    } catch (e) {
      if (e.status === 409) { S.dirty = true; showConflict(text, e.data); status(ui('Waiting for you: your change overlaps with someone else\'s')); }
      else if (e.status === 403 && e.data && e.data.restore) { S.refused = false; status(ui('Not saved: ') + e.message); toast(e.message, 'err'); try { const f = await api('api/file?id=' + encodeURIComponent(S.id)); adopt(f.text, f.version); } catch { /* keep */ } }   // someone else's mark was removed or changed: the editor shows the server's text, the mark is back
      else if (e.status === 403 || e.status === 401 || e.status === 413) { S.refused = true; if (!S.quiet) { status(ui('Not saved: ') + e.message); toast(e.message, 'err'); } if (e.status === 401) location.reload(); }
      else if (e.status === 429) { status(ui('Saving slowly: too many changes in a minute')); clearTimeout(S.retryT); S.retryT = setTimeout(() => scheduleSave(), 5000); }
      else { S.offline = true; status(offlineText(), true); clearTimeout(S.retryT); S.retryT = setTimeout(() => scheduleSave(), 5000); }
    } finally { S.saving = null; if (S.again) { S.again = false; scheduleSave(200); } }
    return ok;
  })();
  return S.saving;
}
/** Stops every pending or retrying save of the open document (used when its unsaved words are given up on purpose). */
function cancelSaves() { clearTimeout(saveTimer); clearTimeout(S.retryT); S.again = false; S.dirty = false; }
/** Resolves to true only when nothing of this document is left unsaved. */
async function flushSave(commit = false) {
  const id = S.id;
  if (S.live) {
    if (!await liveFlush()) return false;
  } else {
    clearTimeout(saveTimer); if (S.saving) await S.saving;
    const ok = await autosave(); if (S.saving) await S.saving;
    if (ok === false || S.dirty) return false;
  }
  // Manual saves and restores must be in History before reporting success.
  return !commit || !id || (id === S.id && !!await act({ action: 'flush' }));
}

/** Show text that came from the server (others' changes, or a merge) without losing the reader's place. */
function adopt(text, version, note) {
  const sc = $(S.view === 'rich' ? '#pane-rich .scroll' : '#preview-scroll');
  const top = sc ? sc.scrollTop : 0;
  const cur = captureCursor();
  S.version = version; S.saved = S.baseText = text;
  if ($('#pane-history').classList.contains('on')) { S.pending = text; S.dirty = false; if (note) banner(note); return; }   // History is open: do not close it under the reader; the new text shows when she goes back
  enterView(S.view, text); S.dirty = false;
  if (sc) sc.scrollTop = top;
  restoreCursor(cur);
  if (note) banner(note);
}
function captureCursor() {
  if (S.view === 'rich') { if (!rich.editor.isFocused) return null; const $h = rich.editor.state.selection.$head; return { idx: $h.index(0), off: $h.parentOffset }; }
  return source.view.hasFocus ? { head: source.view.state.selection.main.head } : null;
}
function restoreCursor(c) {
  if (!c) return;
  try {
    if (S.view === 'rich') { const d = rich.editor.state.doc; const i = Math.min(c.idx, d.childCount - 1); let pos = 0; for (let k = 0; k < i; k++) pos += d.child(k).nodeSize; const n = d.child(i); rich.editor.commands.setTextSelection(Math.min(pos + 1 + c.off, pos + n.nodeSize - 1)); }
    else source.view.dispatch({ selection: { anchor: Math.min(c.head, source.get().length) } });
  } catch { /* leave the cursor where it is */ }
}
function banner(text, sticky) {
  const b = $('#banner'); b.replaceChildren(el('span', { class: 'bt', onclick: (e) => e.currentTarget.classList.toggle('open') }, text), ' ', el('button', { class: 'btn small ghost', onclick: () => (b.className = '') }, ui('Dismiss')));
  b.className = 'on one'; clearTimeout(banner.t); if (!sticky) banner.t = setTimeout(() => (b.className = ''), 20000);
}

function showConflict(mine, data) {
  const b = $('#banner');
  b.replaceChildren(el('span', {}, ui('You and someone else changed the same sentence. Choose which to keep: ')),
    el('button', { class: 'btn small', onclick: () => { b.className = ''; S.dirty = true; autosave({ force: true }); } }, ui('Keep mine')),
    ' ', el('button', { class: 'btn small', onclick: () => { b.className = ''; adopt(data.current.text, data.current.version); } }, ui('Keep theirs')),
    ' ', el('button', { class: 'btn small', onclick: () => { b.className = ''; adopt(data.both, data.current.version); S.dirty = true; scheduleSave(200); } }, ui('Keep both')));
  b.className = 'on';
}

// ---- threads: comments and suggestions as cards -----------------------------------------------------------
const th = (id) => S.threads[id];
function openCount() { return Object.values(S.threads).filter((t) => t.status === 'open' && t.anchored).length; }
function messageEls(t, skipFirstLabel) {
  const list = el('div', { class: 'msgs' });
  t.messages.forEach((m, i) => list.append(el('div', { class: 'msg' },
    el('div', { class: 'who' }, avatar(m.who, m.uid), m.test_account ? el('strong', {}, (lang === 'fa' ? ui('TEST') : ui('Test account'))) : null, el('b', {}, m.who), roleTag(m.role), el('span', { class: 'when' }, fmtShort(m.t)),
      i > 0 && S.me && m.uid === S.me.handle ? el('button', { class: 'x', title: ui('Delete your reply'), onclick: (e) => { e.stopPropagation(); act({ action: 'delete_message', tid: t.id, index: i }); } }, '×') : null),
    el('div', { class: 'text', dir: 'auto' }, m.text))));
  return list;
}
function replyBox(t, onSend) {
  const ta = el('textarea', { class: 'reply-in', rows: 1, placeholder: ui('Reply'), 'aria-label': ui('Reply') });
  ta.value = S.drafts[t.id] || '';
  ta.dataset.tid = t.id;
  ta.addEventListener('input', () => { S.drafts[t.id] = ta.value; ta.style.height = 'auto'; ta.style.height = ta.scrollHeight + 'px'; });
  ta.addEventListener('keydown', (e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); const v = ta.value.trim(); if (v) { delete S.drafts[t.id]; onSend(v); } } if (e.key === 'Escape') ta.blur(); });
  ta.addEventListener('click', (e) => e.stopPropagation());
  const picker = mentionPicker(el, ta, S.mentions, lang, ui);
  return picker ? el('div', {}, picker, ta) : ta;
}
const STATE_LABEL = { open: ui('Open'), answered: ui('Answered'), closed: ui('Closed'), settled: ui('Settled'), partial: ui(decision.status.partial), accepted: ui(decision.status.accepted), declined: ui(decision.status.declined) };
const CLOSE_LABEL = { comment: ui('Resolve'), question: ui('Close'), error: ui('Mark settled'), claim: ui('Mark settled'), idea: ui('Close') };
function typeTag(t) { const ty = typeOf(t), m = TYPES[ty] || TYPES.comment; return el('span', { class: 'ttag t-' + ty }, el('span', { class: 'sign', 'aria-hidden': 'true' }, m.sign), ' ' + m.word); }
function stateChip(t) { return t.state ? el('span', { class: 'state s-' + t.state, title: ui('State of this thread') }, STATE_LABEL[t.state] || t.state) : ''; }
/** J4: her own words, taken back, while nobody has answered. Two clicks, because it cannot be undone. */
function withdrawRow(t, it) {
  if (!S.me || t.uid !== S.me.handle || t.kind === 'discussion' || t.status !== 'open' || t.messages.some((m) => m.uid !== S.me.handle)) return null;
  const row = el('div', { class: 'row own' });
  const ask = el('button', { class: 'btn small ghost withdraw', title: ui('Take back what you wrote. Nobody has answered yet.'), onclick: (e) => { e.stopPropagation(); row.replaceChildren(
    el('span', { class: 'hint' }, ui('Take it back for everyone? ')),
    el('button', { class: 'btn small withdraw-yes', onclick: (e2) => { e2.stopPropagation(); withdrawThread(t.id, it); } }, ui('Withdraw it')),
    el('button', { class: 'btn small ghost', onclick: (e2) => { e2.stopPropagation(); row.replaceChildren(ask); } }, ui('Keep it'))); } }, ui('Withdraw'));
  row.append(ask); return row;
}
function dropMark(t, tid, it) {
  if (t.kind === 'suggestion') {
    if (S.view === 'rich') { const item = collectItems(rich.editor).find((x) => x.id === tid); if (item) resolveSuggestion(rich.editor, item, 'reject'); }
    else { const x = findCritic(source.get()).find((i) => i.id === tid); if (x) source.replace(resolveItem(source.get(), x.index, 'reject'), source.view.state.selection.main.head); }
  } else removeMark(tid, it);
}
/** What the server holds for the document `id`: 'gone' (without the mark), 'unsaved' (our save was not acknowledged), 'present' (saved, yet the mark is still there)
 *  or 'saved' (our save went through but the read-back failed). It works for the document by its own id, also after the person has opened another one. */
async function markState(tid, id) {
  if (S.id === id && !(await flushSave())) return 'unsaved';
  try { const f = await api('api/file?id=' + encodeURIComponent(id)); return f.text.includes('{>>' + tid + '<<}') ? 'present' : 'gone'; } catch { return 'saved'; }
}
S.withdrawing = S.withdrawing || new Map();   // tid -> {id, tries, saved}: taken back, the removal not yet confirmed by a read-back
async function settleWithdrawals() {
  for (const [tid, w] of [...S.withdrawing]) {
    if (S.id === w.id) { const t = th(tid); if (t) dropMark(t, tid); }   // only the document it belongs to is ever edited
    const s = await markState(tid, w.id);
    if (s === 'gone') { S.withdrawing.delete(tid); toast(ui('Taken back. It is gone for everyone who reads this.'), 'ok'); continue; }
    w.saved = s === 'saved' || s === 'present'; w.tries++;
    if (w.tries >= 8) { S.withdrawing.delete(tid); toast(ui('Removal not confirmed. Open the document it was in and take the comment back again.'), 'warn', { label: ui('Check again'), fn: () => { S.withdrawing.set(tid, { ...w, tries: 0 }); settleWithdrawals(); } }); }
  }
  if (S.withdrawing.size) { clearTimeout(settleWithdrawals.t); settleWithdrawals.t = setTimeout(settleWithdrawals, 3000); }
  renderMargin();
}
async function withdrawThread(tid, it) {
  const t = th(tid); if (!t) return;
  const r = await act({ action: 'withdraw', tid });
  if (!r) return;   // refused: the message was shown
  dropMark(t, tid, it);
  S.refused = false; S.quiet = true;
  const doc = S.id; let state = 'unsaved';
  try { state = await markState(tid, doc); } finally { S.quiet = false; }
  if (S.refused) { clearTimeout(saveTimer); S.refused = false; try { const f = await api('api/file?id=' + encodeURIComponent(S.id)); adopt(f.text, f.version); state = f.text.includes('{>>' + tid + '<<}') ? 'unsaved' : 'gone'; } catch { /* keep */ } renderMargin(); }
  if (state === 'gone') return toast(ui('Taken back. It is gone for everyone who reads this.'), 'ok');
  S.withdrawing.set(tid, { id: doc, tries: 0, saved: state === 'saved' || state === 'present' });   // not final: others can still read it until the document is saved
  if (state === 'saved') { status(ui('Removal saved. Checking that the comment is gone.')); toast(ui('Removal saved. Checking that the comment is gone.'), 'warn'); }
  else { status(ui('Taking it back: not final yet, trying again')); toast(ui('Not final yet: the page could not be saved. It stays visible to others until it is; trying again.'), 'warn'); }
  clearTimeout(settleWithdrawals.t); settleWithdrawals.t = setTimeout(settleWithdrawals, 3000);
}
function threadCard(t, it, { active, onFocus }) {
  const card = el('div', { class: `card ${t.kind === 'suggestion' ? 'suggest' : 'comment'} type-${typeOf(t)}${active ? ' active' : ''}${S.highlight.includes(t.id) ? ' new' : ''}`, 'data-tid': t.id, onclick: () => !S.sheet && onFocus && onFocus() });
  if (t.kind === 'suggestion') {
    const body = el('div', { class: 'sgbody' });
    const add = it.add ?? t.new, del = it.del ?? t.old;
    if (del && add) body.append(el('del', {}, short(del)), ' ', el('span', { class: 'arrow' }, ui('becomes')), ' ', el('ins', {}, short(add)));
    else if (add) body.append(el('span', { class: 'arrow' }, ui('add ')), el('ins', {}, short(add)));
    else body.append(el('span', { class: 'arrow' }, ui('delete ')), el('del', {}, short(del)));
    card.append(typeTag(t), el('div', { class: 'who' }, avatar(t.author, t.uid), t.test_account ? el('strong', {}, (lang === 'fa' ? ui('TEST') : ui('Test account'))) : null, el('b', {}, t.author), roleTag(t.author_role), el('span', { class: 'when' }, ui('suggests · ') + fmtShort(t.created)), stateChip(t)), body);
    if (t.suggestion_reason) card.append(el('p', { class: 'reason', dir: 'auto' }, t.suggestion_reason));
    if (!t.change && t.uid === S.me.handle) {
      card.append(el('button', { class: 'btn small explain', onclick: event => {
        event.stopPropagation();
        const explain = value => composer({ title: ui('Reason for this suggestion'),
          placeholder: ui('Why would this help?'), value, maxLength: 500,
          submit: async text => {
            const id = S.id;
            if (!await act({ action: 'explain', tid: t.id, text }) && S.id === id) explain(text);
          } });
        explain(t.suggestion_reason || '');
      } }, t.suggestion_reason ? ui('Edit reason') : ui('Add reason')));
    }
    if (t.change) card.append(el('div', { class: 'chlabel' }, changeLabel(t), ' ', aiTag(t) || ''), claimLines(t) || '', linkNote(t) || '', t.solo ? el('p', { class: 'hint' }, t.unplaced ? ui('Lost its place. Choose where this belongs.') : ui('The text changed here since this copy was made. Decide this one on its own.')) : '');
    if (t.messages.length) card.append(messageEls(t));
    const row = el('div', { class: 'row' });
    if (!S.reviewer && t.change) row.append(el('button', { class:'btn small', onclick:event => {
      event.stopPropagation();
      openChanges();
    } }, ui('Review')));
    else if (!S.reviewer) {
      const form = decisionForm(el, ui, {
        submit: (op, reason) => decide(t.id, op === 'accept' ? 'accepted' : 'rejected', it, reason)
      });
      // A live update rebuilds the margin, including any unfinished decision.
      const key = 'decision:' + S.id + ':' + t.id;
      const choice = form.querySelector('select'), why = form.querySelector('textarea');
      if (S.drafts[key]) [choice.value, why.value] = S.drafts[key];
      form.oninput = () => { S.drafts[key] = [choice.value, why.value]; };
      form.onclick = event => event.stopPropagation();
      row.append(form);
    }
    card.append(row, withdrawRow(t, it) || '', replyBox(t, (v) => act({ action: 'reply', tid: t.id, text: v })));
  } else {
    const ty = typeOf(t);
    card.append(el('div', { class: 'thead' }, typeTag(t), stateChip(t)), messageEls(t),
      t.extra ? el('div', { class: 'extra', dir: 'auto' }, el('b', {}, (EXTRA_LABEL[ty] || ui('More')) + ': '), t.extra) : '',
      replyBox(t, (v) => act({ action: 'reply', tid: t.id, text: v })), withdrawRow(t, it) || '',
      S.reviewer ? '' : el('div', { class: 'row' }, el('button', { class: 'btn small', onclick: (e) => { e.stopPropagation(); resolveThread(t.id, it); } }, CLOSE_LABEL[ty] || ui('Resolve')),
        PUBLISHABLE[ty] && S.me.promote && !t.record && !t.check ? el('button', { class: 'btn small publish-thread', title: ui("Make this public in the project's record. You see exactly what is written first."), onclick: (e) => { e.stopPropagation(); publishThread(t); } }, PUBLISHABLE[ty]) : null),
      t.record || t.check ? el('div', { class: 'notice' }, ui('Published: ') + (t.record || t.check)) : '');
  }
  if (S.sheet && t.anchored && !t.unplaced) {
    if (t.kind === 'comment' && t.quote) card.prepend(el('blockquote', { dir: 'auto' }, t.quote));
    card.append(el('button', { class: 'btn small', onclick: e => {
      e.stopPropagation();
      jumpToText({ id: t.id });
    } }, ui('Jump to text')));
  }
  return card;
}
function legacyCard(text, { onReply, onResolve, onFocus, active }) {
  const parts = splitComment(text).map(parseComment);
  const card = el('div', { class: 'card comment legacy' + (active ? ' active' : ''), onclick: () => !S.sheet && onFocus && onFocus() });
  parts.forEach((p) => card.append(el('div', { class: 'msg' }, p.who ? el('b', {}, p.who) : null, el('span', {}, p.body))));
  const input = el('input', { type: 'text', placeholder: ui('Reply'), 'aria-label': ui('Reply') });
  input.addEventListener('keydown', (e) => { if (e.key === 'Enter' && input.value.trim()) onReply(input.value.trim()); });
  input.addEventListener('click', (e) => e.stopPropagation());
  card.append(el('div', { class: 'reply' }, input, el('button', { class: 'btn small ghost', title: ui('Remove this comment, keep the text'), onclick: (ev) => { ev.stopPropagation(); onResolve(); } }, ui('Resolve'))));
  return card;
}
function draftCard() {
  const d = S.draft;
  if (d.el) return d.el;
  const ty = d.type || 'comment', word = (TYPES[ty] || TYPES.comment).word.toLowerCase();
  const ta = el('textarea', { class: 'reply-in draft-in', rows: 2, dir: 'auto', placeholder: draftHelp(ty), 'aria-label': ui('Write ') + word });
  const ex = EXTRA_LABEL[ty] ? el('textarea', { class: 'reply-in draft-extra', rows: 1, dir: 'auto', placeholder: EXTRA_LABEL[ty] + ui(' (optional)'), 'aria-label': EXTRA_LABEL[ty] }) : null;
  const go = () => { const v = ta.value.trim(); if (v) { d.extra = ex ? ex.value.trim() : ''; sendDraft(v); } };
  for (const x of [ta, ex].filter(Boolean)) x.addEventListener('keydown', (e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); go(); } if (e.key === 'Escape') cancelDraft(); });
  const card = el('div', { class: 'card comment draft active type-' + ty },
    el('div', { class: 'thead' }, typeTag({ type: ty })),
    el('div', { class: 'who' }, avatar(S.me.name, S.me.handle), el('b', {}, myByline()), el('span', { class: 'when' }, ty === 'claim' ? ui('new item') : ui('new ') + word)),
    el('div', { class: 'quote', dir: 'auto' }, '“' + short(d.quote, 90) + '”'), ta, ex,
    ty === 'comment' || S.sheet ? '' : el('div', { class: 'notice' }, ty === 'error' && isPaper() && proposable() ? ui('The author and invited reviewers will see this report. It stays open until resolved or withdrawn.') : S.sandbox ? ui('Practice only: deleted within a day. Not public.') : S.reviewer ? ui('Seen by the author and the invited reviewers. Not public.') : ui('Kept in the project\'s record. Not public.')),
    el('div', { class: 'row' }, el('button', { class: 'btn small primary', onclick: go }, ui('Send')), el('button', { class: 'btn small ghost', onclick: cancelDraft }, ui('Cancel'))));
  d.el = card; d.ta = ta; d.extraInput = ex;
  return card;
}
const short = (s, n = 140) => (s.length > n ? s.slice(0, n - 1) + '…' : s);

async function act(body) {
  try {
    const id = S.id;
    const r = await api('api/thread', { id, ...body });
    if (id !== S.id) return;
    setThreads(r.threads); return r;
  } catch (e) { toast(e.message, 'err'); }
}
function setThreads(list) {
  const sig = JSON.stringify(list);
  S.threads = Object.fromEntries(list.map((t) => [t.id, t]));
  if (sig !== S.threadSig) { S.threadSig = sig; try { updateProposeUi(); if (S.changesOpen) paintChanges(); } catch { /* not started yet */ } renderMargin(); renderRevbar(); renderTypebar(); if (S.sheet) paintDiscussion(); }
}

// comment drafts
function startComment(type) {
  $('#welcome').hidden = true;
  if (typeof type !== 'string') type = 'comment';   // used as a click handler too
  if (!S.id) return;
  if (S.draft) {
    if (!WIDE()) openReview();
    else renderMargin();
    return S.draft.ta.focus();
  }
  if (type === 'comment' && commentPaper(S)) return paperPanel();
  let target, around;
  if (S.view === 'rich') {
    const r = commentTarget(rich.editor);
    if (!r) return toast(ui('Put the cursor in a paragraph or select some words first.'));
    around = textAround(rich.editor, r);
    target = { range: r, ...around, top: rich.editor.view.coordsAtPos(r.from).top };
  } else {
    let { from, to } = source.selection(); const t = source.get();
    if (from === to) { const a = t.lastIndexOf('\n\n', from), b = t.indexOf('\n\n', from); from = a < 0 ? 0 : a + 2; to = b < 0 ? t.length : Math.min(b, from + 240); }
    const quote = t.slice(from, to);
    if (!quote.trim()) return toast(ui('Select some words first.'));
    target = { quote, before: t.slice(Math.max(0, from - 40), from), after: t.slice(to, to + 40), top: 0 };
  }
  S.draft = { id: newId('c'), type, ...target };
  $('#chip').classList.remove('on');
  if (!WIDE()) openReview();
  else renderMargin();
}
function hasDraft() {
  const d = S.draft;
  return d && (d.sending || d.marked || d.ta?.value.trim() || d.extraInput?.value.trim());
}
function cancelDraft() {
  if (S.draft?.sending) return;
  if (S.draft?.marked && !th(S.draft.id)) removeMark(S.draft.id);
  S.draft = null;
  if (S.sheet) closeSheet();
  renderMargin();
  if (S.view === 'rich') rich.editor.commands.focus();
  else source.focus();
}
async function sendDraft(text) {
  const d = S.draft, id = S.id;
  if (!d || d.sending) return;
  if ((S.live && !S.live.synced) || S.offline) {
    return toast(ui('Keep this tab open. Send your comment after reconnecting.'), 'warn');
  }
  // Keep the draft and the unload guard until the thread itself is confirmed.
  d.sending = true;
  const controls = d.el.querySelectorAll('textarea, button');
  controls.forEach(control => { control.disabled = true; });
  try {
    if (d.marked) d.marked = findCritic(getText()).some(item => item.ids?.includes(d.id));
    if (!d.marked && S.view === 'rich') {
      let r = d.range; const ed = rich.editor;
      if (!r || r.to > ed.state.doc.content.size || ed.state.doc.textBetween(r.from, r.to, ' ') !== d.quote) r = findQuote(ed, d.quote, d.before);
      if (!r) return toast(ui('The text moved. Select it again.'), 'warn');
      markComment(ed, r, d.id);
    } else if (!d.marked) {
      const t2 = addCommentMark(source.get(), d.quote, d.before, d.id);
      if (!t2) return toast(ui('The text moved. Select it again.'), 'warn');
      source.silent = false; source.replace(t2, source.view.state.selection.main.head);
    }
    d.marked = true;
    S.refused = false; S.quiet = true;
    let saved;
    try { saved = await flushSave(); } finally { S.quiet = false; }
    if (id !== S.id) return;
    if (S.refused) {
      clearTimeout(saveTimer); S.refused = false;
      try {
        const f = await api('api/file?id=' + encodeURIComponent(id));
        if (S.id === id) adopt(f.text, f.version);
      } catch { /* retain the local text */ }
      return toast(ui('Comment not sent. Check the selection and try again.'), 'warn');
    }
    const message = d.check ? `On the check “${short(d.check.margin, 70)}”: ${text}` : text;
    // A previous response may have been lost. The regular poll can already
    // have confirmed this exact message. Never create a second thread for it.
    if (saved && !th(d.id)) {
      await act({ action: 'new', tid: d.id, type: d.type || 'comment', extra: d.extra || undefined,
        quote: d.quote, before: d.before, after: d.after, text: message });
    }
    if (id !== S.id) return;
    const thread = th(d.id);
    if (!thread) return toast(ui('Comment not confirmed. Keep this tab open and try sending again.'), 'warn');
    if (thread.messages?.[0]?.text !== message || (thread.extra || '') !== (d.extra || '')) {
      return toast(ui('An earlier comment was sent. Copy your new words before closing this draft.'), 'warn');
    }
    S.draft = null;
    renderMargin();
    const settled = S.live ? S.live.synced && !S.live.pending : !S.dirty && !S.offline;
    if (saved && settled) status(d.type && d.type !== 'comment' ? (TYPES[d.type].word + ui(' sent')) : ui('Comment sent'));
  } catch (e) { toast(e.message, 'err'); }
  finally {
    d.sending = false;
    controls.forEach(control => { control.disabled = false; });
    if (S.draft === d) d.ta.focus();
  }
}

// resolve / reopen / accept / reject
async function resolveThread(tid, it) {
  removeMark(tid, it);
  S.refused = false; S.quiet = true;
  const id = S.id;
  let saved;
  try { saved = await flushSave(); } finally { S.quiet = false; }
  if (id !== S.id) return;
  if (!saved && !S.refused) return toast(ui('Not resolved. The comment stays open.'), 'warn');
  if (S.refused) {   // the server did not take the text without the mark: the thread stays open, the editor shows the server's text again
    clearTimeout(saveTimer); S.refused = false;
    try { const f = await api('api/file?id=' + encodeURIComponent(S.id)); adopt(f.text, f.version); } catch { /* keep what is shown */ }
    renderMargin();
    status(ui('Not resolved. The comment stays open.'));
    return;
  }
  if (!await act({ action: 'resolve', tid })) return;
  toast(ui('Comment resolved. It stays under Decided.'), 'ok', { label: ui('Undo'), fn: () => reopenThread(tid) });
}
async function reopenThread(tid) {
  const t = th(tid); if (!t) return;
  let placed = false;
  if (!t.anchored) {
    if (S.view === 'rich') { const r = findQuote(rich.editor, t.quote, t.before); if (r) { markComment(rich.editor, r, tid); placed = true; } }
    else { const t2 = addCommentMark(source.get(), t.quote, t.before, tid); if (t2) { source.replace(t2, source.view.state.selection.main.head); placed = true; } }
  }
  if (!placed && !t.anchored) toast(ui('The text was changed, so this is listed under "Lost its place".'), 'warn');
  await flushSave();
  await act({ action: 'reopen', tid });
  await act({ action: 'flush' });
}
function removeMark(tid, it) {
  if (S.view === 'rich') { const item = collectItems(rich.editor).find((x) => x.kind === 'comment' && x.ids && x.ids.includes(tid)); if (item) removeThread(rich.editor, item, tid); }
  else { const x = findCritic(source.get()).find((i) => i.ids && i.ids.includes(tid)); if (x) source.replace(removeThreadMark(source.get(), x, tid), source.view.state.selection.main.head); }
}
const isChangeSug = (t) => !!(t && t.kind === 'suggestion' && t.change);
const opening = (s) => {
  const w = (s || '').split(/\s+/).filter(Boolean);
  const excerpt = w.slice(0, 6).join(' ') + (w.length > 6 ? '…' : '');
  return lang === 'fa' ? '\u2068' + excerpt + '\u2069' : excerpt;
};
const changeLabel = (t) => ui`Change ${t.para} · ${opening(t.new_plain || t.old_plain)}`;
const claimsOf = (t) => { const c = th(t.change); return c ? (c.claims || []).filter((x) => (x.supports || []).includes(t.id)) : []; };
/** The claims that go with one proposed paragraph, and what would show a claim that still needs evidence. */
function claimLines(t) {
  const cl = claimsOf(t); if (!cl.length) return null;
  return el('ul', { class: 'chclaims for-para' }, ...cl.map((x) => el('li', { class: 'chclaim st-' + (x.state || 'open').replace(' ', '-') }, el('span', { dir: 'auto' }, ui('Claim: ') + x.statement + ' '),
    x.evidence === 'needs' ? el('span', { class: 'evchip needs' }, ui('Evidence needed') + (x.settle ? ' · ' + x.settle : '')) : el('span', { class: 'evchip has' }, ui('Source provided') + (x.source || x.source_url ? ' · ' + (x.source_url || x.source) : '')))));
}
/** A link that changed, or a change that is only formatting, which the paper words alone would hide. */
function linkNote(t) {
  const lb = (t.links_before || []).join(', '), la = (t.links_after || []).join(', ');
  if (lb !== la) return el('p', { class: 'hint linknote', dir: 'auto' }, ui('Link changed: ') + (lb || 'none') + ' → ' + (la || 'none'));
  if (t.old_plain && t.new_plain && t.old_plain === t.new_plain && !t.conflict) return el('p', { class: 'hint linknote' }, ui('Only formatting changed: the words are the same.'));
  return null;
}
const aiTag = (t) => (t && t.ai ? el('span', { class: 'aitag', title: t.ai_model ? ui('Written with AI: ') + t.ai_model : ui('The proposer says an AI wrote or rewrote this') }, ui('Written with AI')) : null);
/** One server operation for proposed changes: it applies exactly the wording that was submitted, records the decision and the credit and saves, or does nothing. */
async function decideChange(ids, status_, reason, selection) {
  if (!(await flushSave())) { toast(ui('Your last changes are not saved yet. Try again in a moment.'), 'warn'); return false; }
  const shown = Object.fromEntries(ids.map((i) => [i, (th(i) || {}).new_plain || '']));
  let r;
  try { r = await api('api/changedecide', { id: S.id, version: S.version, status: status_, tids: ids, reason: reason || undefined, shown, ...selection }); }
  catch (e) {
    toast(e.message, 'err');
    if (e.status === 409) { try { const f = await api('api/file?id=' + encodeURIComponent(S.id)); setThreads(f.threads || []); if (!S.live) adopt(f.text, f.version); } catch { /* keep what is shown */ } }
    return false;
  }
  setThreads(r.threads); if (!S.live) adopt(r.text, r.version);
  if (!r.undo) { toast(status_ === 'rejected' ? ui(decision.status.declined) : ui(decision.status.accepted), 'ok'); return true; }
  toast(ui(decision.status[selection ? 'partial' : status_ === 'accepted' ? 'accepted' : 'declined']) + ' · ' + ids.length, 'ok', { label: ui('Undo'), fn: async () => {
    try { const u = await api('api/changeundo', { id: S.id, token: r.undo }); setThreads(u.threads); if (!S.live) adopt(u.text, u.version); toast(ui('Undone.'), 'ok'); } catch (e) { toast(e.message, 'err'); }
  } });
  return true;
}
function askReason(title, submit) { composer({ title, placeholder: ui(decision.reason), submit }); }
async function decide(tid, status_, it, reason) {
  if (isChangeSug(th(tid))) return openChanges();
  if (!await flushSave()) return toast(ui('Your last changes are not saved yet. Try again in a moment.'), 'warn');
  const action = status_ === 'accepted' ? 'accept' : 'reject';
  const id = S.id;
  const current = () => findCritic(getText()).find(item => item.id === tid);
  const mark = current();
  const same = it.kind === 'suggest'
    ? collectItems(rich.editor).some(row => row.id === tid && row.del === it.del && row.add === it.add)
    : mark?.raw === it.raw;
  if (!mark || !same) return toast(ui('Check the latest changes and retry.'), 'warn');
  try {
    const r = await api('api/decide', { id, shown: { [tid]: mark.raw }, items: [{ tid, status: status_, reason: reason || undefined }] });
    if (id !== S.id) return;
    if (current()?.raw !== mark.raw) return toast(ui('Check the latest changes and retry.'), 'warn');
    delete S.drafts['decision:' + id + ':' + tid];
    setThreads(r.threads);
  }
  catch (e) { toast(e.message, 'err'); return false; }   // refused: nothing is applied to the text
  if (S.view === 'rich') { const item = collectItems(rich.editor).find((x) => x.id === tid); if (item) resolveSuggestion(rich.editor, item, action); }
  else { const x = findCritic(source.get()).find((i) => i.id === tid); if (x) source.replace(resolveItem(source.get(), x.index, action), source.view.state.selection.main.head); }
  const saved = await flushSave();
  if (S.id !== id) return;
  const flushed = await act({ action: 'flush' });
  if (saved && flushed) toast(ui(status_ === 'accepted' ? decision.status.accepted : decision.status.declined), 'ok');
}
async function decideAll(status_, only, reason) {
  if (S.reviewer) return;
  // Recheck the displayed group when the person submits a reason. A poll
  // may have closed a thread or made a change require its own decision.
  const items = findCritic(getText()).filter(x => {
    const t = th(x.id);
    return ['add', 'del', 'sub'].includes(x.type) && t?.kind === 'suggestion' &&
      t.status === 'open' && !t.solo && (!only || only.includes(x.id));
  });
  const ids = [...new Set(items.map(x => x.id))];
  const changes = ids.filter(id => isChangeSug(th(id)));
  const plain = ids.filter(id => !isChangeSug(th(id)));
  if (changes.length && status_ === 'accepted') return openChanges();
  if (S.me.features?.review_session && new Set(changes.map(id => th(id).change)).size > 1) return openChanges();
  if (changes.length && status_ === 'rejected' && !reason) {
    return askReason(ui(decision.reason), why => decideAll(status_, ids, why));
  }
  if (plain.length) await decidePlain(status_, plain, reason);
  if (changes.length) await decideChange(changes, status_, reason);
}
async function decidePlain(status_, only, reason) {
  if (!await flushSave()) return toast(ui('Your last changes are not saved yet. Try again in a moment.'), 'warn');
  const action = status_ === 'accepted' ? 'accept' : 'reject';
  let before = getText();
  let text = before;
  const items = findCritic(text).filter((x) => ['add', 'del', 'sub'].includes(x.type) && (!only || only.includes(x.id)));
  if (!items.length) return;
  for (const x of [...items].reverse()) text = resolveItem(text, x.index, action);
  const ids = items.filter((x) => x.id).map((x) => ({ tid: x.id, status: status_, reason: reason || undefined }));
  const id = S.id, shown = Object.fromEntries(items.map(x => [x.id, x.raw]));
  try {
    const r = await api('api/decide', { id, items: ids, shown });
    if (id !== S.id) return;
    setThreads(r.threads);
  } catch (e) { return toast(e.message, 'err'); }
  if (getText() !== before) {
    before = text = getText();
    const current = findCritic(text).filter(x => x.id && only.includes(x.id));
    if (current.length !== items.length || current.some(x => shown[x.id] !== x.raw))
      return toast(ui('Check the latest changes and retry.'), 'warn');
    for (const x of current.reverse()) text = resolveItem(text, x.index, action);
  }
  const sc = $(S.view === 'rich' ? '#pane-rich .scroll' : '#preview-scroll'); const top = sc ? sc.scrollTop : 0;
  enterView(S.view, text); S.dirty = true; if (sc) sc.scrollTop = top;
  if (!await flushSave()) return;
  await act({ action: 'flush' });
  toast(ui`${items.length} suggestion${items.length === 1 ? '' : 's'} ${ui(status_)}.`, 'ok', { label: ui('Undo'), fn: async () => {
    if (S.id !== id || getText() !== text) return toast(ui('The text changed since this decision. Undo would overwrite those edits.'), 'warn');
    if (!await act({ action: 'undo_decide', tids: ids.map(x => x.tid) }) || getText() !== text) return;
    enterView(S.view, before); S.dirty = true; await flushSave(); await act({ action: 'flush' });
  } });
}

// ---- margin -----------------------------------------------------------------------------------------------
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
function threadEntry(it, top, { active, onFocus, legacy }) {
  if (it.id) {
    const t = th(it.id);
    if (!t) return null;                       // mark just saved, thread still on its way
    if (t.status !== 'open') return null;
    if (S.filter && typeOf(t) !== S.filter) return null;
    return { top, card: threadCard(t, it, { active, onFocus }), id: it.id };
  }
  return legacy ? { top, card: legacy() } : null;
}
function richEntries() {
  const ed = rich.editor, view = ed.view, sel = ed.state.selection;
  const out = [];
  if (!S.filter) for (const c of S.checks || []) { const e = checkEntry(ed, c); if (e) out.push(e); }
  if (WIDE() && !S.sheet && Object.keys(S.owners || {}).length) {
    const headings = [...view.dom.querySelectorAll('h1,h2,h3,h4')];
    for (const [heading, names] of Object.entries(S.owners)) {
      const match = headings.filter(node => node.textContent.trim() === heading);
      if (match.length !== 1) continue;
      out.push({ top: match[0].getBoundingClientRect().top, owner: true,
        card: el('div', { class: 'section-owner' }, ui('Section owner'), ' · ', el('bdi', {}, names.join(', '))) });
    }
  }
  const items = collectItems(ed);
  for (const it of items) {
    let top; try { top = view.coordsAtPos(it.from).top; } catch { top = 0; }
    const focus = () => { ed.chain().focus().setTextSelection(it.point ? it.from : { from: it.from, to: it.to }).run(); };
    const active = sel.from >= it.from && sel.from <= it.to;
    if (it.ids && it.ids.length) { it.ids.forEach((id) => { const e = threadEntry({ ...it, id }, top, { active, onFocus: focus }); if (e) out.push(e); }); continue; }
    if (it.id) {
      const e = threadEntry(it, top, { active, onFocus: focus });
      if (e && !S.reviewer && it.kind === 'suggest' && !S.filter)
        paragraphButtons(ed, items, it, e.card, decideAll, id => th(id)?.status === 'open' && !th(id).solo);
      if (e) out.push(e);
      continue;
    }
    if (it.kind === 'comment') {
      out.push({ top, card: legacyCard(it.text, { active, onFocus: focus, onReply: (r) => { const item = it; const t = it.text + COMMENT_SEP + cleanComment((S.me.name) + ': ' + r); ed.view.dispatch(item.point ? ed.state.tr.setNodeMarkup(item.from, undefined, { text: t }) : ed.state.tr.removeMark(item.from, item.to, ed.schema.marks.comment).addMark(item.from, item.to, ed.schema.marks.comment.create({ text: t }))); }, onResolve: () => removeComment(ed, it) }) });
    } else out.push({ top, card: suggestPlain({ add: short(it.add), del: short(it.del), onFocus: focus, onAccept: () => resolveSuggestion(ed, it, 'accept'), onReject: () => resolveSuggestion(ed, it, 'reject') }) });
  }
  return out;
}

// ---- checks beside the text (R3): the open checks of the study register that touch a paragraph, shown in the margin ----------
const plainAnchor = (a) => a.replace(/^\s*\d+\.\s+/, '').replace(/[*_`]/g, '').replace(/\s+/g, ' ').trim();
function checkEntry(ed, c) {
  const key = plainAnchor(c.anchor || ''); if (!key) return null;
  let at = -1, end = 0;
  ed.state.doc.descendants((n, pos) => { if (at < 0 && n.isTextblock && n.textContent.replace(/\s+/g, ' ').includes(key)) { at = pos; end = pos + n.nodeSize; } return at < 0; });
  if (at < 0) return null;
  let top; try { top = ed.view.coordsAtPos(at + 1).top; } catch { top = 0; }
  const answer = () => { if (S.sheet) closeSheet(); ed.chain().focus().setTextSelection(at + 1).run(); setTimeout(() => { startComment(); if (S.draft) S.draft.check = c; }, 200); };   // after the selection has settled, so the margin is not redrawn under the new box
  const card = el('div', { class: 'card check', 'data-check': c.id },
    el('div', { class: 'sghead' }, c.kind === 'proof-needed' ? ui('Open check: proof needed') : ui('Open check')),
    el('div', { class: 'chk-text' }, c.margin),
    el('div', { class: 'row' }, el('button', { class: 'btn small primary', onclick: (e) => { e.stopPropagation(); answer(); } }, ui('Answer'))));
  return { top, card, check: c.id };
}
/** Open items whose words were changed: never dropped, listed first. */
function lostThreads() { return Object.values(S.threads).filter((t) => t.status === 'open' && !t.anchored && !t.unplaced && (!S.sheet || t.kind === 'comment') && (!S.filter || typeOf(t) === S.filter)); }
/** G7: questions the author made from the discussion: they belong to a part of the document, not to a sentence. */
function looseThreads() { return Object.values(S.threads).filter((t) => t.status === 'open' && t.unplaced && (!S.sheet || t.kind === 'comment') && (!S.filter || typeOf(t) === S.filter)); }
function looseCard(list) {
  const card = el('div', { class: 'card loose' }, el('div', { class: 'sghead' }, ui`From the discussion (${list.length})`),
    el('div', { class: 'chk-text' }, ui('Questions made from what people wrote in the discussion. They belong to a part of the document, not to a sentence.')));
  list.forEach((t) => { const c = threadCard(t, {}, { active: false }); c.style.position = 'static'; c.classList.add('inlost'); c.insertBefore(el('div', { class: 'quote', dir: 'auto' }, ui('In: ') + (t.section || ui('the whole document'))), c.children[1] || null); card.append(c); });
  return card;
}
function lostCard(list) {
  const card = el('div', { class: 'card lost' }, el('div', { class: 'sghead' }, ui`Lost its place (${list.length})`),
    el('div', { class: 'chk-text' }, ui('The words these were raised on were changed. They stay here until someone closes them.')));
  list.forEach((t) => { const c = threadCard(t, {}, { active: false }); c.style.position = 'static'; c.classList.add('inlost'); c.insertBefore(el('div', { class: 'quote', dir: 'auto' }, '\u201c' + short(t.quote || '', 90) + '\u201d'), c.children[1] || null); card.append(c); });
  return card;
}
/** Filter chips with counts: shown when more than one kind of item is open. */
function renderTypebar() {
  const bar = $('#typebar'); if (!bar) return;
  const open = S.id ? Object.values(S.threads).filter((t) => t.status === 'open' && (t.anchored || t.kind === 'comment')) : [];
  const counts = {}; open.forEach((t) => { counts[typeOf(t)] = (counts[typeOf(t)] || 0) + 1; });
  const kinds = Object.keys(TYPES).filter((k) => counts[k]);
  if (S.filter && !counts[S.filter]) S.filter = null;
  if (!S.id || (kinds.length < 2 && !S.filter)) { bar.className = ''; bar.replaceChildren(); return; }
  const chip = (key, label, n) => el('button', { class: 'fchip' + ((S.filter || '') === key ? ' on' : ''), 'data-filter': key, 'aria-pressed': String((S.filter || '') === key), onclick: () => { S.filter = key || null; renderMargin(); } }, `${label} ${n}`);
  bar.replaceChildren(chip('', ui('All'), open.length), ...kinds.map((k) => chip(k, TYPES[k].one, counts[k])));
  bar.className = 'on';
}
function suggestPlain({ add, del, onAccept, onReject, onFocus }) {
  const card = el('div', { class: 'card suggest', onclick: () => !S.sheet && onFocus && onFocus() });
  const body = el('div', { class: 'sgbody' });
  if (del && add) body.append(el('del', {}, del), ' ', el('span', { class: 'arrow' }, ui('becomes')), ' ', el('ins', {}, add)); else if (add) body.append(el('ins', {}, add)); else body.append(el('del', {}, del));
  card.append(el('div', { class: 'sghead' }, ui('Suggested change')), body);
  if (!S.reviewer) card.append(el('div', { class: 'row' }, el('button', { class: 'btn small primary', onclick: (e) => { e.stopPropagation(); onAccept(); } }, ui(decision.choices.accept)), el('button', { class: 'btn small', onclick: (e) => { e.stopPropagation(); onReject(); } }, ui(decision.choices.decline))));
  return card;
}
function sourceEntries() {
  const text = source.get(), out = [];
  const pos = (i) => { const n = $('#preview').querySelector(`[data-ci="${i}"]`); return n ? n.getBoundingClientRect().top : 0; };
  const apply = (t) => source.replace(t, source.view.state.selection.main.head);
  for (const it of findCritic(text)) {
    if (it.hidden) continue;
    const top = pos(it.index);
    const focus = () => source.view.dispatch({ selection: { anchor: it.start }, scrollIntoView: true });
    if (it.ids && it.ids.length) { it.ids.forEach((id) => { const e = threadEntry({ ...it, id }, top, { onFocus: focus }); if (e) out.push(e); }); continue; }
    if (it.id) { const e = threadEntry(it, top, { onFocus: focus }); if (e) out.push(e); continue; }
    if (it.type === 'hl' || it.type === 'cmt') {
      out.push({ top, card: legacyCard(it.comments.join(COMMENT_SEP), { onFocus: focus,
        onReply: (r) => apply(text.slice(0, it.end) + `{>>${cleanComment(myByline() + ': ' + r)}<<}` + text.slice(it.end)),
        onResolve: () => apply(resolveItem(text, it.index, 'accept')) }) });
    } else {
      const add = it.type === 'add' ? it.text : it.type === 'sub' ? it.new : '', del = it.type === 'del' ? it.text : it.type === 'sub' ? it.old : '';
      out.push({ top, card: suggestPlain({ add: short(add), del: short(del), onFocus: focus, onAccept: () => apply(resolveItem(text, it.index, 'accept')), onReject: () => apply(resolveItem(text, it.index, 'reject')) }) });
    }
  }
  return out;
}
let marginRaf = 0;
function queueMargin() { cancelAnimationFrame(marginRaf); marginRaf = requestAnimationFrame(renderMargin); }
function renderMargin() {
  if (!S.id || !['rich', 'source'].includes(S.view) || $('#pane-history').classList.contains('on')) return;
  const ae = document.activeElement;
  const focused = ae && ae.classList && ae.classList.contains('reply-in') ? { tid: ae.dataset.tid, draft: S.draft && ae === S.draft.ta, pos: ae.selectionStart } : null;
  const entries = S.view === 'rich' ? richEntries() : sourceEntries();
  if (S.draft) entries.push({ top: S.draft.top || 0, card: draftCard(), draft: true });
  const lost = lostThreads(), loose = looseThreads();
  if (lost.length) entries.push({ top: -1e9, card: lostCard(lost), lost: true });
  if (loose.length) entries.push({ top: -1e9 + 1, card: looseCard(loose), lost: true });
  if (WIDE() && !S.sheet) {
    const margin = S.view === 'rich' ? $('#rich-margin') : $('#preview-margin'), wrap = S.view === 'rich' ? $('#rich-wrap') : $('#preview-wrap');
    layoutMargin(margin, wrap, entries);
  } else if (S.sheet) {
    const list = $('#sheet-list'), threads = $('#thread-list');
    list.replaceChildren();
    threads.replaceChildren();
    const shown = new Set();
    for (const { id, card, draft } of entries) {
      if (id) shown.add(id);
      if (draft) threads.prepend(card);
      else if (th(id)?.kind === 'suggestion' || card.classList.contains('suggest')) list.append(card);
      else threads.append(card);
    }
    // A proposed change with no matching mark still needs an individual review.
    for (const row of reviewRows(Object.values(S.threads))) {
      if (!row.suggestion || shown.has(row.id)) continue;
      const t = th(row.id);
      list.append(el('div', { class: 'card suggest' }, el('bdi', {}, row.author),
        el('p', { dir: 'auto' }, el('del', {}, row.before), ' ', el('ins', {}, row.after)),
        row.message && el('p', { dir: 'auto' }, row.message), ui('Lost its place'),
        t.change && el('button', { class: 'btn', onclick: () => { closeSheet(); openChanges(); } }, ui('See proposed changes'))));
    }
    if (!S.draft && !S.reviewer && PHONE() && !S.filter && !S.me.features?.review_session) {
      const ids = [...new Set(entries.map(e => e.id).filter(id => {
        const t = th(id);
        return t?.kind === 'suggestion' && t.status === 'open' && !t.solo && !t.change;
      }))];
      const count = ids.length;
      if (count > 1) list.append(el('div', { class: 'row' },
        el('button', { class: 'btn small', onclick: () => decideAll('accepted', ids) }, ui`Accept all (${count})`),
        el('button', { class: 'btn small', onclick: () => decideAll('rejected', ids) }, ui('Reject all'))));
    }
    if (!list.childNodes.length) list.append(el('p', { class: 'none' }, ui('No open suggestions.')));
  }
  document.querySelectorAll('.reply-in:not(.draft-in)').forEach((ta) => { if (ta.value) ta.style.height = ta.scrollHeight + 'px'; });
  if (focused) { const ta = focused.draft ? S.draft.ta : document.querySelector(`.reply-in[data-tid="${focused.tid}"]`); if (ta) { ta.focus(); ta.setSelectionRange(focused.pos, focused.pos); } }
  if (S.draft && !S.draft.focused && (WIDE() || S.sheet)) { S.draft.focused = true; S.draft.ta.focus(); }
  renderBars();
  const n = entries.filter((e) => !e.draft && !e.lost && !e.check && !e.owner).length + lost.length + loose.length;
  renderTypebar();
  S.openCount = n; const bd = $('#btn-more .badge'); if (bd) { bd.textContent = n || ''; bd.hidden = !n; }
}
window.addEventListener('resize', () => { queueMargin(); updateChip(); });
document.addEventListener('load', () => queueMargin(), true);
function reviewRule(paper) {
  if (S.sandbox) return ui('Practice only: deleted within a day. Not public.');
  const audience = isCopy()
    ? ui('Only people with access to this copy can see its notes and suggestions.')
    : ui('The author and invited collaborators see comments and suggestions here immediately.');
  const paragraphs = !paper ? '' : S.me.account && !isPlain()
    ? ui('Members can see paragraph posts on the saved paper. A moderator checks first contributions before sharing them.')
    : isCopy() ? ui('Paragraph posts go directly to the saved paper’s author and invited readers.') : '';
  return [audience, paragraphs, ui('Public posts wait for a person’s approval.')].filter(Boolean).join(' ');
}

function openReview({ suggestions = false, paragraph, section, opener } = {}) {
  if (!S.id) return;
  if ($('#pane-history').classList.contains('on')) closeHistory();
  if (S.sheet) closeSheet();
  S.filter = null;
  const paper = paragraph?.id || commentPaper(S);
  const review = reviewPanel(el, { suggestions, rule: reviewRule(paper), close: closeSheet });
  const { panel, threads } = review;
  const saved = el('div'), cards = el('div', { id: 'thread-list' });
  const discussion = documentDiscussion(section);
  threads.append(cards, saved, discussion);
  review.suggestions.append(el('div', { id: 'sheet-list' }));
  const overview = () => {
    cards.hidden = discussion.hidden = false;
    paperThreads(el, saved, {
      owners: S.owners, jump: jumpToText,
      load: paper && (() => api('api/comments?discussion=1&id=' + encodeURIComponent(paper))),
      open: selected => compose({ selected })
    });
  };
  function compose({ selected, cursor }) {
    cards.hidden = discussion.hidden = true;
    const host = el('div');
    saved.replaceChildren(el('button', { class: 'btn small', onclick: () => {
      overview();
      $('#threads-tab').focus();
    } }, ui('All threads')), host);
    mountComments({ id: paper, selected, cursor, panel, host });
    if (!paragraph || !cursor) $('#threads-tab').focus();
    threads.scrollTop = 0;
  }
  $('.pane.on .margin')?.replaceChildren();
  S.sheet = panel;
  S.sheetOpener = opener || (isCopy() ? '#btn-more' : '.review-list-open');
  document.body.append(panel);
  // Reason prompts and undo must stay inside the native dialog's focus scope.
  panel.append($('#modal-root'), $('#toast'));
  panel.onclose = () => { if (S.sheet === panel) closeSheet(); };
  if (paper) panel.addEventListener('close', refreshQuotes);
  panel.showModal();
  if (paragraph) compose(paragraph);
  else overview();
  paintDiscussion();
  renderMargin();
  if (section !== undefined) discussion.querySelector('textarea').focus();
}

function jumpToText(row) {
  closeSheet();
  const richView = S.view === 'rich';
  if (row.paper) {
    const range = richView && mappedQuote(rich.editor.state, row.id);
    if (range) return rich.editor.chain().focus().setTextSelection(range).scrollIntoView().run();
    return visitParagraph(row.paragraph.anchor, row.paragraph.plain || row.paragraph.text, row.quote);
  }
  const items = richView ? collectItems(rich.editor) : findCritic(source.get());
  const item = items.find(it => it.id === row.id || it.ids?.includes(row.id));
  if (!item) return toast(ui('The text moved. Select it again.'), 'warn');
  if (richView) rich.editor.chain().focus().setTextSelection({ from: item.from, to: item.to }).scrollIntoView().run();
  else {
    source.view.dispatch({ selection: { anchor: item.start, head: item.end }, scrollIntoView: true });
    source.focus();
  }
}
function reviewCards(suggestions) {
  openReview({ suggestions, opener: suggestions ? '#revbar .review-open' : '#btn-more' });
}
function closeSheet() {
  const panel = S.sheet;
  if (!panel) return;
  S.sheet = false;
  document.body.append($('#modal-root'), $('#toast'));
  panel.close();
  panel.remove();
  renderMargin();
  ($(S.sheetOpener) || $('.review-list-open'))?.focus();
  S.sheetOpener = null;
}
// tapping highlighted text on a phone opens the sheet at that card
document.addEventListener('click', (e) => {
  const change = e.target.closest?.('#rich .sg-add, #rich .sg-del');
  if (change && !WIDE() && rich.editor.state.selection.empty) {
    const position = rich.editor.view.posAtDOM(change, 0);
    const item = collectItems(rich.editor).find(i => i.kind === 'suggest' && i.from <= position && i.to > position);
    if (item?.id && th(item.id)?.status === 'open' && th(item.id).uid !== S.me.handle) {
      S.filter = null;
      focusThread(item.id);
    }
    return;
  }
  const m = e.target.closest && e.target.closest('mark.cm-hl'); if (!m || WIDE()) return;
  openReview();
  const id = m.dataset.text; const c = $(`#thread-list [data-tid="${id}"]`); if (c) c.scrollIntoView({ block: 'nearest' });
});

function queuePreviewMargin() { requestAnimationFrame(renderMargin); }
function refreshPreview() {
  if (S.view !== 'source') return;
  $('#preview').innerHTML = renderPreview(source.get());
  renderMargin();
}
(() => {
  const sc = $('#cm .cm-scroller');
  sc && sc.addEventListener('scroll', () => {
    const p = $('#preview-scroll');
    const r = sc.scrollTop / Math.max(1, sc.scrollHeight - sc.clientHeight);
    p.scrollTop = r * (p.scrollHeight - p.clientHeight);
  });
})();

// selection chip: select, one click, type
/** On a phone the formatting and comment buttons sit in a strip that shows only while the text is being touched; the suggest buttons only while words are selected. */
function phoneBar() {
  let focus = false, sel = false;
  try {
    if (S.id && ['rich', 'source'].includes(S.view) && !$('#pane-history').classList.contains('on')) {
      if (S.view === 'rich') { focus = rich.editor.isFocused; sel = focus && !rich.editor.state.selection.empty; }
      else { focus = source.view.hasFocus; const s = source.selection(); sel = focus && s.from !== s.to; }
    }
  } catch { /* leave as is */ }
  document.body.classList.toggle('ed-focus', focus && !S.draft); document.body.classList.toggle('sel-on', sel);
}
$('#rich').addEventListener('focusin', () => requestAnimationFrame(phoneBar));
document.addEventListener('focusout', () => setTimeout(() => updateChip(), 250));
if (window.visualViewport) {   // keep the strip above the on-screen keyboard
  const kb = () => { const v = window.visualViewport; document.documentElement.style.setProperty('--kb', Math.max(0, window.innerHeight - v.height - v.offsetTop) + 'px'); };
  window.visualViewport.addEventListener('resize', kb); window.visualViewport.addEventListener('scroll', kb);
}
function updateChip() {
  phoneBar();
  const chip = $('#chip');
  if (!S.id || commentPaper(S) || S.draft || !['rich', 'source'].includes(S.view) || $('#pane-history').classList.contains('on')) { chip.classList.remove('on'); $('#chip-raise').classList.remove('on'); return; }
  let c = null;
  try {
    if (S.view === 'rich') { const s = rich.editor.state.selection; if (!s.empty && rich.editor.isFocused) c = rich.editor.view.coordsAtPos(s.to); }
    else { const s = source.selection(); if (s.from !== s.to && source.view.hasFocus) c = source.view.coordsAtPos(s.to); }
  } catch { c = null; }
  if (!c) { chip.classList.remove('on'); $('#chip-raise').classList.remove('on'); return; }
  chip.style.left = Math.max(8, Math.min(window.innerWidth - 120, c.left - 10)) + 'px';
  chip.style.top = Math.max(60, c.top - 40) + 'px';
  chip.classList.add('on');
  const cr = $('#chip-raise'); cr.style.left = (chip.offsetLeft + chip.offsetWidth + 4) + 'px'; cr.style.top = chip.style.top; cr.classList.add('on');
}
$('#chip').addEventListener('mousedown', (e) => e.preventDefault());
$('#chip').addEventListener('click', startComment);
function raiseMenu(anchor) {
  closeRaise();
  if (!S.id) return;
  const menu = el('div', { id: 'raise-menu', role: 'menu', 'aria-label': isPaper() && proposable() ? ui('Ask or report') : ui('Raise') },
    ...RAISE.map(([k, label]) => el('button', { role: 'menuitem', class: 'ritem t-' + k, onmousedown: (e) => e.preventDefault(), onclick: () => { closeRaise(); startComment(k); } }, el('span', { class: 'sign', 'aria-hidden': 'true' }, TYPES[k].sign), ' ' + (k === 'idea' && isPaper() && proposable() ? ui('Share an idea without editing') : label))));
  document.body.append(menu);
  if (PHONE()) menu.classList.add('sheet');
  else { const r = anchor.getBoundingClientRect(); menu.style.left = Math.max(8, Math.min(window.innerWidth - 220, r.left)) + 'px'; menu.style.top = (r.bottom + 4) + 'px'; }
  if (!PHONE() || document.activeElement === anchor) menu.querySelector('button').focus();   // on a touch screen a first item marked before any touch looks like a choice
  menu.addEventListener('keydown', (e) => { if (e.key === 'Escape') { closeRaise(); anchor.focus(); } });
  setTimeout(() => document.addEventListener('mousedown', outsideRaise, true), 0);
}
function outsideRaise(e) { const m = $('#raise-menu'); if (m && !m.contains(e.target)) closeRaise(); }
function closeRaise() { const m = $('#raise-menu'); if (m) m.remove(); document.removeEventListener('mousedown', outsideRaise, true); }
$('#chip-raise').addEventListener('mousedown', (e) => e.preventDefault());
$('#chip-raise').addEventListener('click', (e) => raiseMenu(e.currentTarget));
document.addEventListener('keydown', (e) => { if ((e.ctrlKey || e.metaKey) && e.altKey && e.key.toLowerCase() === 'm' &&
    S.id && !S.draft && !$('#modal-root.on, dialog[open], #pane-history.on') &&
    !e.target.closest('input, textarea, select')) { e.preventDefault(); startComment(); } });

// ---- revbar: since line, counts, resolved list, accept all ---------------------------------------------------
function renderRevbar() {
  const bar = $('#revbar'); bar.replaceChildren(); renderTip();
  if (!S.id) { bar.className = ''; return; }
  bar.className = 'on';
  const left = el('div', { class: 'since' });
  const sn = S.since;
  const all = Object.values(S.threads);
  const openSuggestions = all.filter(t => t.kind === 'suggestion' && t.status === 'open');
  const eligible = t => t.kind === 'suggestion' && t.status === 'open' && !t.solo && !t.change;
  const ids = all.filter(eligible).map(t => t.id);
  const sugg = ids.length;
  if (sn && !sn.none && sn.counts && !S.sinceDismissed && (sn.ids.length || (sn.mine_ids || []).length || sn.data)) {
    const c = sn.counts, parts = [], mn = sn.mine || {}, mt = (mn.answered || 0) + (mn.accepted || 0) + (mn.declined || 0);
    if (c.comments) parts.push(ui`left ${c.comments} comment${c.comments > 1 ? 's' : ''}`);
    const pending = sn.ids.filter(id => th(id) && eligible(th(id))).length;
    if (pending) parts.push(ui`${pending} suggestion${pending > 1 ? 's' : ''}`);
    const who = sn.who.join(ui(' and '));
    let line = ui`Since ${sn.since ? fmtShort(sn.since) : ui('your last visit')}: ${who} ${parts.length ? parts.join(ui(' and ')) : ''}`;
    const dn = sn.data ? ui`${sn.data} data question${sn.data > 1 ? 's' : ''} answered` : '';
    if (mt || (!parts.length && dn && !c.replies && !c.resolved)) line = ui('Since your last visit: ') + [mn.answered && ui`${mn.answered} answered`, mn.accepted && ui`${mn.accepted} accepted`, mn.declined && ui`${mn.declined} declined`, dn].filter(Boolean).join(', ');
    const extra = []; if (c.replies) extra.push(`${ui('answered')} ${c.replies}`); if (c.resolved) extra.push(ui`resolved ${c.resolved}`);
    if (extra.length && !mt) line += (parts.length ? ui(', and ') : '') + extra.join(', ');
    if (dn && !line.includes(dn)) line += ' \u00b7 ' + dn;
    left.append(el('span', {}, line + (sn.reasons && sn.reasons.length ? ui('. Reason: ') + sn.reasons.join('; ') : '') + ' · '), el('button', { class: 'linkish', onclick: () => (sn.ids.length || (sn.mine_ids || []).length ? showSince() : $('#btn-ask').click()) }, S.highlight.length ? ui('Next') : ui('Show')), ' ', el('button', { class: 'linkish', title: ui('Hide this line'), onclick: () => { S.sinceDismissed = true; S.highlight = []; renderRevbar(); renderMargin(); } }, '×'));
  }
  bar.append(left, el('span', { class: 'grow' }));
  if (openSuggestions.length) bar.append(el('button', { class: 'btn small review-open',
    onclick: () => reviewCards(true) }, ui`Review suggestions (${openSuggestions.length})`));
  if (!isCopy() && !S.reviewer && all.some(t => t.change && t.status === 'open'))
    bar.append(el('button', { class: 'btn small', onclick: openChanges }, ui('Proposed changes')));
  else if (!isCopy() && !S.reviewer && sugg > 1 && !PHONE()) bar.append(el('button', { class: 'btn small primary', onclick: () => decideAll('accepted', ids) }, ui`Accept all (${sugg})`), el('button', { class: 'btn small', onclick: () => decideAll('rejected', ids) }, ui('Reject all')));
  const resolved = all.filter((t) => t.status === 'resolved' || (t.kind === 'suggestion' && (t.status === 'accepted' || t.status === 'rejected' || t.status === 'partial'))), lost = all.filter((t) => t.status === 'open' && !t.anchored && t.kind === 'comment');
  if (resolved.length || S.panel) bar.append(el('button', { class: 'btn small', id: 'btn-resolved', onclick: () => { S.panel = !S.panel; renderPanel(); } }, ui`Decided (${resolved.length})`));   // K10: not shown at zero
  if (!left.childNodes.length && !openSuggestions.length && (PHONE() || !(resolved.length || S.panel))) bar.className = '';   // nothing to show: the Resolved list is under More
  S.resolvedLabel = ui`Decided (${resolved.length})`;
  renderPanel();
  document.title = (S.waiting || '') + (S.highlight.length || (sn && sn.ids && !S.sinceDismissed) ? `(${(sn && sn.ids ? sn.ids.length : 0)}) ` : '') + (S.titleBase || ui('{brand} Writing'));
}
function showSince() {
  const ids = [...new Set([...(S.since && S.since.mine_ids || []), ...((S.since && S.since.ids) || [])])];
  if (!ids.length) return;
  S.highlight = ids; S.sinceIdx = ((S.sinceIdx ?? -1) + 1) % ids.length;
  renderMargin(); renderRevbar();
  const tid = ids[S.sinceIdx];
  if (!WIDE()) openReview({ suggestions: th(tid)?.kind === 'suggestion' });
  const host = WIDE() ? $('.pane.on .margin') : $('#sheet');
  const c = [...host.querySelectorAll('.card[data-tid]')].find(card => card.dataset.tid === tid);
  if (c) { c.tabIndex = -1; c.focus({ preventScroll: true }); }
  if (c) { c.scrollIntoView({ block: 'center', behavior: 'smooth' }); c.classList.add('pulse'); setTimeout(() => c.classList.remove('pulse'), 1600); }
  const t = th(tid); const mk = document.querySelector(`mark.cm-hl[data-text="${tid}"], [data-tid="${tid}"]`);
  if (mk && mk.scrollIntoView) { const sc = $(S.view === 'rich' ? '#pane-rich .scroll' : '#preview-scroll'); if (sc && t) mk.scrollIntoView({ block: 'center', behavior: 'smooth' }); }
}
function renderPanel() {
  let p = $('#resolved-panel');
  if (!S.panel || !S.id) { p.className = ''; return; }
  const all = Object.values(S.threads);
  const resolved = all.filter((t) => t.status === 'resolved' || (t.kind === 'suggestion' && (t.status === 'accepted' || t.status === 'rejected' || t.status === 'partial'))).sort((a, b) => (b.closed || '').localeCompare(a.closed || ''));
  const lost = all.filter((t) => t.status === 'open' && !t.anchored && t.kind === 'comment');
  p.replaceChildren(el('div', { class: 'ptitle' }, ui('Decided'), el('button', { class: 'x', onclick: () => { S.panel = false; renderPanel(); } }, '×')));
  const row = (t, label, btn) => el('div', { class: 'prow' }, el('div', { class: 'pq' }, '“' + short(t.quote || (t.old ? t.old + ' \u2192 ' : '') + (t.new || ''), 70) + '”'), el('div', { class: 'pm' }, t.messages.length ? `${t.messages[0].who}: ${short(t.messages[t.messages.length - 1].text, 90)}` : ui`${t.author} suggested this`), el('div', { class: 'pw' }, label), btn);
  resolved.forEach((t) => t.kind === 'suggestion'
    ? p.append(row(t, ui`${t.status === 'partial' ? ui(decision.status.partial) : t.status === 'accepted' ? ui(decision.status.accepted) : ui(decision.status.declined)} by ${t.closed_by || ''} ${t.closed ? fmtShort(t.closed) : ''}${t.reason ? ui(' · Reason: ') + t.reason : ''}`, null))
    : p.append(row(t, ui`Resolved by ${t.closed_by || ''} ${t.closed ? fmtShort(t.closed) : ''}`, el('button', { class: 'btn small', onclick: () => reopenThread(t.id) }, ui('Reopen')))));
  if (!resolved.length) p.append(el('div', { class: 'none' }, ui('Nothing decided yet.')));
  p.className = 'on';
}

// ---- W1 to W4: propose a change (the practice room only) ---------------------------------------------------------------------------
const AFFECT_WORDS = { 'main result': ui('The main result'), abstract: ui('The abstract or "In short"'), 'table or figure': ui('A table or a figure'), method: ui('The method'), wording: ui('Only the wording') };
const AFFECT_KEYS = Object.keys(AFFECT_WORDS).filter(k => k !== 'wording');
const isCopy = () => !!(S.copy && S.copy.label);
const proposable = () => !!(S.me && S.me.proposals && S.id && (isCopy() || rootOf(S.id) === S.me.proposals.of));
const paperParams = new URLSearchParams(location.hash.slice(1));
const selectedPaper = paperParams.get('copy') || paperParams.get('fork') || paperParams.get('paper') || paperParams.get('suggest') || new URLSearchParams(location.search).get('paper');
const loadIdentity = (slug = S.me?.proposals?.slug || selectedPaper) =>
  api(slug ? 'api/me?paper=' + encodeURIComponent(slug) : 'api/me');
const isPlain = () => S.me?.proposals?.kind === 'plain';
const isPaper = () => isPlain() || S.me?.proposals?.kind === 'paper';
function proposeLabel(request, count) {
  if (request?.held) return ui('Check status');
  if (request?.status === 'returned') return ui`Send round ${request.sent + 1}`;
  if (!count) return ui('Propose these changes');
  if (lang === 'fa') return `پیشنهاد ${count} تغییر`;
  return count === 1 ? 'Propose 1 change' : `Propose ${count} changes`;
}
const WHERE = () => isPlain() ? ui('the original') : (isPaper() ? ui('the paper') : ui('the practice text'));
/** An invited reviewer is held to comments and suggestions on the paper itself, but in her own copy she writes like an author: nothing becomes the paper until the author accepts. */
function syncRole() {
  const rev = !!S.me && ['reviewer', 'co_writer'].includes(S.me.role) && !isCopy();
  $('#btn-files').hidden = isCopy() && S.files.length <= 1;
  $('#btn-guest').hidden = rev || isCopy() || !!S.me.guest;
  if (rev === S.reviewer) return;
  S.reviewer = rev; document.body.classList.toggle('reviewer', rev);
  $('#btn-version').hidden = rev;
  if (!rev) { S.suggesting = false; rich.setSuggesting(false); $('#pane-rich').classList.remove('suggesting'); }
}
function updateProposeUi() {
  const b = $('#btn-propose'), bar = $('#copybar');
  const status = S.copyStatus;
  b.hidden = !proposable();
  b.className = isCopy() ? 'btn primary' : 'btn';
  b.textContent = isCopy() ? proposeLabel(status?.request, status?.outstanding?.length) :
    S.me?.proposals?.copy ? ui('Go to my copy') : ui('Make your copy');
  b.title = isCopy() ? ui('Tell the author what you changed and why') : ui('Edit your own copy. Only changes the author accepts reach the paper.');
  const ch = Object.values(S.threads).filter((t) => t.kind === 'change'), nopen = ch.filter((t) => t.status === 'open').length;
  const bc = $('#btn-changes'); bc.hidden = isCopy() || !ch.length; bc.textContent = ui('Changes') + (nopen ? ` (${nopen})` : '');
  const nav = $('#copy-nav');
  nav.replaceChildren();
  if (!isCopy()) { bar.className = ''; bar.replaceChildren(); return; }

  const paper = isPaper() && !isPlain();
  const back = paper ? (lang === 'fa' ? 'بازگشت به مقاله' : 'Back to the paper') : ui('Back to ') + WHERE();
  const href = S.reading?.id === S.id ? S.reading.href :
    S.me.proposals?.copy_only ? `/${lang}/papers/${S.me.proposals.slug}/` : null;
  const leave = async e => {
    e.preventDefault();
    const target = e.currentTarget.href;
    if (await flushSave()) location.assign(target);
  };
  nav.append(href ? el('a', { id: 'reading-back', href, onclick: leave }, back) :
    el('button', { id: 'cp-back', class: 'linkish', onclick: () =>
      openFile(S.copy.of + '/' + S.id.split('/').slice(1).join('/')) }, back));

  const heading = paper ? (lang === 'fa' ? `نسخهٔ شما از ${S.copy.of}. ` : `Your copy of ${S.copy.of}. `) : ui('This is your copy. ');
  const hint = paper && lang === 'en' ? 'Change anything; only what the author accepts reaches the paper.' :
    ui('Edit freely. Only changes the author accepts reach the paper.');
  const progress = el('div', { class: 'cp-progress' }, el('span', { id: 'cp-count', 'aria-live': 'polite' }));
  if (paper && S.me.account && (S.me.features?.public_copies || S.me.features?.open_copies)) {
    const url = '/edit/' + lang + '/papers/' + S.me.proposals.slug + '/copies/make/';
    progress.append(' · ', el('a', { href: url + 'compare/', onclick: leave },
      lang === 'fa' ? 'مقایسه با متن اصلی' : 'Compare with the original'));
    if (S.me.features.public_copies) progress.append(' · ', el('a', { href: url, onclick: leave },
      lang === 'fa' ? 'چه کسی می‌بیند؟' : 'Who can see it?'));
  }
  bar.replaceChildren(el('div', { class: 'cptext' }, el('b', {}, heading), hint), progress,
    el('div', { id: 'cpstate', class: 'cpstate' }));
  bar.className = 'on'; refreshCopyState();
}
function refreshOpenCopy() {
  if (!document.hidden && isCopy() && !S.dirty && !S.saving) refreshCopyState();
}
window.addEventListener('focus', refreshOpenCopy);
setInterval(() => {
  if (S.copyStatus?.request?.paragraphs.some(x => x.state === 'open')) refreshOpenCopy();
}, 30000);
async function refreshCopyState(snapshot) {
  if (!isCopy()) return;
  try {
    // Older responses must not replace the count from a later save.
    const id = S.id, refresh = Symbol();
    S.copyRefresh = refresh;
    const c = snapshot || await api('api/copy?label=' + encodeURIComponent(S.copy.label)), box = $('#cpstate');
    if (!box || id !== S.id || refresh !== S.copyRefresh) return;
    S.copyStatus = c;
    const count = c.changes.length;
    $('#cp-count').textContent = lang === 'fa' ? `تاکنون ${count} تغییر` :
      count === 1 ? '1 change so far' : `${count} changes so far`;
    const label = proposeLabel(c.request, c.outstanding?.length);
    $('#btn-propose').textContent = label;
    $('#btn-propose').title = c.request?.held ? label : ui('Tell the author what you changed and why');
    showResume(c);
    const panel = $('#copybar .git-sync');
    if (!c.gitSync || lang !== 'en') panel?.remove();
    else if (!panel) {
      const label = S.copy.label;
      const request = async (source, preview) => {
        if (S.id !== id || !await flushSave() || S.id !== id || S.dirty || S.saving)
          throw new Error(words.staleUpdate);
        const result = await api('api/copy', { action: 'git', label, source, preview, version: S.version });
        if (S.id !== id || S.dirty || S.saving) throw new Error(words.staleUpdate);
        if (preview && result.version) {
          setThreads(result.threads);
          adopt(result.text, result.version);
          await refreshCopyState();
          if (S.id === id) await openSendForm();
        }
        return result;
      };
      $('#copybar').append(gitPanel(el, ui, c.gitSync, request));
    }
    $('#copybar .copy-update-notice')?.remove();
    if (c.update || c.undoUpdate) {
      $('#copybar').append(updateNotice(el, words, c, () => updateMyCopy(), save => updateMyCopy(save)));
    }
    if (!c.request) { box.replaceChildren(); return; }
    if (!isPaper()) {
      const paras = c.request.paragraphs, count = k => paras.filter(x => x.state === k).length;
      const reasons = paras.filter(x => x.reason).map(x => x.reason);
      box.textContent = ui`Sent to the author: ${count('accepted')} accepted, ${count('declined')} declined, ${count('open')} waiting. ${reasons.join(' · ')}`;
      return;
    }
    // A decision belongs to the submitted text. The working copy may have
    // changed again, including a complete reversal of an edit.
    const rows = c.request.paragraphs.map(x => ({
      ...x, label: ui(decision.status[x.state]) + (x.reason ? ' · ' + x.reason : ''),
    }));
    const outcomes = rows.flatMap(x => x.sentences || [x]);
    const n = state => outcomes.filter(x => x.state === state).length;
    const counts = c.request.status === 'returned' ? ui(decision.status.returned) + ' · ' + c.request.reason :
      c.request.held ? ui(decision.status.held) :
      ['accepted','declined','open'].map(key => ui(decision.status[key]) + ' ' + n(key)).join(' · ');
    const reasons = [...new Set(rows.filter(x => ['declined', 'partial'].includes(x.state) && x.reason).map(x => x.reason))];
    const details = el('details', { class: 'outcomes' }, el('summary', {}, counts,
      ...reasons.map(reason => el('bdi', {}, ' · ', reason))),
      ...rows.map(x => el('p', { dir: 'auto' }, el('b', {}, x.label), ' · ', x.after || ui('Removed: ') + x.before)));
    const previous = box.querySelector('details');
    if (previous?.textContent !== details.textContent ||
        box.querySelector('.proposal-link')?.getAttribute('href') !== statusUrl(c.request)) {
      details.open = !!previous?.open;
      box.replaceChildren(el('a', { class: 'proposal-link', href: statusUrl(c.request), target: '_blank', rel: 'noopener' }, words.status), details);
      if (c.request.held) box.append(el('a', { class: 'reply-link', href: '/account/?lang=' + lang + '#submissions', target: '_blank', rel: 'noopener' },
        ui('Track replies in your account')));
    }
    if (S.view === 'rich' && !S.dirty) {
      const current = new Set(c.changes.map(x => x.key));
      rich.editor.view.dispatch(rich.editor.state.tr.setMeta('copyOutcomes', rows.filter(row => current.has(row.key))));
    }
  } catch { /* the line is a help */ }
}
function updateError(e) {
  if (e.data?.unmatched) return words.unmatched;
  if (e.data?.invalid) return words.invalidUpdate;
  if (e.status === 409) return words.staleUpdate;
  return e.message;
}
async function updateMyCopy(save) {
  const id = S.id, label = S.copy.label;
  if (!(await flushSave()) || S.id !== id) return toast(ui('Your last changes are not saved yet. Try again in a moment.'), 'warn');
  const request = body => api('api/copyupdate', { label, ...body });
  const apply = async body => {
    if (S.id !== id || S.dirty || S.saving) throw new Error(words.staleUpdate);
    const result = await request(body);
    if (S.id !== id) return;
    if (!S.dirty && !S.saving) {
      setThreads(result.threads);
      adopt(result.text, result.version);
    }
    await refreshCopyState();
    toast(save ? words.undone : result.equal ? words.equalPaper : words.updated, 'ok');
  };
  try {
    if (save) return await apply({ action: 'undo', save });
    const plan = await request({ action: 'preview' });
    if (S.id !== id) return;
    const dialog = updateDialog(el, words, plan,
      choices => apply({ action: 'finish', fingerprint: plan.fingerprint, choices }), updateError,
      S.copy.of + ' · ' + label);
    document.body.append(dialog);
    dialog.showModal();
  } catch (e) {
    toast(updateError(e), 'err');
    refreshOpenCopy();
  }
}
async function startCopy() {
  await flushSave();
  try {
    const r = await api('api/copy', { action: 'start', paper: S.me.proposals?.slug, doc: S.id.split('/').slice(1).join('/') });
    S.me = await loadIdentity(); await loadFiles(); await openFile(r.start);
  } catch (e) { toast(e.message, 'err'); }
}
async function throwCopy() {
  if (!confirm(ui('Delete your copy? Changes you already sent stay with ') + WHERE() + '.')) return;
  try { const r = await api('api/copy', { action: 'discard', label: S.copy.label }); cancelSaves(); S.id = null; S.copy = null; if (S.me.proposals?.copy_only) return location.assign('/account/?lang=' + lang); S.me = await loadIdentity(); await loadFiles(); await openFile(r.start); toast(ui('Your copy is deleted.'), 'ok'); }
  catch (e) { toast(e.message, 'err'); }
}
$('#btn-propose').addEventListener('click', () => { if (isCopy()) openSendForm(); else if (S.me.proposals.copy) openFile(`${S.me.proposals.copy}/${S.id.split('/').slice(1).join('/')}`); else startCopy(); });
const WAITING = { new:'', waiting:ui(decision.status.open),
  ...Object.fromEntries(Object.entries(decision.status).map(([key, text]) => [key, ui(text)])) };
async function openSendForm() {
  if (!(await flushSave())) return toast(ui('Your last changes are not saved yet. Try again in a moment.'), 'warn');
  const id = S.id;
  let c; try { c = await api('api/copy?label=' + encodeURIComponent(S.copy.label)); } catch (e) { return toast(e.message, 'err'); }
  if (id !== S.id) return;
  if (c.request?.held || S.copyStatus?.request?.held) {
    await refreshCopyState(c);
    return toast(c.request?.held ? ui('Already sent. You can keep editing while you wait for a moderator.') :
      ui('The review status changed. Check your copy for the next step.'), 'ok');
  }
  const err = el('div', { class: 'ferr', role: 'alert', tabindex: '-1' });
  if (!c.changes.length) return toast(ui('Your copy matches the original. Edit a paragraph first.'), 'warn');
  const out = c.changes.filter((x) => c.outstanding.includes(x.key));
  const omitted = c.changes.filter(x => x.omitted);
  const leftOut = omitted.length ? ui('Left out because the author declined these edits. Change the wording to propose them again.') +
    ' ' + omitted.map(x => ui('Change ') + x.n + ' · ' + opening(x.after || x.before)).join(' · ') : '';
  if (!out.length) return toast(leftOut || ui('No new changes to send. Check the decisions in your copy.'), 'warn');
  const title = isPaper() && S.me.features?.proposal_pages ? el('input', { type: 'text', id: 'fr-title',
    maxlength: 140, dir: 'auto', value: (['open', 'returned'].includes(c.request?.status) && c.request.title) ||
      (out[0].after || out[0].before).replace(/\s+/g, ' ').trim().slice(0, 140) }) : null;
  const explain = title && !isPlain() && lang === 'en';
  const summary = el('input', { type: 'text', id: 'fr-summary', required: true, maxlength: 300, dir: 'auto', placeholder: explain ? ui('I added the time so readers know when we measured.') : ui('For example: Brighter lamps, earlier song') });
  const wording = el('input', { type: 'checkbox', id: 'fr-wording', class: 'fr-aff', value: 'wording' });
  if (isPlain() && out.some(change => change.kind === 'add')) wording.disabled = true;
  const claimsBox = el('div', { class: 'claims' });
  let nclaim = 0;
  const describe = x => (x.state === 'declined' ? ui(decision.status.declined) + (x.reason ? ' · ' + x.reason : '') : ui('Change ') + x.n) + ' · ' + opening(x.after || x.before);
  const mkClaim = (paragraph) => {
    const k = ++nclaim;
    const stmt = el('input', { type: 'text', id: 'cl-stmt-' + k, class: 'cl-stmt', maxlength: 300, dir: 'auto', placeholder: ui('One sentence, for example: Bright lamps make blackbirds sing earlier.') });
    const ev = el('select', { id: 'cl-ev-' + k, class: 'cl-ev' }, el('option', { value: 'source' }, ui('A source or a link')), el('option', { value: 'result' }, ui('A result in this paper')), el('option', { value: 'needs' }, ui('It still needs evidence')));
    const src = el('input', { type: 'text', id: 'cl-src-' + k, class: 'cl-src', maxlength: 300, dir: 'auto' }), settle = el('input', { type: 'text', id: 'cl-settle-' + k, class: 'cl-settle', maxlength: 300, dir: 'auto', placeholder: ui('What would show it? (optional)') });
    const srcL = el('label', { for: 'cl-src-' + k }, ''), setL = el('label', { for: 'cl-settle-' + k }, ui('What would show it? (optional)'));
    const sync = () => { const v = ev.value; src.hidden = srcL.hidden = v === 'needs'; settle.hidden = setL.hidden = v !== 'needs'; srcL.textContent = v === 'source' ? ui('The source, or a link') : ui('Which result of this paper'); src.placeholder = v === 'source' ? ui('https://… or a reference') : ui('For example: Table 2'); };
    ev.addEventListener('change', sync); sync();
    const only = out.length === 1;
    const paras = paragraph ? null : el('fieldset', { class: 'cl-paras' }, el('legend', {}, ui('Which changed paragraphs does it support?')), ...out.map((x) => el('label', { class: 'chk' }, el('input', { type: 'checkbox', value: x.key, checked: only }), ' ' + describe(x))));
    const row = el('div', { class: 'claim', 'data-paragraph': paragraph?.key }, paragraph ? el('strong', {}, describe(paragraph)) : null, el('label', { for: 'cl-stmt-' + k }, ui('The claim, in one sentence')), stmt, el('label', { for: 'cl-ev-' + k }, ui('What it rests on')), ev, srcL, src, setL, settle, paras,
      el('button', { type: 'button', class: 'btn small ghost', onclick: () => row.remove() }, ui('Remove this claim')));
    return row;
  };
  if (isPaper()) out.forEach(x => claimsBox.append(mkClaim(x)));
  else claimsBox.append(mkClaim());
  const claimsWrap = el('div', { class: 'claimswrap' }, el('h4', {}, ui('What does your change claim?')), claimsBox, el('button', { type: 'button', class: 'btn small', id: 'fr-addclaim', onclick: () => claimsBox.append(mkClaim()) }, ui('Add a claim')));
  wording.addEventListener('change', () => { claimsWrap.hidden = wording.checked; });
  const affects = AFFECT_KEYS.map((k) => el('label', { class: 'chk' }, el('input', { type: 'checkbox', value: k, class: 'fr-aff' }), ' ' + AFFECT_WORDS[k]));
  const ai = el('input', { type: 'checkbox', id: 'fr-ai' }), aiModel = el('input', { type: 'text', id: 'fr-aimodel', maxlength: 80, dir: 'auto', placeholder: ui('For example: the name of the model') });
  const aiRow = el('div', { class: 'airow', hidden: true }, el('label', { for: 'fr-aimodel' }, ui('Which AI? (optional)')), aiModel);
  ai.addEventListener('change', () => { aiRow.hidden = !ai.checked; });
  const reasons = new Map();
  function reasonField(x) {
    if (!explain) return null;
    const input = el('input', { type: 'text', maxlength: 300, dir: 'auto' });
    reasons.set(x.key, input);
    return el('label', {}, `Why make change ${x.n}? (optional)`, input);
  }
  const list = el('div', { class: 'plainchanges' }, ...out.map((x) => el('div', { class: 'pchange' }, el('span', { class: 'plabel' }, describe(x)),
    x.before && x.after ? wordMarks(x.before, x.after, 'ad', 'added') : el('p', { class: 'ptext', dir: 'auto' }, el('span', { class: x.after ? 'ad' : 'rm' }, x.after || x.before)),
    linkNote({ old_plain: x.before, new_plain: x.after, links_before: x.links_before, links_after: x.links_after }) || '',
    reasonField(x))));
  const rest = c.changes.filter((x) => x.state === 'waiting');
  const done = rest.length ? el('p', { class: 'hint' }, rest.map((x) => ui`Change ${x.n}: ${WAITING[x.state]}`).join(' · ')) : null;
  const memberProposal = isPaper() && !isPlain() && S.me.account;
  const heading = proposeLabel(c.request);
  const reply = c.request?.status === 'returned' ?
    el('textarea', { id: 'fr-reply', maxlength: 300, dir: 'auto' }) : null;
  const returned = c.request?.paragraphs.filter(x => x.state === 'returned') || [];
  const unchanged = reply && returned.length === out.length && returned.every(x => c.outstanding.includes(x.key));
  const sendLabel = reply || lang === 'fa' ? heading : ui('Send proposal');
  const go = el('button', { class: 'btn primary', id: 'fr-send', type: 'submit' }, sendLabel);
  const checked = isPlain() ? el('input', { type: 'checkbox', required: true }) : null;
  const form = el('form', { class: 'modal send', role: 'dialog', 'aria-label': heading, novalidate: true },
    el('h3', {}, heading), el('p', {}, isPlain() ? ui('Invited readers can see your proposal. The person responsible for this text decides on each paragraph.') : memberProposal
      ? ui('A moderator takes a first look at each new proposal. If they pass it on, invited reviewers can see it and later edits. The author decides what to accept.')
      : isPaper() ? ui('Everyone invited to this paper can see your proposal. The author decides on each paragraph. You can keep editing and send an update.') : ui('Other guests see your proposal under your pen name. They decide on each paragraph. You can keep editing and send an update.')),
    title ? el('label', { for: 'fr-title' }, lang === 'fa' ? 'عنوان' : ui('Title')) : null, title,
    leftOut ? el('p', { class: 'hint', dir: 'auto' }, leftOut) : null,
    reply ? el('p', { dir: 'auto' }, c.request.reason) : null,
    reply ? el('label', { for: 'fr-reply' }, unchanged ?
      ui('No wording changed. Revise a paragraph or reply to the author’s request.') :
      ui('Reply to the author’s request (optional)')) : null, reply,
    el('h4', {}, ui('What did you change?')), list, done || '', el('label', { for: 'fr-summary' }, explain ? ui('What changed and why does it help?') : ui('In one line')), summary,
    el('label', { class: 'chk' }, wording, ui(' Only wording: no new claim')), claimsWrap,
    checked ? el('label', { class: 'chk' }, checked, ui('This answer claims no more than the paper itself.')) : null,
    el('h4', {}, ui('What does it affect?')), el('div', { class: 'chks' }, ...affects),
    el('h4', {}, ui('Who wrote it?')), el('label', { class: 'chk' }, ai, ui(' An AI wrote or rewrote part of this')), aiRow,
    el('p', { class: 'hint' }, isPaper() ? ui`They read it under your name, ${myByline()}. Leave out private details and account names.` : ui`They read it under your made-up name, ${myByline()}. Leave out names of people and accounts.`),
    err, el('div', { class: 'row end' }, el('button', { type: 'button', class: 'btn ghost', onclick: closeModal }, ui('Cancel')), go));
  const checkFirst = isPaper() && S.me.features?.proposal_checks;
  const checkLabel = lang === 'fa' ? 'بررسی پیش از ارسال' : 'Check before sending';
  const checks = el('ul', { role: 'status', tabindex: -1 });
  let reviewed, generation = 0;
  if (checkFirst) {
    err.before(checks);
    go.textContent = checkLabel;
    form.addEventListener('input', () => {
      generation++;
      reviewed = null;
      checks.replaceChildren();
      go.textContent = checkLabel;
    });
  }
  let fixes;
  // Moderated account submissions cannot send a private paper item key.
  if (workSlug() && S.me.features?.proposal_links && !(lang === 'en' && memberProposal)) {
    try {
      const previous = c.request?.number && ['withdrawn', 'decided'].includes(c.request.status) ? null : c.request?.id;
      fixes = await tasks.sendPicker(workSlug(), previous, explain ? out : null);
      if (fixes) summary.after(fixes.field);
    } catch (e) { err.textContent = e.message; }
    if (id !== S.id) return;
  }
  form.dataset.sticky = '1';
  form.addEventListener('keydown', (e) => { if (e.key === 'Escape') closeModal(); });
  const fail = (msg, target) => { err.textContent = msg; err.focus(); if (target) setTimeout(() => target.focus(), 0); return false; };
  form.addEventListener('submit', async (e) => {
    e.preventDefault(); err.textContent = '';
    if (unchanged && !reply.value.trim()) return fail(ui('No wording changed. Revise a paragraph or reply to the author’s request.'), reply);
    if (!summary.value.trim()) return fail(explain ? ui('Describe the change and why it helps in one sentence.') : ui('Say in one line what you changed.'), summary);
    const rows = wording.checked ? [] : [...claimsBox.children];
    claimsBox.querySelectorAll('.source-error').forEach(e => e.remove());
    claimsBox.querySelectorAll('[aria-invalid]').forEach(field => {
      field.removeAttribute('aria-invalid'); field.removeAttribute('aria-describedby');
    });
    const claims = rows.map((r) => {
      const ev = r.querySelector('.cl-ev').value, v = r.querySelector('.cl-src').value.trim();
      return { statement: r.querySelector('.cl-stmt').value, evidence: ev, source: ev === 'needs' ? '' : v, settle: r.querySelector('.cl-settle').value,
        paragraphs: r.dataset.paragraph ? [r.dataset.paragraph] : [...r.querySelectorAll('.cl-paras input:checked')].map((i) => i.value) };
    });
    if (checked && !checked.checked) return fail(ui('Check the answer against the original.'), checked);
    if (checked && !wording.checked && !claims.some(c => c.evidence === 'source'))
      return fail(ui('Include at least one source.'), claimsBox.querySelector('.cl-ev'));
    if (!wording.checked && !claims.length) return fail(ui('Add a claim, or tick "Only wording: no new claim".'), $('#fr-addclaim'));
    const bad = claims.findIndex((x) => !x.statement.trim());
    if (bad >= 0) return fail(ui('Each claim needs a sentence.'), rows[bad].querySelector('.cl-stmt'));
    const none = claims.findIndex((x) => !x.paragraphs.length);
    if (none >= 0) return fail(ui('Choose at least one paragraph for this claim.'), rows[none].querySelector('.cl-paras input'));
    go.disabled = true;
    let checking;
    try {
      const payload = { lang, checked_source: checked?.checked, fixes: fixes?.value || undefined, copy: S.copy.label, fingerprint: c.fingerprint, reply: reply?.value, title: title?.value, summary: summary.value, wording_only: wording.checked, claims, affects: [...form.querySelectorAll('.fr-aff:checked')].map((i) => i.value), ai: ai.checked, ai_model: ai.checked ? aiModel.value : '' };
      const notes = [...reasons].filter(([, field]) => field.value.trim());
      if (notes.length) payload.paragraph_reasons = Object.fromEntries(notes.map(([key, field]) => [key, field.value.trim()]));
      const signature = JSON.stringify(payload);
      if (checkFirst && reviewed !== signature) {
        checking = generation;
        checks.replaceChildren(el('li', {}, ui('Running checks…')));
        const response = await api('api/copy', { ...payload, action: 'check' });
        go.disabled = false;
        if (generation !== checking) return;
        checks.replaceChildren(...response.checks.map(line =>
          el('li', {}, (line.passed ? '✓ ' : '⚠ ') + line.text)));
        if (response.checks.find(line => line.check === 'privacy')?.passed) {
          reviewed = signature;
          go.textContent = sendLabel;
        }
        checks.focus();
        return;
      }
      const r = await api('api/copy', { ...payload, action: 'send' });
      closeModal();
      if (r.number && r.slug && !r.held && id === S.id && !S.dirty && !S.saving && !hasDraft()) {
        location.assign(statusUrl(r));
        return;
      }
      toast((isPlain() ? ui(decision.status.open) : r.held ? (lang === 'fa' ? 'در صندوق خصوصی نویسنده است.' : ui(decision.status.held)) : isPaper() ? ui('Proposal sent. Everyone invited to this paper can see it. The author decides what to accept.') : ui('Sent. Other guests can now read it and decide.')) + (r.both_wordings ? ui` ${r.both_wordings} paragraph${r.both_wordings > 1 ? 's were' : ' was'} also changed in the original. Reviewers see both wordings.` : '') + (r.unmapped ? ui` ${r.unmapped} claim link${r.unmapped > 1 ? 's point' : ' points'} to a paragraph that needs no decision.` : '') + (r.unplaced ? ui` ${r.unplaced} could not be placed in the text and is listed on its own.` : ''), 'ok', { label: isPaper() ? words.status : ui('Try reviewing your change'), fn: isPaper() ? () => window.open(statusUrl(r), '_blank', 'noopener') : tryReviewing });
      refreshCopyState();
    } catch (e2) {
      if (checking === generation) checks.replaceChildren(el('li', {}, ui('Checks unavailable. Try again later.')));
      go.disabled = false;
      const index = e2.data?.source_index;
      if (Number.isInteger(index) && rows[index]?.isConnected) {
        const field = rows[index].querySelector('.cl-src');
        field.after(el('div', { id: field.id + '-error', class: 'source-error ferr', role: 'alert' }, e2.message));
        field.setAttribute('aria-invalid', 'true');
        field.setAttribute('aria-describedby', field.id + '-error');
        field.focus(); field.scrollIntoView({ block: 'center' }); return;
      }
      err.textContent = e2.message;
      if (e2.status === 409 && e2.data && e2.data.changed) err.append(' ', el('button', { type: 'button', class: 'btn small', onclick: () => { closeModal(); openSendForm(); } }, ui('Check again')));
      err.focus();
    }
  });
  showModal(form); (title || summary).focus();
}
/** After sending: the shared text, with the list of proposed changes open, as the person who decides would see it. */
async function tryReviewing() {
  if (!S.copy) return;
  const target = `${S.copy.of}/${S.id.split('/').slice(1).join('/')}`;
  if (await openFile(target) === false) return;
  openChanges();
}

// The author's side: the list of proposed changes. Each changed paragraph is one of the ordinary suggestions of the text; the buttons here decide them with one server operation.
async function returnProposal(c, reason) {
  if (!await flushSave()) return;
  const body = new URLSearchParams({action:'return', revision:c.return_revision, reason});
  try {
    const response = await fetch(statusUrl(c).replace(/^\/edit\//, ''), {method:'POST', body});
    if (response.ok && response.redirected) return location.assign(response.url);
  } catch { /* Reload before retrying an uncertain decision. */ }
  toast(ui('Reload the proposal.'), 'err');
}
function changeThreads() { return Object.values(S.threads).filter((t) => t.kind === 'change').sort((a, b) => (b.created || '').localeCompare(a.created || '')); }
function paintChanges() {
  const box = $('#changes-box'); if (!box) return;
  const list = changeThreads();
  box.replaceChildren();
  if (!S.reviewer && list.length > 1) {
    list.sort((a, b) => a.status === 'open' && b.status === 'open'
      ? (a.created || '').localeCompare(b.created || '') : Number(b.status === 'open') - Number(a.status === 'open'));
    box.append(el('p', { class: 'hint' }, ui('Proposals waiting for you come first, oldest first.')));
  }
  if (S.me.features?.release_status && S.files.some(f => f.id === S.id && f.release_status)) {
    const ledger = el('details', {}, el('summary', {}, ui('Accepted changes')));
    box.append(ledger);
    ledger.addEventListener('toggle', async () => {
      if (!ledger.open) return;
      const body = el('div');
      ledger.replaceChildren(ledger.firstChild, body);
      try {
        const result = await api('api/release-status?id=' + encodeURIComponent(S.id));
        for (const item of result.accepted) {
          const state = item.version ? ui('Released in version ') + item.version :
            ui('Accepted, not yet released');
          body.append(el('p', {}, [item.number && ui('Proposal ') + item.number,
            ui('Paragraph ') + item.paragraph, state].filter(Boolean).join(' · ')),
            el('blockquote', {dir:'auto'}, item.text));
        }
        if (!result.accepted.length) body.append(ui('Nothing here yet.'));
      } catch { body.append(ui('Could not load accepted changes.')); }
    });
  }
  if (!list.length) box.append(el('p', {}, ui('Nobody has proposed a change to this text yet.')));
  list.forEach((c) => {
    const sg = Object.values(S.threads).filter((t) => t.kind === 'suggestion' && t.change === c.id && t.status !== 'withdrawn').sort((a, b) => (a.para || 0) - (b.para || 0));
    const open = sg.filter((t) => t.status === 'open'), allable = open.filter((t) => !t.solo), solo = open.filter((t) => t.solo);
    const mine = S.me && c.author === S.me.name;
    const card = el('section', { class: 'chcard', 'data-change': c.id },
      el('div', { class: 'chhead' }, avatar(c.author, c.uid), c.test_account ? el('strong', {}, (lang === 'fa' ? ui('TEST') : ui('Test account'))) : null, el('b', {}, c.author + (mine ? ui(' (you)') : '')), el('span', { class: 'when' }, ui(' proposes a change') + (c.sent > 1 ? ui` (sent ${c.sent} times)` : '') + ' · ' + fmtShort(c.created)), c.ai ? el('span', { class: 'aitag', title: ui('The proposer says an AI wrote or rewrote part of this') }, ui('Written with AI')) : null),
      c.number && c.slug ? el('a', { href: statusUrl(c), target: '_blank', rel: 'noopener' },
        (lang === 'fa' ? 'پیشنهاد ' : 'Proposal ') + c.number + (c.title ? ' · ' + c.title : '')) : null,
      el('p', { class: 'chsum', dir: 'auto' }, c.summary),
      c.claims.length ? el('ul', { class: 'chclaims' }, ...c.claims.map((x) => el('li', { class: 'chclaim st-' + (x.state || 'open').replace(' ', '-') }, el('span', { dir: 'auto' }, x.statement + ' '),
        x.evidence === 'needs' ? el('span', { class: 'evchip needs' }, ui('Evidence needed') + (x.settle ? ' · ' + x.settle : '')) : el('span', { class: 'evchip has' }, ui('Source provided')), ' ',
        x.evidence !== 'needs' && (x.source || x.source_url) ? el('span', { class: 'src', dir: 'auto' }, x.source_url || x.source) : null, ' ',
        ['supported', 'unsupported'].includes(x.state) ? el('span', { class: 'evchip ' + (x.state === 'supported' ? 'ok' : 'no') },
          x.state === 'supported' ? ui('Supported by the source') : ui('Unsupported by the source')) : null,
        x.unmapped ? el('span', { class: 'hint' }, ui(' Not tied to a paragraph that needs a decision.')) : null))) : c.wording_only === false ? null : el('p', { class: 'hint' }, ui('Only wording: no new claim.')),
      c.affects.length ? el('p', { class: 'hint' }, ui('Affects: ') + c.affects.map((a) => AFFECT_WORDS[a] || a).join(', ')) : null);
    sg.forEach((t) => {
      const state = t.status === 'rejected' ? 'declined' : t.status;
      const st = state !== 'open' && decision.status[state] ? ui(decision.status[state]) : '';
      const row = el('div', { class: 'chpara st-' + t.status, 'data-tid': t.id }, el('span', { class: 'plabel' }, changeLabel(t)), ' ', aiTag(t) || '',
        t.unplaced ? el('div', { class: 'both', role: 'note' }, el('b', {}, ui('Lost its place. Choose where this belongs. ')), ui('Their change removes this paragraph, but other people have comments or suggestions in it. It cannot be applied here without losing those.'),
          el('div', { class: 'pside before' }, el('span', { class: 'plabel' }, ui('The text now')), el('p', { class: 'ptext', dir: 'auto' }, t.theirs || ''))) :
        t.conflict ? el('div', { class: 'both', role: 'note' }, el('b', {}, ui('The text changed here since this copy was made. ')), t.beside ? ui('Other people have comments or suggestions in this paragraph, so their wording is offered as a new paragraph beside it. Accept adds it and keeps the current one. To use their wording instead, decide the other suggestions on this paragraph first.') : ui('Both wordings:'),
          el('div', { class: 'pside before' }, el('span', { class: 'plabel' }, ui('The text now')), el('p', { class: 'ptext', dir: 'auto' }, t.theirs || ui('(removed)'))),
          el('div', { class: 'pside after' }, el('span', { class: 'plabel' }, ui('Their wording')), el('p', { class: 'ptext', dir: 'auto' }, t.mine || ui('(removed)')))) :
        t.old_plain && t.new_plain ? el('div', {}, el('div', { class: 'pside before' }, el('span', { class: 'plabel' }, ui('Before')), wordMarks(t.old_plain, t.new_plain, 'rm', 'removed')), el('div', { class: 'pside after' }, el('span', { class: 'plabel' }, ui('After')), wordMarks(t.old_plain, t.new_plain, 'ad', 'added'))) :
        el('div', { class: 'pside ' + (t.new_plain ? 'after' : 'before') }, el('span', { class: 'plabel' }, t.new_plain ? ui('Added') : ui('Removed')), el('p', { class: 'ptext', dir: 'auto' }, el('span', { class: t.new_plain ? 'ad' : 'rm' }, t.new_plain || t.old_plain))),
        linkNote(t) || '', claimLines(t) || '', sentenceResults(el, ui, t.sentences),
        !S.reviewer && t.choices ? sentenceReview(el, ui, t.choices, (sentences, reason) =>
          decideChange([t.id], 'partial', reason, {sentences, sentence_revision:t.sentence_revision})) : null,
        st ? el('div', { class: 'chstate' }, st) : null,
        st && t.reason ? el('p', {dir:'auto'}, t.reason) : null,
        t.status === 'open' && (!S.reviewer || t.can_accept_part) ? decisionForm(el, ui, {
          accept:!t.unplaced, request:!S.reviewer && !!c.return_revision, decline:!S.reviewer,
          submit:(op, why) => op === 'return' ? returnProposal(c, why) :
            decideChange([t.id], op === 'accept' ? 'accepted' : 'rejected', why)
        }) : null);
      card.append(row);
    });
    if (allable.length > 1 && !S.reviewer) {
      const ids = allable.map(t => t.id);
      card.append(el('details', {class:'group-decision'},
        el('summary', {}, ui('Decide together') + ' · ' + ids.length),
        el('p', {}, ui('The contributor will see the same reason for each of these edits. Edits that need a separate decision stay open.')),
        decisionForm(el, ui, {submit:(op, reason) => {
          if (allable.some(t => {
            const now = th(t.id);
            return !now || now.status !== 'open' || now.solo || now.change !== c.id || now.new_plain !== t.new_plain;
          })) return toast(ui('These edits changed. Review them again.'), 'warn');
          return decideChange(ids, op === 'accept' ? 'accepted' : 'rejected', reason);
        }})));
    }
    if (solo.length && !S.reviewer) card.append(el('p', {class:'hint'}, ui('Conflicting edits need a separate decision.')));
    box.append(card);
  });
  if (workSlug() && !isCopy() && S.me.features?.proposal_links) {
    tasks.reviewLinks(box, list, S.id, workSlug(), !S.reviewer, S.me.handle);
  }
}
function openChanges() {
  S.changesOpen = true;
  const box = el('div', { id: 'changes-box' });
  showModal(el('div', { class: 'modal wide changes', role: 'dialog', 'aria-label': ui('Proposed changes') }, el('h3', {}, ui('Proposed changes')), box,
    el('div', { class: 'row end' }, el('button', { class: 'btn ghost', onclick: () => { S.changesOpen = false; closeModal(); } }, ui('Close')))));
  paintChanges();
}
$('#btn-changes').addEventListener('click', openChanges);

// ---- presence ---------------------------------------------------------------------------------------------
function renderPeople() {
  const box = $('#people'); box.replaceChildren();
  const here = S.presence.filter((p) => p.file === S.id);
  if (S.live?.synced) {
    for (const [client, state] of S.live.awareness.getStates()) {
      const user = state.user;
      if (user?.name && !here.some(p => p.name === user.name && p.color === user.color))
        here.push({ id: client === S.live.awareness.clientID ? S.me.handle : null, name: user.name, color: user.color, age: 0 });
    }
  }
  box.hidden = !here.length || (isCopy() && here.every(p => p.id === S.me.handle));
  for (const p of here.slice(0, 3)) {
    box.append(el('span', { class: 'av' + (p.id === S.me.handle ? ' me' : ''),
      style: `background:${p.color}`, title: p.name, 'aria-hidden': 'true' }, initials(p.name)));
  }
  if (here.length > 3) box.append(el('span', { class: 'extra-count' }, '+' + (here.length - 3)));
  const label = ui('In this document now: ') + here.map(p => p.name).join(', ');
  box.setAttribute('aria-label', label);
  const announcement = $('#presence-status');
  if (announcement.textContent !== label) announcement.textContent = here.length ? label : '';
  const list = $('#people-list');
  if (list) list.replaceChildren(...here.map(p => el('li', {},
    el('bdi', {}, p.name), p.id === S.me.handle ? ui(' (you)') : '',
    ' · ', el('bdi', {}, p.section || ui('this document')), ' · ', p.age < 15 ? ui('now') : ui`${p.age} s ago`)));
  document.querySelectorAll('#file-list .file').forEach((b) => {
    b.querySelectorAll('.pdot').forEach((d) => d.remove());
    S.presence.filter((p) => p.file === b.dataset.id && (!S.me || p.id !== S.me.handle)).forEach((p) => b.append(el('span', { class: 'pdot', style: `background:${p.color}`, title: p.name + ui(' is here') })));
  });
  renderBars();
}
$('#people').after(el('span', { id: 'presence-status', role: 'status', 'aria-atomic': 'true' }));
$('#people').addEventListener('click', () => {
  const title = ui('In this document now');
  showModal(el('div', { class: 'modal', role: 'dialog', 'aria-label': title },
    el('h3', {}, title), el('ul', { id: 'people-list' }),
    el('button', { class: 'btn', onclick: closeModal }, ui('Close'))));
  renderPeople();
});
function renderBars() {
  const layer = $('#bars'); layer.replaceChildren();
  if (S.view !== 'rich' || !S.id || !$('#pane-rich').classList.contains('on')) return;
  const dom = rich.editor.view.dom, wrap = $('#rich-wrap').getBoundingClientRect();
  const peers = rich.peers();
  if (peers) return drawCarets(peers, rich.editor.view, layer, wrap, el);
  S.presence.filter((p) => p.file === S.id && S.me && p.id !== S.me.handle && p.para != null && p.para >= 0).forEach((p) => {
    const b = dom.children[p.para]; if (!b) return;
    const r = b.getBoundingClientRect();
    layer.append(el('div', { class: 'pbar', style: `top:${r.top - wrap.top}px;height:${Math.max(r.height, 20)}px;background:${p.color}` }, el('span', { class: 'flag', style: `background:${p.color}` }, p.name)));
  });
}
function cursorInfo() {
  try {
    if (S.view === 'rich') {
      const d = rich.editor.state.doc, $h = rich.editor.state.selection.$head, idx = $h.index(0);
      let section = '';
      for (let k = Math.min(idx, d.childCount - 1); k >= 0; k--) { const n = d.child(k); if (n.type.name === 'heading') { section = n.textContent; break; } }
      return { para: idx, section };
    }
    const t = source.get(), head = source.view.state.selection.main.head;
    const lines = t.slice(0, head).split('\n'); let section = '';
    for (let k = lines.length - 1; k >= 0; k--) { const m = lines[k].match(/^#{1,4}\s+(.*)/); if (m) { section = m[1]; break; } }
    return { para: -1, section };
  } catch { return { para: -1, section: '' }; }
}
async function pollOnce() {
  if (!S.id) return;
  try {
    const id = S.id, previousThreads = S.threadSig;
    const r = await api('api/presence', { id, ...cursorInfo() });
    if (id !== S.id) return;
    S.presence = r.presence; renderPeople();
    if (previousThreads === S.threadSig) setThreads(r.threads);
    if (r.version !== S.version && !S.live && !S.saving && !S.dirty && !S.draft && !S.refused) {
      const f = await api('api/file?id=' + encodeURIComponent(S.id));
      if (id !== S.id || S.dirty || S.saving || S.live || S.draft) return;
      const w = r.writer || {};
      adopt(f.text, f.version, w.external || !w.name ? ui('Changed outside the editor.') : ui`Changed by ${w.name} at ${fmtShort(w.at)}.`);
      setThreads(f.threads);
    }
  } catch (e) {
    if (e.status === 401) location.reload();
    S.presence = [];
    renderPeople();
  }
}
setInterval(pollOnce, 6000);
let cursorT = null;
function cursorTick() {
  // Paragraph bars need the HTTP poll. A live save or more typing must
  // not postpone it. pollOnce reads the latest selection when it runs.
  if (cursorT !== null) return;
  cursorT = setTimeout(() => {
    cursorT = null;
    return pollOnce();
  }, 1200);
}

// ---- toolbar ----------------------------------------------------------------------------------------------
function composer({ title, placeholder, submit, hint, action, maxLength, value = '', multiline = true, optional = false }) {
  closeModal();
  const input = multiline ? el('textarea', { rows: 3, placeholder }) : el('input', { type: 'text', placeholder });
  input.value = value;
  input.setAttribute('aria-label', placeholder || title);
  const go = () => { const v = input.value.trim(); if (!v && !optional) return; closeModal(); submit(v); };
  input.addEventListener('keydown', (e) => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey || !multiline)) { e.preventDefault(); go(); } if (e.key === 'Escape') { e.preventDefault(); closeModal(); } });
  const box = el('div', { class: 'modal small', role: 'dialog', 'aria-label': title }, el('h3', {}, title),
    hint ? el('p', { class: 'hint', id: 'composer-hint' }, hint) : null, input,
    el('div', { class: 'row end' }, el('button', { class: 'btn ghost', onclick: closeModal }, ui('Cancel')), el('button', { class: 'btn primary', onclick: go }, action || ui('OK'))));
  if (hint) {
    input.setAttribute('aria-describedby', 'composer-hint');
  }
  if (maxLength) input.maxLength = maxLength;
  showModal(box); input.focus();
}
let modalOpener;
function showModal(box) {
  const root = $('#modal-root');
  if (!root.classList.contains('on')) modalOpener = document.activeElement;
  root.replaceChildren(el('div', { class: 'overlay', onmousedown: (e) => { if (e.target.classList.contains('overlay') && !box.dataset.sticky) closeModal(); } }, box));
  root.className = 'on';
  box.setAttribute('aria-modal', 'true');
  const controls = () => [...box.querySelectorAll('button, a[href], input, select, textarea, summary, [tabindex="0"]')]
    .filter(b => !b.disabled && b.getClientRects().length);
  box.tabIndex = -1;
  (box.classList.contains('more') ? controls()[0] || box : box).focus();
  box.addEventListener('keydown', e => {
    if (e.defaultPrevented || !box.isConnected) return;
    if (e.key === 'Escape' && !box.dataset.sticky) {
      e.preventDefault();
      closeModal();
    }
    if (e.key !== 'Tab') return;
    const buttons = controls(), first = buttons[0] || box, last = buttons.at(-1) || box;
    if (e.target === box || e.target === (e.shiftKey ? first : last)) {
      e.preventDefault();
      (e.shiftKey ? last : first).focus();
    }
  });
}
function closeModal() {
  $('#modal-root').replaceChildren();
  $('#modal-root').className = '';
  S.changesOpen = false;
  modalOpener?.focus();
  modalOpener = null;
}

function btn(label, title, fn, cls = '') { return el('button', { class: 'tb ' + cls, title, onmousedown: (e) => e.preventDefault(), onclick: fn }, label); }
function modeSwitch() {
  const label = ui('Editing changes the text directly. Suggesting lets the author accept or decline each edit.');
  const mode = (value, word) => {
    const pressed = (value === 'suggest') === S.suggesting;
    return el('button', { 'data-mode': value, 'aria-pressed': String(pressed), class: pressed ? 'on' : '',
      onclick: () => setSuggesting(value === 'suggest') }, word);
  };
  return el('div', { class: 'seg mode', id: 'mode-switch', role: 'group', title: label, 'aria-label': label },
    mode('edit', ui('Editing')), mode('suggest', ui('Suggesting')));
}
function buildToolbar() {
  const tb = $('#toolbar'); tb.replaceChildren(); tb.scrollLeft = 0;
  if (!S.id) return;
  const paper = commentPaper(S);
  const reviewBtn = btn(ui('Review'), ui('Open review'), () => openReview(), 'review-list-open');
  reviewBtn.setAttribute('aria-haspopup', 'dialog');
  const raiseBtn = btn(isPaper() && proposable() && (isCopy() || !PHONE()) ? ui('Ask or report ▾') : ui('Raise \u25be'), ui('Ask a question, report an error, say that something needs evidence, or propose an idea'), (e) => raiseMenu(e.currentTarget), 'accent raise');
  const commentBtn = btn(paper ? words.comment : ui('Comment'), ui('Select some text, then click here (Ctrl+Alt+M). No selection: comments on this paragraph.'), startComment, paper ? 'accent paper-comment' : 'accent');
  commentBtn.setAttribute('aria-keyshortcuts', 'Control+Alt+M Meta+Alt+M');
  if (S.reviewer && isPaper() && proposable()) {
    tb.append(btn(ui('Report an error'), ui('Report an error in this paragraph'), () => startComment('error'), 'accent phone-report'));
  }
  if (S.reviewer) { tb.append(el('strong', { class: 'fixed-mode' }, ui('Suggesting')), commentBtn, reviewBtn, raiseBtn, el('span', { class: 'grow' }), el('span', { class: 'hint' }, ui('Your typing is recorded as suggestions for the author.'))); return; }
  const actions = isCopy() ? [commentBtn, raiseBtn] : [commentBtn, reviewBtn, raiseBtn];
  if (S.view === 'rich') {
    const ed = rich.editor, c = () => ed.chain().focus();
    tb.append(
      modeSwitch(), ...actions, el('span', { class: 'sep' }),
      btn(ui('B'), ui('Bold'), () => c().toggleBold().run(), 'b'), btn(ui('I'), ui('Italic'), () => c().toggleItalic().run(), 'i'),
      el('span', { class: 'sep' }),
      btn(ui('Heading 1'), ui('Heading 1'), () => c().toggleHeading({ level: 1 }).run()), btn(ui('Heading 2'), ui('Heading 2'), () => c().toggleHeading({ level: 2 }).run()),
      btn(ui('Text'), ui('Normal paragraph'), () => c().setParagraph().run()),
      el('span', { class: 'sep' }),
      btn(ui('Bullets'), ui('Bulleted list'), () => c().toggleBulletList().run()), btn(ui('Numbers'), ui('Numbered list'), () => c().toggleOrderedList().run()), btn(ui('Quote'), ui('Quote'), () => c().toggleBlockquote().run()),
    );
    if (S.suggesting) document.querySelectorAll('#toolbar .tb:not(.accent):not(.review-list-open)').forEach(button => { button.disabled = true; });
  } else {
    const cmSel = () => source.selection();
    const act2 = (kind, ask) => {
      const { from, to } = cmSel(); const sel = source.get().slice(from, to);
      const apply = (extra) => { source.view.dispatch({ changes: { from, to, insert: markupFor(kind, sel, extra) } }); source.focus(); };
      if (kind === 'delete') return apply();
      if (kind !== 'insert' && !sel) return toast(ui('Select the text to replace first.'));
      composer({ title: ask.title, placeholder: ask.ph, submit: (t) => apply(t) });
    };
    tb.append(...actions,
      btn(ui('Suggest deletion'), ui('Mark the selected text for deletion'), () => { const { from, to } = cmSel(); if (from === to) return toast(ui('Select the text to delete first.')); act2('delete'); }, 'sg'),
      btn(ui('Suggest replacement'), ui('Propose new wording for the selected text'), () => act2('replace', { title: ui('Suggest replacement'), ph: ui('The new wording') }), 'sg'),
      btn(ui('Suggest insertion'), ui('Propose text to add at the cursor'), () => act2('insert', { title: ui('Suggest an addition'), ph: ui('The text to add') }), 'sg'),
      el('span', { class: 'grow' }),
      el('span', { class: 'hint' }, ui('Comments and suggestions are written into the file as CriticMarkup.')));
  }
}
function updateToolbar() {
  if (S.view !== 'rich' || S.reviewer) return;
  const ed = rich.editor;
  document.querySelectorAll('#toolbar .tb.b,#toolbar .tb.i').forEach((b) => b.classList.toggle('on', ed.isActive(b.classList.contains('b') ? 'bold' : 'italic')));
}
function setSuggesting(v) {
  S.suggesting = v; rich.setSuggesting(v);
  document.querySelectorAll('#mode-switch button').forEach(b => {
    const selected = (b.dataset.mode === 'suggest') === v;
    b.classList.toggle('on', selected);
    b.setAttribute('aria-pressed', String(selected));
  });
  $('#pane-rich').classList.toggle('suggesting', v);
  document.querySelectorAll('#toolbar .tb:not(.accent):not(.review-list-open)').forEach(button => { button.disabled = v; });
  if (!S.reviewer) toast(v ? ui('Suggesting: your typing and deleting are recorded as suggestions') :
    isCopy() ? ui('Editing your copy') : ui('Typing changes the shared text directly.'));
  if (!S.reviewer) rich.editor.commands.focus();
}

// ---- views ------------------------------------------------------------------------------------------------
function showPane(name) {
  document.querySelectorAll('.pane').forEach((p) => p.classList.toggle('on', p.id === 'pane-' + name));
}
function selectView(view) {
  document.querySelectorAll('#view-switch button').forEach(b => {
    const selected = b.dataset.view === view;
    b.classList.toggle('on', selected);
    b.setAttribute('aria-pressed', String(selected));
  });
}
function enterView(v, text) {
  if (S.reviewer) v = 'rich';
  S.view = v;
  selectView(v);
  if (!S.id) { showPane('empty'); return; }
  rich.bind(null);
  if (S.live && v === 'rich') source.bind(null);
  if (S.live) { if (text !== undefined && text !== S.live.ytext.toString()) liveSetText(text); text = S.live.ytext.toString(); }
  if (v === 'rich') {
    showPane('rich');
    const ok = rich.load(text);
    refreshQuotes();
    if (S.live) bindRich(S.live);
    if (!ok) toast(ui('Rich text may change the layout of this file. Use Source to keep the formatting.'), 'warn');
    $('#status-hint').textContent = S.reviewer || isCopy() ? '' :
      ui('Editing changes the text. Suggesting marks it for review. Select words and press Ctrl+Alt+M to comment.');
  } else {
    showPane('source');
    source.silent = true; if (S.live) source.bind(S.live); else source.set(text); source.silent = false;
    $('#status-hint').textContent = ui('Source view: edit Markdown on the left, live preview on the right.');
    refreshPreview();
  }
  if (S.reviewer) setSuggesting(true);
  buildToolbar(); renderMargin(); renderBars(); renderTip(); updateChip(); liveIndicator();
}
async function switchView(v) {
  if (S.reviewer) return;

  if (v === S.view && $('#pane-' + v).classList.contains('on')) return;
  localStorage.setItem('osos-editor-view', v);
  if (!S.id) { S.view = v; selectView(v); return; }
  const text = S.live ? undefined : S.view && $('#pane-history').classList.contains('on') ? S.pending : getText();
  enterView(v, text);
  if (!S.live) setDirty(text !== S.saved);
  if (v === 'source' && !S.live) {
    const id = S.id;
    if (await flushSave() && S.id === id && S.view === v && await startLive(id)) {
      enterView(S.view);
      status(ui('Live · Autosave on'));
    }
  }
}
document.querySelectorAll('#view-switch button').forEach((b) => b.addEventListener('click', () => switchView(b.dataset.view)));

// ---- files ------------------------------------------------------------------------------------------------
const SITE = location.pathname.startsWith('/edit/') ? location.origin : '';   // the site's own address, when the editor runs behind it
async function siteJson(p) { if (!SITE) return null; try { const r = await fetch(SITE + p); return r.ok ? await r.json() : null; } catch { return null; } }
function myByline() {
  return (S.me.test_account ? ui('Test account · ') : '') + (S.me.name || '');
}
function setName() {
  const n = $('#btn-name');
  if (S.me.account) n.title = ui('Open your account menu');
  n.replaceChildren(el('i', { style: `background:${S.me.color || '#888'}` }), myByline());
}
/** J6: the first thing an invited reviewer sees, on every width: who she is here, the author's question, where to start, how to comment. The name chip shows it again. */
function writingGuide() {
  if (isCopy()) return el('details', { class: 'writing-guide' },
    el('summary', {}, ui('How to contribute · راهنمای همکاری')),
    el('p', {}, lang === 'fa' ? 'نسخهٔ خودتان را ویرایش کنید. برای فرستادن تغییرها به نویسنده، دکمهٔ پیشنهاد را بزنید و دلیل تغییر را بنویسید.' :
      'Edit your copy. When you’re ready, choose Propose and explain why your changes would help.'));
  return el('details', { class: 'writing-guide' }, el('summary', {}, ui('How to contribute · راهنمای همکاری')),
    el('p', {}, ui('Select words and use Ask or report to flag an error or share an idea without editing. Use Review to talk about the paper or a section. Typing on the paper suggests wording for approval. Make your copy opens your copy, where Editing changes your draft and Suggesting tracks suggestions.')),
    lang === 'fa' ? null : el('p', { lang: 'fa', dir: 'rtl' }, 'متن را انتخاب کنید و از «Ask or report» خطا را گزارش کنید یا ایده‌ای مطرح کنید. «Discussion» برای گفت‌وگو دربارهٔ مقاله یا یک بخش آن است. تایپ در مقاله پیشنهاد تغییر است. «Make your copy» نسخهٔ شما را باز می‌کند. در آن، «Editing» پیش‌نویس شما را تغییر می‌دهد و «Suggesting» پیشنهادها را ثبت می‌کند.'));
}
const askText = () => { const q = S.me && typeof S.me.question === 'string' ? S.me.question.trim() : ''; return /^(null|none|undefined|nan)?$/i.test(q) ? '' : q; };
function welcome(force) {
  if (!S.reviewer || S.sandbox || !S.me) { $('#welcome').hidden = true; return; }
  const paper = isPaper() && proposable();
  const key = paper ? 'osos-paper-pen-' + S.me.id + '-' + S.me.name : 'osos-editor-welcome-' + S.me.id;
  let seen = false; try { seen = localStorage.getItem(key) === '1'; } catch { /* no storage: show it each time */ }
  if (seen && !force) return;
  const ent = S.files.find((f) => f.id === S.me.start) || S.files[0];
  const box = $('#welcome'), close = () => {
    try { localStorage.setItem(key, '1'); } catch { /* show again */ }
    box.hidden = true; box.replaceChildren();
  };
  const go = el('button', { class: 'btn primary', onclick: close }, ui('Start reading'));
  if (paper) {
    go.textContent = ui('Confirm pen name and start reading');
    box.replaceChildren(el('h3', {}, ui('Your pen name is '), el('bdi', {}, myByline())),
      el('p', {}, S.me.account ? ui('Public credit uses your pen name and profile address. Your writing and timing may also identify you.') : ui('Only this pen name appears publicly in credits and History, and your real name never appears unless you choose it as your pen name.')),
      S.me.account ? el('a', { href: '/account/' }, ui('Edit your profile')) : el('p', {}, ui('For a different name, contact the author before writing.')),
      askText() ? el('p', { dir: 'auto' }, askText()) : null,
      el('div', { class: 'row end' }, go), writingGuide());
    box.hidden = false;
    return;
  }
  box.replaceChildren(...[el('h3', {}, ui`You are ${myByline()} here`),
    askText() ? el('div', { class: 'wq', dir: 'auto' }, el('div', { class: 'hint' }, ui('The author asks you')), el('b', {}, askText())) : null,
    ent ? el('p', {}, ui('Start with '), el('b', {}, ent.title || ui('the paper')), '.') : null,
    el('p', {}, PHONE() ? ui('Select a sentence, then tap Comment at the bottom. To propose new wording, type over the words: it is recorded as a suggestion.') : ui('Select a sentence, then press Comment. To propose new wording, just type over the words: it is recorded as a suggestion, and the author accepts or declines it.')),
    el('p', { class: 'hint' }, ui('Leave out your real name, city and university. Other participants can see which section you are reading. Accepted work may become public.')),
    el('div', { class: 'row end' }, go)].filter(Boolean));
  box.hidden = false;
}
function openIdentity() {
  if (S.me?.account) openMore();
  else welcome(true);
}
$('#btn-name').addEventListener('click', openIdentity);
$('#btn-name').addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); openIdentity(); } });
const rootOf = (id) => id.split('/')[0];
/** The project of a root: its title and home from the site's api/doors.json, when the root is tied to one (config "projects"). */
function projectOf(root) {
  const tex = S.files?.find(f => f.root === root && f.paperTitle);
  if (tex) return { title: tex.paperTitle };
  if (root === 'Farsi plain texts') return { title: ui(root) };
  if (isPaper() && root === S.me.proposals.copy) return { title: ui('Your copy') };
  const slug = (S.me.projects || {})[root], pr = slug && S.doors && S.doors.projects && S.doors.projects[slug];
  return { slug, title: pr ? pr.title : root, home: pr && SITE ? SITE + pr.home : null };
}
// One link (R4): a bundle invite carries its token in the address once (#osos-i=...); it is kept for the ideas workspace (the same key the
// site's reply box uses, "osos.chipin") and removed from the address at once.
(function () {
  try {
    const m = /(?:^|&)osos-i=([A-Za-z0-9_-]{16,80})(?:&|$)/.exec(location.hash.slice(1));
    if (m) { sessionStorage.setItem('osos.chipin', m[1]); localStorage.setItem('osos-editor-i', m[1]); history.replaceState(null, '', location.pathname + location.search); }
  } catch { /* no storage: the ideas link opens without the reply box */ }
})();
function renderBar() {
  const p = projectOf(S.root);
  $('#proj-name').textContent = p.title;
  const bp = $('#bar-project'); bp.textContent = p.title;
  for (const a of [bp, $('#bar-osos')]) if (!SITE) a.removeAttribute('href');
  if (SITE) { $('#bar-osos').href = SITE + '/'; const home = p.home || (p.slug ? `${SITE}/projects/${p.slug}/` : null); if (home) bp.href = home; else bp.removeAttribute('href'); }
  const pa = $('#bar-paper'); pa.hidden = !(SITE && p.slug); if (!pa.hidden) pa.href = `${SITE}/en/case/${p.slug}/`;
  let ti = ''; try { ti = localStorage.getItem('osos-editor-i') || ''; } catch { /* none */ }
  const bi = $('#bar-ideas'), bd = $('#bar-data');
  bi.hidden = !(SITE && ti) || S.reviewer;   // K2: an invited reviewer has nothing to do on the Ideas page yet if (!bi.hidden) { bi.href = p.slug ? `${SITE}/explore/?i=${encodeURIComponent(ti)}#/r/${encodeURIComponent(p.slug)}` : `${SITE}/explore/?i=${encodeURIComponent(ti)}#/ideas`; bi.target = '_blank'; bi.rel = 'noopener'; bi.title = p.slug ? 'The ideas and questions that belong to this paper' : 'Ideas'; }
  bd.hidden = !(SITE && p.slug); if (!bd.hidden) { bd.href = `${SITE}/en/projects/${p.slug}/#dataset`; bd.target = '_blank'; bd.rel = 'noopener'; bd.title = ui('Opens in a new tab'); }
  const pick = $('#root-pick'); pick.hidden = (S.roots || []).length < 2;
  if (!pick.hidden) pick.replaceChildren(...S.roots.map((r) => el('option', { value: r, selected: r === S.root }, projectOf(r).title)));
  S.titleBase = p.title + ui(' · {brand} Writing');
  document.title = (S.waiting || '') + S.titleBase;
}
function setRoot(root) { S.root = root; renderBar(); renderFiles(); }
$('#root-pick').addEventListener('change', (e) => { setRoot(e.target.value); const f = S.files.find((x) => x.root === S.root); if (f && !S.me.start) { /* stay on the open file; the list shows the other project */ } });
async function loadFiles() {
  const j = await api('api/files');
  S.files = j.files; S.roots = j.roots || [...new Set(j.files.map((f) => f.root))];
  if (!S.doors) S.doors = await siteJson('/api/doors.json');
  if (!S.root) {
    const h = decodeURIComponent(location.hash.slice(1).split('&')[0]);
    const mapped = S.roots.find((r) => (S.me.projects || {})[r]);
    S.root = S.roots.includes(rootOf(h)) ? rootOf(h) : S.me.start && S.roots.includes(rootOf(S.me.start)) ? rootOf(S.me.start) : mapped || S.roots[0] || '';
  }
  renderBar(); renderFiles();
}
function renderFiles() {
  const q = $('#file-q').value.trim().toLowerCase();
  const box = $('#file-list'); box.replaceChildren();
  const roots = {};
  S.files.filter((f) => f.root === S.root && (!q || f.id.toLowerCase().includes(q) || (f.title || '').toLowerCase().includes(q))).forEach((f) => (roots[f.root] ||= []).push(f));   // only the open project
  for (const [root, fs] of Object.entries(roots)) {
    for (const f of fs) {
      const parts = f.path.split('/'); const name = parts.pop();
      box.append(el('button', { class: 'file' + (f.id === S.id ? ' on' : ''), 'data-id': f.id, ...(S.reviewer ? {} : { title: f.path }), onclick: () => { openFile(f.id); if (PHONE()) document.body.classList.add('nofiles'); } },
        el('span', { class: 'fname' }, f.title || name), parts.length ? el('span', { class: 'fdir' }, parts.join('/')) : null));
    }
  }
  if (!Object.keys(roots).length) box.append(el('div', { class: 'none' }, ui('No files found.')));
  renderPeople();
}
$('#file-q').addEventListener('input', renderFiles);
$('#btn-files').addEventListener('click', () => document.body.classList.toggle('nofiles'));

async function openFile(id, opts = {}) {
  if (S.id) {
    if (hasDraft()) {
      toast(ui('Send or cancel your draft before changing documents.'), 'warn');
      if ($('#pane-history').classList.contains('on')) closeHistory();
      startComment();
      return false;
    }
    if (opts.discard) cancelSaves();   // letting go on purpose: no retry may save these words after all
    else {
      const stillRemoving = [...S.withdrawing.values()].some((w) => w.id === S.id && !w.saved);
      const saved = (await flushSave()) && !stillRemoving;
      if (!saved) {   // the open document stays open until the server has it, or the person says to let it go (this holds for a click on the document that is already open, too)
        toast(ui('Your last changes here are not saved yet, so this document stays open. Keep editing, or discard them.'), 'warn', { label: ui('Discard unsaved edits'), fn: () => openFile(id, { discard: true }) });
        return false;
      }
      if (S.id === id) return true;   // nothing to reload: everything is saved and it is the same document
    }
    clearTimeout(saveTimer); leave(); stopLive();
  }
  try {
    const file = S.files.find(item => item.id === id);
    if (file?.latex) {
      S.id = null;
      return await latexPaper(file, { api, el });
    }
    if (file?.copy_space && file.copy_space !== S.me.proposals?.slug) S.me = await loadIdentity(file.copy_space);
    const f = await api('api/file?id=' + encodeURIComponent(id));
    if (f.me_role) S.me.role = f.me_role;
    const plain = file?.language === 'fa';
    for (const pane of document.querySelectorAll('#rich, #cm, #preview')) {
      pane.lang = plain ? 'fa' : 'en';
      pane.dir = plain ? 'rtl' : 'ltr';
    }
    renderCtx.fileId = id;
    S.checks = []; api('api/checks?id=' + encodeURIComponent(id)).then((c) => { S.checks = c.checks || []; queueMargin(); }).catch(() => {});
    try { const b = await api('api/bib?id=' + encodeURIComponent(id)); renderCtx.bib = b.entries; renderCtx.bibFiles = b.files; } catch { renderCtx.bib = {}; renderCtx.bibFiles = []; }
    if (PHONE()) document.body.classList.add('nofiles');
    S.id = id; refreshAsk();   // after S.id is set: refreshAsk reads it (J1: the button was missing on the first document)
    if (rootOf(id) !== S.root && S.roots.includes(rootOf(id))) setRoot(rootOf(id)); if (f.me_name) { S.me.name = f.me_name; setName(); } S.version = f.version; S.saved = f.text; S.baseText = f.text; S.since = f.since; S.sinceDismissed = false; S.highlight = []; S.sinceIdx = undefined; S.draft = null;
    S.mentions = f.mentions;
    S.owners = f.section_owners || {};
    S.aiExternal = f.ai_review === 'gateway';
    S.aiReview = f.ai_review && lang === 'en' ? id : null;
    S.threads = Object.fromEntries((f.threads || []).map((t) => [t.id, t])); S.threadSig = JSON.stringify(f.threads || []);
    S.copyStatus = null; S.copy = f.copy || null; syncRole(); updateProposeUi();
    updatePublishBtn(); showPaperTools();
    const parts = id.split('/');
    const ent = S.files.find((x) => x.id === id);
    $('#title-name').textContent = (ent && ent.title) || parts[parts.length - 1].replace(/\.md$/, '');
    $('#title-path').textContent = plain && !isCopy() ? ui('Farsi plain texts') : isCopy() && isPaper() ? ui('Your copy') : parts.slice(0, -1).join(' / ');
    $('#btn-version').disabled = $('#btn-history').disabled = !f.git;
    const savedBy = f.last?.author === 'the platform' && lang === 'fa' ? 'سامانه' : f.last?.author;
    status.last = f.last ? (f.last.author === 'Earlier author' ? ui`Last saved as it was brought in, ${fmtDate(f.last.date)}` : ui`Last saved by ${savedBy}, ${fmtDate(f.last.date)}`) : ui('Opened');
    enterView(S.view, f.text);
    S.dirty = S.offline = false; status(status.last);
    // Live typing is available in both views. Keep the chosen view on connect.
    if (!S.me.guest && S.me.role !== 'reviewer' && await startLive(id)) {
      enterView(S.view);
      status(ui('Live · Autosave on'));
    }
    if (f.uncommitted && !S.reviewer) { if (PHONE()) banner(ui('Earlier edits are saved along with yours.')); else toast(ui('Some earlier edits are missing from the history. Your next save will include them.'), 'warn'); }
    renderFiles(); renderRevbar();
    welcome();
    if (/[&]raise=/.test(location.hash)) $('#welcome').hidden = true;
    const h = location.hash.match(/p=(\d+)/);   // read the paragraph before the address is rewritten
    const qm = location.hash.match(/[&]q=([^&]*)/);
    const rz = /[&]raise=(question|error|claim|idea|comment)(?:&|$)/.exec(location.hash), go0 = /[&]go=(propose|edit)(?:&|$)/.exec(location.hash);   // from the reading page: "Report an error" at a paragraph, "Edit", "Make your copy"
    const norm = (t) => t.replace(/[^\p{L}\p{N}]+/gu, ' ').trim().toLowerCase();
    const q = qm ? norm(decodeURIComponent(qm[1])).split(' ').slice(0, 10).join(' ') : '';
    if (history.replaceState && isCopy() && isPaper() && S.me.account && S.me.features?.open_copies) {
      const fragment = S.reading?.id === id ? new URL(S.reading.href, location.href).hash : '';
      history.replaceState(null, '', '?do=copy&paper=' + encodeURIComponent(S.me.proposals.slug) + '&lang=' + lang + fragment);
    } else if (history.replaceState) history.replaceState(null, '', workSlug()
      ? '#' + new URLSearchParams({ paper: workSlug(), lang }) : '#' + encodeURIComponent(id) + '&lang=' + lang);
    pollOnce();
    if (go0 && S.me.proposals && S.me.proposals.kind === 'paper' && !isCopy() && rootOf(id) === S.me.proposals.of) { if (S.me.proposals.copy) { openFile(`${S.me.proposals.copy}/${id.split('/').slice(1).join('/')}`); return; } startCopy(); return; }   // an invited reviewer's Edit and Make your copy: her own copy
    if (h || q) {
      let tries = 0;
      const go = () => {
        const kids = S.view === 'rich' ? [...rich.editor.view.dom.children] : [];
        // the site renders references ("Figure 5.2") differently from the source, so also try the quote without its first words
        const qw = q ? q.split(' ') : [];
        const tries2 = []; for (let d = 0; d <= 4 && qw.length - d >= 3; d++) tries2.push(qw.slice(d).join(' '));
        let b = null;
        for (const t of tries2) { b = kids.find((k) => norm(k.textContent).includes(t)); if (b) break; }
        if (!b && h) b = kids[+h[1]];
        if (b) {
          b.scrollIntoView({ block: 'center' }); b.classList.add('pulse'); setTimeout(() => b.classList.remove('pulse'), 1600);
          if (rz && S.view === 'rich') { try { rich.editor.chain().focus().setTextSelection(rich.editor.view.posAtDOM(b, 0) + 1).run(); } catch { /* the cursor stays where it was */ } startComment(rz[1]); }
        }
        else if (++tries < 10) setTimeout(go, 200);
        else if (rz) toast(ui('That paragraph could not be found. Select the words and choose Report an error from the toolbar menu.'), 'warn');
      };
      setTimeout(go, 200);
    }
  } catch (e) { toast(e.message, 'err'); }
}
function leave() {
  if (!S.id) return;
  try { navigator.sendBeacon('api/leave', new Blob([JSON.stringify({ id: S.id })], { type: 'application/json' })); } catch {}
}
window.addEventListener('pagehide', leave);
window.addEventListener('beforeunload', (e) => { if ((S.live ? S.live.pending : S.dirty || S.saving) || hasDraft()) { e.preventDefault(); e.returnValue = ''; } });
document.addEventListener('keydown', (e) => { if ((e.ctrlKey || e.metaKey) && e.key === 's') { e.preventDefault(); flushSave(true); } });
// ---- diff rendering ---------------------------------------------------------------------------------------
function pairLines(dels, adds) {
  const out = [];
  const n = Math.max(dels.length, adds.length);
  for (let i = 0; i < n; i++) out.push(wordDiffRow(dels[i], adds[i]));
  return out.flat();
}
function wordDiffRow(d, a) {
  if (d !== undefined && a !== undefined) {
    const parts = wordParts(d, a);
    const dl = el('div', { class: 'dl del', dir: 'auto' }, el('span', { class: 'sign' }, '-'));
    const al = el('div', { class: 'dl add', dir: 'auto' }, el('span', { class: 'sign' }, '+'));
    parts.forEach((p) => {
      if (p.added) al.append(el('mark', {}, p.value)); else if (p.removed) dl.append(el('mark', {}, p.value));
      else { dl.append(p.value); al.append(p.value); }
    });
    return [dl, al];
  }
  if (d !== undefined) return [el('div', { class: 'dl del', dir: 'auto' }, el('span', { class: 'sign' }, '-'), d)];
  return [el('div', { class: 'dl add', dir: 'auto' }, el('span', { class: 'sign' }, '+'), a)];
}
function diffBlock(a, b, title) {
  const wrap = el('div', { class: 'diffbox' }, el('div', { class: 'dtitle' }, title));
  if (a === b) { wrap.append(el('div', { class: 'dnone' }, ui('No changes.'))); return wrap; }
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
const RAISED_WORDS = { question: ui('asked a question'), error: ui('reported an error'), claim: ui('said this needs evidence'), idea: ui('proposed an idea') };
const BROUGHT_IN = ui('The text as it was brought in');
const CHANGE_WORDS = { marks: ui('changed a comment or suggestion'), withdraw: ui('took back a comment'), edit: ui('edited the text'), suggest: ui('suggested a change'), accept: ui('accepted a suggestion'), decline: ui('declined a suggestion'), comment: ui('wrote a comment'), raise: ui('raised a question'), restore: ui('put back an older version'), version: ui('named a version'), publish: ui('published a version'), discuss: ui('wrote in the discussion'), request: ui('sent a change for review'), copy: ui('started a copy') };
const penName = (a) => (a === 'Maint' ? ui('Project lead') : a === 'Earlier author' ? ui('Original author') : a);
const isVersion = (c) => /^Version: /.test(c.subject || '') || c.change === 'version';
const saveWord = (c) => c.proposer ? ui`${c.proposer}'s change, accepted by ${penName(c.author)}` :
  !c.change && c.author === 'Maint' && c.subject === 'The paper' ? ui('First version') : (c.change === 'raise' && RAISED_WORDS[c.raised] ? RAISED_WORDS[c.raised] : !c.change && /^(init|initial commit)$/i.test(c.subject || '') ? BROUGHT_IN : isVersion(c) ? (/^Version: /.test(c.subject || '') ? c.subject.replace(/^Version:\s*/, '') : c.subject || CHANGE_WORDS.version) : CHANGE_WORDS[c.change] || (c.subject || ui('(no message)')));
const fmtDay = (iso) => { try { return new Date(iso).toLocaleDateString(lang, { dateStyle: 'medium' }); } catch { return iso; } };
function docTitle() {
  const m = (S.id ? getText() : '').match(/^#\s+(.+)$/m);
  const t = m ? m[1].replace(/\{#[^}]*\}|[*_`]|\[([^\]]*)\]\([^)]*\)/g, '$1').replace(/\s+/g, ' ').trim() : '';
  return t || $('#title-name').textContent;
}
function wordMarks(before, after, cls, side) {   // the paragraph before or after, the words that differ marked
  const out = el('p', { class: 'ptext', dir: 'auto' });
  wordParts(before, after).forEach((p) => { if (p[side]) out.append(el('span', { class: cls }, p.value)); else if (!p.added && !p.removed) out.append(p.value); });
  return out;
}
function plainChanges(d) {
  const box = el('div', { class: 'plainchanges' });
  (d.changes || []).forEach((x) => {
    const one = el('div', { class: 'pchange' });
    if (x.before && x.after) one.append(el('div', { class: 'pside before' }, el('span', { class: 'plabel' }, ui('Before')), wordMarks(x.before, x.after, 'rm', 'removed')), el('div', { class: 'pside after' }, el('span', { class: 'plabel' }, ui('After')), wordMarks(x.before, x.after, 'ad', 'added')));
    else if (x.after) one.append(el('div', { class: 'pside after' }, el('span', { class: 'plabel' }, ui('Added')), el('p', { class: 'ptext', dir: 'auto' }, el('span', { class: 'ad' }, x.after))));
    else one.append(el('div', { class: 'pside before' }, el('span', { class: 'plabel' }, ui('Removed')), el('p', { class: 'ptext', dir: 'auto' }, el('span', { class: 'rm' }, x.before))));
    box.append(one);
  });
  if (!box.children.length) box.append(el('div', { class: 'dnone' }, ui('The words did not change in this save.')));
  return box;
}
async function openHistory() {
  if (!S.id || $('#pane-history').classList.contains('on')) return;
  if (S.sheet) closeSheet();
  S.pending = getText();
  S.beforeHistory = S.view;
  const pane = $('#pane-history'), id = S.id;
  pane.classList.remove('who-on');
  const back = el('button', { class: 'btn', onclick: closeHistory }, ui('Back to writing'));
  const line = el('div', { class: 'empty', role: 'status' }, ui('Loading history'));
  pane.replaceChildren(back, line);
  showPane('history'); $('#toolbar').replaceChildren();
  $('#tip').hidden = true;
  back.focus();
  try {
    const h = await api('api/history?id=' + encodeURIComponent(S.id));
    if (id !== S.id || !line.isConnected || !pane.classList.contains('on')) return;
    const list = el('div', { class: 'hlist' }), detail = el('div', { class: 'hdetail scroll' }, el('div', { class: 'empty' }, h.commits.length ? ui('Pick a save on the left to see what changed.') : ui('Nothing saved yet.')));
    const rows = []; let last = null, request = 0;
    const currentSelection = n => n === request && S.id === id && detail.isConnected && pane.classList.contains('on');
    const who = el('div', { class: 'whodoc' });
    const whoBtn = el('button', { class: 'btn small', id: 'btn-who', 'aria-pressed': 'false' }, ui('Who wrote this'));
    const setWho = (on) => { whoBtn.setAttribute('aria-pressed', String(on)); whoBtn.classList.toggle('on', on); pane.classList.toggle('who-on', on); };
    async function show(c, row) {
      const current = ++request;
      setWho(false); detail.scrollTop = 0; last = [c, row];
      rows.forEach(r => {
        r.classList.toggle('on', r === row);
        r.setAttribute('aria-current', String(r === row));
      });
      detail.replaceChildren(el('div', { class: 'empty' }, ui('Loading')));
      try {
        const d = await api(`api/diff?id=${encodeURIComponent(S.id)}&rev=${c.hash}`);
        if (!currentSelection(current)) return;
        const named = isVersion(c);
        detail.replaceChildren(
          el('div', { class: 'dhead' }, named ? el('div', { class: 'kind' }, ui('Version')) : null, el('h3', {}, saveWord(h.commits.find(x => x.hash === c.hash) || c)), el('div', { class: 'meta' }, `${penName(d.author)}${d.role === 'author' ? ui(' (author)') : ''}  ·  ${fmtDate(d.date)}` + (d.suggested_by && !c.proposer ? ui('  ·  suggested by ') + d.suggested_by : ''))),
          plainChanges(d),
          workSlug() && !isCopy() && S.me.features?.paragraph_restore
            ? tasks.restore(S.id, c.hash, plainChanges, () => S.dirty || S.saving || S.live && S.live.ytext.toString() !== S.saved) : '',
          el('div', { class: 'row' }, ...(d.threads || []).map((x) => el('button', { class: 'btn open-thread', onclick: () => { closeHistory(); setTimeout(() => focusThread(x.id), 150); } }, ui`Open the thread (${(TYPES[x.type] || TYPES.comment).word.toLowerCase()}, ${(STATE_LABEL[x.state] || x.state).toLowerCase()})`)),
            S.reviewer ? null : el('button', { class: 'btn', title: ui('Put this older version back as the current text. It becomes a new version; nothing is lost.'), onclick: e => restore(c, e.currentTarget, () => currentSelection(current)) }, ui('Restore this version'))),
          el('details', { class: 'gitfold' }, el('summary', {}, ui('Details for Git users')), el('div', { class: 'meta' }, ui('Saved change ') + (d.hash || c.hash)), d.patch ? renderPatch(d.patch) : el('div', { class: 'dnone' }, ui('No text changes in this save.'))));
      } catch (e) { if (currentSelection(current)) detail.replaceChildren(el('div', { class: 'empty' }, e.message)); }
    }
    function compare() {
      ++request;
      setWho(false);
      for (const row of rows) {
        row.classList.remove('on');
        row.setAttribute('aria-current', 'false');
      }
      const label = (c, i) => [h.commits.length - i, saveWord(c), penName(c.author), fmtDate(c.date)].join(' · ');
      const choose = (title, index) => el('select', { 'aria-label': title },
        ...h.commits.map((c, i) => el('option', { value: i, selected: i === index }, label(c, i))));
      const before = choose(ui('Before'), 1), after = choose(ui('After'), 0);
      const output = el('div', {});
      const status = el('div', { role: 'status' });
      async function update() {
        const current = ++request;
        const a = h.commits[before.value], b = h.commits[after.value];
        output.replaceChildren();
        if (a === b) { status.textContent = ui('Choose two different saves.'); return; }
        status.textContent = ui('Loading');
        try {
          const result = await api(`api/diff?id=${encodeURIComponent(id)}&base=${a.hash}&rev=${b.hash}`);
          if (!currentSelection(current)) return;
          status.textContent = result.changes.length ? ui('Changed paragraphs') + ' · ' + result.changes.length : ui('The words are the same.');
          if (result.changes.length) output.append(plainChanges(result));
        } catch (error) {
          if (currentSelection(current)) status.replaceChildren(error.message, ' ', el('button', { class: 'btn', onclick: update }, ui('Try again')));
        }
      }
      before.onchange = after.onchange = update;
      detail.replaceChildren(el('div', { class: 'compare-saves' },
        el('label', {}, ui('Before'), before), el('label', {}, ui('After'), after)), status, output);
      detail.scrollTop = 0;
      before.focus();
      update();
    }
    async function showWho() {
      const current = ++request;
      setWho(true); rows.forEach(r => { r.classList.remove('on'); r.setAttribute('aria-current', 'false'); });
      detail.replaceChildren(el('div', { class: 'empty' }, ui('Loading')));
      try {
        const b = await api('api/blame?id=' + encodeURIComponent(S.id));
        if (!currentSelection(current)) return;
        who.replaceChildren(el('div', { class: 'hnote' }, ui(b.note || '')), ...b.paragraphs.map((p) => el('div', { class: 'wp' + (p.heading ? ' head' : '') },
          el('button', { class: 'wrow wname', title: ui('Open the save that last changed this paragraph'), onclick: () => show({ hash: p.hash, short: p.short, subject: p.how, change: '' }, null) }, el('b', {}, penName(p.author)), roleTag(p.role), p.ai ? el('span', { class: 'aitag' }, ui('Written with AI')) : null, el('span', { class: 'wdate' }, fmtDay(p.date))),
          p.sentence_credit ? el('p', {dir:'auto'}, penName(p.sentence_credit.author), ' · ', p.sentence_credit.text) : null,
          el('p', { class: 'ptext', dir: 'auto' }, p.plain || p.text))));
        if (!b.paragraphs.length) who.append(el('div', { class: 'empty' }, ui('Nothing saved yet.')));
        detail.replaceChildren(who);
      } catch (e) { if (currentSelection(current)) detail.replaceChildren(el('div', { class: 'empty' }, e.message)); }
    }
    whoBtn.addEventListener('click', () => { if (whoBtn.getAttribute('aria-pressed') === 'true') { if (last) show(last[0], last[1]); else { request++; setWho(false); detail.replaceChildren(el('div', { class: 'empty' }, ui('Pick a save to see what changed.'))); } } else showWho(); });
    const addRow = (c) => {
      const row = el('button', { class: 'hrow' + (isVersion(c) ? ' named' : ''), onclick: () => show(c, row) }, el('div', { class: 'hsub' }, saveWord(c)), el('div', { class: 'hmeta' }, saveWord(c) === BROUGHT_IN ? null : el('b', {}, penName(c.author)), saveWord(c) === BROUGHT_IN ? null : roleTag(c.role), (saveWord(c) === BROUGHT_IN ? '' : '  ') + fmtDate(c.date)));
      row._c = c; rows.push(row); return row;
    };
    const vers = h.commits.filter(isVersion), saves = h.commits.filter((c) => !isVersion(c));
    if (vers.length) list.append(el('div', { class: 'hhead' }, ui('Versions')), ...vers.map(addRow));
    list.append(el('div', { class: 'hhead' }, S.reviewer ? ui('Changes') : ui('Saves')), ...saves.map(addRow));
    if (!saves.length) list.append(el('div', { class: 'hnote' }, S.reviewer ? ui('No changes yet.') : ui('No saves yet.')));
    pane.replaceChildren(el('div', { class: 'hwrap' }, el('div', { class: 'hside' },
      el('div', { class: 'hbar' }, back, el('b', {}, ui('History')), whoBtn,
        h.commits.length > 1 ? el('button', { class: 'btn small compare-open', onclick: compare }, ui('Compare saves')) : null), h.note ? el('div', { class: 'hnote' }, lang === 'fa' ? ui('Names were revealed at publication. Earlier saves use these pen names.') + ' ' + Object.entries(h.note.map).map(([pen, name]) => pen + ' ← ' + name).join('، ') : h.note.text) : null, list), detail));
    back.focus();
    (rows.find((r) => r._c === h.commits[0]) || rows[0] || { click() {} }).click();
  } catch {
    line.replaceChildren(ui('History could not load.'), ' ', el('button', { class: 'btn', onclick: () => {
      closeHistory();
      openHistory();
    } }, ui('Try again')));
  }
}
function closeHistory() {
  const t = S.pending;
  enterView(S.beforeHistory, S.live ? undefined : t);
  if (!S.live) setDirty(t !== S.saved);
  renderRevbar();
  (PHONE() ? $('#btn-more') : $('#btn-history')).focus();
}
async function restore(c, button, current) {
  const id = S.id;
  const currentText = () => S.live ? getText() : S.pending;
  const before = currentText();
  button.disabled = true;
  try {
    if (!await flushSave()) return toast(ui('Your last changes are not saved yet. Try again in a moment.'), 'warn');
    if (!current()) return;
    const f = await api(`api/file?id=${encodeURIComponent(id)}&rev=${c.hash}`);
    if (!current()) return;
    if (currentText() !== before || S.draft) {
      return toast(ui('Return to writing and check your changes before restoring.'), 'warn');
    }
    S.pending = f.text;
    closeHistory();
    if (S.live) liveSetText(f.text);
    if (await flushSave(true) && S.id === id) toast(ui('Version restored and saved.'), 'ok');
    else if (S.id === id) toast(ui('Restore not confirmed. Keep this tab open.'), 'warn');
  } catch {
    if (current()) toast(ui('This version could not load. Try again.'), 'err');
  } finally { button.disabled = false; }
}
$('#btn-history').addEventListener('click', openHistory);


// ---- phone: the "More" sheet, the one-line tip, the file name that opens Files ---------------------------------------
async function joinInbox(selected) {
  const path = 'api/join/inbox';
  try {
    const requests = await api(path);
    const box = el('div', { class: 'modal', role: 'dialog', 'aria-label': ui('Join requests') },
      el('button', { class: 'btn', onclick: closeModal }, ui('Close')),
      el('h3', {}, ui('Join requests (') + requests.length + ')'),
      el('p', {}, ui('Decisions stay private. No message or invitation is sent. No access is granted.')));
    for (const r of requests) {
      if (typeof selected === 'string' && selected !== r.receipt) continue;
      const card = el('section', { class: 'reader-card' },
        el('strong', { dir: 'auto' }, r.pen), el('p', {}, r.track + ' · ' + fmtDate(r.created * 1000)),
        el('p', { dir: 'auto' }, r.area), el('p', { dir: 'auto' }, r.text),
        el('p', { dir: 'auto' }, r.contact || ui('No contact provided')));
      box.append(card);
      if (r.state !== 'waiting') {
        card.append(el('p', { dir: 'auto' }, ui(r.state) + ' · ' + r.reason));
        continue;
      }
      const reason = el('textarea', { maxlength: 1000, rows: 2, dir: 'auto' });
      const decide = async state => {
        if (!reason.value.trim()) return toast(ui('Write a private reason first.'), 'err');
        try {
          await api(path, { receipt: r.receipt, state, reason: reason.value });
          controls.replaceWith(el('p', { dir: 'auto' }, ui(state) + ' · ' + reason.value));
        } catch (e) { toast(e.message, 'err'); }
      };
      const controls = el('div', {}, el('label', {}, ui('Private reason'), reason),
        el('button', { class: 'btn', onclick: () => decide('invited') }, ui('Invited')),
        el('button', { class: 'btn', onclick: () => decide('not now') }, ui('Not now')));
      card.append(controls);
    }
    showModal(box);
  } catch (e) { toast(e.message, 'err'); }
}

async function readerInbox(selected) {
  const path = 'api/reader-reports/inbox';
  try {
    const reports = await api(path);
    const box = el('div', { class: 'modal', role: 'dialog', 'aria-label': ui('Reader reports') },
      el('button', { class: 'btn', onclick: closeModal }, ui('Close')),
      el('h3', {}, ui('Open science paper · Reader reports (') + reports.length + ')'));
    for (const [receipt, r] of reports) {
      if (typeof selected === 'string' && selected !== receipt) continue;
      const field = el('textarea', { maxlength: 1000, rows: 4, dir: 'auto', 'aria-label': ui('Summary or reason') });
      const decide = async action => {
        const text = action === 'spam' ? '' : field.value.trim();
        if (action !== 'spam' && !text) return toast(ui('Write a summary or a reason first.'), 'err');
        if (action === 'accept' && !confirm(ui('Publish this summary on Errors') + (r.pen ? ui(' with the pen name ') + r.pen : '') + '?\n\n' + text)) return;
        try {
          await api(path, { receipt, action, text });
          card.remove();
          box.querySelector('h3').textContent = ui('Reader reports (') + box.querySelectorAll('section').length + ')';
        } catch (e) { toast(e.message, 'err'); }
      };
      const card = el('section', { class: 'reader-card' },
        el('a', { href: '/' + lang + '/papers/open-science-civic-tech/#' + r.anchor, target: '_blank', rel: 'noopener' },
          ui('Current paragraph (reported on version ') + r.version + ')'),
        el('p', { dir: 'auto' }, r.problem), r.evidence && el('p', { dir: 'auto' }, r.evidence),
        el('p', {}, (r.test_account ? ui('Test account · ') : '') + (r.pen ? ui('Public pen name · ') + r.pen : ui('Anonymous'))),
        el('label', {}, ui('Write a public summary without personal details, or a private reason for declining.'), field),
        el('div', { class: 'row wrap' }, ...[['accept', ui('Accept and publish')], ['decline', ui('Decline')], ['spam', ui('Spam')]]
          .map(([action, label]) => el('button', { class: 'btn', onclick: () => decide(action) }, label))));
      box.append(card);
    }
    showModal(box);
  } catch (e) { toast(e.message, 'err'); }
}

async function requestAIReview(proposal) {
  const id = S.id;
  if (S.aiExternal && !window.confirm(ui('Send the manuscript and any selected proposal to the configured external AI service? The feedback will appear in Threads.'))) return;
  if (!(await flushSave()) || S.id !== id) return toast(ui('Save your changes first.'), 'warn');
  try {
    toast(ui('Requesting a first-pass review…'));
    const result = await api('api/ai-review', {id, version: S.version, proposal});
    if (id !== S.id) return;
    const file = await api('api/file?id=' + encodeURIComponent(id));
    if (id !== S.id) return;
    setThreads(file.threads);
    const title = ui('First-pass review');
    showModal(el('div', {class:'modal wide', role:'dialog', lang:'en', dir:'ltr', 'aria-label':title},
      el('h2', {}, title),
      ...result.report.split('\n\n').map(line => el('p', {dir:'auto'}, line)),
      el('p', {}, ui('Saved in Threads. Verify claims and sources yourself.')),
      result.suggested ? el('button', {class:'btn', onclick:openChanges}, ui('See proposed changes')) : null,
      el('button', {class:'btn', onclick:closeModal}, ui('Close'))));
  } catch (e) { toast(e.message, 'err'); }
}

function openMore() {
  const row = (label, fn, { sub, disabled } = {}) => el('button', { class: 'more-row', disabled: disabled || null, onclick: () => { closeModal(); setTimeout(fn, 0); } }, el('span', {}, label), sub ? el('span', { class: 'sub' }, sub) : null);
  const n = S.openCount || 0, dark = document.documentElement.dataset.theme === 'dark';
  const rows = isCopy() ? [] : [row(ui('Review') + (n ? ` (${n})` : ''), () => reviewCards(false), { sub: ui('Read comments and review suggestions'), disabled: !S.id })];
  if (isCopy() && n) rows.push(row(ui('Comments') + ` (${n})`, () => reviewCards(false)));
  if (isCopy() && workSlug()) rows.push(row(words.lists, () => paperPanel({ list: true })));
  if (!isCopy() && S.id && S.aiReview === S.id) {
    rows.push(row(ui('Ask AI to review this paper'), () => requestAIReview(),
      {sub:ui('Post feedback in Threads and suggestions in Changes.')}));
    for (const c of changeThreads().filter(c => c.status === 'open' && c.made_by === 'person' && c.submissions?.length)) {
      rows.push(row(ui('Ask AI to review this proposal'), () => requestAIReview(c.id), {sub:c.title || c.summary}));
    }
  }
  if (PHONE() && $('.rooms-link')) rows.push(row(ui('Write together'), () => $('.rooms-link').click(),
    { sub: ui('Open private section drafts') }));
  if (!S.reviewer && PHONE()) {
    const richView = S.view === 'rich';
    rows.push(row(richView ? ui('Source') : ui('Rich text'), () => switchView(richView ? 'source' : 'rich'),
      { sub: richView ? ui('Edit Markdown directly') : ui('Format text or suggest changes') }));
    if (!$('#btn-files').hidden) rows.push(row(ui('Files'), () => $('#btn-files').click()));
  }
  if (S.me.account && S.me.inbox_available) rows.push(row(ui('For you') + (S.waiting ? ' ' + S.waiting : ''), () => $('#for-you-open').click()));
  if (S.accountMenu?.profile_ready) rows.push(row(ui('Your profile'), () => { location.href = '/' + lang + '/people/' + S.me.account + '/'; }));
  if (S.accountMenu?.dashboard) rows.push(row(ui('Dashboard · decisions') + (S.waiting ? ' ' + S.waiting : ''), () => $('#for-you-open').click()));
  if (S.accountMenu?.invitations) rows.push(row(ui('Paper invitations'), () => { location.href = '/account/invitations/?lang=' + lang; }));
  if (S.me.account) rows.push(row(S.me.test_account ? ui('Test account · Settings') : ui('Account settings'), () => { location.href = '/account/'; }));
  if (S.resolvedLabel && !/\(0\)$/.test(S.resolvedLabel)) rows.push(row(S.resolvedLabel, () => { S.panel = true; renderPanel(); }, { disabled: !S.id }));
  if (!isCopy() || PHONE()) rows.push(row(ui('History'), () => $('#btn-history').click(), { sub: ui('Earlier versions of this file'), disabled: $('#btn-history').disabled }));
  if (isPaper() && proposable()) rows.push(row(ui('Pen name · ') + myByline(), () => {
    const guide = writingGuide(); guide.open = true;
    showModal(el('div', { class: 'modal', role: 'dialog' }, el('h3', {}, myByline()), guide,
      el('button', { class: 'btn', onclick: closeModal }, ui('Close'))));
  }, { sub: ui('How to contribute · راهنمای همکاری') }));
  if (!S.reviewer) rows.push(row($('#btn-version').textContent, () => $('#btn-version').click(), {
    sub: isCopy() ? ui('Find it in History without sending changes') : ui('Find this draft in History'),
    disabled: !S.id || $('#btn-version').disabled,
  }));
  if (!$('#btn-publish').hidden) rows.push(row(ui('Publish this version'), () => $('#btn-publish').click(), { sub: ui('Make the text public, without comments') }));
  if (isCopy()) rows.push(row(ui('Delete copy'), throwCopy));
  else if (!$('#btn-propose').hidden) rows.push(row($('#btn-propose').textContent, () => $('#btn-propose').click(), { sub: ui('Your own copy of this text') }));
  if (!$('#btn-changes').hidden) rows.push(row($('#btn-changes').textContent, () => $('#btn-changes').click(), { sub: ui('What others propose') }));
  if (!$('#btn-ask').hidden) rows.push(row(ui('Ask the data'), () => $('#btn-ask').click(), { sub: ui('Ask the author to run a table') }));
  if (!isCopy() && S.me.join_requests) rows.push(row(ui('Join requests'), joinInbox));
  if (!isCopy() && S.me.reader_reports) rows.push(row(ui('Reader reports'), readerInbox));
  if (!$('#btn-guest').hidden) rows.push(row(ui('Invite a guest'), () => $('#btn-guest').click(), { sub: ui('A link for one more person') }));
  if (!S.me.local) rows.push(row(ui('Sign out'), signOut));
  async function signOut() {
    try {
      if (S.live) { if (!await liveFlush()) throw new Error(ui("Still offline. Save before signing out.")); }
      else if (!await autosave()) return;
      await api('api/logout', {});
      location.replace(location.pathname);
    } catch (e) { toast(e.message, 'err'); }
  }
  rows.push(row(dark ? ui('Light colours') : ui('Dark colours'), () => $('#btn-theme').click()));
  showModal(el('div', { class: 'modal more', onkeydown: e => {
    if (!['ArrowDown', 'ArrowUp'].includes(e.key)) return;
    e.preventDefault();
    const buttons = Array.from(e.currentTarget.querySelectorAll('button:not(:disabled)'));
    const i = buttons.indexOf(document.activeElement);
    buttons[(Math.max(0, i) + (e.key === 'ArrowUp' ? -1 : 1) + buttons.length) % buttons.length].focus();
  }, role: 'dialog', 'aria-label': ui('More') }, ...rows, el('button', { class: 'more-row close', onclick: closeModal }, ui('Close'))));
}
$('#btn-more').addEventListener('click', openMore);
$('#title').addEventListener('click', () => { if (PHONE() && !(S.reviewer && S.files.length <= 1)) document.body.classList.toggle('nofiles'); });
/** One line of help under the bar, until the first comment is sent or the person closes it. */
function renderTip() {
  const t = $('#tip'); let gone = false; try { gone = localStorage.getItem('osos-editor-tip') === '1'; } catch {}
  if (isCopy()) { t.hidden = true; return; }
  if (PHONE() && S.id && S.me?.role === 'reviewer' && isPaper() && proposable()) {
    t.hidden = !!S.draft;
    t.replaceChildren(el('span', {}, ui('You are '), el('bdi', {}, myByline()),
      ui(' · Tap a paragraph to comment or report an error.')));
    return;
  }
  const show = PHONE() && S.id && !$('#pane-history').classList.contains('on') && !gone && !S.draft && !Object.values(S.threads).some((x) => S.me && x.uid === S.me.handle);
  t.hidden = !show; if (!show) return;
  const hint = !S.reviewer && !isCopy() && S.view === 'rich'
    ? ui('Editing changes the text. Suggesting marks it for review.')
    : ui('Select a sentence, then tap Comment.');
  t.replaceChildren(el('span', {}, hint), el('button', { class: 'x', 'aria-label': ui('Hide this tip'), onclick: () => { try { localStorage.setItem('osos-editor-tip', '1'); } catch {} renderTip(); } }, '\u00d7'));
}
window.matchMedia('(max-width: 699px)').addEventListener('change', () => { renderRevbar(); renderTip(); updateChip(); });

// ---- G7: the recorded discussion of a document or of one heading -----------------------------------------------------
const discussThreads = () => Object.values(S.threads).filter((t) => t.kind === 'discussion');
function sectionsOf() {
  const out = [];
  for (const l of (S.id ? getText() : '').split('\n')) { const m = l.match(/^#{1,3}\s+(.*)/); if (m) { const h = m[1].replace(/\s+/g, ' ').trim().slice(0, 120); if (h && !out.includes(h)) out.push(h); } }
  return out;
}
function paintDiscussion() {
  const box = $('#discuss-msgs'); if (!box) return;
  const sec = S.discussSec || '';
  const th_ = discussThreads().find((t) => (t.section || '') === sec);
  const total = discussThreads().filter((t) => (t.section || '') !== sec).reduce((a, t) => a + t.messages.length, 0);
  box.replaceChildren();
  if (!th_ || !th_.messages.length) box.append(el('div', { class: 'none' }, sec ? ui('Nobody has written about this part yet.') : ui('Nobody has written about this document yet.')));
  (th_ ? th_.messages : []).forEach((m, i) => box.append(el('div', { class: 'msg dmsg' + (m.flagged ? ' flagged' : '') },
    el('div', { class: 'who' }, avatar(m.who, m.uid), m.test_account ? el('strong', {}, (lang === 'fa' ? ui('TEST') : ui('Test account'))) : null, el('b', {}, m.who), roleTag(m.role), el('span', { class: 'when' }, fmtShort(m.t))),
    el('div', { class: 'text', dir: 'auto' }, m.text),
    m.question ? el('div', { class: 'notice' }, ui('This became a question in the margin.'))
      : S.reviewer ? '' : el('button', { class: 'btn small to-question', onclick: async () => { const r = await act({ action: 'to_question', tid: th_.id, index: i }); if (r) { toast(ui('Now a question in the margin.'), 'ok'); paintDiscussion(); } } }, ui('Turn into a question')))));
  const other = $('#discuss-other'); if (other) other.textContent = total ? ui`${total} more message${total > 1 ? 's' : ''} in other parts of this document.` : '';
  box.scrollTop = box.scrollHeight;
}
async function sendDiscussion(ta, warnBox, confirm) {
  const v = ta.value.trim(); if (!v) return;
  try {
    const id = S.id;
    const r = await api('api/thread', { id, action: 'discuss', section: S.discussSec || '', text: v, confirm: confirm || undefined });
    if (id !== S.id) return;
    ta.value = ''; warnBox.replaceChildren(); setThreads(r.threads); paintDiscussion();
  } catch (e) {
    if (e.status === 409 && e.data && e.data.warn) {
      warnBox.replaceChildren(el('div', { class: 'warn-box', role: 'alert' }, e.message, el('div', { class: 'row' }, el('button', { class: 'btn small', onclick: () => warnBox.replaceChildren() }, ui('Let me change it')), el('button', { class: 'btn small primary', onclick: () => sendDiscussion(ta, warnBox, true) }, ui('Send anyway')))));
    } else toast(e.message, 'err');
  }
}
function documentDiscussion(section = '') {
  S.discussSec = section;
  const sections = new Set([...sectionsOf(), ...discussThreads().map(t => t.section).filter(Boolean)]);
  const sel = el('select', { id: 'discuss-sec', 'aria-label': ui('About') }, el('option', { value: '' }, ui('The whole document')), ...[...sections].map((h) => el('option', { value: h }, short(h, 60))));
  sel.value = S.discussSec; sel.addEventListener('change', () => { S.discussSec = sel.value; paintDiscussion(); });
  const ta = el('textarea', { rows: 2, dir: 'auto', placeholder: ui('Write to everyone in this document'), 'aria-label': ui('Write to everyone in this document') });
  const warnBox = el('div', { id: 'discuss-warn' });
  ta.addEventListener('keydown', (e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendDiscussion(ta, warnBox); } });
  return el('div', { class: 'document-thread' },
    el('h3', {}, ui('Document and sections')), el('label', {}, ui('About'), sel),
    el('div', { id: 'discuss-msgs', class: 'dmsgs' }), el('div', { id: 'discuss-other', class: 'hint' }), warnBox, ta,
    el('div', { class: 'row end' }, el('button', { class: 'btn primary', onclick: () => sendDiscussion(ta, warnBox) }, ui('Send'))));
}
function focusThread(tid) {
  if (!S.threads[tid]) return toast(ui('That thread is no longer here.'), 'warn');
  S.highlight = [tid]; if (!WIDE()) openReview({ suggestions: th(tid)?.kind === 'suggestion' });
  renderMargin(); renderRevbar();
  const host = WIDE() ? $('.pane.on .margin') : $('#sheet');
  const c = [...host.querySelectorAll('.card[data-tid]')].find(card => card.dataset.tid === tid);
  if (c) { c.tabIndex = -1; c.focus({ preventScroll: true }); }
  if (c) { c.scrollIntoView({ block: 'center', behavior: 'smooth' }); c.classList.add('pulse'); setTimeout(() => c.classList.remove('pulse'), 1600); }
}

// ---- G5: the author names a version and it goes to the paper's public repository ----------------------------------------
function updatePublishBtn() { const b = $('#btn-publish'); b.hidden = isCopy() || !(S.id && S.me && (S.me.publish || []).includes(S.id.split('/')[0])); }
$('#btn-publish').addEventListener('click', async () => {
  if (!S.id) return;
  if (!await flushSave()) return toast(ui('Your last changes are not saved yet. Try again in a moment.'), 'warn');
  let info; try { info = await api('api/publish?id=' + encodeURIComponent(S.id)); } catch (e) { return toast(e.message, 'err'); }
  const input = el('input', { type: 'text', 'aria-label': ui('Name of this version'), placeholder: ui('For example: Chapter 5 after the first review') });
  const go = el('button', { class: 'btn primary', onclick: async () => {
    if (!input.value.trim()) return input.focus();
    go.disabled = true;
    try { const r = await api('api/publish', { id: S.id, message: input.value, write: true }); closeModal(); toast(ui`Saved to the paper’s public history as ${r.commit.slice(0, 7)}. It goes online with the next site update.`, 'ok'); }
    catch (e) { go.disabled = false; toast(e.message, 'err'); }
  } }, ui('Publish'));
  const bad = info.problems.length || info.unchanged; go.disabled = !!bad;
  showModal(el('div', { class: 'modal publish', role: 'dialog', 'aria-label': ui('Publish this version') }, el('h3', {}, ui('Publish this version')),
    el('p', {}, ui`Git saves the text in the public history without comments or suggestions. It shows the name ${info.as}. Date: ${info.day}, no hour.`),
    el('ul', { class: 'plain' }, el('li', {}, ui`${info.added} line${info.added === 1 ? '' : 's'} added, ${info.removed} removed since the last public version.`),
      el('li', {}, ui`${info.marks} comment or suggestion mark${info.marks === 1 ? '' : 's'} stay${info.marks === 1 ? 's' : ''} private.` + (info.suggestions_left_out ? ui` ${info.suggestions_left_out} suggestion${info.suggestions_left_out > 1 ? 's are' : ' is'} not accepted yet, so the old words are published.` : '')),
      info.suggested_by_reviewer ? el('li', {}, ui('The history says "Suggested-by: a reviewer". It leaves out the name.')) : null),
    info.problems.length ? el('div', { class: 'warn-box', role: 'alert' }, ...info.problems.map(problem => errorText(problem))) : info.unchanged ? el('div', { class: 'notice' }, ui('This is already the latest public version.')) : el('div', { class: 'notice ok' }, ui('Check passed: no word of the private list, no handle, no link to an account.')),
    input, el('div', { class: 'row end' }, el('button', { class: 'btn ghost', onclick: closeModal }, ui('Cancel')), go)));
  input.focus();
});

// ---- G9: the author publishes what a reviewer raised, after seeing exactly what will be written -------------------------
async function publishThread(t) {
  const ty = typeOf(t), first = ((t.messages[0] || {}).text || '').split(/(?<=[.?!])\s/)[0].slice(0, 120);
  const title = el('input', { type: 'text', value: first, dir: 'auto', 'aria-label': ui('Title in the record') });
  const pre = el('pre', { class: 'promote-pre', dir: 'auto' }, ui('Checking'));
  const go = el('button', { class: 'btn primary', disabled: true }, ui('Publish'));
  const run = async (write) => { try { return await api('api/promote', { id: S.id, tid: t.id, title: title.value, write }); } catch (e) { return { ok: false, error: e.message, threads: null }; } };
  const check = async () => { pre.textContent = ui('Checking'); pre.classList.remove('bad'); go.disabled = true; const r = await run(false); if (r.ok) { pre.textContent = r.text; go.disabled = false; } else { pre.textContent = r.error; pre.classList.add('bad'); } };
  title.addEventListener('change', check);
  go.addEventListener('click', async () => { go.disabled = true; const r = await run(true); closeModal(); if (r.threads) setThreads(r.threads); toast(r.ok ? ui('Published. The thread now links to it.') : r.error, r.ok ? 'ok' : 'err'); });
  showModal(el('div', { class: 'modal wide publish', role: 'dialog', 'aria-label': ui('Publish this') }, el('h3', {}, ui('Publish as ') + ({ question: ui('a question'), idea: ui('an idea'), error: ui('an error'), claim: ui('a claim') }[ty] || ui('a record'))),
    el('p', {}, ui('Only the title and the first message are written, as "a reviewer". Names and the other messages stay private. Below is exactly what will be written.')),
    el('label', {}, ui('Title in the record')), title, pre, el('div', { class: 'row end' }, el('button', { class: 'btn ghost', onclick: closeModal }, ui('Cancel')), go)));
  check();
}

// ---- theme, start -----------------------------------------------------------------------------------------
function applyTheme(t) { document.documentElement.dataset.theme = t; $('#btn-theme').textContent = t === 'dark' ? ui('Light') : ui('Dark'); }
$('#btn-theme').addEventListener('click', () => { const t = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark'; applyTheme(t); try { localStorage.setItem('osos-editor-theme', t); } catch {} });
applyTheme(document.documentElement.dataset.theme);
$('#btn-version').addEventListener('click', () => composer({
  title: ui('Name this version'), placeholder: ui('Name of this version'), multiline: false, maxLength: 200,
  hint: isCopy()
    ? ui('Your draft saves automatically. Naming this version helps you find it in History without sending a proposal.')
    : ui('Your draft saves automatically. A name helps you find this version in History.'),
  action: ui('Name this version'),
  submit: async (m) => {
    const id = S.id;
    if (!S.live && (!await flushSave() || S.id !== id)) return toast(ui('Version not saved. Keep this tab open and try again after saving.'), 'err');
    await autosave({ named: true, message: m });
  }
}));

// ---- Ask the data (R5) ---------------------------------------------------------------------------------------------
const STATE_WORDS = { asked: ui('Asked, waiting'), answered: ui('Answered'), declined: ui(decision.status.declined) };
async function refreshAsk() {
  const b = $('#btn-ask'); b.hidden = true;
  if (!S.id) return;
  try { const a = await api('api/asks?id=' + encodeURIComponent(S.id)); S.ask = a; b.hidden = !a.enabled; } catch { S.ask = null; }
}
$('#btn-ask').addEventListener('click', async () => {
  if (!S.id) return;
  await refreshAsk();   // the author may have answered since this page was opened
  const a = S.ask || { mine: [], totals: {}, days: 14 };
  const claim = el('select', { 'aria-label': ui('Which claim') }, el('option', { value: '' }, ui('Choose a claim')),
    ...(S.checks || []).map((c) => el('option', { value: c.margin }, short(c.margin, 90))), el('option', { value: 'Another claim (I describe it below)' }, ui('Another claim')));
  const table = el('textarea', { rows: 4, 'aria-label': ui('The table you want'), placeholder: ui('For example: per group, the share of users whose top hashtag is not one of the labelled ones, before and after September 2022') });
  const prog = el('textarea', { rows: 3, 'aria-label': ui('A program (optional)'), placeholder: ui('Optional: paste a program. It is run by the author, on the private data.') });
  const out = el('div', { class: 'ask-mine' });
  const link = (txt) => { const f = document.createDocumentFragment(); String(txt).split(/(https?:\/\/[^\s<>"')]+)/).forEach((part, i) => f.append(i % 2 ? el('a', { href: part, target: '_blank', rel: 'noopener' }, part) : part)); return f; };
  const paint = (x) => {
    out.replaceChildren(...(x.mine.length ? [el('h4', { class: 'ask-h' }, ui('Your questions'))] : []), el('p', { class: 'hint' }, ui`So far: ${x.totals.asked || 0} waiting, ${x.totals.answered || 0} answered, ${x.totals.declined || 0} declined.`),
      ...x.mine.map((m) => {
        const det = el('div', { class: 'ask-detail', hidden: true },
          el('div', { class: 'hint' }, ui('The table you asked for')), el('div', { class: 'ask-table', dir: 'auto' }, m.table || ''),
          m.status === 'answered' ? el('div', { class: 'ask-answer', dir: 'auto' }, el('b', {}, ui('The answer') + (m.answered ? ' (' + m.answered + ')' : '')), el('div', { class: 'ask-text' }, m.answer ? link(m.answer) : ui('The author has marked this answered, but has not written the totals yet.')),
            el('p', { class: 'hint' }, m.public ? ui('It is also published, without your name, on the paper\'s page of answered questions, once the author has published the site.') : ui('It is published, without your name, once the author has read it. That page is updated when the author publishes.'))) : null,
          m.status === 'declined' ? el('div', { class: 'ask-answer' }, el('b', {}, ui(decision.status.declined)), el('div', { class: 'ask-text', dir: 'auto' }, m.reason || ui('No reason was given.'))) : null,
          m.status === 'asked' ? el('div', { class: 'hint' }, ui('Waiting for the author. You will see the answer here, and in the line at the top, when it is written.')) : null);
        const head = el('button', { class: 'ask-open', 'aria-expanded': 'false', onclick: () => {
          const on = det.hidden; det.hidden = !on; head.setAttribute('aria-expanded', String(on));
          if (on && m.new) { m.new = false; head.querySelector('.ask-new') && head.querySelector('.ask-new').remove(); api('api/askread', { id: S.id, rid: m.id }).catch(() => {}); if (S.since && S.since.data) { S.since.data = Math.max(0, S.since.data - 1); renderRevbar(); } }
        } }, el('b', {}, STATE_WORDS[m.status] || m.status), m.new ? el('span', { class: 'ask-new' }, ' new') : null, ' ', el('span', {}, (m.asked || '') + ' · ' + short(m.claim || '', 90)));
        return el('div', { class: 'ask-row' }, head, det);
      }));
  };
  paint(a);
  const send = el('button', { class: 'btn primary', onclick: async () => {
    try {
      const r = await api('api/ask', { id: S.id, claim: claim.value, table: table.value, program: prog.value });
      S.ask = r; paint(r); table.value = ''; prog.value = ''; claim.value = ''; toast(ui('Sent. The author answers within ') + a.days + ui(' days, as totals.'), 'ok');
    } catch (e) { toast(e.message, 'err'); }
  } }, ui('Send the question'));
  showModal(el('div', { class: 'modal ask', role: 'dialog', 'aria-label': ui('Ask the data') }, el('h3', {}, ui('Ask the data')),
    el('p', { class: 'hint' }, ui('The data stays with the author. You ask a question; the author runs it and answers with totals (never below 10 accounts). The answer is published, without your name, once the author has read it. Do not write your name, city or university here.')),
    out, el('h4', { class: 'ask-h' }, ui('Ask something new')),
    el('label', {}, ui('Which claim?')), claim, el('label', {}, ui('The table you want')), table, el('label', {}, ui('A program (optional)')), prog,
    el('div', { class: 'row end' }, el('button', { class: 'btn ghost', onclick: closeModal }, ui('Close')), send)));
});

$('#btn-guest').addEventListener('click', () => {
  const sel = el('select', { 'aria-label': ui('Role') }, el('option', { value: 'reviewer' }, ui('Reviewer: comments and suggestions')), el('option', { value: 'author' }, ui('Author: edits the text')));
  const out = el('div', { class: 'guest-out' });
  const make = el('button', { class: 'btn primary', onclick: async () => {
    try {
      if (!S.id) return toast(ui('Open a document first: a guest is invited to its project.'), 'warn');
      const r = await api('api/guest', { role: sel.value, root: S.id.split('/')[0] });
      const link = new URL('i/' + r.token, location.href).href.replace(/#.*/, '');
      const box = el('input', { type: 'text', readonly: true, value: link, 'aria-label': ui('Invite link'), onfocus: (e) => e.target.select() });
      out.replaceChildren(el('p', {}, ui('Guest '), el('b', {}, r.pseudonym), ' (', ui(r.role), ui('). Send this link by any messenger; it works once per person and is shown only now.')), box,
        el('button', { class: 'btn', onclick: () => { box.select(); navigator.clipboard && navigator.clipboard.writeText(link); toast(ui('Link copied'), 'ok'); } }, ui('Copy')));
      make.hidden = true;
    } catch (e) { toast(e.message, 'err'); }
  } }, ui('Create guest link'));
  showModal(el('div', { class: 'modal small', role: 'dialog', 'aria-label': ui('Invite a guest') }, el('h3', {}, ui('Invite a guest')),
    el('p', { class: 'hint' }, ui('The guest gets a random name (for example "Quiet Heron"). In a double-blind project everybody is shown under such a name, you too.')), sel, out,
    el('div', { class: 'row end' }, el('button', { class: 'btn ghost', onclick: closeModal }, ui('Close')), make)));
});

const words = writerWords[lang];
const statusUrl = request => request.number && request.slug
  ? '/edit' + (request.slug === 'farsi-texts' ? '/fa/texts/' : '/' + lang + '/papers/' + request.slug + '/') + 'changes/' + request.number + '/'
  : '?proposal=' + encodeURIComponent(request.id) + '&lang=' + lang + (isPaper() ? '&paper=' + encodeURIComponent(S.me.proposals.slug) : '');

async function proposalPage(id) {
  const page = el('main', { id: 'proposal-status' }, el('h1', {}, words.status));
  document.title = words.status;
  $('#app').style.display = 'none';
  document.body.append(page);
  const grant = S.me.proposals;
  if (!isPaper()) return page.append(words.unavailable);
  const request = await api('api/proposal?id=' + encodeURIComponent(id) + '&lang=' + lang + '&paper=' + encodeURIComponent(grant.slug)).catch(() => null);
  if (!request || request.id !== id) return page.append(words.unavailable);
  page.append(el('a', { href: isPlain() ? '?lang=fa&paper=farsi-texts' : '/' + lang + '/papers/' + encodeURIComponent(grant.slug) + '/' }, isPlain() ? ui('Farsi plain texts') : words.back),
    el('h2', { dir: 'auto' }, request.summary));
  if (request.credit) page.append(el('p', { dir: 'auto' }, request.credit));
  if (request.checks) page.append(el('ul', {}, ...request.checks.map(line =>
    el('li', {}, (line.passed ? '✓ ' : '⚠ ') + line.text))));
  if (request.held) {
    page.append(el('strong', {}, ui(decision.status.held)),
      el('p', {}, ui('If the moderator passes it on, the author can ask for changes or decide on each paragraph.')),
      el('a', { href: '/account/?lang=' + lang + '#submissions' }, ui('Track replies in your account')));
  }
  else if (request.paragraphs.some(row => row.state === 'open'))
    page.append(el('strong', {}, ui(decision.status.open)));
  for (const row of request.paragraphs) {
    const comparison = el('div', { class: 'proposal-diff' });
    comparison.innerHTML = renderProseDiff(row.before, row.after, ui, lang);
    const version = (label, text) => el('div', {}, el('strong', {}, label), el('p', { dir: 'auto' }, text || words.empty));
    page.append(el('section', { 'data-state': row.state },
      el('h3', {}, ui('Change ') + row.n + ' · ' + ui(decision.status[row.state])),
      sentenceResults(el, ui, row.sentences),
      row.reason ? el('p', { dir: 'auto' }, row.reason) : null,
      comparison, el('div', { class: 'versions' }, version(words.original, row.before), version(words.suggested, row.after))));
  }
}

const paperTools = el('div', { id: 'paper-tools', lang, dir: lang === 'fa' ? 'rtl' : 'ltr' });
$('#copybar').after(paperTools);
const workSlug = () => S.me?.paper_work?.[sharedPaper(S)];
const tasks = paperTasks({ el, api, words, toast,
  openChange: (fid, tid) => fromInbox({ kind: 'change', fid, tid }),
  openItem: item => { S.changesOpen = false; closeModal(); paperPanel({ list: true, item, selected: item.id }); }
});
let quoteRequest = 0;
async function refreshQuotes() {
  const request = ++quoteRequest;
  if (!S.id || S.view !== 'rich' || !commentPaper(S) || document.hidden) return;
  const id = S.id;
  const empty = { threads: [], paragraphs: [] };
  const discussion = await api('api/comments?discussion=1&id=' + encodeURIComponent(sharedPaper(S))).catch(() => empty);
  if (request !== quoteRequest || S.id !== id || S.view !== 'rich') return;
  const { view } = rich.editor;
  view.dispatch(view.state.tr.setMeta('discussion', discussion).setMeta('addToHistory', false));
}
setInterval(refreshQuotes, 10000);
$('#rich').addEventListener('click', event => {
  const quote = event.target.closest('.thread-quote');
  if (quote && rich.editor.state.selection.empty) paperPanel({ selected: quote.dataset.thread });
});
function paperPanel({ list = false, id = sharedPaper(S), selected, item } = {}) {
  if (list) return mountComments({ list, id, selected, item });
  const cursor = selected ? null : selection(S.view, rich.editor, source);
  openReview({ paragraph: { id, selected, cursor }, opener: '#toolbar .paper-comment' });
}
function mountComments({ list = false, id, selected, item, panel, host, cursor, paper = workSlug(), fixes }) {
  const dialog = openComments(id, S.me.role === 'author', api, el, {
    list, selected, language: lang, words, translate: ui, paper, fixes, paragraphs: !!commentPaper(S),
    decorate: tasks.decorate, tab: item?.kind, filter: item && item.state !== 'open' ? 'resolved' : 'filterOpen',
    cursor, panel, host, close: host && closeSheet,
    dirty: () => !selected && !!(S.dirty || S.saving || S.live && S.live.ytext.toString() !== S.saved),
    go: async p => {
      if ((selected || fixes) && S.id !== id && !isCopy()) await openFile(id);
      if (sharedPaper(S) === id) visitParagraph(p.anchor, p.plain || p.text);
    }
  });
  if (list) dialog.addEventListener('close', refreshQuotes);
}
async function visitParagraph(anchor, quote, selected) {
  if (S.view !== 'rich') await switchView('rich');
  focusParagraph(rich.editor, anchor, quote, paperTools, el, words, (node, pos) => quoteRange(node, pos, selected));
}
function showPaperTools() {
  paperTools.replaceChildren();
  if (!workSlug() || isCopy()) return;
  paperTools.append(el('button', { class: 'btn', onclick: () => paperPanel({ list: true }) }, words.lists));
  if (isPaper()) {
    const mine = changeThreads().filter(c => c.uid === S.me.handle)[0];
    if (mine) api('api/proposal?id=' + encodeURIComponent(mine.id)).then(request => {
      if (S.id === sharedPaper(S) && S.threads[mine.id]) showResume({ request, changes: [] });
    }).catch(() => {});
  }
}
function showResume(status) {
  const slug = workSlug();
  if (!slug) return;
  const state = resumeState(status, words);
  const old = paperTools.querySelector('.resume');
  if (!state || state.action === 'send') return old?.remove();
  const run = () => {
    if (state.action === 'paragraph') return visitParagraph('p-intro-1', (isCopy() ? state.row.after : state.row.before) || state.row.before || state.row.after);
    window.open(statusUrl(status.request), '_blank', 'noopener');
  };
  const strip = el('div', { class: 'resume' }, state.text, ' · ', el('button', { class: 'btn', onclick: run }, state.label));
  if (state.action === 'reason') strip.append(' · ', el('a', { href: '/' + lang + '/papers/' + slug + '/#revisions', target: '_blank', rel: 'noopener' }, words.version));
  if (old) old.replaceWith(strip); else paperTools.append(strip);
}

async function jump(params) {
  const slug = params.get('paper'), anchor = params.get('anchor'), action = params.get('resume');
  const refused = () => { paperTools.replaceChildren(el('p', { role: 'alert' }, words.noGrant)); };
  try {
    if (!S.me.features?.issue_lists) return refused();
    const work = await api('api/paper-work?paper=' + encodeURIComponent(slug));
    let target = destination(S.me, slug, work.mode);
    if (!target) return refused();
    if (params.has('fixes')) {
      const number = params.get('fixes');
      if (lang !== 'en' || !S.me.features?.proposal_links || !S.me.features?.proposal_pages ||
          !/^[1-9]\d{0,9}$/.test(number)) return refused();
      // Reading a linked report must never create a reviewer's copy.
      if (target.id && await openFile(target.id) === false) return refused();
      return mountComments({ list: true, id: target.shared, paper: slug, fixes: Number(number) });
    }
    if (action === 'reason' && work.mode === 'copy') {
      const file = await api('api/file?id=' + encodeURIComponent(target.shared));
      const mine = file.threads.filter(t => t.kind === 'change' && t.uid === S.me.handle)
        .sort((a, b) => b.sent_at.localeCompare(a.sent_at))[0];
      if (!mine) return refused();
      return proposalPage(mine.id);
    }
    if (!target.id) {
      if (action === 'paragraph' && work.resume?.open) target.id = target.shared;
      else {
        const created = await api('api/copy', { action: 'start', paper: S.me.proposals?.slug, doc: S.me.proposals.doc });
        S.me = await loadIdentity();
        target = destination(S.me, slug, work.mode);
        if (!target?.id || target.id !== created.start) return refused();
        await loadFiles();
      }
    }
    const href = '/' + lang + '/papers/' + slug + '/' + (anchor ? '#' + encodeURIComponent(anchor) : '');
    S.reading = { id: target.id, href };
    S.view = 'rich';
    await openFile(target.id);
    if (S.id !== target.id) return refused();
    $('#welcome').hidden = true;
    if (action === 'send' && isCopy()) return openSendForm();
    if (action === 'changes' && !isCopy()) return openChanges();
    if (action === 'paragraph') {
      let row;
      if (isCopy()) {
        const status = await api('api/copy?label=' + encodeURIComponent(S.copy.label));
        row = status.request?.paragraphs.find(x => x.state === 'open');
      } else row = Object.values(S.threads).find(t => t.change && t.uid === S.me.handle && t.status === 'open');
      if (S.id === target.id) return visitParagraph('p-intro-1', row?.after || row?.before || row?.old_plain || '');
    }
    if (anchor) {
      const quote = await publishedParagraph(slug, anchor);
      if (target.id === S.id) return visitParagraph(anchor, quote);
    }
  } catch { refused(); }
}

async function fromReading(params) {
  const grant = S.me.proposals;
  if (!isPaper() || params.get('suggest') !== grant.slug) return toast(words.unavailable, 'warn');
  const anchor = params.get('anchor');
  const reading = '/' + lang + '/papers/' + encodeURIComponent(grant.slug) + '/#' + encodeURIComponent(anchor);
  let id = grant.copy && grant.copy + '/' + grant.doc;
  if (!id) {
    const result = await api('api/copy', { action: 'start', paper: S.me.proposals?.slug, doc: grant.doc });
    id = result.start;
    S.me = await loadIdentity();
    await loadFiles();
  }
  S.reading = { id, href: reading };
  await openFile(id);
  if (!isCopy() || S.id !== id) return;
  setSuggesting(true);
  const { view, commands } = rich.editor;
  const block = matchParagraph(view.dom.children, anchor, params.get('quote') || '');
  if (!block) {
    $('#copybar').append(el('strong', { role: 'alert' }, words.missing));
    return;
  }
  commands.setTextSelection(view.posAtDOM(block, 0));
  // A view decoration (not a class set by hand): the editor redraws paragraphs when the shared text arrives and would drop a plain class.
  const { view: pmView } = rich.editor, at = pmView.state.doc.resolve(pmView.posAtDOM(block, 0)).before(1);
  pmView.dispatch(pmView.state.tr.setMeta('readingTarget', at).setMeta('addToHistory', false));
  requestAnimationFrame(() => { const t = document.querySelector('#rich .reading-target') || block; t.scrollIntoView({ block: 'center' }); });
  setTimeout(() => { try { rich.editor.view.dispatch(rich.editor.view.state.tr.setMeta('readingTarget', null).setMeta('addToHistory', false)); } catch { /* editor closed */ } }, 6000);
}

async function fromInbox(row) {
  if (row.kind === 'code' && row.number) return location.assign('/account/propose/' + row.number + '/?lang=' + lang);
  if (row.number && row.slug) return location.assign(statusUrl(row));
  if (row.kind === 'join') return joinInbox(row.receipt);
  if (row.kind === 'report') return readerInbox(row.receipt);
  if (row.copy) return openFile(row.copy);
  if (await openFile(row.fid) === false || S.id !== row.fid) return;
  if (row.kind === 'paragraph') return paperPanel({ id: row.fid, selected: row.tid });
  if (row.kind === 'change' || row.change) {
    openChanges();
    const card = [...document.querySelectorAll('#changes-box [data-change]')]
      .find(c => c.dataset.change === (row.change || row.tid));
    if (card) { card.tabIndex = -1; card.focus(); card.scrollIntoView({ block: 'start' }); }
  } else if (row.kind === 'discussion') {
    openReview({ section: S.threads[row.tid]?.section || '' });
  } else focusThread(row.tid);
}

async function start() {
  try { S.me = await loadIdentity(); } catch (e) { document.body.textContent = ui('This is the private writing space. You need an invite link.'); return; }
  if (S.me.account && SITE) {
    siteJson('/api/me').then(me => {
      if (me?.signed_in && me.handle === S.me.account) S.accountMenu = me;
    });
  }
  if (S.me.account && S.me.features?.co_writers) {
    const { rooms } = await api('api/collab/rooms');
    if (new URLSearchParams(location.search).has('write') || S.me.role === 'co_writer') {
      return writingPage(rooms, api, el);
    }
    if (rooms.length) $('#btn-name').before(el('a', { class: 'btn rooms-link', href: '?write&lang=' + lang }, ui('Write together')));
  }
  const proposal = new URLSearchParams(location.search).get('proposal');
  if (proposal) return proposalPage(proposal);
  S.reviewer = S.me.role !== 'author';
  document.body.classList.toggle('reviewer', S.reviewer);
  if (S.reviewer) S.view = 'rich';
  if (PHONE()) document.body.classList.add('nofiles');
  setName();
  if (S.me.guest && (S.me.roots || []).length === 1 && S.me.roots[0] === 'Sandbox') {   // practice space: say once, in the page, that it is cleared
    S.view = 'rich'; S.sandbox = true;
    $('#revbar').before(el('div', { id: 'sandbox-note', role: 'note' }, ui('Practice space: what you write here, comments and Raise included, is deleted within a day and never published.')));
  }
  if (S.reviewer) { $('#btn-version').hidden = true; }
  if (S.me.join_requests) $('#btn-guest').before(el('button', { id: 'btn-join', class: 'btn', onclick: joinInbox }, ui('Join requests')));
  if (S.me.reader_reports) $('#btn-guest').before(el('button', { id: 'btn-reports', class: 'btn', onclick: readerInbox }, ui('Reader reports')));
  $('#btn-guest').hidden = S.reviewer || !!S.me.guest;
  if (!S.me.local) $('#top').classList.add('has-more');
  $('#btn-more').replaceChildren(ui('More'), el('span', { class: 'badge', hidden: true }));
  selectView(S.view);
  await loadFiles();
  if (S.reviewer && S.files.length <= 1) document.body.classList.add('nofiles');
  loadParas();
  if (S.me.contributor_inbox) $('#btn-name').before(el('a', { class: 'btn', href: '/account/inbox/?lang=' + lang },
    ui('First look')));
  const landing = new URLSearchParams(location.search).get('do') === 'copy';
  if (paperParams.has('fork') || landing) {
    if (!isPaper() || selectedPaper !== S.me.proposals.slug) return toast(words.unavailable, 'warn');
    const grant = S.me.proposals;
    const anchor = landing ? location.hash.slice(1) : paperParams.get('anchor');
    try {
      const intent = new URLSearchParams(location.search);
      if (!grant.copy) {
        if (landing || intent.has('update') || intent.has('propose')) return toast(words.unavailable, 'warn');
        if (S.me.features?.public_copies && S.me.account)
          return location.assign('/edit/' + lang + '/papers/' + grant.slug + '/copies/make/');
        await api('api/copy', { action: 'start', paper: grant.slug, doc: grant.doc });
        S.me = await loadIdentity();
        await loadFiles();
      }
      const id = S.me.proposals.copy + '/' + grant.doc;
      const href = '/' + lang + '/papers/' + grant.slug + '/' + (anchor ? '#' + encodeURIComponent(anchor) : '');
      S.reading = { id, href };
      S.view = 'rich';
      await openFile(id);
      if (S.id !== id || !isCopy()) return toast(words.unavailable, 'warn');
      $('#welcome').hidden = true;
      if (intent.get('update') === '1') return updateMyCopy();
      if (intent.get('propose') === '1') return openSendForm();
      if (anchor) {
        const quote = await publishedParagraph(grant.slug, anchor);
        if (S.id === id) return visitParagraph(anchor, quote);
      }
    } catch (error) { toast(error.message || words.unavailable, 'warn'); }
    return;
  }
  if (selectedPaper === 'farsi-texts' && !proposal && !location.hash) {
    const file = S.files.find(item => item.language === 'fa' && item.root === 'Farsi plain texts');
    if (!file) return toast(words.unavailable, 'warn');
    S.me.start = file.id;
  }
  if (S.me.inbox_available) {
    const params = new URLSearchParams(location.search);
    const inbox = forYou({ api, el, wordParts, navigate: fromInbox, name: myByline(),
      review: (order, host, back) => reviewSession({ order, host, back, api, el, wordParts, ui }),
      fa: lang === 'fa',
      count: n => {
        S.waiting = n ? '(' + n + ') ' : '';
        document.title = S.waiting + (S.titleBase || ui('{brand} Writing'));
      } });
    $('#btn-name').before(inbox.trigger);
    if (await inbox.load(params.has('inbox'), !location.hash && !selectedPaper)) {
      document.body.classList.remove('nofiles');
      return;
    }
  }
  if (S.me.features?.proposal_pages) {
    const slug = location.hash.split('=')[1];
    const grant = S.me.proposals;
    if (location.hash.startsWith('#copy=') && grant?.slug === slug && grant.copy) {
      const id = grant.copy + '/' + grant.doc;
      // Opening the file replaces the address with the ordinary copy link.
      const preview = S.me.features?.copy_updates && new URLSearchParams(location.search).get('update') === '1';
      if (await openFile(id) !== false && preview && S.id === id && isCopy())
        return updateMyCopy();
      return;
    }
    if (location.hash.startsWith('#review=')) {
      const file = S.files.find(f => f.proposal_slug === slug);
      if (file && await openFile(file.id) !== false) return openChanges();
    }
  }
  if (location.hash.startsWith('#paper=')) return jump(new URLSearchParams(location.hash.slice(1)));
  if (location.hash.startsWith('#suggest=')) return fromReading(new URLSearchParams(location.hash.slice(1)));
  const h = decodeURIComponent(location.hash.slice(1).split('&')[0]);   // the file id; &p= and &q= follow it
  const paper = isPaper() && S.me.proposals.of + '/' + S.me.proposals.doc;
  const target = S.files.some((f) => f.id === h) ? h : (S.me.start && S.files.some((f) => f.id === S.me.start) ? S.me.start : null);
  if (h === 'files') document.body.classList.remove('nofiles');
  else if (target) openFile(target);
  else if (paper && S.files.some((f) => f.id === paper)) openFile(paper);
  else if (S.reviewer && S.files.length === 1) openFile(S.files[0].id);
  else document.body.classList.remove('nofiles');   // no file to open: on a phone show the list instead of an empty page
}
start().catch((e) => toast(e.message, 'err'));
document.addEventListener('selectionchange', cursorTick);
// "See on the site": hover (or tap) a paragraph of a paper chapter; the link goes to that paragraph on the case page (/en/case/<slug>/#5.86)
async function loadParas() { S.paras = await siteJson('/en/_app/paper-paragraphs.json') || {}; }
// The block's number in the map is its place among the blank-line separated chunks of the Markdown (front matter left out), the same
// as tools/paper_blocks.py counts them. The rendered views do not have the same blocks (headings, lists, figures), so the block under
// the pointer is found in the chunks by its text, as paper_blocks.py does, and only then looked up.
const nz = (t) => t.replace(/\[([^\]]*)\]\([^)]*\)/g, '$1').replace(/\{[a-z]+\}`[^`]*`/g, '').toLowerCase().replace(/[^a-z0-9]/g, '');
let chunkCache = { text: null, chunks: [] };
function chunksNow() {
  const t = S.live ? S.live.ytext.toString() : S.view === 'source' ? source.get() : S.saved;   // (not rich.commit(): too slow per hover)
  if (chunkCache.text !== t) chunkCache = { text: t, chunks: t.replace(/^---[\s\S]*?\n---\n/, '').split(/\n\s*\n/).filter((c) => c.trim()).map(nz) };
  return chunkCache.chunks;
}
function paraOf(el0) {
  const root = el0.closest('#rich .ProseMirror, #preview'); if (!root || !S.id || !S.paras) return null;
  let b = el0; while (b && b.parentElement !== root) b = b.parentElement;
  if (!b) return null;
  const slug = (S.me.projects || {})[rootOf(S.id)], map = S.paras[S.id.split('/').pop()];
  if (!slug || !map) return null;
  const t = nz(b.textContent); if (t.length < 12) return null;
  const chunks = chunksNow();
  for (const k of [t.slice(0, 30), t.slice(60, 90), t.slice(-30)]) {
    if (k.length < 12) continue;
    const i = chunks.findIndex((c) => c.includes(k));
    if (i >= 0) return map[i] ? { b, pn: map[i], slug } : null;
  }
  return null;
}
(() => {
  const a = $('#see-site'); let cur = null;
  const hide = () => { a.hidden = true; cur = null; };
  // sits at the top right of the block, kept inside the visible part of its scroll area; hidden when the block is scrolled away
  const place = () => {
    if (!cur) return;
    const r = cur.b.getBoundingClientRect(), s = cur.b.closest('.scroll').getBoundingClientRect();
    if (r.bottom < s.top + 24 || r.top > s.bottom - 24) { a.hidden = true; return; }
    a.hidden = false;
    { const above = r.top - 26; a.style.top = Math.min(above >= s.top + 2 ? above : r.bottom + 2, s.bottom - 28) + 'px'; }   // K9: above the paragraph (below when there is no room), not over its words
    a.style.left = Math.max(4, Math.min(r.right - a.offsetWidth - 6, innerWidth - a.offsetWidth - 6)) + 'px';
  };
  const show = (t) => {
    const p = t && t.closest ? paraOf(t) : null;
    if (!p) { if (!a.matches(':hover')) hide(); return; }
    if (cur && cur.b === p.b) return;
    cur = p;
    a.href = `${SITE}/en/case/${p.slug}/#${p.pn}`; a.textContent = ui`See on the site \u00b7 ${p.pn}`; a.title = ui`Open paragraph ${p.pn} of the paper on the site`;
    a.hidden = false; place();
  };
  if (!SITE) return;
  let touchAt = 0;   // a tap is followed by emulated mouse events: ignore them
  document.addEventListener('mouseover', (e) => { if (Date.now() - touchAt > 1200) show(e.target); });
  document.addEventListener('pointerdown', (e) => { if (e.pointerType === 'touch') { touchAt = Date.now(); show(e.target); } });
  for (const sel of ['#pane-rich .scroll', '#preview-scroll']) { const sc = $(sel); sc && sc.addEventListener('scroll', () => requestAnimationFrame(place), { passive: true }); }
  a.addEventListener('mouseleave', hide);
})();
window.__osos = { paraOf, S, rich, source, flushSave, pollOnce };
