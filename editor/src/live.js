// Live typing: a shared text (Yjs) per document, kept in step with the collab service over a websocket.
// Own small provider (instead of y-websocket) so it can carry the "saved" and "banner" messages and so a dropped
// connection keeps every local change and sends it on return.
import * as Y from 'yjs';
import * as sync from 'y-protocols/sync';
import * as awarenessProtocol from 'y-protocols/awareness';
import * as encoding from 'lib0/encoding';
import * as decoding from 'lib0/decoding';
import { diffChars } from 'diff';

export function wsUrl(id, port) {
  const base = location.pathname.startsWith('/edit/') ? `${location.origin}/edit/collab/ws` : `${location.protocol}//${location.hostname}:${port}/ws`;
  return base.replace(/^http/, 'ws') + '?id=' + encodeURIComponent(id);
}

export function createLive({ id, url, user, onState, onMessage, onDoc }) {
  let ws = null, closed = false, synced = false, helloed = false, wait = 500, everSynced = false, reset = null;
  // baseText: the text the server is known to have (set at a sync and when it confirms a save with nothing typed since), so a lost
  // last keystroke cannot be mistaken for delivered
  const L = { epoch: null, baseText: '', lastLocal: 0, get synced() { return synced; }, get everSynced() { return everSynced; }, get connected() { return !!ws && ws.readyState === 1; } };

  /** A fresh shared document (at the start, and again when the server's copy is of another epoch). */
  function setup() {
    const ydoc = new Y.Doc(), ytext = ydoc.getText('t');
    const awareness = new awarenessProtocol.Awareness(ydoc);
    awareness.setLocalStateField('user', { name: user.name, color: user.color, colorLight: user.color + '33' });
    L.ydoc = ydoc; L.ytext = ytext; L.awareness = awareness;
    ydoc.on('update', (u, origin) => {
      if (origin !== L && L.connected && helloed) { const e = encoding.createEncoder(); encoding.writeVarUint(e, 0); sync.writeUpdate(e, u); ws.send(encoding.toUint8Array(e)); }
      if (origin !== L) L.lastLocal = Date.now();
    });
    awareness.on('update', ({ added, updated, removed }, origin) => {
      if (origin === L || !L.connected || !helloed) return;
      const e = encoding.createEncoder(); encoding.writeVarUint(e, 1);
      encoding.writeVarUint8Array(e, awarenessProtocol.encodeAwarenessUpdate(awareness, added.concat(updated, removed))); ws.send(encoding.toUint8Array(e));
    });
    onDoc && onDoc(L);
  }
  setup();

  /** The server's document is not the one this browser grew from (everybody left, or the service restarted): its text is the file.
   *  Start a new document from the server and put back only what was typed here and never reached the server. */
  function startAfresh() {
    reset = { base: L.baseText, local: L.ytext.toString() };
    try { L.awareness.setLocalState(null); } catch {}
    L.ydoc.destroy();
    synced = false;
    setup();
  }
  /** Put back what was typed here and never reached the server: the character-level difference base -> local, moved onto the server's
   *  text T by the difference base -> T (so other people's edits in the same paragraph stay). */
  function applyLocalDiff(r) {
    if (r.base === r.local) return;
    const T = L.ytext.toString();
    const eq = []; { let bi = 0, ti = 0; for (const p of diffChars(r.base, T)) { const n = p.value.length; if (p.added) ti += n; else if (p.removed) bi += n; else { eq.push([bi, ti, n]); bi += n; ti += n; } } }
    // lo: just after the last unchanged stretch before pos; hi: start of the next one (both in T)
    const lo = (pos) => { let t = 0; for (const [b, ti, n] of eq) { if (pos < b) return t; if (pos <= b + n) return ti + (pos - b); t = ti + n; } return t; };
    const hi = (pos) => { for (const [b, ti, n] of eq) { if (pos <= b + n) return pos < b ? ti : ti + (pos - b); } return T.length; };
    const ops = []; { let bi = 0, cur = null;
      for (const p of diffChars(r.base, r.local)) {
        const n = p.value.length;
        if (p.removed) { cur = cur || { at: bi, del: 0, ins: '' }; cur.del += n; bi += n; }
        else if (p.added) { cur = cur || { at: bi, del: 0, ins: '' }; cur.ins += p.value; }
        else { if (cur) ops.push(cur); cur = null; bi += n; }
      }
      if (cur) ops.push(cur); }
    const todo = [];
    for (const o of ops) {
      let from = o.del ? hi(o.at) : lo(o.at), to = o.del ? lo(o.at + o.del) : from;
      if (to < from) { if (!o.ins) continue; to = from; }
      if (o.del && T.slice(from, to) !== r.base.slice(o.at, o.at + o.del)) { to = from; if (!o.ins) continue; }   // they changed it too: keep theirs, add ours
      if (!o.del && (T.slice(from, from + o.ins.length) === o.ins || T.slice(Math.max(0, from - o.ins.length), from) === o.ins)) continue;   // delivered after all
      todo.push({ from, to, ins: o.ins });
    }
    todo.sort((x, y) => y.from - x.from);
    L.ydoc.transact(() => { for (const o of todo) { if (o.to > o.from) L.ytext.delete(o.from, o.to - o.from); if (o.ins) L.ytext.insert(o.from, o.ins); } }, 'local-diff');
  }

  function open() {
    if (closed) return;
    ws = new WebSocket(url); ws.binaryType = 'arraybuffer';
    ws.onopen = () => { wait = 500; helloed = false; };    // nothing is sent before the server's hello: it says which document epoch this is
    ws.onmessage = (ev) => {
      if (typeof ev.data === 'string') {
        let m; try { m = JSON.parse(ev.data); } catch { return; }
        if (m.type === 'hello') {
          if (L.epoch && m.epoch !== L.epoch) startAfresh();
          L.epoch = m.epoch; helloed = true;   // from here on every local change is sent, synced or not (a key pressed before the sync answer must not be held back)
          const e = encoding.createEncoder(); encoding.writeVarUint(e, 0); sync.writeSyncStep1(e, L.ydoc); ws.send(encoding.toUint8Array(e));
          if (L.awareness.getLocalState() !== null) { const a = encoding.createEncoder(); encoding.writeVarUint(a, 1); encoding.writeVarUint8Array(a, awarenessProtocol.encodeAwarenessUpdate(L.awareness, [L.ydoc.clientID])); ws.send(encoding.toUint8Array(a)); }
          return;
        }
        if (m.type === 'saved') { const at = Date.now(); setTimeout(() => { if (L.lastLocal < at - 300 && L.connected && synced) L.baseText = L.ytext.toString(); }, 400); }
        onMessage && onMessage(m); return;
      }
      const dec = decoding.createDecoder(new Uint8Array(ev.data)); const t = decoding.readVarUint(dec);
      if (t === 0) {
        const e = encoding.createEncoder(); encoding.writeVarUint(e, 0);
        const st = sync.readSyncMessage(dec, e, L.ydoc, L);
        if (encoding.length(e) > 1) ws.send(encoding.toUint8Array(e));
        if (st === sync.messageYjsSyncStep2 && !synced) {
          synced = true; everSynced = true;
          L.baseText = L.ytext.toString();
          if (reset) { const r = reset; reset = null; applyLocalDiff(r); onState && onState('reset'); }
          onState && onState('synced');
        }
      } else if (t === 1) awarenessProtocol.applyAwarenessUpdate(L.awareness, decoding.readVarUint8Array(dec), L);
    };
    ws.onclose = () => {
      const was = synced; synced = false; helloed = false;
      awarenessProtocol.removeAwarenessStates(L.awareness, [...L.awareness.getStates().keys()].filter((c) => c !== L.ydoc.clientID), L);
      if (closed) return;
      onState && onState(everSynced ? 'offline' : 'failed', was);
      setTimeout(open, wait); wait = Math.min(wait * 2, 8000);
    };
    ws.onerror = () => {};
  }
  open();
  L.send = (o) => { if (L.connected) ws.send(JSON.stringify(o)); };
  L.destroy = () => { closed = true; try { L.awareness.setLocalState(null); } catch {} try { ws && ws.close(); } catch {} L.ydoc.destroy(); };
  L.disconnect = () => { try { ws && ws.close(); } catch {} };   // for tests; reconnects by itself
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
