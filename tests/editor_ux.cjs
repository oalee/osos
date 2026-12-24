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
  constructor(tag, attrs = {}, ...children) {
    this.tag = tag;
    this.attrs = attrs;
    this.id = attrs.id;
    this.dataset = {};
    this.style = {};
    this.classList = {contains: name => this.className?.split(' ').includes(name), toggle: noop, add: noop, remove: noop};
    this.className = attrs.class;
    this.isConnected = true;
    this.replaceChildren(...children);
    if (tag === 'select') this.value = this.childNodes.find(x => x.attrs.selected)?.attrs.value;
  }
  setAttribute(k,v) { this.attrs[k] = v; }
  append(...xs) { this.childNodes.push(...xs.flat().filter(x => x != null)); }
  replaceChildren(...xs) { this.childNodes = []; this.append(...xs); }
  set textContent(x) { this.replaceChildren(x); }
  get textContent() { return this.childNodes.map(x => x.textContent ?? x).join(''); }
  addEventListener(event, fn) { this['on'+event] = fn; }
  focus() { document.activeElement = this; }
  click() { return this.attrs.onclick({currentTarget:this}); }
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
  assert.ok(panel.textContent.includes(client.name));
  onState('synced');
  assert.match(panel.textContent,/paper stays unchanged/);
  assert.ok(panel.textContent.includes(client.role === 'author' ? 'Owner' : 'Co-writer'));
  assert.ok(panel.textContent.includes(peer.name));
  onState('offline');
  assert.ok(panel.textContent.includes(client.name));
  assert.ok(!panel.textContent.includes(peer.name));
  onState('synced');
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
  assert.match(history.textContent,/Back to writing.*History could not load.*Try again/);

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
  assert.equal(rows[1].attrs['aria-current'], 'true');
  assert.equal(rows[0].attrs['aria-current'], 'false');
  release({author:'Maple', words:'Latest wording'});
  await Promise.resolve();
  assert.match(detail.textContent,/Earlier wording/);
  assert.doesNotMatch(detail.textContent,/Latest wording/);
  const compare = sidebar.childNodes[0].childNodes.find(x => x.attrs?.class?.includes('compare-open'));
  const calls = [];
  events.api = async path => {
    calls.push(path);
    return {changes:[{}],words:'Two selected saves'};
  };
  compare.click();
  await Promise.resolve();
  const [before, after] = detail.childNodes[0].childNodes.map(label => label.childNodes[1]);
  assert.equal(document.activeElement, before);
  assert.equal(before.attrs['aria-label'], 'Before');
  assert.match(calls[0], /base=b&rev=a$/);
  after.value = 1;
  await after.onchange();
  assert.match(detail.textContent, /Choose two different saves/);
  before.value = 0;
  await before.onchange();
  assert.match(calls[1], /base=a&rev=b$/);
  assert.match(detail.textContent, /Two selected saves/);
  assert.doesNotMatch(detail.textContent, /Restore/);
  history.className = 'pane';
}
function handlers(code, names, overrides = {}) {
  const values = {...scope, ...overrides};
  return new Function(...Object.keys(values), code + '\nreturn {' + names + '};')(...Object.values(values));
}
const deferred = () => {
  let resolve;
  const promise = new Promise(done => {resolve = done;});
  return {resolve, promise};
};
async function paragraphPresence() {
  const peer = {id:'oak', name:'Oak', color:'#234567'};
  const state = {id:'River', view:'rich', me:{handle:'elm'}, presence:[]};
  const awareness = new EventEmitter();
  awareness.getStates = () => new Map([[2, {user:peer}]]);
  const rect = {getBoundingClientRect:()=>({top:10,height:24})};
  $('#pane-rich').className = 'pane on';
  $('#rich-wrap').getBoundingClientRect = rect.getBoundingClientRect;
  const timers = new Map(), reports = [];
  let now = 0, onMessage, paragraph = 0;
  const {startLive, cursorTick} = handlers(
    section('async function startLive(', 'function liveIndicator()') +
    section('function renderPeople()', "$('#people').after") +
    section('function renderBars()', '// ---- toolbar'),
    'startLive, cursorTick', {
      S:state, liveIndicator:noop, myByline:()=>'Elm', initials:name=>name[0],
      rich:{peers:()=>undefined, editor:{view:{dom:{children:[rect,rect]}},
        state:{doc:{childCount:0}, selection:{$head:{index:()=>paragraph}}}}},
      createLive:options=>{
        onMessage = options.onMessage;
        queueMicrotask(()=>options.onState('synced'));
        return {synced:true, awareness};
      },
      setInterval:noop, clearTimeout:key=>timers.delete(key),
      setTimeout:(fn,delay)=>{const key = {fn};timers.set(key,now+delay);return key;},
      api:async (path, data)=>{
        if (path.startsWith('api/collab/auth')) return {};
        reports.push([path,data.para]);
        return {presence:[{...peer,file:state.id,para:1}], threads:[]};
      }, setThreads:noop
    });
  assert.ok(await startLive(state.id));
  assert.equal($('#people').textContent,'O');
  assert.equal($('#bars').textContent,'');
  cursorTick();
  now = 400;
  paragraph = 1;
  cursorTick();
  now = 820; // Relay autosave plus write latency, before the pending cursor poll.
  onMessage({type:'saved'});
  assert.equal(timers.size,1);
  const [[timer, due]] = timers;
  assert.ok(due < 2000, 'Presence poll delayed until ' + due + ' ms');
  now = due;
  timers.delete(timer);
  await timer.fn();
  assert.deepEqual(reports,[['api/presence',1]]);
  assert.equal($('#bars').childNodes[0].className,'pbar');
  assert.equal($('#bars').textContent,peer.name);
  onMessage({type:'saved'});
  assert.equal(timers.size,1, 'A later save still refreshes threads');
}
async function saveAndView() {
  const calls = [], ack = deferred(), connect = deferred();
  const live = {ytext: 'One', pending:false};
  const state = {id:'River',live,view:'rich',saved:'One'};
  const {autosave, switchView, textForSave} = handlers(
    section('function textForSave()', '/** Stops every pending') +
    section('async function switchView(', "document.querySelectorAll('#view-switch"),
    'autosave, switchView, textForSave', {S:state, liveFlush:()=>ack.promise,
      api:async (path, data)=>calls.push(data), getText:()=>state.saved, setDirty:noop, status:noop,
      localStorage:{setItem:(k,v)=>calls.push(v)}, enterView:v=>state.view=v,
      flushSave:async()=>true, startLive:()=>connect.promise});
  const saving = autosave({named:true,message:'For review'});
  state.id = 'Lake';
  ack.resolve(true);
  assert.equal(await saving,false);
  assert.deepEqual(calls,[]);
  state.live = null;
  const switching = switchView('source');
  await Promise.resolve();
  await switchView('rich');
  connect.resolve(true);
  await switching;
  assert.equal(state.view,'rich');
  assert.deepEqual(calls,['source','rich']);
  $('#pane-history').className = 'pane on';
  state.pending = 'Updated by a peer';
  assert.equal(textForSave(),state.pending);
  const {syncRole} = handlers(section('function syncRole()', 'function updateProposeUi()'),
    'syncRole',{S:state,isCopy:()=>state.copy});
  state.me = {role:'reviewer'};
  state.files = [{id:'River'}];
  syncRole();
  assert.ok(state.reviewer && $('#btn-version').hidden);
  state.copy = true;
  syncRole();
  assert.ok(!state.reviewer && !$('#btn-version').hidden);
  assert.ok($('#btn-guest').hidden && $('#btn-files').hidden);
  $('#pane-history').className = 'pane';
}
async function unavailable() {
  const {writingPage} = handlers(writing.slice(writing.indexOf('function writingPage')), 'writingPage',
    {lang:'en', location:{hash:''}, document:{body,getElementById:()=>el('div',{})}});
  writingPage([{...clients[0],id:'sample'}],async()=>{throw Error('offline');},el);
  const page = body.childNodes.at(-1), button = page.childNodes.at(-2).childNodes[0];
  const label = button.textContent;
  await button.click();
  assert.equal(button.textContent,label);
  assert.ok(!button.disabled);
  assert.match(page.textContent,/again to retry/);
}
async function comment(critic) {
  let text = 'Water flows.', sent = 0, success = 0;
  const first = deferred();
  const draft = {id:'c12345',quote:text,el:el('div',{},el('button',{})),ta:el('textarea',{})};
  const state = {id:'River', view:'source',draft, threads:{}};
  const source = {get:()=>text,replace:v=>text=v,view:{state:{selection:{main:{head:1}}}}};
  const {sendDraft, hasDraft} = handlers(section('function hasDraft()', '// resolve / reopen'),
    'sendDraft, hasDraft', {...critic,S:state,source,getText:source.get,th:id=>state.threads[id],
      flushSave:()=>first.promise,renderMargin:noop,status:()=>success++,act:async()=>{sent++;}});
  const send = sendDraft('Check this');
  assert.ok(hasDraft());
  assert.equal(draft.el.childNodes[0].disabled,true);
  await sendDraft('Check this');
  first.resolve(true);
  await send;
  assert.equal(sent,1);
  assert.equal(success,0);
  assert.equal(state.draft,draft);
  assert.equal(draft.el.childNodes[0].disabled,false);
  // A poll delivered the thread when the HTTP response was lost.
  state.threads[draft.id] = {messages:[{text:'Check this'}]};
  await sendDraft('Check this');
  assert.equal(sent,1);
  assert.equal(success,1);
  assert.equal(state.draft,null);
  assert.equal(text,'{==Water flows.==}{>>c12345<<}');
  state.draft = {...draft,marked:false,quote:'Moved'};
  await sendDraft('Another comment');
  assert.ok(state.draft);
  assert.equal(success,1);
}
const {reviewRows, reviewPanel, paperThreads} = handlers(
  fs.readFileSync('editor/src/review-list.mjs', 'utf8').replace(/^import .*$/m, '').replaceAll('export ', ''),
  'reviewRows, reviewPanel, paperThreads', {lang:'en'});

