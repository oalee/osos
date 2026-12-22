import { Plugin, PluginKey } from '@tiptap/pm/state';
import { Decoration, DecorationSet } from '@tiptap/pm/view';

const quotes = new PluginKey('discussionQuotes');

export function mappedQuote(state, id) {
  const marks = quotes.getState(state)?.find(undefined, undefined, spec => spec.thread === id);
  if (marks?.length !== 1) return null;
  const { from, to } = marks[0];
  return { from, to };
}

// Keep the saved discussion out of Markdown. Match visible text only, across
// formatting boundaries. Never jump to the first of several identical quotes.
export function quoteRange(node, start, quote) {
  if (!quote || !node?.isTextblock) return null;
  const text = node.textBetween(0, node.content.size, '', '\uFFFC');
  const index = text.indexOf(quote);
  if (index < 0 || text.indexOf(quote, index + 1) !== -1) return null;
  return { from: start + index, to: start + index + quote.length };
}

export function discussionMarks(doc, discussion, mapped = DecorationSet.empty) {
  const blocks = new Map(), marks = [];
  doc.forEach((node, pos) => {
    if (node.type.name !== 'paragraph') return;
    const key = node.textContent.replace(/\s+/g, ' ').trim();
    blocks.set(key, blocks.has(key) ? null : { node, pos });
  });
  const paragraphs = new Map(discussion.paragraphs.map(p => [p.anchor, p.plain || p.text]));
  const tracked = new Map(mapped.find().map(mark => [mark.spec.thread, mark]));
  for (const t of discussion.threads) {
    if (t.inline || t.state !== 'open' || !t.anchor) continue;
    const block = blocks.get(paragraphs.get(t.anchor));
    if (!block) continue;
    // Typing inside the quote can change its wording. Keep the mapped range
    // only while the saved thread still points to this same paragraph.
    const prior = tracked.get(t.id);
    const start = block.pos + 1;
    const range = prior && prior.from >= start && prior.to <= start + block.node.content.size
      ? prior : quoteRange(block.node, start, t.quote);
    if (range) marks.push(Decoration.inline(range.from, range.to,
      { class: 'thread-quote', 'data-thread': t.id }, { thread: t.id }));
  }
  return DecorationSet.create(doc, marks);
}

export function quotePlugin() {
  return new Plugin({
    key: quotes,
    state: {
      init: () => DecorationSet.empty,
      apply(tr, previous) {
        const discussion = tr.getMeta('discussion');
        const mapped = previous.map(tr.mapping, tr.doc);
        return discussion ? discussionMarks(tr.doc, discussion, mapped) : mapped;
      },
    },
    props: { decorations(state) { return this.getState(state); } }
  });
}
