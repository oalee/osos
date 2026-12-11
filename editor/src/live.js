// Live typing: a shared text (Yjs) per document, kept in step with the collab service over a websocket.
// Own small provider (instead of y-websocket) so it can carry the "saved" and "banner" messages and so a dropped
// connection keeps every local change and sends it on return.
import * as Y from 'yjs';
import * as sync from 'y-protocols/sync';
import * as awarenessProtocol from 'y-protocols/awareness';
import * as encoding from 'lib0/encoding';
import * as decoding from 'lib0/decoding';

export function wsUrl(id, port) {
  const base = location.pathname.startsWith('/edit/') ? `${location.origin}/edit/collab/ws` : `${location.protocol}//${location.hostname}:${port}/ws`;
  return base.replace(/^http/, 'ws') + '?id=' + encodeURIComponent(id);
}

export function createLive({ id, url, user, onState, onMessage }) {
  const ydoc = new Y.Doc(), ytext = ydoc.getText('t');
  const awareness = new awarenessProtocol.Awareness(ydoc);
  awareness.setLocalStateField('user', { name: user.name, color: user.color, colorLight: user.color + '33' });
  let ws = null, closed = false, synced = false, wait = 500, everSynced = false;
  const L = { ydoc, ytext, awareness, get synced() { return synced; }, get everSynced() { return everSynced; }, get connected() { return !!ws && ws.readyState === 1; } };

  ydoc.on('update', (u, origin) => {
    if (origin === L || !L.connected) return;
    const e = encoding.createEncoder(); encoding.writeVarUint(e, 0); sync.writeUpdate(e, u); ws.send(encoding.toUint8Array(e));
  });
  awareness.on('update', ({ added, updated, removed }, origin) => {
    if (origin === L || !L.connected) return;
    const e = encoding.createEncoder(); encoding.writeVarUint(e, 1);
    encoding.writeVarUint8Array(e, awarenessProtocol.encodeAwarenessUpdate(awareness, added.concat(updated, removed))); ws.send(encoding.toUint8Array(e));
  });

  function open() {
    if (closed) return;
    ws = new WebSocket(url); ws.binaryType = 'arraybuffer';
    ws.onopen = () => {
      wait = 500;
      const e = encoding.createEncoder(); encoding.writeVarUint(e, 0); sync.writeSyncStep1(e, ydoc); ws.send(encoding.toUint8Array(e));
      if (awareness.getLocalState() !== null) { const a = encoding.createEncoder(); encoding.writeVarUint(a, 1); encoding.writeVarUint8Array(a, awarenessProtocol.encodeAwarenessUpdate(awareness, [ydoc.clientID])); ws.send(encoding.toUint8Array(a)); }
    };
    ws.onmessage = (ev) => {
      if (typeof ev.data === 'string') { try { onMessage && onMessage(JSON.parse(ev.data)); } catch {} return; }
      const dec = decoding.createDecoder(new Uint8Array(ev.data)); const t = decoding.readVarUint(dec);
      if (t === 0) {
        const e = encoding.createEncoder(); encoding.writeVarUint(e, 0);
        const st = sync.readSyncMessage(dec, e, ydoc, L);
        if (encoding.length(e) > 1) ws.send(encoding.toUint8Array(e));
        if (st === sync.messageYjsSyncStep2 && !synced) { synced = true; everSynced = true; onState && onState('synced'); }
      } else if (t === 1) awarenessProtocol.applyAwarenessUpdate(awareness, decoding.readVarUint8Array(dec), L);
    };
    ws.onclose = () => {
      const was = synced; synced = false;
      awarenessProtocol.removeAwarenessStates(awareness, [...awareness.getStates().keys()].filter((c) => c !== ydoc.clientID), L);
      if (closed) return;
      onState && onState(everSynced ? 'offline' : 'failed', was);
      setTimeout(open, wait); wait = Math.min(wait * 2, 8000);
    };
    ws.onerror = () => {};
  }
  open();
  L.send = (o) => { if (L.connected) ws.send(JSON.stringify(o)); };
  L.destroy = () => { closed = true; try { awareness.setLocalState(null); } catch {} try { ws && ws.close(); } catch {} ydoc.destroy(); };
  L.disconnect = () => { try { ws && ws.close(); } catch {} };   // for the offline test; reconnects by itself
  L.block = false;
  return L;
}

// ---- helpers shared by the views ------------------------------------------------------------------------------
export function prefixSuffix(a, b) {
  let p = 0; const n = Math.min(a.length, b.length);
  while (p < n && a.charCodeAt(p) === b.charCodeAt(p)) p++;
  let s = 0;
  while (s < n - p && a.charCodeAt(a.length - 1 - s) === b.charCodeAt(b.length - 1 - s)) s++;
  return [p, s];
}

/** Position `pos` in the text before a Quill-style delta, as it is after it. assoc>0: stays after text inserted exactly at pos. */
export function mapThrough(pos, delta, assoc) {
  let oi = 0, shift = 0;
  for (const op of delta) {
    if (op.retain != null) { oi += op.retain; continue; }
    if (op.insert != null) {
      const n = typeof op.insert === 'string' ? op.insert.length : 1;
      if (oi < pos || (oi === pos && assoc > 0)) shift += n;
      continue;
    }
    if (op.delete != null) {
      const end = oi + op.delete;
      if (end <= pos) shift -= op.delete; else if (oi < pos) shift -= pos - oi;
      oi = end;
    }
    if (oi > pos) break;
  }
  return pos + shift;
}
