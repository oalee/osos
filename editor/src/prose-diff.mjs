// Display only. The reader supplies public text blocks, the editor supplies
// the two text snapshots of a proposal. Never serialize this back to Markdown.
import { diffArrays } from 'diff';

const escape = s => s.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
const tokens = s => s.match(/[\p{L}\p{M}\p{N}\u200c\u200d]+|\s+|./gu) || [];

const identity = (text, ...values) => typeof text === 'string' ? text : String.raw({ raw: text }, ...values);

export function wordParts(before, after) {
  // Tokenize here so Persian words and their joining characters stay together.
  const parts = diffArrays(tokens(before), tokens(after), { maxEditLength: 1500 }) ||
    [{ removed: true, value: [before] }, { added: true, value: [after] }];
  return parts.map(part => ({ ...part, value: part.value.join('') }));
}

function words(before, after, structured, ui, lang) {
  const parts = wordParts(before, after);
  if (structured) return parts.map(part => [
    part.added ? 'ins' : part.removed ? 'del' : '', part.value
  ]);
  return parts.map(part => {
    const text = escape(part.value).replaceAll('\n', '¶<br>');
    if (!part.added && !part.removed) return text;
    const [tag, label] = part.added ? ['ins', 'Added'] : ['del', 'Removed'];
    const cue = s => `<bdi class="pv-a11y" lang="${lang}">${s}</bdi>`;
    return cue(ui(label) + ': ') + `<${tag}>${text}</${tag}>` + cue(ui` End of ${ui(label.toLowerCase())} text. `);
  }).join('');
}

function blocks(input) {
  const list = typeof input === 'string' ? input.split(/\n\s*\n/).map(s => ['p', s]) : input;
  let section = '';
  return list.flatMap(([type, raw]) => {
    const text = raw.trim().replace(/\s+/gu, ' ');
    if (type === 'h2') section = text;
    return text ? [{ type, text, section }] : [];
  });
}

function span(list, start, size) {
  const text = list.slice(start, start + size).map(b => b.text).join('\n');
  const counts = new Map();
  const terms = tokens(text.toLowerCase()).filter(t => /[\p{L}\p{N}]/u.test(t));
  for (const t of terms) counts.set(t, (counts.get(t) || 0) + 1);
  return { start, size, text, counts, length: terms.length, type: list[start].type };
}

// Multiset Dice coefficient. Retain repeated words but ignore punctuation.
function similarity(a, b) {
  if (a.text === b.text) return 1;
  let overlap = 0;
  for (const [word, count] of a.counts) overlap += Math.min(count, b.counts.get(word) || 0);
  return 2 * overlap / (a.length + b.length || 1);
}

