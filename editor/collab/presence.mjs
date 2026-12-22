import { createDecoder, readVarUint } from 'lib0/decoding';
import { applyAwarenessUpdate, modifyAwarenessUpdate } from 'y-protocols/awareness';

// One awareness client per socket. Only the authenticated byline and colour
// may travel alongside its relative selection, including in named drafts.
export function receivePresence(room, socket, update) {
  const decoder = createDecoder(update);
  if (readVarUint(decoder) !== 1) return;
  const id = readVarUint(decoder);
  const own = room.conns.get(socket);
  if (!own || id === room.awareness.clientID || (own.size && !own.has(id))) return;
  for (const [other, ids] of room.conns) if (other !== socket && ids.has(id)) return;
  const { name, color } = socket.user;
  const safe = modifyAwarenessUpdate(update, state => state == null ? null : {
    user: { name, color, colorLight: color + '33' }, cursor: state.cursor || null
  });
  own.add(id);
  applyAwarenessUpdate(room.awareness, safe, socket);
}
