import { ui } from './i18n.js';
// Markdown owns the change. The two marks and the trailing thread point are
// one undoable transaction, including on the very first live keystroke.
import { Plugin, TextSelection } from '@tiptap/pm/state';
import { ReplaceStep } from '@tiptap/pm/transform';
import { prefixSuffix, mapThrough } from './live.js';
import { newId } from './critic.js';

export function suggestionMode(enabled, items, mine, warn) {
  const local = new Set();
  const owns = id => id && (local.has(id) || mine(id));
  const blocked = () => { warn(ui('Suggest words in one paragraph at a time, outside other review marks.')); return true; };

  function replace(view, from, to, text, back = false) {
    const { state } = view, { doc, schema, tr } = state;
    const start = doc.resolve(from);
    if (!start.sameParent(doc.resolve(to)) || !start.parent.isTextblock ||
        !start.parent.type.allowsMarkType(schema.marks.suggestAdd)) return blocked();
    // Blank lines and nested CriticMarkup cannot be represented inside a change.
    text = text.replace(/\r?\n+/g, ' ');
    const changes = items({ state }).filter(i => i.kind === 'suggest');
    const edit = changes.find(i => owns(i.id) && from >= i.to - i.add.length && to <= i.to);
    const offset = edit && edit.to - edit.add.length;
    const proposed = edit ? edit.add.slice(0, from - offset) + text + edit.add.slice(to - offset) : text;
    if (/\{(?:\+\+|--|~~|==|>>)|(?:\+\+|--|~~|==|<<)\}|~>/.test(proposed)) return blocked();
    const add = schema.marks.suggestAdd.create();
    let cursor;
    if (edit) {
      // Editing one's proposed side never nests a second suggestion.
      if (!proposed && !edit.del) tr.delete(edit.to, edit.to + 1);
      if (text) tr.replaceWith(from, to, schema.text(text, [add]));
      else tr.delete(from, to);
      cursor = from + text.length;
    } else {
      let unsafe = false;
      doc.nodesBetween(from, to, n => {
        if (!n.isInline) return;
        if (!n.isText || n.marks.some(m => ['suggestAdd', 'suggestDel', 'comment', 'code'].includes(m.type.name))) unsafe = true;
      });
      if (unsafe || changes.some(i => from > i.from && from <= i.to) ||
          start.marks().some(m => ['comment', 'code'].includes(m.type.name))) return blocked();
      if (from !== to) tr.addMark(from, to, schema.marks.suggestDel.create());
      if (text) tr.insert(to, schema.text(text, [add]));
      const end = to + text.length;
      // Repeated backspaces extend a deletion to the left.
      if (text || !changes.some(i => i.from === to && owns(i.id) && i.del)) {
        const id = newId('s');
        local.add(id);
        tr.insert(end, schema.nodes.commentPoint.create({ text: id }));
      }
      cursor = back ? from : end;
    }
    tr.setSelection(TextSelection.create(tr.doc, cursor));
    view.dispatch(tr.setMeta('tracked', true).scrollIntoView());
    return true;
  }

  function erase(view, back) {
    const { selection: { from, to }, doc } = view.state;
    if (from !== to) return replace(view, from, to, '', true);
    let at = from;
    for (;;) {
      const pos = doc.resolve(at);
      const n = back ? pos.nodeBefore : pos.nodeAfter;
      if (!n) return true;
      if ((n.type.name === 'commentPoint' && /^s[a-z0-9]{4,8}$/.test(n.attrs.text)) ||
          n.marks.some(m => m.type.name === 'suggestDel')) {
        at += (back ? -1 : 1) * n.nodeSize;
        continue;
      }
      if (!n.isText) return blocked();
      const parts = new Intl.Segmenter(undefined, { granularity: 'grapheme' }).segment(n.text);
      const len = parts.containing(back ? n.text.length - 1 : 0).segment.length;
      return replace(view, back ? at - len : at, back ? at : at + len, '', back);
    }
  }

  return {
    plugin: new Plugin({ props: {
      handleDrop: () => enabled(),
      handleKeyDown(view, e) {
        if (!enabled() || e.isComposing) return false;
        if (e.key === 'Enter') return blocked();
        if (e.key === 'Backspace' || e.key === 'Delete') return erase(view, e.key === 'Backspace');
        return (e.ctrlKey || e.metaKey) && ['b', 'i', 'u', 'k', 'e', 'j'].includes(e.key.toLowerCase());
      },
      handleTextInput: (view, from, to, text) => enabled() && replace(view, from, to, text),
      handlePaste(view, e) {
        if (!enabled()) return false;
        const { from, to } = view.state.selection;
        const text = e.clipboardData?.getData('text/plain');
        return text ? replace(view, from, to, text) : blocked();
      },
      handleDOMEvents: {
        beforeinput(view, e) {
          if (!enabled() || e.isComposing || !e.cancelable) return false;
          const { from, to } = view.state.selection;
          if (/^insert(Text|ReplacementText)$/.test(e.inputType) && e.data) replace(view, from, to, e.data);
          else if (e.inputType.startsWith('delete')) erase(view, !e.inputType.endsWith('Forward'));
          else if (!/^insert(Paragraph|LineBreak)$|^format/.test(e.inputType)) return false;
          e.preventDefault();
          return true;
        },
      },
    } }),
    // Native composition and cut can arrive directly as replace transactions.
    bind(view) {
      const dispatch = view.props.dispatchTransaction;
      view.setProps({ dispatchTransaction(tr) {
        const step = tr.steps[0];
        if (enabled() && !tr.getMeta('tracked') && !tr.getMeta('preventUpdate') &&
            (tr.isGeneric || tr.getMeta('composition') != null || tr.getMeta('uiEvent') === 'cut') &&
            tr.steps.length === 1 && step instanceof ReplaceStep &&
            (!step.slice.size || step.slice.content.childCount === 1 && step.slice.content.firstChild.isText)) {
          replace(view, step.from, step.to, step.slice.content.textBetween(0, step.slice.content.size));
        } else dispatch(tr);
      } });
    },
  };
}