async function review() {
  const state = {me:{}};
  const {reviewRule} = handlers(section('function reviewRule(', 'function openReview('), 'reviewRule',
    {S:state, isCopy:()=>state.copy, isPlain:()=>false});
  assert.match(reviewRule(null), /invited collaborators.*immediately.*Public posts wait for a person/);
  state.copy = true;
  assert.match(reviewRule('River'), /this copy.*saved paper/);
  state.me.account = true;
  assert.match(reviewRule('River'), /Members.*moderator/);
  let closed = 0;
  const {panel, threads, suggestions} = reviewPanel(el, {rule:reviewRule('River'), close:()=>closed++});
  assert.equal(panel.attrs['aria-label'], 'Review');
  assert.equal(panel.attrs['aria-describedby'], 'review-rule');
  const tabs = panel.childNodes.find(x=>x.attrs.role === 'tablist');
  const [first, second] = tabs.childNodes;
  const draft = el('textarea', {});
  draft.value = 'Words in progress';
  threads.append(draft);
  for (const [key,index] of [['ArrowLeft',1],['Home',0],['End',1],['ArrowRight',0]]) {
    let prevented = false;
    tabs.onkeydown({target:index ? first : second,key,preventDefault:()=>prevented=true});
    assert.ok(prevented);
    assert.equal(document.activeElement, tabs.childNodes[index]);
    [threads,suggestions].forEach((pane,i)=>{
      const tab = tabs.childNodes[i];
      assert.equal(tab.attrs['aria-controls'], pane.id);
      assert.equal(tab.id, pane.attrs['aria-labelledby']);
      assert.equal(tab.attrs['aria-selected'], String(i === index));
      assert.equal(tab.tabIndex, i === index ? 0 : -1);
      assert.equal(pane.hidden, i !== index);
    });
  }
  assert.equal(threads.childNodes[0].value, draft.value);
  second.click();
  assert.ok(threads.hidden && !suggestions.hidden);
  first.click();
  const host = el('div', {});
  threads.append(host);
  let tries = 0, selected, jumped;
  const t = {id:'private',state:'open',quote:'Water',text:'Question',anchor:'a',replies:[]};
  paperThreads(el,host,{load:async()=>{
    if (!tries++) throw Error('offline');
    return {paragraphs:[{anchor:'a'}],threads:[t,{...t,inline:true},{...t,state:'resolved'}]};
  },open:id=>selected=id,jump:row=>jumped=row.quote});
  await Promise.resolve();
  assert.match(host.textContent, /Comments could not load/);
  await host.childNodes[0].childNodes.at(-1).click();
  assert.doesNotMatch(host.textContent,/private/);
  const articles = host.childNodes[1].childNodes.filter(x=>x.tag==='article');
  assert.equal(articles.length, 1);
  const [jump, open] = articles[0].childNodes.at(-1).childNodes;
  jump.click();
  open.click();
  assert.equal(jumped, 'Water');
  assert.equal(selected, 'private');
  panel.oncancel({preventDefault:noop});
  assert.equal(closed, 1);
}

