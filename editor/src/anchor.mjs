// Match the H2 numbering in tools/papers.py. H3s do not restart the counter.
function section(title) {
  return title.match(/^(\d+)\./)?.[1] ||
    title.toLowerCase().split('. ')[0].replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'section';
}
const words = text => text.normalize('NFKC').toLowerCase().match(/[\p{L}\p{N}]+/gu) || [];

// Dice similarity of adjacent words preserves order and tolerates small edits.
function similarity(a, b) {
  if (a.join(' ') === b.join(' ')) return 1;
  if (Math.min(a.length, b.length) < 4) return 0;
  const pairs = xs => xs.slice(1).map((w, i) => xs[i] + ' ' + w);
  const counts = new Map();
  for (const pair of pairs(a)) counts.set(pair, (counts.get(pair) || 0) + 1);
  let hits = 0;
  for (const pair of pairs(b)) {
    if (counts.get(pair)) {
      hits++;
      counts.set(pair, counts.get(pair) - 1);
    }
  }
  return 2 * hits / (a.length + b.length - 2);
}

export function matchParagraph(blocks, anchor, quote, strict = false) {
  const target = words(quote);
  if (!target.length || !/^p-[a-z0-9-]+-[1-9]\d*$/.test(anchor)) return null;
  let heading = 'intro', n = 0;
  const matches = [];
  for (const block of blocks) {
    if (block.tagName === 'H2') {
      heading = section(block.textContent.trim());
      n = 0;
    }
    if (block.tagName !== 'P') continue;
    const direct = anchor === `p-${heading}-${++n}`;
    const score = similarity(target, words(block.textContent));
    if (!strict && direct && score === 1) return block;
    if (score > 0) matches.push({ block, score, direct });
  }
  matches.sort((a, b) => b.score - a.score);
  const [best, next] = matches;
  if (!best || best.score < (best.direct ? .58 : .7) || (next && best.score - next.score < .08)) return null;
  return best.block;
}
