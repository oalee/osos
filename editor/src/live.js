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

/** Pure part of the put-back: the edits (applied from the end backwards) that move what was typed here (r.local, grown from r.base) onto the server's text T. */
export function localDiffOps(r, T) {
  if (r.base === r.local) return [];
  const eq = []; { let bi = 0, ti = 0; for (const p of diffChars(r.base, T)) { const n = p.value.length; if (p.added) ti += n; else if (p.removed) bi += n; else { eq.push([bi, ti, n]); bi += n; ti += n; } } }
  // lo: just after the last unchanged stretch before pos; hi: start of the next one (both in T)
  const lo = (pos) => { let t = 0; for (const [b, ti, n] of eq) { if (pos < b) return t; if (pos <= b + n) return ti + (pos - b); t = ti + n; } return t; };
  const hi = (pos) => { for (const [b, ti, n] of eq) { if (pos <= b + n) return pos < b ? ti : ti + (pos - b); } return T.length; };
  // nxt: where, in T, the unchanged stretch that starts exactly at pos (in the old text) begins, i.e. the end of what T inserted at that spot (-1: none)
  const nxt = (pos) => { for (const [b, ti] of eq) if (b === pos) return ti; return -1; };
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
    // What T put at this spot is the first part of what was typed here (another window with the same unconfirmed keys put it back first, or the
    // service had it already): add only the rest. A short stretch proves nothing (it may be someone else's words), so only from 8 characters.
    if (!o.del) {
      // R: what T itself inserted at exactly this spot of the old text (never the unchanged text next to it)
      const s = o.at === 0 && eq.length && eq[0][0] === 0 ? 0 : from;
      const last = eq[eq.length - 1];
      const e = nxt(o.at) >= 0 ? nxt(o.at) : (o.at === r.base.length && (!last || last[0] + last[2] === o.at) ? T.length : s);
      const R = T.slice(s, e);
      if (R && (R === o.ins || (o.ins.length >= 8 && R.startsWith(o.ins)))) continue;   // delivered after all
      if (R.length >= 8 && o.ins.startsWith(R)) { todo.push({ from: e, to: e, ins: o.ins.slice(R.length) }); continue; }
    }
    todo.push({ from, to, ins: o.ins });
  }
  todo.sort((x, y) => y.from - x.from);
  return todo;
}