async function suggestionDecision() {
  const {decisionForm} = await import('../editor/src/decision.mjs');
  const {el, text} = await import('./review_dom.mjs');
  const state = {...S, me:{handle:'owner'}, reviewer:false, drafts:{}};
  const calls = [];
  const {threadCard} = handlers(section('function threadCard(', 'function legacyCard('), 'threadCard', {
    S:state, decisionForm, el, decide:(...args) => calls.push(args), typeOf:noop, short:x=>x,
    typeTag:noop, avatar:noop, fmtShort:noop, stateChip:noop, withdrawRow:noop, replyBox:noop
  });
  const item = {add:'height'};
  const render = () => threadCard({kind:'suggestion', id:'s', uid:'other', messages:[]}, item, {}).querySelector('form');
  for (const [choice, status] of [['accept','accepted'], ['decline','rejected']]) {
    const form = render();
    assert.deepEqual(form.querySelectorAll('option').map(text), ['Choose a decision','Accept','Decline']);
    form.querySelector('select').value = choice;
    const why = form.querySelector('textarea');
    why.value = ' ';
    await form.requestSubmit();
    assert.equal(calls.length, 0);
    why.value = '  Matches the notes.  ';
    form.oninput();
    await render().requestSubmit();
    assert.deepEqual(calls.pop(), ['s', status, item, 'Matches the notes.']);
  }
  state.reviewer = true;
  assert.equal(render(), undefined);
}

