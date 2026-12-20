// Exercise the editor's controls with a small DOM adapter. No browser, sockets or files of user data.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const { EventEmitter } = require('node:events');
const clients = JSON.parse(fs.readFileSync(0, 'utf8'));
const main = fs.readFileSync('editor/src/main.js', 'utf8');
const writing = fs.readFileSync('editor/src/writing.js', 'utf8');
const section = (start, end) => {
  const i = main.indexOf(start), j = main.indexOf(end, i);
  assert.ok(i >= 0 && j > i);
  return main.slice(i, j);
};
const ui = (s, ...values) => typeof s === 'string' ? s : String.raw(s, ...values);
const noop = () => {};
class Element {
  constructor(tag, attrs, ...children) {
    this.tag = tag;
    this.attrs = attrs;
    this.dataset = {};
    this.classList = {contains: name => this.className?.split(' ').includes(name), toggle: noop, add: noop, remove: noop};
    this.className = attrs.class;
    this.isConnected = true;
    this.replaceChildren(...children);
  }
  setAttribute(k,v) { this.attrs[k] = v; }
  append(...xs) { this.childNodes.push(...xs.flat().filter(x => x != null)); }
  replaceChildren(...xs) { this.childNodes = []; this.append(...xs); }
  set textContent(x) { this.replaceChildren(x); }
  get textContent() { return this.childNodes.map(x => x.textContent ?? x).join(''); }
  addEventListener(event, fn) { this['on'+event] = fn; }
  focus() { document.activeElement = this; }
  click() { return this.attrs.onclick(); }
  getClientRects() { return [1]; }
  querySelectorAll() { return this.childNodes.filter(x => x.tag === 'button'); }
  showModal() { this.open = true; }
  close() { this.open = false; this.onclose(); }
  remove() { this.isConnected = false; }
}
const el = (...args) => new Element(...args);
const body = el('body', {}), document = {body, querySelectorAll: () => []};
const nodes = new Map();
const $ = key => {
  if (!nodes.has(key)) nodes.set(key, el('div', {}));
  return nodes.get(key);
};
const window = {addEventListener(k,f){this[k]=f;}, removeEventListener(k){delete this[k];}};
const rich = {editor:{commands:{focus:noop}}, setSuggesting(value){this.suggesting=value;}};
const S = {id:'River', me:{}, view:'rich', suggesting:false, highlight:[], threads:{}};
const PHONE = () => window.innerWidth === 375;
const events = {};
const scope = {el, document, window, $, S, rich, PHONE, ui, isCopy:()=>false, commentPaper:()=>false,
  isPaper:()=>false, renderPanel:noop, renderTip:noop, toast:noop, startComment:noop,
  openChanges:noop, raiseMenu:noop, confirm:()=>false, wsUrl:noop, reviewCards:()=>events.review=true,
  createSource:()=>({view:{contentDOM:el('div',{}), destroy:noop},bind:noop}),
  createLive:options=>{events.options=options;return events.live;},
  getText:()=> 'Current text', showPane:noop, closeSheet:noop,
  api:path=>events.api(path), isVersion:c=>c.change === 'version', saveWord:c=>c.subject,
  penName:name=>name, roleTag:noop, fmtDate:()=>'', BROUGHT_IN:'Original', workSlug:noop,
  plainChanges:d=>d.words};
