// Rich text view: Tiptap (ProseMirror) with Markdown parse/serialise, CriticMarkup as marks, MyST blocks as atoms.
import { Editor, Mark, Node, Extension, mergeAttributes } from '@tiptap/core';
import StarterKit from '@tiptap/starter-kit';
import Link from '@tiptap/extension-link';
import Image from '@tiptap/extension-image';
import Table from '@tiptap/extension-table';
import TableRow from '@tiptap/extension-table-row';
import TableHeader from '@tiptap/extension-table-header';
import TableCell from '@tiptap/extension-table-cell';
import { Markdown } from 'tiptap-markdown';
import { Plugin, TextSelection } from '@tiptap/pm/state';
import { splitFront, protect, expand, splitBlocks, reconcile, joinPieces } from './docmodel.js';
import { COMMENT_SEP, cleanComment } from './critic.js';

const decode = (s) => { try { return decodeURIComponent(s || ''); } catch { return s || ''; } };

const SuggestAdd = Mark.create({
  name: 'suggestAdd', inclusive: true, priority: 1100,
  parseHTML: () => [{ tag: 'ins[data-c]' }],
  renderHTML: ({ HTMLAttributes }) => ['ins', mergeAttributes(HTMLAttributes, { class: 'sg-add' }), 0],
  addStorage: () => ({ markdown: { serialize: { open: '{++', close: '++}', mixable: true, expelEnclosingWhitespace: false } } }),
});
const SuggestDel = Mark.create({
  name: 'suggestDel', inclusive: false, priority: 1100,
  parseHTML: () => [{ tag: 'del[data-c]' }],
  renderHTML: ({ HTMLAttributes }) => ['del', mergeAttributes(HTMLAttributes, { class: 'sg-del' }), 0],
  addStorage: () => ({ markdown: { serialize: { open: '{--', close: '--}', mixable: true, expelEnclosingWhitespace: false } } }),
});
const CommentMark = Mark.create({
  name: 'comment', inclusive: false, priority: 1100,
  addAttributes: () => ({ text: { default: '' } }),
  parseHTML: () => [{ tag: 'mark[data-c]', getAttrs: (el) => ({ text: decode(el.getAttribute('data-text')) }) }],
  renderHTML: ({ HTMLAttributes }) => ['mark', { class: 'cm-hl', 'data-text': HTMLAttributes.text }, 0],
  addStorage: () => ({
    markdown: {
      serialize: {
        open: '{==',
        close: (state, mark) => '==}' + (mark.attrs.text ? '{>>' + mark.attrs.text + '<<}' : ''),
        mixable: false, expelEnclosingWhitespace: false,
      },
    },
  }),
});
const CommentPoint = Node.create({
  name: 'commentPoint', group: 'inline', inline: true, atom: true, selectable: true,
  addAttributes: () => ({ text: { default: '' } }),
  parseHTML: () => [{ tag: 'span[data-c="point"]', getAttrs: (el) => ({ text: decode(el.getAttribute('data-text')) }) }],
  renderHTML: ({ node }) => ['span', { class: 'cm-point', 'data-text': node.attrs.text, title: 'Comment' }],
  addStorage: () => ({ markdown: { serialize: (state, node) => state.write('{>>' + node.attrs.text + '<<}') } }),
});
const RawInline = Node.create({
  name: 'rawInline', group: 'inline', inline: true, atom: true,
  addAttributes: () => ({ id: { default: '0' }, text: { default: '' } }),
  parseHTML: () => [{ tag: 'span[data-rawi]', getAttrs: (el) => ({ id: el.getAttribute('data-rawi'), text: decode(el.getAttribute('data-text')) }) }],
  renderHTML: ({ node }) => ['span', { class: 'raw-i', title: 'Kept exactly as written. Edit it in Source view.' }, node.attrs.text],
  addStorage: () => ({ markdown: { serialize: (state, node) => state.write(`⟦i:${node.attrs.id}⟧`) } }),
});
const RawBlock = Node.create({
  name: 'rawBlock', group: 'block', atom: true, selectable: true, draggable: false,
  addAttributes: () => ({ id: { default: '0' }, text: { default: '' } }),
  parseHTML: () => [{ tag: 'div[data-rawb]', getAttrs: (el) => ({ id: el.getAttribute('data-rawb'), text: decode(el.getAttribute('data-text')) }) }],
  renderHTML: ({ node }) => {
    const t = node.attrs.text;
    const first = t.split('\n')[0];
    const m = first.match(/^(?::{3,}|`{3,}|~{3,})\s*\{?([\w:-]+)/);
    const label = t.startsWith('$$') ? 'Equation' : m ? m[1].replace(/^\{|\}$/g, '') : 'Block';
    return ['div', { class: 'raw-b', title: 'Kept exactly as written. Edit it in Source view.' }, ['div', { class: 'raw-label' }, label + ' (edit in Source view)'], ['pre', {}, t]];
  },
  addStorage: () => ({ markdown: { serialize: (state, node) => { state.write(`⟦b:${node.attrs.id}⟧`); state.closeBlock(node); } } }),
});

// ---- Suggesting mode: typing and deleting become {++ ++} / {-- --} -------------------------------------
function markDeleted(tr, from, to, schema) {
  const ins = schema.marks.suggestAdd, del = schema.marks.suggestDel;
  const mark = [], remove = [];
  tr.doc.nodesBetween(from, to, (node, pos) => {
    if (!node.isInline) return;
    const s = Math.max(pos, from), e = Math.min(pos + node.nodeSize, to);
    if (node.marks.some((m) => m.type === ins)) remove.push([s, e]);
    else if (!node.marks.some((m) => m.type === del)) mark.push([s, e]);
  });
  mark.forEach(([s, e]) => tr.addMark(s, e, del.create()));
  remove.reverse().forEach(([s, e]) => tr.delete(s, e));
  return tr;
}
function suggestInsert(view, text) {
  const { schema } = view.state;
  const { from, to } = view.state.selection;
  const tr = view.state.tr;
  let at = from;
  if (from !== to) { markDeleted(tr, from, to, schema); at = to; }
  tr.insert(at, schema.text(text, [schema.marks.suggestAdd.create()]));
  tr.setSelection(TextSelection.create(tr.doc, at + text.length));
  view.dispatch(tr.scrollIntoView());
  return true;
}
function suggestDelete(view, back) {
  const { state } = view; const { schema } = state; const sel = state.selection;
  const tr = state.tr;
  if (!sel.empty) {
    markDeleted(tr, sel.from, sel.to, schema);
    tr.setSelection(TextSelection.create(tr.doc, Math.min(sel.from, tr.doc.content.size)));
    view.dispatch(tr); return true;
  }
  let pos = sel.from;
  const ok = (p) => p >= 0 && p <= state.doc.content.size;
  const isDel = (a, b) => state.doc.rangeHasMark(a, b, schema.marks.suggestDel);
  for (let guard = 0; guard < 5000; guard++) {
    const a = back ? pos - 1 : pos, b = back ? pos : pos + 1;
    if (!ok(a) || !ok(b)) return false;
    const $a = state.doc.resolve(a), $b = state.doc.resolve(b);
    if (!$a.parent.isTextblock || $a.parent !== $b.parent) return false; // joining blocks is not tracked
    if (isDel(a, b)) { pos = back ? a : b; continue; }
    const before = tr.doc.content.size;
    markDeleted(tr, a, b, schema);
    const removed = before - tr.doc.content.size; // an own suggestion is really removed
    const np = back ? a : (removed ? a : b);
    tr.setSelection(TextSelection.create(tr.doc, Math.max(0, Math.min(np, tr.doc.content.size))));
    view.dispatch(tr); return true;
  }
  return false;
}
function suggestPlugin(getMode) {
  return new Plugin({
    props: {
      handleDOMEvents: {
        beforeinput(view, ev) {
          if (!getMode() || ev.isComposing) return false;
          let done = false;
          if ((ev.inputType === 'insertText' || ev.inputType === 'insertReplacementText') && ev.data) done = suggestInsert(view, ev.data);
          else if (ev.inputType === 'insertParagraph' || ev.inputType === 'insertLineBreak') return false;
          else if (ev.inputType === 'deleteContentBackward') done = suggestDelete(view, true);
          else if (ev.inputType === 'deleteContentForward') done = suggestDelete(view, false);
          else if (ev.inputType === 'deleteByCut') done = suggestDelete(view, true);
          if (done) ev.preventDefault();
          return done;
        },
      },
      handleKeyDown(view, ev) {
        if (!getMode() || ev.ctrlKey || ev.metaKey || ev.altKey || ev.isComposing) return false;
        if (ev.key === 'Backspace') return suggestDelete(view, true);
        if (ev.key === 'Delete') return suggestDelete(view, false);
        return false;
      },
      handlePaste(view, ev) {
        if (!getMode()) return false;
        const text = ev.clipboardData && ev.clipboardData.getData('text/plain');
        return text ? suggestInsert(view, text) : false;
      },
    },
  });
}

export function createRich(el, { onChange, onSelect }) {
  let suggesting = false;
  const editor = new Editor({
    element: el,
    extensions: [
      StarterKit.configure({ heading: { levels: [1, 2, 3, 4] } }),
      Link.configure({ openOnClick: false, autolink: false }),
      Image, Table.configure({ resizable: false }), TableRow, TableHeader, TableCell,
      SuggestAdd, SuggestDel, CommentMark, CommentPoint, RawInline, RawBlock,
      Markdown.configure({ html: true, tightLists: true, bulletListMarker: '-', linkify: false, breaks: false, transformPastedText: false }),
      Extension.create({ name: 'suggestMode', addProseMirrorPlugins: () => [suggestPlugin(() => suggesting)] }),
    ],
    editorProps: { attributes: { class: 'rich-doc', spellcheck: 'true' } },
    onUpdate: () => onChange && onChange(),
    onSelectionUpdate: () => onSelect && onSelect(),
  });
  let model = null; // {front, raws, prefix, blocks, N}
  const serializer = () => editor.storage.markdown.serializer;
  const blockStrings = () => {
    const doc = editor.state.doc, out = [];
    doc.forEach((child) => out.push(
      serializer().serialize(editor.schema.topNodeType.create(null, child)).replace(/\s+$/, '')
        .replace(/\{--((?:(?!--\}).)*)--\}\{\+\+((?:(?!\+\+\}).)*)\+\+\}/gs, '{~~$1~>$2~~}')));
    return out;
  };
  function load(text) {
    const { front, body } = splitFront(text);
    const p = protect(body);
    editor.commands.setContent(p.html, false);
    const sb = splitBlocks(p.pre, p.html);
    const N = blockStrings();
    model = { front, raws: p.raws, prefix: sb.prefix, blocks: sb.blocks, N, original: text, ok: sb.blocks.length === N.length };
    return model.ok;
  }
  /** Current Markdown for the document in the editor. */
  function commit() {
    const N = blockStrings();
    if (model.N.length === N.length && model.N.every((x, i) => x === N[i])) return model.original; // untouched
    let body;
    if (model.ok) {
      const pieces = reconcile(model, N);
      body = joinPieces(model.prefix, pieces);
      model.blocks = pieces.map(({ body: b, trail }) => ({ body: b, trail })); model.N = N; model.prefix = model.prefix;
    } else body = N.join('\n\n') + '\n';
    const out = model.front + expand(body, model.raws);
    model.original = out;
    return out;
  }
  return {
    editor, load, commit,
    get ok() { return model && model.ok; },
    setSuggesting(v) { suggesting = v; },
    isSuggesting: () => suggesting,
    destroy: () => editor.destroy(),
  };
}

// ---- items for the margin -----------------------------------------------------------------------------
export function collectItems(editor) {
  const { doc, schema } = editor.state;
  const items = [];
  const cm = schema.marks.comment, ad = schema.marks.suggestAdd, dl = schema.marks.suggestDel;
  let curC = null, curS = null;
  doc.descendants((node, pos) => {
    if (node.type.name === 'commentPoint') { items.push({ kind: 'comment', from: pos, to: pos + 1, text: node.attrs.text, point: true }); curC = null; return; }
    if (!node.isText) { if (node.isTextblock) { curC = null; curS = null; } return; }
    const c = node.marks.find((m) => m.type === cm);
    if (c) {
      if (curC && curC.text === c.attrs.text && curC.to === pos) curC.to = pos + node.nodeSize;
      else { curC = { kind: 'comment', from: pos, to: pos + node.nodeSize, text: c.attrs.text }; items.push(curC); }
    } else curC = null;
    const a = node.marks.some((m) => m.type === ad), d = node.marks.some((m) => m.type === dl);
    if (a || d) {
      if (!curS || curS.to !== pos) { curS = { kind: 'suggest', from: pos, to: pos, add: '', del: '' }; items.push(curS); }
      curS.to = pos + node.nodeSize;
      if (a) curS.add += node.text; else curS.del += node.text;
    } else curS = null;
  });
  return items;
}

export function resolveSuggestion(editor, item, action) {
  const { schema } = editor.state;
  const tr = editor.state.tr;
  const ad = schema.marks.suggestAdd, dl = schema.marks.suggestDel;
  const dropMark = action === 'accept' ? dl : ad, keepMark = action === 'accept' ? ad : dl;
  const del = [];
  tr.doc.nodesBetween(item.from, item.to, (node, pos) => {
    if (!node.isText) return;
    const s = Math.max(pos, item.from), e = Math.min(pos + node.nodeSize, item.to);
    if (node.marks.some((m) => m.type === dropMark)) del.push([s, e]);
  });
  tr.removeMark(item.from, item.to, keepMark);
  del.reverse().forEach(([s, e]) => tr.delete(s, e));
  editor.view.dispatch(tr);
}

export function setCommentText(editor, item, text) {
  const { schema } = editor.state;
  const tr = editor.state.tr;
  if (item.point) tr.setNodeMarkup(item.from, undefined, { text });
  else { tr.removeMark(item.from, item.to, schema.marks.comment); if (text !== null) tr.addMark(item.from, item.to, schema.marks.comment.create({ text })); }
  editor.view.dispatch(tr);
}
export function removeComment(editor, item) {
  const tr = editor.state.tr;
  if (item.point) tr.delete(item.from, item.to); else tr.removeMark(item.from, item.to, editor.schema.marks.comment);
  editor.view.dispatch(tr);
}
export function addComment(editor, text) {
  const { from, to, empty } = editor.state.selection;
  const t = cleanComment(text);
  if (empty) editor.chain().focus().insertContent({ type: 'commentPoint', attrs: { text: t } }).run();
  else editor.chain().focus().setMark('comment', { text: t }).setTextSelection(to).run();
}
export { COMMENT_SEP };