export function paragraphChanges(editor, changes, item) {
  const para = editor.state.doc.resolve(item.from);
  return changes.filter(i => i.kind === 'suggest' && i.from >= para.start() && i.to <= para.end());
}

export function paragraphButtons(editor, changes, item, card, decide, eligible) {
  const group = paragraphChanges(editor, changes, item);
  if (group.length < 2 || group[0] !== item || !group.every(i => eligible(i.id))) return;
  const row = document.createElement('div');
  row.className = 'row';
  for (const [label, status] of [[ui('Accept'), 'accepted'], [ui('Reject'), 'rejected']]) {
    const button = document.createElement('button');
    button.className = 'btn small';
    button.textContent = label + ui(' paragraph');
    button.onclick = event => {
      event.stopPropagation();
      decide(status, group.map(i => i.id));
    };
    row.append(button);
  }
  card.append(row);
}

// Share only Markdown. Remote refreshes must never echo or enter local undo.
export function liveMarkdown(editor, load, commit, refresh) {
  let shared, positions;
  function receive(event, transaction) {
    if (transaction?.origin === editor) return;
    const before = editor.state;
    const text = shared.toString();
    if (text === commit()) return;
    const old = event && positions?.();
    load(text);
    const next = old && positions();
    const doc = editor.state.doc;
    const start = before.doc.content.findDiffStart(doc.content);
    const end = before.doc.content.findDiffEnd(doc.content);
    const map = pos => {
      const index = old?.markdown(pos);
      const mapped = index == null ? null : next.rich(mapThrough(index, event.delta, -1));
      return mapped ?? (!end || pos <= start ? pos : Math.min(doc.content.size, Math.max(start, pos + end.b - end.a)));
    };
    const { anchor, head } = before.selection;
    editor.view.dispatch(editor.state.tr.setSelection(TextSelection.between(doc.resolve(map(anchor)), doc.resolve(map(head)))));
    refresh();
  }
  editor.on('update', () => {
    if (!shared) return;
    const a = shared.toString(), b = commit();
    if (a === b) return;
    let [left, right] = prefixSuffix(a, b);
    // Y.Text cannot split a surrogate pair at a shared UTF-16 prefix.
    if (left && /[\uD800-\uDBFF]/.test(a[left - 1])) left--;
    if (right && /[\uDC00-\uDFFF]/.test(a[a.length - right])) right--;
    shared.doc.transact(() => {
      shared.delete(left, a.length - left - right);
      shared.insert(left, b.slice(left, b.length - right));
    }, editor);
  });
  return (ytext, mapping) => {
    positions = mapping;
    shared?.unobserve(receive);
    shared = ytext;
    if (shared) { shared.observe(receive); receive(); }
  };
}
