// Source view: CodeMirror 6 editor + live preview (rendered Markdown with CriticMarkup).
import { EditorView, keymap, lineNumbers, highlightActiveLine, drawSelection, Decoration, ViewPlugin } from '@codemirror/view';
import { EditorState } from '@codemirror/state';
import { defaultKeymap, history, historyKeymap, indentWithTab } from '@codemirror/commands';
import { markdown } from '@codemirror/lang-markdown';
import { syntaxHighlighting, HighlightStyle, bracketMatching } from '@codemirror/language';
import { tags as t } from '@lezer/highlight';
import MarkdownIt from 'markdown-it';
import { findCritic, criticToHtml } from './critic.js';
import { splitFront } from './docmodel.js';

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

export function createSource(parent, { onChange, onSelect }) {
  const view = new EditorView({
    parent,
    state: EditorState.create({
      doc: '',
      extensions: [
        lineNumbers(), history(), drawSelection(), highlightActiveLine(), bracketMatching(),
        keymap.of([...defaultKeymap, ...historyKeymap, indentWithTab]),
        markdown(), syntaxHighlighting(hl), criticDecos, EditorView.lineWrapping,
        EditorView.updateListener.of((u) => { if (u.docChanged) onChange && onChange(); if (u.selectionSet || u.docChanged) onSelect && onSelect(); }),
      ],
    }),
  });
  return {
    view,
    get: () => view.state.doc.toString(),
    set(text) { view.dispatch({ changes: { from: 0, to: view.state.doc.length, insert: text }, selection: { anchor: 0 } }); },
    replace(text, cursor) { view.dispatch({ changes: { from: 0, to: view.state.doc.length, insert: text }, selection: { anchor: Math.min(cursor ?? 0, text.length) } }); },
    selection() { const s = view.state.selection.main; return { from: s.from, to: s.to }; },
    focus: () => view.focus(),
  };
}

// ---- preview ----------------------------------------------------------------------------------------------
const md = new MarkdownIt({ html: true, linkify: true });

/** MyST ::: directives become simple admonition boxes in the preview. */
function admonitions(body) {
  const lines = body.split('\n'), out = [], stack = [];
  let fence = null;
  for (const l of lines) {
    const f = l.match(/^\s{0,3}(`{3,}|~{3,})/);
    if (fence) { if (f && f[1][0] === fence[0] && f[1].length >= fence.length) fence = null; out.push(l); continue; }
    if (f) { fence = f[1]; out.push(l); continue; }
    const o = l.match(/^(:{3,})\s*\{?([\w-]+)\}?\s*(.*)$/);
    const c = l.match(/^(:{3,})\s*$/);
    if (o && !c) { stack.push(o[1].length); out.push('', `<div class="adm adm-${o[2].toLowerCase()}"><div class="adm-title">${o[2]}${o[3] ? ': ' + o[3].replace(/</g, '&lt;') : ''}</div>`, ''); continue; }
    if (c && stack.length && c[1].length >= stack[stack.length - 1]) { stack.pop(); out.push('', '</div>', ''); continue; }
    out.push(l);
  }
  return out.join('\n');
}

const BAD_TAGS = ['script', 'iframe', 'object', 'embed', 'style', 'link', 'meta', 'base', 'form'];
export function sanitize(html) {
  const doc = new DOMParser().parseFromString(`<div>${html}</div>`, 'text/html');
  doc.querySelectorAll(BAD_TAGS.join(',')).forEach((n) => n.remove());
  doc.querySelectorAll('*').forEach((n) => {
    [...n.attributes].forEach((a) => {
      if (/^on/i.test(a.name) || (/^(href|src|xlink:href)$/i.test(a.name) && /^\s*javascript:/i.test(a.value))) n.removeAttribute(a.name);
    });
  });
  return doc.body.firstChild.innerHTML;
}

export function renderPreview(text) {
  const crit = criticToHtml(text, 'preview');
  const f2 = splitFront(crit);
  let html = md.render(admonitions(f2.body));
  html = html.replace(/<(ins|del|mark|span)( data-c="[^"]*"[^>]*)>/g, (m, tag, rest) => {
    const cls = rest.includes('"add"') ? 'sg-add' : rest.includes('"del"') ? 'sg-del' : rest.includes('"cmt"') ? 'cm-hl' : 'cm-point';
    return `<${tag} class="${cls}"${rest}>`;
  });
  const props = f2.front ? '<div class="props">Document properties (front matter) are kept as written. Edit them in the left pane.</div>' : '';
  return sanitize(props + html);
}
