// Live typing for the OSOS editor: one shared text (Yjs) per document, a websocket per browser.
// The Python editor service stays the authority for who may do what and for writing files; this process only
//   - asks it (with the browser's own cookie) whether this person may type in this document,
//   - keeps the shared text and relays changes and cursors between people,
//   - writes the text back through the Python service about a second after typing (it merges with changes made outside).
// Usage: node collab/server.mjs   env: PORT (8131), PY (http://127.0.0.1:8130), SECRET_FILE
import { WebSocketServer } from 'ws';
import { trackOwners } from './owners.mjs';
import { watchAccess, receiveDraft } from './access.mjs';
import http from 'node:http';
import fs from 'node:fs';
import crypto from 'node:crypto';
import * as Y from 'yjs';
import * as sync from 'y-protocols/sync';
import * as awarenessProtocol from 'y-protocols/awareness';
import * as encoding from 'lib0/encoding';
import * as decoding from 'lib0/decoding';

const PORT = +(process.env.PORT || 8131);
const PY = process.env.PY || 'http://127.0.0.1:8130';
const SECRET = fs.readFileSync(process.env.SECRET_FILE || '/secret', 'utf8').trim();
const WRITE_MS = +(process.env.WRITE_MS || 800), DISK_MS = +(process.env.DISK_MS || 1000);
const MSG_SYNC = 0, MSG_AWARENESS = 1;
const docs = new Map();

async function py(path, { method = 'GET', body, headers = {} } = {}) {
  const r = await fetch(PY + path, { method, headers: { 'X-Collab-Secret': SECRET, ...(body ? { 'Content-Type': 'application/json' } : {}), ...headers }, body: body ? JSON.stringify(body) : undefined });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw Object.assign(new Error(j.error || r.statusText), { status: r.status });
  return j;
}

function prefixSuffix(a, b) {
  let p = 0; const n = Math.min(a.length, b.length);
  while (p < n && a.charCodeAt(p) === b.charCodeAt(p)) p++;
  let s = 0;
  while (s < n - p && a.charCodeAt(a.length - 1 - s) === b.charCodeAt(b.length - 1 - s)) s++;
  return [p, s];
}

async function getDoc(id) {
  let d = docs.get(id);
  if (d) return d.ready.then(() => d);
  const ydoc = new Y.Doc();
  d = { id, ydoc, ytext: ydoc.getText('t'), awareness: new awarenessProtocol.Awareness(ydoc), conns: new Map(), base: null, dirty: new Set(), timer: null, writing: false, again: false, diskTimer: null, fails: 0, epoch: crypto.randomUUID() };
  d.awareness.setLocalState(null);
  docs.set(id, d);
  d.ready = (async () => {
    const f = await py('/api/collab/load?id=' + encodeURIComponent(id));
    d.base = { text: f.text, version: f.version };
    ydoc.transact(() => d.ytext.insert(0, f.text), 'init');
    d.owners = trackOwners(d.ytext);
    ydoc.on('update', (update, origin) => {
      const enc = encoding.createEncoder(); encoding.writeVarUint(enc, MSG_SYNC); sync.writeUpdate(enc, update);
      const m = encoding.toUint8Array(enc);
      for (const ws of d.conns.keys()) if (ws !== origin) send(ws, m);
      if (origin && origin.uid) { d.dirty.add(origin.uid); schedule(d); }
    });
    d.awareness.on('update', ({ added, updated, removed }, origin) => {
      const changed = added.concat(updated, removed);
      const enc = encoding.createEncoder(); encoding.writeVarUint(enc, MSG_AWARENESS);
      encoding.writeVarUint8Array(enc, awarenessProtocol.encodeAwarenessUpdate(d.awareness, changed));
      const m = encoding.toUint8Array(enc);
      for (const ws of d.conns.keys()) send(ws, m);
    });
    d.diskTimer = setInterval(() => watchDisk(d).catch(() => {}), DISK_MS);
  })();
  try { await d.ready; } catch (e) { docs.delete(id); throw e; }
  return d;
}

function send(ws, m) { if (ws.readyState === 1) ws.send(m); }
function broadcastJson(d, o) { const s = JSON.stringify(o); for (const ws of d.conns.keys()) if (ws.readyState === 1) ws.send(s); }
function schedule(d, ms = WRITE_MS) { clearTimeout(d.timer); d.timer = setTimeout(() => write(d).catch(() => {}), ms); }
/** A document with nobody in it is dropped only after its text has reached the file. */
function dropIfIdle(d) {
  if (d.conns.size || d.dirty.size || d.flushes?.size || docs.get(d.id) !== d) return;
  clearInterval(d.diskTimer); clearTimeout(d.timer); d.ydoc.destroy(); docs.delete(d.id);
}

