// Source and rich views share Y.Text offsets, never DOM offsets or screen coordinates.
import * as Y from 'yjs';
import { expand } from './docmodel.js';

// Keep top-level boundaries from the round-trip model. Search within each block
// in document order so identical paragraphs, front matter and atoms stay distinct.
export function positions(doc, model) {
  const runs = [];
  if (model?.ok && doc.childCount === model.blocks.length) {
    let start = model.front.length + expand(model.prefix, model.raws).length;
    doc.forEach((block, offset, i) => {
      const { body, trail } = model.blocks[i];
      const raw = expand(body, model.raws);
      if (block.isTextblock && !block.content.size) runs.push([offset + 1, start + raw.length, 0]);
      let at = 0;
      block.descendants((node, pos) => {
        if (!node.isLeaf || at < 0) return;
        const text = node.isText ? node.text : node.type.name === 'commentPoint'
          ? '{>>' + node.attrs.text + '<<}' : node.attrs.text || (node.type.name === 'hardBreak' ? '\n' : '');
        if (!text) return;
        const from = offset + 1 + pos;
        // A soft line break is a space in ProseMirror. Backslash escapes
        // and indentation can also split a single text run in Markdown.
        const match = raw.indexOf(text, at);
        if (match >= 0) {
          runs.push([from, start + match, node.isText ? text.length : 0]);
          at = match + text.length;
          if (!node.isText) runs.push([from + 1, start + at, 0]);
        } else if (node.isText) {
          for (let j = 0; j < text.length; j++) {
            while (at < raw.length && raw[at] !== text[j] && !(text[j] === ' ' && /\s/.test(raw[at]))) at++;
            if (at === raw.length) { at = -1; return; }
            runs.push([from + j, start + at++, 1]);
          }
        }
        // Never match subsequent words inside a link destination.
        if (at >= 0 && node.marks.some(m => m.type.name === 'link') && raw.startsWith('](', at)) {
          const end = raw.indexOf(')', at + 2);
          if (end >= 0) at = end + 1;
        }
      });
      start += expand(body + trail, model.raws).length;
    });
  }
  function lookup(index, side) {
    const run = runs.find(r => index >= r[side] && index <= r[side] + r[2]);
    return run && run[1 - side] + index - run[side];
  }
  return { markdown: p => lookup(p, 0), rich: p => lookup(p, 1) };
}

export function carets(editor, model, ytext, awareness, redraw) {
  let doc, map, closed = false, queued = false;
  function current() {
    if (doc !== editor.state.doc) {
      doc = editor.state.doc;
      map = positions(doc, model());
    }
    return map;
  }
  function send() {
    if (closed || !awareness.getLocalState()) return;
    const { anchor, head } = editor.state.selection;
    const a = current().markdown(anchor), h = current().markdown(head);
    const cursor = a == null || h == null ? null : {
      anchor: Y.createRelativePositionFromTypeIndex(ytext, a, -1),
      head: Y.createRelativePositionFromTypeIndex(ytext, h, -1)
    };
    const last = awareness.getLocalState().cursor;
    if (last && cursor && Y.compareRelativePositions(last.head, cursor.head) &&
        Y.compareRelativePositions(last.anchor, cursor.anchor)) return;
    if (last || cursor) awareness.setLocalStateField('cursor', cursor);
  }
  // Selection events can precede serialization. Wait for the shared change
  // and any selection restoration in liveMarkdown to complete.
  function schedule() {
    if (queued) return;
    queued = true;
    queueMicrotask(() => { queued = false; if (!closed) { send(); redraw(); } });
  }
  function peers() {
    const out = [];
    for (const [id, state] of awareness.getStates()) {
      if (id === awareness.clientID || !state?.cursor?.head) continue;
      try {
        const abs = Y.createAbsolutePositionFromRelativePosition(state.cursor.head, ytext.doc);
        if (abs?.type !== ytext) continue;
        const pos = current().rich(abs.index);
        if (pos == null) continue;
        const other = state.cursor.anchor && Y.createAbsolutePositionFromRelativePosition(state.cursor.anchor, ytext.doc);
        const anchor = other?.type === ytext ? current().rich(other.index) : null;
        const { name, color } = state.user || {};
        out.push({ pos, anchor, name: typeof name === 'string' ? name.slice(0, 80) : '',
          color: /^#[0-9a-f]{6}$/i.test(color) ? color : '#21689f' });
      } catch { /* An unknown or malformed position cannot place a caret. */ }
    }
    return out;
  }
  editor.on('selectionUpdate', schedule);
  editor.on('update', schedule);
  ytext.observe(schedule);
  awareness.on('change', redraw);
  schedule();
  return { peers, destroy() {
    closed = true;
    awareness.off('change', redraw);
    ytext.unobserve(schedule);
    editor.off('selectionUpdate', schedule);
    editor.off('update', schedule);
    if (awareness.getLocalState()?.cursor) awareness.setLocalStateField('cursor', null);
  } };
}

// The overlay sits outside contenteditable. Both rectangles are viewport-relative.
export function drawCarets(peers, view, layer, wrap, el) {
  for (const { pos, anchor, name, color } of peers) {
    if (anchor != null && anchor !== pos) {
      // DOM ranges handle wrapped lines, reverse selections and mixed scripts.
      const start = view.domAtPos(Math.min(anchor, pos), 1);
      const end = view.domAtPos(Math.max(anchor, pos), -1);
      const range = view.dom.ownerDocument.createRange();
      range.setStart(start.node, start.offset);
      range.setEnd(end.node, end.offset);
      for (const r of range.getClientRects()) {
        if (r.width && r.height) layer.append(el('div', { class: 'rich-selection', 'aria-hidden': 'true',
          style: `left:${r.left - wrap.left}px;top:${r.top - wrap.top}px;width:${r.width}px;height:${r.height}px;background:${color}` }));
      }
    }
    const rect = view.coordsAtPos(pos);
    layer.append(el('div', { class: 'rich-caret', 'aria-hidden': 'true',
      style: `left:${rect.left - wrap.left}px;top:${rect.top - wrap.top}px;height:${rect.bottom - rect.top}px;background:${color}` },
      el('span', { class: rect.left + 130 > wrap.right ? 'flag at-end' : 'flag', dir: 'auto', style: `background:${color}` }, name)));
  }
}
