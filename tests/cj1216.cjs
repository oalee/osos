// Real relay, browser provider and Yjs. Replace only transport, listener and disk.
const assert = require('node:assert/strict');
const { EventEmitter } = require('node:events');
const { createRequire } = require('node:module');
const { resolve } = require('node:path');
const editor = createRequire(resolve('editor/package.json'));
const { buildSync } = editor('esbuild');
const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
async function until(condition) {
  for (let i = 0; i < 250; i++) {
    if (condition()) return;
    await delay(10);
  }
  throw Error('Timed out waiting for ' + condition);
}
const room = 'First/.writing/sample';
const listener = new EventEmitter();
listener.listen = () => {};
const peers = new Map();
let granted = true, disk = 'Birds', revision = 0, stall, failWrite = false;
async function python(url, options) {
  const request = new URL(url);
  const uid = options.headers.cookie;
  const response = data => ({ok:true, json:async () => data});
  switch (request.pathname) {
    case '/api/collab/auth':
      assert.equal(request.searchParams.get('id'), room);
      if (!granted && uid === 'pine') return {ok:false,status:403,text:async () => ''};
      return response({uid, name:uid, role:uid === 'pine' ? 'co_writer' : 'author',room});
    case '/api/collab/load': return response({text:disk, version:String(revision)});
    case '/api/collab/disk': return response({changed:false});
    case '/api/collab/write': {
      const row = JSON.parse(options.body);
      assert.equal(row.id, room);
      assert.equal(row.base_version, String(revision));
      if (stall) { const barrier = stall; stall = null; await barrier; }
      if (failWrite) {
        failWrite = false;
        return {ok:false, status:503, json:async () => ({error:'Simulated write failure'})};
      }
      disk = row.text;
      return response({text:disk, version:String(++revision)});
    }
    default: throw Error('Unexpected request');
  }
}
class WebSocketServer {
  handleUpgrade(req, client, head, connect) {
    const ws = new EventEmitter();
    ws.readyState = client.readyState = 1;
    ws.pause = ws.resume = () => {};
    ws.terminate = () => client.close();
    ws.send = data => queueMicrotask(() => client.onmessage({data}));
    client.server = ws;
    client.onopen();
    connect(ws);
  }
}
class Socket {
  constructor(uid) {
    peers.set(uid, this);
    this.readyState = 0;
    queueMicrotask(() => listener.emit('upgrade',
      {url:'/ws?id=' + encodeURIComponent(room),headers:{cookie:uid,host:'fixture.invalid'}},this,null));
  }
  send(data) { this.server.emit('message', data, typeof data !== 'string'); }
  close() {
    if (this.readyState === 3) return;
    this.readyState = this.server.readyState = 3;
    this.server.emit('close');
    this.onclose();
  }
}
function load(entry) {
  const output = buildSync({entryPoints:[entry], bundle:true, write:false,
    packages:'external', platform:'node', format:'cjs'}).outputFiles[0].text;
  const mod = {exports:{}};
  const mocks = { ws:{WebSocketServer}, 'node:http':{createServer:() => listener},
    'node:fs':{readFileSync:() => 'fixture'} };
  const run = new Function('module','require','process','fetch','WebSocket',output);
  run(mod, key => mocks[key] || editor(key), {env:{WRITE_MS:20},on(){}}, python, Socket);
  return mod.exports;
}
async function run() {
  load('editor/collab/server.mjs');
  const {createLive} = load('editor/src/live.js');
  const reports = [];
  const connect = name => createLive({id:room,url:name,user:{name,color:'#234567'},
    onSave:state => { if (name === 'pine') reports.push(state); }});
  const a = connect('elm'), b = connect('pine');
  await until(() => a.synced && b.synced);
  assert.equal(b.ytext.toString(), 'Birds');
  b.disconnect();
  b.ytext.insert(5, ' sing.');
  assert.ok(b.pending);
  assert.equal(await b.flush(), false);
  assert.ok(!reports.includes('saved'));
  a.ytext.insert(0, 'Two ');
  await until(() => b.synced && disk === 'Two Birds sing.');
  assert.equal(a.ytext.toString(), disk);
  assert.equal(b.ytext.toString(), disk);
  await until(() => !b.pending);
  assert.equal(reports.at(-1), 'saved');

  // A delayed write, a newer keystroke and two flushes must not report
  // success for the wrong snapshot, even after another writer's broadcast.
  let release;
  stall = new Promise(done => { release = done; });
  b.ytext.insert(0, 'More ');
  const first = b.flush();
  await until(() => !stall);
  b.ytext.insert(0, 'Even ');
  const second = b.flush();
  assert.equal(await first, false);
  await delay(50);
  assert.ok(b.pending);
  assert.equal(reports.at(-1), 'saving');
  release();
  assert.equal(await second, true);
  assert.equal(disk, 'Even More Two Birds sing.');
  assert.equal(reports.at(-1), 'saved');

  failWrite = true;
  b.ytext.insert(0, 'Listen! ');
  assert.equal(await b.flush(), false);
  assert.ok(b.pending);
  assert.equal(reports.at(-1), 'retry');
  assert.equal(await b.flush(), true);
  assert.equal(b.pending, false);
  assert.equal(disk, 'Listen! Even More Two Birds sing.');
  await delay(1100); // periodic recheck must keep a current co-writer connected
  assert.ok(b.synced);
  granted = false;
  b.ytext.insert(0, 'Denied ');
  await until(() => !b.connected);
  assert.equal(a.ytext.toString(), 'Listen! Even More Two Birds sing.');
  assert.equal(disk, a.ytext.toString());
  b.destroy();
  a.destroy();
  await delay(50);
}
run().catch(error => { console.error(error); process.exit(1); });
