// Attribute new points to authenticated websocket connections, even when
// the relay batches updates from several writers into one disk write.
export function trackOwners(ytext) {
  const owners = new Map();
  const points = () => new Set(Array.from(ytext.toString().matchAll(/\{>>(s[a-z0-9]{4,8})<<\}/g), m => m[1]));
  let known = points();
  ytext.observe((event, transaction) => {
    const current = points();
    const uid = transaction.origin?.uid;
    if (uid) for (const id of current) if (!known.has(id)) owners.set(id, uid);
    for (const id of known) if (!current.has(id)) owners.delete(id);
    known = current;
  });
  return owners;
}
