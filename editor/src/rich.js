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
import { Decoration, DecorationSet } from '@tiptap/pm/view';
import { MarkdownSerializerState } from 'prosemirror-markdown';
import { splitFront, protect, expand, splitBlocks, reconcile, joinPieces, unescapeCitations } from './docmodel.js';
import { COMMENT_SEP, cleanComment, ID_RE, newId } from './critic.js';
const idsOf = (t) => (t || '').split(COMMENT_SEP).filter((x) => ID_RE.test(x));
import { renderRaw, sanitize, setLabels } from './render.js';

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
  renderHTML: ({ node }) => ['span', { class: ID_RE.test(node.attrs.text) && node.attrs.text[0] === 's' ? 'cm-point sid' : 'cm-point', 'data-text': node.attrs.text, title: 'Comment' }],
  addStorage: () => ({ markdown: { serialize: (state, node) => state.write('{>>' + node.attrs.text + '<<}') } }),
});
const RawInline = Node.create({
  name: 'rawInline', group: 'inline', inline: true, atom: true,
  addAttributes: () => ({ id: { default: '0' }, text: { default: '' } }),
  parseHTML: () => [{ tag: 'span[data-rawi]', getAttrs: (el) => ({ id: el.getAttribute('data-rawi'), text: decode(el.getAttribute('data-text')) }) }],
  renderHTML: ({ node }) => { const e = document.createElement('span'); e.className = 'raw-i'; e.title = node.attrs.text + '  (kept as written; edit it in Source view)'; e.innerHTML = sanitize(renderRaw('i', node.attrs.text)); return e; },
  addStorage: () => ({ markdown: { serialize: (state, node) => state.write(`⟦i:${node.attrs.id}⟧`) } }),
});
const RawBlock = Node.create({
  name: 'rawBlock', group: 'block', atom: true, selectable: true, draggable: false,
  addAttributes: () => ({ id: { default: '0' }, text: { default: '' } }),
  parseHTML: () => [{ tag: 'div[data-rawb]', getAttrs: (el) => ({ id: el.getAttribute('data-rawb'), text: decode(el.getAttribute('data-text')) }) }],
  renderHTML: ({ node }) => {
    const e = document.createElement('div'); e.className = 'raw-b rendered'; e.title = 'Kept exactly as written. Edit it in Source view.';
    e.innerHTML = sanitize(renderRaw('b', node.attrs.text));
    return e;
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
function suggestPlugin(getMode, reviewer) {
  return new Plugin({
    props: {
      // a reviewer can only suggest word changes: no paragraph splits, no formatting, no drops
      handleDrop: () => reviewer(),
      handleKeyDown(view, ev) {
        if (reviewer() && (ev.key === 'Enter' || ((ev.ctrlKey || ev.metaKey) && ['b', 'i', 'u', 'k', 'e', 'j'].includes(ev.key.toLowerCase())))) return true;
        if (!getMode() || ev.ctrlKey || ev.metaKey || ev.altKey || ev.isComposing) return false;
        if (ev.key === 'Backspace') return suggestDelete(view, true);
        if (ev.key === 'Delete') return suggestDelete(view, false);
        return false;
      },
      handleDOMEvents: {
        beforeinput(view, ev) {
          if (reviewer() && (ev.inputType === 'insertParagraph' || ev.inputType === 'insertLineBreak' || ev.inputType.startsWith('format'))) { ev.preventDefault(); return true; }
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
      handlePaste(view, ev) {
        if (!getMode()) return false;
        const text = ev.clipboardData && ev.clipboardData.getData('text/plain');
        return text ? suggestInsert(view, text) : false;
      },
    },
  });
}

// a MyST label line such as `(sec:snap)=` is a target for links, not text for a reader: keep it in the file, do not show it
const LABEL_LINE = /^\([A-Za-z0-9_:.\-]+\)=$/;
// Review outcomes are view decorations only. Never serialize them into the manuscript.
function outcomePlugin() {
  const clean = (s) => s.replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
  return new Plugin({
    state: {
      init: () => DecorationSet.empty,
      apply(tr, previous) {
        const rows = tr.getMeta('copyOutcomes');
        if (!rows) return tr.docChanged ? DecorationSet.empty : previous;
        const blocks = new Map(), marks = [];
        tr.doc.forEach((node, pos) => {
          const key = clean(node.textContent);
          if (key) blocks.set(key, blocks.has(key) ? null : { node, pos });
        });
        for (const row of rows) {
          const block = blocks.get(clean(row.after));
          if (!block) continue; // deleted or ambiguous text remains in the outcome list
          marks.push(Decoration.node(block.pos, block.pos + block.node.nodeSize,
            { class: 'copy-outcome', 'data-outcome': row.label }));
        }
        return DecorationSet.create(tr.doc, marks);
      },
    },
    props: { decorations(state) { return this.getState(state); } },
  });
}

function labelPlugin() {
  return new Plugin({ props: { decorations(state) {
    const out = [];
    state.doc.forEach((n, off) => { if (n.type.name === 'paragraph' && LABEL_LINE.test(n.textContent.trim())) out.push(Decoration.node(off, off + n.nodeSize, { class: 'md-label', 'aria-hidden': 'true' })); });
    return DecorationSet.create(state.doc, out);
  } } });
}

export function createRich(el, { onChange, onSelect, reviewer = () => false }) {
  let suggesting = false;
  const editor = new Editor({
    element: el,
    extensions: [
      StarterKit.configure({ heading: { levels: [1, 2, 3, 4] } }),
      Link.configure({ openOnClick: false, autolink: false }),
      Image, Table.configure({ resizable: false }), TableRow, TableHeader, TableCell,
      SuggestAdd, SuggestDel, CommentMark, CommentPoint, RawInline, RawBlock,
      Markdown.configure({ html: true, tightLists: true, bulletListMarker: '-', linkify: false, breaks: false, transformPastedText: false }),
      Extension.create({ name: 'suggestMode', priority: 1000, addProseMirrorPlugins: () => [suggestPlugin(() => suggesting, reviewer), labelPlugin(), outcomePlugin()] }),
    ],
    editorProps: { attributes: { class: 'rich-doc', spellcheck: 'true' } },
    onUpdate: () => onChange && onChange(),
    onSelectionUpdate: () => onSelect && onSelect(),
  });
  let model = null; // {front, raws, prefix, blocks, N}
  // tiptap-markdown's own state class trims emphasis marks at offsets of the OUTPUT before the inline text is appended: after a block prefix
  // (`> `, `- `) it eats the first character of a bold start, and of a comment mark's `{`. The base class of prosemirror-markdown already moves
  // whitespace out of emphasis marks, so serialise with it.
  const serializer = () => {
    const sz = editor.storage.markdown.serializer;
    if (!sz.__base) {
      sz.__base = true;
      sz.serialize = function (content) {
        const st = new MarkdownSerializerState(this.nodes, this.marks, { hardBreakNodeName: 'hardBreak' });
        st.renderContent(content);
        return st.out;
      };
    }
    return sz;
  };
  const blockStrings = () => {
    const doc = editor.state.doc, out = [];
    doc.forEach((child) => out.push(
      unescapeCitations(serializer().serialize(editor.schema.topNodeType.create(null, child)).replace(/\s+$/, ''))
        .replace(/\{--((?:(?!--\}).)*)--\}\{\+\+((?:(?!\+\+\}).)*)\+\+\}/gs, '{~~$1~>$2~~}')));
    return out;
  };
  function load(text) {
    const { front, body } = splitFront(text);
    setLabels(text);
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
    editor, load, commit, get model() { return model; },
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
    if (node.type.name === 'commentPoint') {
      const t = node.attrs.text;
      if (ID_RE.test(t) && t[0] === 's' && curS && curS.to === pos) { curS.id = t; curS.idPos = pos; curS = null; curC = null; return; }
      items.push({ kind: 'comment', from: pos, to: pos + 1, text: t, point: true, id: ID_RE.test(t) ? t : null }); curC = null; return;
    }
    if (!node.isText && node.type.name !== 'rawInline') { if (node.isTextblock) { curC = null; curS = null; } return; }
    const c = node.marks.find((m) => m.type === cm);
    if (c) {
      if (curC && curC.text === c.attrs.text && curC.to === pos) curC.to = pos + node.nodeSize;
      else { curC = { kind: 'comment', from: pos, to: pos + node.nodeSize, text: c.attrs.text, ids: idsOf(c.attrs.text), id: idsOf(c.attrs.text)[0] || null }; items.push(curC); }
    } else curC = null;
    const a = node.marks.some((m) => m.type === ad), d = node.marks.some((m) => m.type === dl);
    if (a || d) {
      if (!curS || curS.to !== pos) { curS = { kind: 'suggest', from: pos, to: pos, add: '', del: '' }; items.push(curS); }
      curS.to = pos + node.nodeSize;
      if (a) curS.add += node.text || ''; else curS.del += node.text || '';
    } else curS = null;
  });
  return items;
}

/** Every suggestion without an id gets an id mark behind it. The selection stays where it was. */
export function ensureSuggestionIds(editor) {
  const todo = collectItems(editor).filter((i) => i.kind === 'suggest' && !i.id);
  if (!todo.length) return false;
  const { state } = editor;
  const tr = state.tr;
  const sel = state.selection;
  todo.reverse().forEach((i) => tr.insert(i.to, editor.schema.nodes.commentPoint.create({ text: newId('s') })));
  // keep the cursor before the id marks that were put in behind it
  tr.setSelection(TextSelection.create(tr.doc, tr.mapping.map(sel.from, -1), tr.mapping.map(sel.to, -1)));
  editor.view.dispatch(tr);
  return true;
}

/** Document range of a plain-text quote inside one paragraph (prefer the occurrence with the same text before it). */
export function findQuote(editor, quote, before) {
  if (!quote) return null;
  let hit = null, first = null;
  editor.state.doc.descendants((node, pos) => {
    if (hit || !node.isTextblock) return;
    let text = '', map = [];
    node.forEach((child, off) => { if (child.isText) { for (let k = 0; k < child.text.length; k++) map.push(pos + 1 + off + k); text += child.text; } else { map.push(-1); text += '\u0001'; } });
    let from = 0, i;
    while ((i = text.indexOf(quote, from)) >= 0) {
      const r = { from: map[i], to: map[i + quote.length - 1] + 1 };
      if (!first) first = r;
      if (before && text.slice(Math.max(0, i - before.length), i) === before) { hit = r; return; }
      from = i + 1;
    }
  });
  return hit || first;
}

/** The range to comment on: the selection, or the paragraph (first sentence run) around the cursor. */
export function commentTarget(editor) {
  const { from, to, empty, $from } = editor.state.selection;
  if (!empty) return { from, to };
  const b = $from.parent;
  if (!b.isTextblock || !b.textContent.trim()) return null;
  const start = $from.start(), text = b.textContent;
  let end = text.length;
  if (end > 240) { const m = text.slice(0, 240).match(/^[\s\S]*[.!?]\s/); end = m ? m[0].length : 240; }
  return { from: start, to: start + Math.min(end, b.content.size) };
}

/** Comment on a range. Where text already carries a comment, the new thread joins that mark ({==x==}{>>c1<<}{>>c2<<}). */
export function markComment(editor, range, id) {
  const { state } = editor, tr = state.tr, cm = state.schema.marks.comment;
  state.doc.nodesBetween(range.from, range.to, (node, pos) => {
    if (!node.isText && node.type.name !== 'rawInline') return;
    const s = Math.max(pos, range.from), e = Math.min(pos + node.nodeSize, range.to);
    const old = node.marks.find((m) => m.type === cm);
    tr.addMark(s, e, cm.create({ text: old ? old.attrs.text + COMMENT_SEP + id : id }));
  });
  tr.setSelection(TextSelection.create(tr.doc, range.to));
  editor.view.dispatch(tr);
}
/** Remove one thread from the comment marks of this item (the mark goes when it was the last one). */
export function removeThread(editor, item, tid) {
  const tr = editor.state.tr, cm = editor.schema.marks.comment;
  const rest = item.text.split(COMMENT_SEP).filter((x) => x !== tid).join(COMMENT_SEP);
  tr.removeMark(item.from, item.to, cm);
  if (rest) tr.addMark(item.from, item.to, cm.create({ text: rest }));
  editor.view.dispatch(tr);
}
export function textAround(editor, range) {
  const d = editor.state.doc;
  return { quote: d.textBetween(range.from, range.to, ' '), before: d.textBetween(Math.max(0, range.from - 40), range.from, ' ').slice(-40), after: d.textBetween(range.to, Math.min(d.content.size, range.to + 40), ' ') };
}

export function resolveSuggestion(editor, item, action) {
  const { schema } = editor.state;
  const tr = editor.state.tr;
  const ad = schema.marks.suggestAdd, dl = schema.marks.suggestDel;
  const dropMark = action === 'accept' ? dl : ad, keepMark = action === 'accept' ? ad : dl;
  const del = [];
  if (item.idPos != null) tr.delete(item.idPos, item.idPos + 1);
  tr.doc.nodesBetween(item.from, item.to, (node, pos) => {
    if (!node.isText && node.type.name !== 'rawInline') return;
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