async function batch(critic) {
  const calls = [];
  const threads = Object.fromEntries(['a','b','c','d','e'].map(id=>[id,{id,kind:'suggestion',status:'open',messages:[]}]));
  threads.b.solo = true;
  threads.c.status = 'returned';
  const state = {id:'River',threads,view:'rich',sheet:true,me:{}};
  const entries = () => ['a','b','c','d','a'].map(id=>({id,card:el('div',{})}));
  const {renderMargin} = handlers(section('function renderMargin()', "window.addEventListener('resize'"),
    'renderMargin',{S:state, th:id=>threads[id], WIDE:()=>false, PHONE:()=>true,richEntries:entries,
      reviewRows,lostThreads:()=>[],looseThreads:()=>[],renderBars:noop,renderTypebar:noop,
      decideAll:(result,ids)=>calls.push([result,ids])});
  renderMargin();
  const sheet = $('#sheet-list');
  assert.match(sheet.textContent,/Accept all \(2\)/);
  sheet.childNodes.at(-1).childNodes[0].click();
  assert.deepEqual(calls,[['accepted',['a','d']]]);
  state.reviewer = true;
  renderMargin();
  assert.doesNotMatch(sheet.textContent,/Accept all/);

  // The actual action must use the same set, even if another suggestion
  // appeared or one became ineligible while the reason dialog was open.
  const group = Object.fromEntries(['s1111','s2222','s3333','s4444'].map(id =>
    [id,{id,kind:'suggestion',status:'open',change:'round'}]));
  const marks = Object.keys(group).map(id => '{++A++}{>>'+id+'<<}').join(' ');
  let submit, handled;
  const {decideAll} = handlers(section('async function decideAll(', 'async function decidePlain('),
    'decideAll', {...critic,S:state,th:id=>group[id],getText:()=>marks,isChangeSug:t=>!!t.change,
      decision:require("../editor/decision.json"),askReason:(prompt,fn)=>submit=fn,decideChange:ids=>handled=ids});
  state.reviewer = false;
  await decideAll('rejected',['s1111','s2222','s3333']);
  group.s2222.solo = true;
  group.s3333.status = 'withdrawn';
  await submit('Needs more evidence');
  assert.deepEqual(handled,['s1111']);
}
async function restores() {
  for (const outcome of ['closed','peer','failure','success']) {
    const file = deferred(), state = {id:'River',pending:'Now'};
    let selected = true, applied, saves = 0;
    const {restore} = handlers(section('async function restore(', "$('#btn-history').addEventListener"),
      'restore',{S:state,flushSave:async()=>++saves > 0,api:()=>file.promise,closeHistory:()=>applied=state.pending});
    const button = el('button',{});
    const attempt = restore({hash:'a'},button,()=>selected);
    await Promise.resolve();
    assert.ok(button.disabled);
    if (outcome === 'closed') selected = false;
    if (outcome === 'peer') state.pending = 'Changed by peer';
    file.resolve(outcome === 'failure' ? Promise.reject(Error('offline')) : {text:'Before'});
    await attempt;
    assert.equal(button.disabled,false);
    assert.equal(applied,outcome === 'success' ? 'Before' : undefined);
    assert.equal(saves,outcome === 'success' ? 2 : 1);
  }
}
(async()=>{
  const critic = await import('data:text/javascript,' + encodeURIComponent(fs.readFileSync('editor/src/critic.js','utf8')));
  await unavailable();
  await paragraphPresence();
  await saveAndView();
  await review();
  await suggestionDecision();
  await batch(critic);
  await comment(critic);
  await restores();
  for (const width of [375,1366]) {
    await owner(width);
    room(clients[0],clients[1]);
    room(clients[1],clients[0]);
  }
})().catch(err=>{console.error(err);process.exitCode=1;});
