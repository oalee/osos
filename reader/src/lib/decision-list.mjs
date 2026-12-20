// Display references by name. Preserve the underlying route and anchor.
export function readable(value, labels, fallback = 'related record', file = 'source file') {
  return String(value || '')
    .replace(/(?:[a-z][a-z0-9-]*\/)?[QIPDE]-\d{3,}(?:\/C\d+)?\b/g, ref =>
      labels.get(ref.split('/C')[0]) || labels.get('osos/' + ref.split('/C')[0]) || fallback)
    .replace(/(?:\/(?:home|tmp|var|Users)\/|(?:docs|site|tools|dev|projects)\/)[^\s]+/g, () => file);
}

// Keep MyST link destinations, list structure and claim anchors intact.
export function publicBlocks(blocks, labels, copy) {
  function visit(node) {
    if (node.children) return { ...node, children: node.children.map(visit) };
    if (!['text', 'inlineCode'].includes(node.type) || /^D-\d+\/C\d+$/.test(node.value)) return node;
    return { ...node, value: readable(node.value, labels, copy.related, copy.file) };
  }
  return blocks.map(visit);
}

export function timeline(records, trials, copy) {
  const rows = [...records, ...trials.map(t => ({
    ...t, letter: 'E', status: t.outcome, date: (t.decided || t.started || '').slice(0, 10),
    anchor: t.id.split('/').pop().toLowerCase()
  }))];
  const labels = new Map(rows.filter(r => !/\b[A-Z]-\d{3}/.test(r.title)).map(r => [r.id, r.title]));
  return rows.map(r => describe(r, labels, copy))
    .sort((a, b) => (b.date || '').localeCompare(a.date || '') || b.id.localeCompare(a.id));
}

export function describe(r, labels, copy) {
  const clean = value => readable(value, labels, copy.related, copy.file);
  const title = clean(r.title);
  const summary = clean(r.summary);
  const note = copy.notes[r.id];
  const reason = note?.[2] || clean(r.reason || r.claims?.[0]?.text?.split('Evidence:')[0]);
  return { ...r, title, summary, reason, change: note?.[1] || summary,
    who: copy[note?.[0] || 'unknown'], revision: note?.[3] };
}