async function watchDisk(d) {
  if (d.writing || d.dirty.size) return;
  const r = await py(`/api/collab/disk?id=${encodeURIComponent(d.id)}&v=${d.base.version}`);
  if (r.changed) await write(d, true);
}

/** Send the shared text to the Python service; it merges with anything that changed on disk and answers with the result. */
async function write(d, outside = false) {
  if (d.writing) { d.again = true; return; }
  d.writing = true;
  // A flush arriving during this write belongs to the NEXT snapshot. Keep
  // only the latest request per socket, including across rapid Ctrl+S presses.
  const flushes = d.flushes;
  d.flushes = new Map();
  let saved = false;
  try {
    const text = d.ytext.toString(), uids = [...d.dirty];
    d.dirty.clear(); // edits during the request belong to the next batch
    const owners = Object.fromEntries(d.owners);
    const r = await py('/api/collab/write', { method: 'POST', body: { id: d.id, text, base_version: d.base.version, base_text: d.base.text, uids, owners } })
      .catch(error => { for (const uid of uids) d.dirty.add(uid); throw error; });
    if (r.text !== text) {
      if (d.ytext.toString() === text) {
        const [p, s] = prefixSuffix(text, r.text);
        d.ydoc.transact(() => { d.ytext.delete(p, text.length - p - s); d.ytext.insert(p, r.text.slice(p, r.text.length - s)); }, 'external');
        d.base = { text: r.text, version: r.version };
        const who = r.by ? `Changed by ${r.by}.` : 'Changed outside the editor.';
        broadcastJson(d, { type: 'banner', text: r.conflict ? 'Your text and a change made outside the editor overlapped; both were kept. Please read it through.' : who });
      } else { d.again = true; return; }   // typing went on meanwhile: keep the old base, the next write merges again
    } else d.base = { text, version: r.version };
    d.fails = 0;
    saved = true;
    broadcastJson(d, { type: 'saved', t: Date.now(), version: r.version });
  } catch (e) {
    d.fails++; console.error('write failed', d.id, e.message, '(retry', d.fails + ')');
    schedule(d, Math.min(30000, 1000 * 2 ** d.fails));   // the text stays in memory and in the browsers; try again with backoff
    throw e;
  } finally {
    for (const [ws, request] of flushes || []) {
      send(ws, JSON.stringify({ type: 'flushed', request, error: !saved }));
    }
    d.writing = false;
    if (d.again) { d.again = false; schedule(d, 100); }
    else if (!d.fails) dropIfIdle(d);
  }
}

const server = http.createServer((q, s) => { s.writeHead(404); s.end(); });
const wss = new WebSocketServer({ noServer: true, maxPayload: 8 * 1024 * 1024 });
const perUser = new Map();

server.on('upgrade', async (req, socket, head) => {
  const fail = (code) => { socket.write(`HTTP/1.1 ${code} x\r\nConnection: close\r\n\r\n`); socket.destroy(); };
  try {
    const u = new URL(req.url, 'http://x');
    if (!u.pathname.endsWith('/ws')) return fail(404);
    const id = u.searchParams.get('id') || '';
    const origin = req.headers.origin;
    if (origin && new URL(origin).hostname !== String(req.headers.host).replace(/:\d+$/, '')) return fail(403);   // same site (the port may differ when run directly)
    const fwd = {};
    for (const h of ['cookie', 'authorization', 'host', 'x-forwarded-for', 'x-forwarded-host', 'x-forwarded-proto', 'x-forwarded-prefix']) if (req.headers[h]) fwd[h] = req.headers[h];
    if (/^(127\.0\.0\.1|localhost)(:\d+)?$/.test(fwd.host || '')) fwd.host = new URL(PY).host;   // direct local use: the port differs
    const check = () => fetch(PY + '/api/collab/auth?id=' + encodeURIComponent(id),
      { headers: fwd, signal: AbortSignal.timeout(3000) });
    const r = await check();
    if (!r.ok) { console.error('auth refused', r.status, await r.text().catch(() => '')); return fail(r.status === 401 ? 401 : 403); }
    const user = await r.json();
    if (user.room && user.room !== id || user.role !== 'author' &&
        !(user.role === 'co_writer' && user.room === id)) return fail(403);
    if ((perUser.get(user.uid) || 0) >= 8) return fail(429);
    const d = await getDoc(id);
    wss.handleUpgrade(req, socket, head, (ws) => {
      const access = watchAccess(ws, user.uid, async () => {
        const response = await check();
        if (!response.ok) throw new Error('Access ended');
        return response.json();
      }, user.role, user.room);
      connect(ws, d, user, access);
    });
  } catch (e) { console.error('upgrade', e.message); fail(500); }
});

