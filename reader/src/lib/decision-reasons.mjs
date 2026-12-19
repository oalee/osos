// The subject is the approved parent, never a search term or a title match.
export function reasonsFor(comments, subject) {
  return comments.filter(row =>
    row.kind === 'reason' && row.parent === subject &&
    ['for', 'against', 'depends'].includes(row.side) &&
    typeof row.text === 'string' && row.text.trim() &&
    !/(?:[/\\]|\b[A-Z]-\d{3,}|\b[on]-[a-f0-9]{12}|[a-zA-Z0-9_-]{32,})/.test(row.text)
  ).map(({ side, text }) => ({ side, text }));
}
