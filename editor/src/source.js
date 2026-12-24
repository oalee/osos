// Source view: CodeMirror 6 editor + live preview (rendered Markdown with CriticMarkup).
import { EditorView, keymap, lineNumbers, highlightActiveLine, drawSelection, Decoration, ViewPlugin } from '@codemirror/view';
import { EditorState, Compartment } from '@codemirror/state';
import { yCollab, yUndoManagerKeymap } from 'y-codemirror.next';
import * as Y from 'yjs';
import { prefixSuffix } from './live.js';
import { defaultKeymap, history, historyKeymap, indentWithTab } from '@codemirror/commands';
import { markdown } from '@codemirror/lang-markdown';
import { StreamLanguage, syntaxHighlighting, HighlightStyle, bracketMatching } from '@codemirror/language';
import { tags as t } from '@lezer/highlight';
import { findCritic, criticToHtml } from './critic.js';
import { splitFront } from './docmodel.js';
import { renderMd, refsSection, ctx, setLabels } from './render.js';

const hl = HighlightStyle.define([
  { tag: t.heading, class: 'tk-heading' }, { tag: t.strong, class: 'tk-strong' }, { tag: t.emphasis, class: 'tk-em' },
  { tag: t.link, class: 'tk-link' }, { tag: t.url, class: 'tk-url' }, { tag: t.monospace, class: 'tk-code' },
  { tag: t.quote, class: 'tk-quote' }, { tag: [t.processingInstruction, t.meta, t.contentSeparator], class: 'tk-meta' },
]);

const criticDecos = ViewPlugin.fromClass(class {
  constructor(view) { this.decorations = this.build(view); }
  update(u) { if (u.docChanged) this.decorations = this.build(u.view); }
  build(view) {
    const ranges = [];
    for (const it of findCritic(view.state.doc.toString())) {
      const cls = { add: 'cr-add', del: 'cr-del', sub: 'cr-sub', hl: 'cr-hl', cmt: 'cr-cmt' }[it.type];
      ranges.push(Decoration.mark({ class: cls }).range(it.start, it.end));
    }
    return Decoration.set(ranges, true);
  }
}, { decorations: (v) => v.decorations });

const latex = StreamLanguage.define({
  token(s) {
    if (s.eatSpace()) return null;
    if (s.match(/^%.*/)) return 'comment';
    if (s.match(/^\\(?:[A-Za-z@]+\*?|.)/) || s.match(/^@[\w-]+/)) return 'keyword';
    if (s.match(/^\$\$?|^[&_^#]/)) return 'operator';
    if (s.match(/^[{}\[\]]/)) return 'bracket';
    if (s.match(/^[\w-]+(?=\s*=)/)) return 'propertyName';
    s.match(/^[^\s%\\@$&_^#{}\[\]]+/) || s.next();
    return null;
  },
  languageData: { commentTokens: { line: '%' } }
});
const texStyle = HighlightStyle.define([
  { tag: t.keyword, class: 'tk-heading' }, { tag: t.comment, class: 'tk-meta' },
  { tag: [t.operator, t.bracket, t.propertyName], class: 'tk-code' },
]);

export function createSource(parent, { onChange, onSelect, tex = false, readOnly = false, initial = '' }) {
  const mode = new Compartment();   // plain editing history, or the shared text of live typing
  const plain = [history(), keymap.of(historyKeymap)];
  const view = new EditorView({
    parent,
    state: EditorState.create({
      doc: initial,
      extensions: [
        EditorState.readOnly.of(readOnly),
        lineNumbers(), mode.of(plain), drawSelection(), highlightActiveLine(), bracketMatching(),
        keymap.of([...defaultKeymap, indentWithTab]),
        tex ? [latex, syntaxHighlighting(texStyle)] : [markdown(), syntaxHighlighting(hl), criticDecos],
        EditorView.lineWrapping,
        EditorView.updateListener.of((u) => { if (u.docChanged) onChange && onChange(); if (u.selectionSet || u.docChanged) onSelect && onSelect(); }),
      ],
    }),
  });
  return {
    view,
    get: () => view.state.doc.toString(),
    /** Bind to the shared text of live typing (live = {ytext, awareness}) or back to plain editing (null). */
    bind(live) {
      if (this.live) view.dispatch({ effects: mode.reconfigure(plain) });   // let go of the old shared text first
      if (live) {
        const t = live.ytext.toString();
        if (view.state.doc.toString() !== t) view.dispatch({ changes: { from: 0, to: view.state.doc.length, insert: t } });
        view.dispatch({ effects: mode.reconfigure([yCollab(live.ytext, live.awareness, { undoManager: new Y.UndoManager(live.ytext) }), keymap.of(yUndoManagerKeymap)]) });
      } else view.dispatch({ effects: mode.reconfigure(plain) });
      this.live = live || null;
    },
    set(text) { view.dispatch({ changes: { from: 0, to: view.state.doc.length, insert: text }, selection: { anchor: 0 } }); },
    replace(text, cursor) {
      const cur = view.state.doc.toString(), [p, s] = prefixSuffix(cur, text);
      view.dispatch({ changes: { from: p, to: cur.length - s, insert: text.slice(p, text.length - s) }, selection: { anchor: Math.min(cursor ?? 0, text.length) } });
    },
    selection() { const s = view.state.selection.main; return { from: s.from, to: s.to }; },
    focus: () => view.focus(),
  };
}

// ---- preview ----------------------------------------------------------------------------------------------
export function renderPreview(text) {
  ctx.cited = new Set();
  setLabels(text);
  const crit = criticToHtml(text, 'preview');
  const f = splitFront(crit);
  const props = f.front ? '<div class="props">Document properties (front matter) are kept as written. Edit them in the left pane.</div>' : '';
  const note = !ctx.bibFiles.length && /\{cite/.test(text) ? '<div class="props">No bibliography file was found for this document, so citations show their keys.</div>' : '';
  let html = renderMd(f.body);
  html = html.replace(/<(ins|del|mark|span)( data-c="[^"]*"[^>]*)>/g, (m, tag, rest) => {
    const cls = rest.includes('"add"') ? 'sg-add' : rest.includes('"del"') ? 'sg-del' : rest.includes('"cmt"') ? 'cm-hl' : 'cm-point';
    return `<${tag} class="${cls}"${rest}>`;
  });
  return props + note + html + refsSection();
}