function connect(ws, d, user, access) {
  ws.binaryType = 'arraybuffer';
  d.conns.set(ws, new Set());
  perUser.set(user.uid, (perUser.get(user.uid) || 0) + 1);
  ws.uid = user.uid; ws.user = user;
  ws.send(JSON.stringify({ type: 'hello', user, epoch: d.epoch }));   // first: a browser whose document is from an older epoch starts afresh before any sync
  const hello = encoding.createEncoder(); encoding.writeVarUint(hello, MSG_SYNC); sync.writeSyncStep1(hello, d.ydoc); send(ws, encoding.toUint8Array(hello));
  const aw = d.awareness.getStates();
  if (aw.size) { const e = encoding.createEncoder(); encoding.writeVarUint(e, MSG_AWARENESS); encoding.writeVarUint8Array(e, awarenessProtocol.encodeAwarenessUpdate(d.awareness, [...aw.keys()])); send(ws, encoding.toUint8Array(e)); }
  function receive(data, isBinary) {
    try {
      if (!isBinary) {
        const o = JSON.parse(data.toString());
        if (o.type === 'flush') {
          const request = Number.isSafeInteger(o.request) ? o.request : undefined;
          if (o.automatic && !d.writing && !d.dirty.size && d.base.text === d.ytext.toString()) {
            send(ws, JSON.stringify({ type: 'flushed', request }));
          } else {
            (d.flushes ||= new Map()).set(ws, request);
            clearTimeout(d.timer);
            write(d).catch(() => {});
          }
        }
        return;
      }
      const dec = decoding.createDecoder(new Uint8Array(data)); const t = decoding.readVarUint(dec);
      if (t === MSG_SYNC) {
        const enc = encoding.createEncoder(); encoding.writeVarUint(enc, MSG_SYNC);
        const st = sync.readSyncMessage(dec, enc, d.ydoc, ws);
        if (encoding.length(enc) > 1) send(ws, encoding.toUint8Array(enc));
        ws.lastType = st;
      } else if (t === MSG_AWARENESS) {
        const upd = decoding.readVarUint8Array(dec);
        awarenessProtocol.applyAwarenessUpdate(d.awareness, upd, ws);
        // remember which awareness clients belong to this socket, to drop them when it closes
        const dd = decoding.createDecoder(upd); const n = decoding.readVarUint(dd);
        for (let i = 0; i < n; i++) { const cid = decoding.readVarUint(dd); decoding.readVarUint(dd); const st = decoding.readVarString(dd); if (st !== 'null') d.conns.get(ws).add(cid); }
      }
    } catch (e) { console.error('msg', e.message); }
  }
  if (user.room) receiveDraft(ws, access, receive);
  else ws.on('message', receive);
  ws.on('close', () => {
    const ids = d.conns.get(ws); d.conns.delete(ws);
    perUser.set(user.uid, Math.max(0, (perUser.get(user.uid) || 1) - 1));
    if (ids && ids.size) awarenessProtocol.removeAwarenessStates(d.awareness, [...ids], null);
    if (!d.conns.size) { clearTimeout(d.timer); write(d).catch(() => {}); }   // dropped inside write() once saved; retried with backoff if it fails
  });
}
server.listen(PORT, '127.0.0.1', () => console.log(`collab on 127.0.0.1:${PORT} -> ${PY}`));
process.on('SIGTERM', async () => {
  for (let i = 0; i < 5; i++) {   // the Python service keeps answering while it stops us; try a few times
    let bad = false;
    for (const d of docs.values()) { clearTimeout(d.timer); await write(d).catch(() => { bad = true; }); }
    if (!bad) break;
    await new Promise((r) => setTimeout(r, 800));
  }
  process.exit(0);
});
