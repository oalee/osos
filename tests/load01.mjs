// Real ws framing and HTTP upgrades over paired streams. No TCP listener.
import { registerHooks } from 'node:module';
import { pathToFileURL } from 'node:url';
import { Duplex, PassThrough } from 'node:stream';
import { createInterface } from 'node:readline';
import http from 'node:http';
import fs from 'node:fs';

const base = pathToFileURL(process.env.LOAD_MODULES + '/../package.json').href;
registerHooks({resolve(name, context, next) {
  return next(name, /^(ws|yjs|lib0|y-protocols)(\/|$)/.test(name) ?
    {...context, parentURL:base} : context);
}});
const {default: WebSocket} = await import('ws');
const Y = await import('yjs');
const sync = await import('y-protocols/sync');
const enc = await import('lib0/encoding');
const dec = await import('lib0/decoding');
const input = createInterface({input:process.stdin})[Symbol.asyncIterator]();
const {room, cookies} = JSON.parse((await input.next()).value);
let relay;
http.Server.prototype.listen = function () { relay = this; };
process.env.SECRET_FILE = 'synthetic';
process.env.PY = 'http://127.0.0.1:0';
const read = fs.readFileSync;
fs.readFileSync = (file, ...args) => file === 'synthetic' ? 'fixture' : read(file, ...args);
global.fetch = async (url, opts) => {
  console.log(JSON.stringify({url, cookie:opts.headers.cookie, body:opts.body}));
  const reply = JSON.parse((await input.next()).value);
  return Response.json(reply);
};
await import('../editor/collab/server.mjs');
function pair() {
  const a = new PassThrough(), b = new PassThrough();
  const client = Duplex.from({readable:a, writable:b});
  relay.emit('connection', Duplex.from({readable:b, writable:a}));
  return client;
}
const started = performance.now();
const markers = cookies.map((_, i) => '[' + i + ']');
const clients = cookies.map(cookie => {
  const ws = new WebSocket('ws://127.0.0.1:0/ws?id=' + encodeURIComponent(room),
    {headers:{Cookie:cookie}, createConnection:pair});
  const doc = new Y.Doc(), text = doc.getText('t');
  const ready = Promise.withResolvers(), saved = Promise.withResolvers();
  function frame(write) {
    const out = enc.createEncoder();
    enc.writeVarUint(out, 0);
    write(out);
    if (enc.length(out) > 1) ws.send(enc.toUint8Array(out));
  }
  ws.on('open', () => frame(out => sync.writeSyncStep1(out, doc)));
  ws.on('message', (data, binary) => {
    if (!binary) {
      if (JSON.parse(data).type === 'saved') saved.resolve();
      return;
    }
    const reader = dec.createDecoder(data);
    if (dec.readVarUint(reader) !== 0) return;
    frame(out => {
      if (sync.readSyncMessage(reader, out, doc, ws) === sync.messageYjsSyncStep2)
        ready.resolve(performance.now()-started);
    });
  });
  doc.on('update', (change, origin) => {
    if (origin !== ws) frame(out => sync.writeUpdate(out, change));
  });
  return {ready, saved, text};
});
setTimeout(() => process.exit(2), 15000);
const joins = await Promise.all(clients.map(c => c.ready.promise));
const edit = performance.now();
const convergence = clients.map(({text}) => new Promise(resolve => {
  text.observe(() => {
    if (markers.every(m => text.toString().includes(m))) resolve(performance.now()-edit);
  });
}));
clients.forEach(({text}, i) => text.insert(0, markers[i]));
const syncs = await Promise.all(convergence);
await Promise.all(clients.map(c => c.saved.promise));
if (new Set(clients.map(c => c.text.toString())).size !== 1) throw Error('divergent');
console.log(JSON.stringify({joins, syncs, saved:performance.now()-edit, text:clients[0].text.toString()}));
process.exit(0);