const functions = [
  writing.slice(writing.indexOf('function openRoom')),
  section('let modalOpener;', 'function updateToolbar'),
  section('function setSuggesting(', '// ---- views'),
  section('function renderRevbar()', 'function showSince'),
  section('async function openHistory()', 'async function restore('),
  'return {openRoom, buildToolbar, renderRevbar, showModal, openHistory};'
];
const app = new Function(...Object.keys(scope), functions.join('\n'))(...Object.values(scope));
function room(client, peer) {
  const awareness = new EventEmitter();
  const states = new Map([[1,{user:client}],[2,{user:peer}]]);
  awareness.getStates = () => states;
  let flushed = false;
  events.live = {awareness,ydoc:{clientID:1},flush:()=>flushed=true,destroy:noop};
  app.openRoom(client,client,el);
  const panel = body.childNodes.at(-1), {onState, onSave} = events.options;
  const close = panel.childNodes[0].childNodes[1];
  onState('synced');
  assert.match(panel.textContent,/paper stays unchanged/);
  assert.ok(panel.textContent.includes(client.role === 'author' ? 'Owner' : 'Co-writer'));
  assert.ok(panel.textContent.includes(peer.name));
  states.delete(2);
  awareness.emit('change');
  assert.ok(!panel.textContent.includes(peer.name));
  events.live.pending = true;
  onSave('saving');
  assert.match(panel.textContent,/Saving/);
  onState('offline');
  assert.match(panel.textContent,/Keep this page open/);
  onState('synced');
  assert.ok(!panel.textContent.includes('Draft saved'));
  onSave('retry');
  close.attrs.onclick();
  assert.ok(panel.open);
  const e = {preventDefault(){this.prevented=true;},stopPropagation:noop};
  window.beforeunload(e);
  assert.ok(e.prevented);
  panel.onkeydown({...e,key:'s',ctrlKey:true});
  assert.ok(flushed);
  events.live.pending = false;
  onSave('saved');
  assert.match(panel.textContent,/Draft saved/);
  close.attrs.onclick();
  assert.ok(!panel.open && !window.beforeunload);
}
async function owner(width) {
  window.innerWidth = width;
  S.reviewer = false;
  S.suggesting = false;
  app.buildToolbar();
  const [mode, comment] = $('#toolbar').childNodes;
  assert.equal(comment.textContent,'Comment');
  assert.ok(comment.attrs['aria-keyshortcuts'].includes('Control+Alt+M'));
  assert.equal(mode.childNodes[0].attrs['aria-pressed'],'true');
  mode.childNodes[1].attrs.onclick();
  assert.ok(S.suggesting && rich.suggesting);
  S.threads = {a:{kind:'suggestion',status:'open'}, b:{kind:'suggestion',status:'open'}};
  app.renderRevbar();
  const bar = $('#revbar');
  assert.equal(bar.textContent.includes('Accept all'), width !== 375);
  bar.childNodes.find(x=>x.attrs?.class?.includes('review-open')).attrs.onclick();
  assert.ok(events.review);
  events.review = false;
  S.reviewer = true;
  app.buildToolbar();
  app.renderRevbar();
  assert.ok(!bar.textContent.includes('Accept all'));
  assert.ok(!$('#toolbar').textContent.includes('Editing'));
  const opener = el('button', {}), button = el('button', {});
  opener.focus();
  const dialog = el('div',{class:'modal more'},button);
  app.showModal(dialog);
  assert.equal(document.activeElement,button);
  dialog.onkeydown({key:'Escape',preventDefault:noop});
  assert.equal(document.activeElement,opener);
  const history = $('#pane-history');
  events.api = async () => { throw Error('offline'); };
  await app.openHistory();
  assert.match(history.textContent,/Back to writing.*History could not load/);

  // Two revisions selected in quick succession. A slow response for the
  // first save must not overwrite the second selection.
  S.reviewer = false;
  let release;
  events.api = path => {
    if (path.startsWith('api/history')) {
      history.className = 'pane on';
      return {commits:[{change:'version',subject:'For review',hash:'a'}, {subject:'Earlier save',hash:'b'}]};
    }
    if (path.endsWith('rev=a')) return new Promise(resolve => { release = resolve; });
    assert.ok(path.endsWith('rev=b'));
    return {author:'Maple',words:'Earlier wording'};
  };
  await app.openHistory();
  assert.match(history.textContent,/Versions.*For review.*Saves.*Earlier save/);
  const [sidebar, detail] = history.childNodes[0].childNodes;
  const rows = sidebar.childNodes.at(-1).querySelectorAll('button');
  await rows[1].click();
  release({author:'Maple', words:'Latest wording'});
  await Promise.resolve();
  assert.match(detail.textContent,/Earlier wording/);
  assert.doesNotMatch(detail.textContent,/Latest wording/);
  history.className = 'pane';
}
(async()=>{
  for (const width of [375,1366]) {
    await owner(width);
    room(clients[0],clients[1]);
    room(clients[1],clients[0]);
  }
})().catch(err=>{console.error(err);process.exitCode=1;});
