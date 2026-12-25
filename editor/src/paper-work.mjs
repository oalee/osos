import { matchParagraph } from './anchor.mjs';

const study = /^wlf-propaganda(-[1-9])?$/;
const chapters = ['', 'introduction', 'computational-propaganda', 'digital-dissidence', 'dataset',
  'propaganda-analysis', 'explaining-persuasion', 'discussion', 'appendices'];

export function readerURL(slug, lang = 'en') {
  if (!study.test(slug)) return '/' + lang + '/papers/' + encodeURIComponent(slug) + '/';
  const chapter = Number(slug.split('-')[2] || 0);
  const base = '/' + lang + '/wlf-paper';
  if (chapter === 9) return base + '/source/';
  return chapter ? base + '-' + chapter + '-' + chapters[chapter] + '/' : base + '/';
}

export function destination(me, slug, mode) {
  if (me.features?.issue_lists !== true || !/^[a-z0-9-]+$/.test(slug) || (/wlf/i.test(slug) && !study.test(slug))) return null;
  const matches = Object.keys(me.paper_work || {}).filter(id => me.paper_work[id] === slug);
  if (matches.length !== 1) return null;
  const shared = matches[0], grant = me.proposals;
  if (mode === 'shared') return { shared, id: shared };
  if (mode !== 'copy' || grant?.slug !== slug || grant.of + '/' + grant.doc !== shared) return null;
  return { shared, id: grant.copy ? grant.copy + '/' + grant.doc : null };
}

export function resumeState(status, w) {
  const count = status.changes.filter(x => x.state === 'new').length;
  if (count) return { text: w.saved, label: count === 1 ? w.sendOne : w.sendEdits.replace('{n}', count), action: 'send' };
  const rows = status.request?.paragraphs || [];
  if (!rows.length) return null;
  const pending = rows.find(x => x.state === 'open');
  if (pending) return { text: w.waiting, label: w.backHere, action: 'paragraph', row: pending };
  const n = state => rows.flatMap(r => r.sentences || [r]).filter(x => x.state === state).length;
  return { text: w.outcome.replace('{a}', n('accepted')).replace('{d}', n('declined')), label: w.reason, action: 'reason' };
}

// The public fragment only identifies the paper and paragraph. Fetch the
// wording from the reader, never from a URL parameter or a private copy.
export async function publishedParagraph(slug, anchor) {
  if (!/^p-[a-z0-9-]+-[1-9]\d*$/.test(anchor)) return '';
  try {
    const response = await fetch(readerURL(slug), { credentials: 'omit' });
    if (!response.ok) return '';
    const doc = new DOMParser().parseFromString(await response.text(), 'text/html');
    const paragraphs = doc.querySelectorAll('#reading p#' + anchor);
    return paragraphs.length === 1 ? paragraphs[0].textContent.trim() : '';
  } catch { return ''; }
}

export function focusParagraph(editor, anchor, quote, tools, el, w, select) {
  const { view, commands } = editor;
  const focus = block => {
    const pos = view.posAtDOM(block, 0);
    commands.setTextSelection(select?.(view.state.doc.resolve(pos).parent, pos) || pos);
    commands.focus();
    // Main's readingTarget decoration follows redraws during live sync.
    const at = view.state.doc.resolve(pos).before(1);
    view.dispatch(view.state.tr.setMeta('readingTarget', at).setMeta('addToHistory', false));
    setTimeout(() => {
      if (!view.isDestroyed) view.dispatch(view.state.tr.setMeta('readingTarget', null).setMeta('addToHistory', false));
    }, 6000);
    requestAnimationFrame(() => {
      if (view.isDestroyed || pos > view.state.doc.content.size) return;
      const paragraph = view.domAtPos(pos).node;
      const element = paragraph.nodeType === 1 ? paragraph : paragraph.parentElement;
      element.scrollIntoView({ block: 'center' });
      if (!view.dom.querySelector('.reading-target')) element.animate([{ background: 'var(--accent-soft)' }, { background: 'transparent' }], 3500);
    });
  };
  tools.querySelector('.passage-search')?.remove();
  const block = matchParagraph(view.dom.children, anchor, quote, true);
  if (block) return focus(block);
  const input = el('input', { type: 'search', placeholder: w.search, 'aria-label': w.search });
  const results = el('div');
  const search = el('div', { class: 'passage-search' }, el('p', { role: 'alert' }, w.again), input, results);
  input.oninput = () => {
    const q = input.value.toLowerCase().trim();
    results.replaceChildren();
    if (!q) return;
    for (const p of view.dom.querySelectorAll('p')) {
      if (p.textContent.toLowerCase().includes(q)) results.append(el('button', { class: 'btn', dir: 'auto',
        onclick: () => { search.remove(); focus(p); } }, p.textContent));
    }
    if (!results.childNodes.length) results.append(w.none);
  };
  tools.append(search);
  input.focus();
}