export function createLive({ id, url, user, onState, onMessage, onDoc, onSave }) {
  let ws = null, closed = false, synced = false, helloed = false, wait = 500, everSynced = false, reset = null;
  // baseText: the text the server is known to have (set at a sync and when it confirms a save with nothing typed since), so a lost
  // last keystroke cannot be mistaken for delivered
  let local = 0, confirmed = 0, serial = 0, saving, timer;
  const L = { epoch: null, baseText: '', get pending() { return confirmed !== local; }, get synced() { return synced; }, get everSynced() { return everSynced; }, get connected() { return !!ws && ws.readyState === 1; } };

  // Sync only tells us that the relay has exchanged Yjs updates. A broadcast
  // save may be for someone else's earlier edit. Wait for our own snapshot.
  function schedule(ms) {
    clearTimeout(timer);
    if (!closed && synced && L.pending) timer = setTimeout(() => L.flush(true), ms);
  }
  function finish(ok) {
    if (!saving) return;
    const batch = saving;
    saving = null;
    clearTimeout(batch.timeout);
    if (ok) confirmed = batch.local;
    const current = ok && !L.pending;
    if (current) L.baseText = L.ytext.toString();
    batch.resolve(current);
    if (closed || !synced) return;
    if (current) onSave?.('saved');
    else if (!ok && L.pending) { onSave?.('retry'); schedule(5000); }
  }
  L.flush = (automatic = false) => {
    if (closed || !synced || !L.connected) return Promise.resolve(false);
    if (saving?.local === local) return saving.promise;
    if (saving) { clearTimeout(saving.timeout); saving.resolve(false); }
    clearTimeout(timer);
    const request = ++serial;
    let resolve;
    const promise = new Promise(done => { resolve = done; });
    saving = { local, request, resolve, promise, timeout: setTimeout(() => finish(false), 3000) };
    ws.send(JSON.stringify({ type: 'flush', request, automatic }));
    return promise;
  };
  function ready() {
    onState?.('synced');
    if (L.pending) { onSave?.('saving'); schedule(0); }
  }

  // W: the document that talks to the server (L itself, except between a new-epoch hello and its sync answer, when W is a
  // fresh one and L.ydoc is still the old one the person types into)
  let W = L;
  function make() {
    const ydoc = new Y.Doc(), ytext = ydoc.getText('t');
    const awareness = new awarenessProtocol.Awareness(ydoc);
    awareness.setLocalStateField('user', { name: user.name, color: user.color, colorLight: user.color + '33' });
    ydoc.on('update', (u, origin) => {
      if (origin !== L && W.ydoc === ydoc && L.connected && helloed) { const e = encoding.createEncoder(); encoding.writeVarUint(e, 0); sync.writeUpdate(e, u); ws.send(encoding.toUint8Array(e)); }
      if (origin !== L) {
        local++;
        if (synced) { onSave?.('saving'); schedule(800); }
      }
    });
    awareness.on('update', ({ added, updated, removed }, origin) => {
      if (origin === L || W.awareness !== awareness || !L.connected || !helloed) return;
      const e = encoding.createEncoder(); encoding.writeVarUint(e, 1);
      encoding.writeVarUint8Array(e, awarenessProtocol.encodeAwarenessUpdate(awareness, added.concat(updated, removed))); ws.send(encoding.toUint8Array(e));
    });
    return { ydoc, ytext, awareness };
  }
  function setup() { Object.assign(L, make()); onDoc && onDoc(L); }
  setup();

  /** The server's document is not the one this browser grew from (everybody left, or the service restarted): its text is the file.
   *  Start a new document from the server and put back only what was typed here and never reached the server. */
  function startAfresh() {
    // The old document stays what the person types into until the sync answer (then reset.local is read from it); a fresh one only talks to the server.
    if (reset) { try { W.awareness.destroy(); W.ydoc.destroy(); } catch {} } else reset = { base: L.baseText };
    synced = false;
    W = make();
  }
  /** The sync answer of a new epoch has arrived in W: it becomes the document, and what was typed meanwhile is put back. */
  function swapIn() {
    const r = reset; reset = null;
    r.local = L.ytext.toString();
    try { L.awareness.destroy(); } catch {}
    L.ydoc.destroy();
    Object.assign(L, { ydoc: W.ydoc, ytext: W.ydoc.getText('t'), awareness: W.awareness }); W = L;
    onDoc && onDoc(L);
  }
  /** Put back what was typed here and never reached the server: the character-level difference base -> local, moved onto the server's
   *  text T by the difference base -> T (so other people's edits in the same paragraph stay). */
  function applyLocalDiff(r) {
    const todo = localDiffOps(r, L.ytext.toString());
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
          const e = encoding.createEncoder(); encoding.writeVarUint(e, 0); sync.writeSyncStep1(e, W.ydoc); ws.send(encoding.toUint8Array(e));
          if (W.awareness.getLocalState() !== null) { const a = encoding.createEncoder(); encoding.writeVarUint(a, 1); encoding.writeVarUint8Array(a, awarenessProtocol.encodeAwarenessUpdate(W.awareness, [W.ydoc.clientID])); ws.send(encoding.toUint8Array(a)); }
          return;
        }
        if (m.type === 'flushed' && saving && m.request === saving.request) finish(!m.error);
        if (m.type === 'saved' && synced && !L.pending) L.baseText = L.ytext.toString();
        onMessage && onMessage(m); return;
      }
      const dec = decoding.createDecoder(new Uint8Array(ev.data)); const t = decoding.readVarUint(dec);
      if (t === 0) {
        const e = encoding.createEncoder(); encoding.writeVarUint(e, 0);
        const st = sync.readSyncMessage(dec, e, W.ydoc, L);
        if (encoding.length(e) > 1) ws.send(encoding.toUint8Array(e));
        if (st === sync.messageYjsSyncStep2 && !synced) {
          if (reset) {
            // Every window that watched the same typing holds the same unconfirmed keys and would put them back at the same moment (doubling them).
            // So each waits a random moment, then looks at the server's text again: what a faster window put back is found there and not added twice.
            const r = reset, w = W;
            setTimeout(() => {
              if (closed || reset !== r || W !== w || !L.connected || synced) return;
              synced = true; everSynced = true; swapIn(); L.baseText = L.ytext.toString(); applyLocalDiff(r); onState && onState('reset'); ready();
            }, 30 + Math.random() * 500);
          } else { synced = true; everSynced = true; if (!L.pending) L.baseText = L.ytext.toString(); ready(); }
        }
      } else if (t === 1) awarenessProtocol.applyAwarenessUpdate(W.awareness, decoding.readVarUint8Array(dec), L);
    };
    ws.onclose = () => {
      const was = synced; synced = false; helloed = false;
      clearTimeout(timer); finish(false);
      awarenessProtocol.removeAwarenessStates(W.awareness, [...W.awareness.getStates().keys()].filter((c) => c !== W.ydoc.clientID), L);
      if (closed) return;
      onState && onState(everSynced ? 'offline' : 'failed', was);
      setTimeout(open, wait); wait = Math.min(wait * 2, 8000);
    };
    ws.onerror = () => {};
  }
  open();
  L.send = (o) => { if (L.connected) ws.send(JSON.stringify(o)); };
  L.destroy = () => { closed = true; clearTimeout(timer); finish(false); try { L.awareness.setLocalState(null); } catch {} try { ws && ws.close(); } catch {} if (W !== L) { try { W.ydoc.destroy(); } catch {} } L.ydoc.destroy(); };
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