function align(old, next, paired, withRanges) {
  const left = old.map((_, i) => span(old, i, 1));
  const right = next.map((_, i) => span(next, i, 1));
  // The paper-wide diff can pair by order or distance for display. A
  // paragraph trail must not use those tie breakers to assign credit.
  const trail = withRanges === 'trail';
  const uncertain = new Set();
  const used = new Set(), taken = new Set(), matches = [];
  const free = (s, set) => {
    for (let i = 0; i < s.size; i++) if (set.has(s.start + i)) return false;
    return true;
  };
  function pair(a, b) {
    for (let i = 0; i < a.size; i++) used.add(a.start + i);
    for (let i = 0; i < b.size; i++) taken.add(b.start + i);
    matches.push({ a, b });
  }

  // Exact fingerprints first, consuming duplicate occurrences in order.
  const index = new Map();
  for (const a of left) {
    const key = a.type + ':' + a.text;
    if (!index.has(key)) index.set(key, []);
    index.get(key).push(a);
  }
  if (trail) {
    const seen = new Map();
    for (const b of right) {
      const key = b.type + ':' + b.text;
      const options = index.get(key);
      if (!options) continue;
      if (options.length > 1 || seen.has(key)) {
        for (const a of options) uncertain.add(a);
        if (seen.has(key)) uncertain.add(seen.get(key));
        uncertain.add(b);
      }
      seen.set(key, b);
    }
  }
  for (const b of right) {
    const a = index.get(b.type + ':' + b.text)?.shift();
    if (a) pair(a, b);
  }

  // Compare a single block against adjacent runs on the other side.
  // Require evidence from every member to avoid swallowing unrelated inserts.
  const candidates = [];
  function consider(singles, list, occupied, reverse) {
    for (const one of singles) {
      if ((reverse ? taken : used).has(one.start)) continue;
      for (let i = 0; i < list.length; i++) {
        for (let j = i; j < Math.min(list.length, i + 4); j++) {
          const part = list[j];
          if (occupied.has(j) || part.type !== one.type) break;
          const score = similarity(one, part);
          if (j === i && !reverse && (score >= .5 || paired)) {
            candidates.push({ a: one, b: part, score });
          }
          if (part.type !== 'p' || score * (one.length + part.length) < part.length) break;
          if (j === i) continue;
          const run = span(list, i, j - i + 1);
          const combined = similarity(one, run);
          if (combined >= .8) candidates.push({
            a: reverse ? run : one, b: reverse ? one : run, score: combined - .02
          });
        }
      }
    }
  }
  consider(left, right, taken, false);
  consider(right, left, used, true);
  const distance = c => Math.abs(c.a.start - c.b.start);
  candidates.sort((x, y) => y.score - x.score || distance(x) - distance(y));
  const best = new Map();
  if (trail) {
    // Require a unique best match in both directions. A tied runner-up
    // for a different block must not disqualify a stronger match here.
    for (const candidate of candidates) {
      for (const side of [candidate.a, candidate.b]) {
        const first = best.get(side);
        if (!first) best.set(side, candidate);
        else if (first.score === candidate.score) uncertain.add(side);
      }
    }
  }
  for (const c of candidates) {
    if (!free(c.a, used) || !free(c.b, taken)) continue;
    if (trail && (best.get(c.a) !== c || best.get(c.b) !== c)) uncertain.add(c.b);
    pair(c.a, c.b);
  }

  // A full rewrite has no shared words. For history only, keep its
  // lineage when the unchanged neighbours pin down one source position.
  if (withRanges && left.length === right.length) {
    const fixed = new Set(matches.filter(m => m.a.start === m.b.start &&
      m.a.size === 1 && m.b.size === 1 && m.a.text === m.b.text).map(m => m.a.start));
    for (let i = 0; i < left.length; i++) {
      if (!used.has(i) && !taken.has(i) && left[i].type === right[i].type &&
          (i === 0 || fixed.has(i - 1)) && (i === left.length - 1 || fixed.has(i + 1))) {
        pair(left[i], right[i]);
      }
    }
  }

  // The longest in-order subsequence stays put even when insertions shift it.
  matches.sort((x, y) => x.b.start - y.b.start);
  const tails = [];
  for (const m of matches) {
    let n = tails.findIndex(t => t.a.start > m.a.start);
    if (n < 0) n = tails.length;
    m.previous = tails[n - 1];
    tails[n] = m;
  }
  for (let m = tails.at(-1); m; m = m.previous) m.stable = true;

  // Place deletions just before the next stationary neighbour.
  const rows = [];
  let cursor = 0;
  function removed(end) {
    while (cursor < end) {
      if (!used.has(cursor)) rows.push({ a: left[cursor] });
      cursor++;
    }
  }
  let k = 0;
  for (const b of right) {
    const m = matches[k];
    if (m?.b.start === b.start) {
      if (m.stable) removed(m.a.start);
      rows.push(m);
      k++;
    } else if (!taken.has(b.start)) rows.push({ b });
  }
  removed(left.length);
  if (trail) {
    for (const row of rows) {
      const { a, b } = row;
      // An unmatched addition can also be the other side of a tie.
      row.stop = a?.size > 1 || b?.size > 1 || uncertain.has(a) || uncertain.has(b) ||
        (!a && uncertain.has(best.get(b)?.a));
    }
  }
  return rows;
}

export function proseRows(before, after, withRanges = false, ui = identity, lang = 'en') {
  const old = blocks(before), next = blocks(after);
  // One supplied pair can be a complete rewrite.
  const paired = old.length === 1 && next.length === 1;
  return align(old, next, paired, withRanges).map(({ a, b, stable, stop }) => {
    const kind = !a ? 'added' : !b ? 'removed' : a.size > 1 ? 'merged' :
      b.size > 1 ? 'split' : !stable ? 'moved' : a.text === b.text ? 'same' : 'changed';
    if (withRanges) return [
      kind, a && [a.start, a.size], b && [b.start, b.size],
      kind === 'same' ? [] : words(a?.text || '', b?.text || '', true),
      ...(withRanges === 'trail' ? [stop] : [])
    ];
    const section = b ? next[b.start].section : old[a.start].section;
    const movement = a && b && !stable ? ui` from block ${a.start + 1} to ${b.start + 1}` : '';
    const label = kind === 'same' ? ui('Unchanged') : ui(kind === 'merged' ? 'Combined' : kind[0].toUpperCase() + kind.slice(1)) +
      (a?.size > 1 ? ui` ${a.size} paragraphs` : b?.size > 1 ? ui` into ${b.size} paragraphs` : '') +
      (movement && kind !== 'moved' ? ui(' and moved') : '') + movement;
    const body = kind === 'same' ? escape(b.text) : words(a?.text || '', b?.text || '', false, ui, lang);
    return [kind, section, `<div class="pv-item pv-${kind}"><span class="pv-kind" lang="${lang}">${label}</span><p dir="auto">${body}</p></div>`];
  });
}

export function renderProseDiff(before, after, ui, lang) {
  return proseRows(before || '', after || '', false, ui, lang).map(row => row[2]).join('');
}
