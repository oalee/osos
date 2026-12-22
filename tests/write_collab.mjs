import assert from 'node:assert/strict';
import * as Y from 'yjs';
import { Awareness, encodeAwarenessUpdate, removeAwarenessStates } from 'y-protocols/awareness';
import { Schema } from '@tiptap/pm/model';
import { EditorState } from '@tiptap/pm/state';
import { receivePresence } from '../editor/collab/presence.mjs';
import { drawCarets } from '../editor/src/rich-carets.js';
import { mappedQuote, quotePlugin, quoteRange } from '../editor/src/thread-quotes.js';
import { addCommentMark } from '../editor/src/critic.js';
import { reviewRows } from '../editor/src/review-list.mjs';

const a = new Y.Doc(), b = new Y.Doc(), relay = new Y.Doc();
const alice = new Awareness(a), bob = new Awareness(b), hub = new Awareness(relay);
const first = { user: { name: 'Elm', color: '#123456' } };
const second = { user: { name: 'Oak', color: '#234567' } };
const room = { awareness:hub, conns:new Map([[first,new Set()], [second,new Set()]]) };
const selection = { head:{ tname:'t', assoc:-1 }, anchor:{ tname:'t', assoc:0 } };
alice.setLocalState({ user:{name:'Wrong',color:'red'}, cursor:selection });
receivePresence(room,first,encodeAwarenessUpdate(alice,[a.clientID]));
const peer = () => hub.getStates().get(a.clientID);
assert.deepEqual(peer(),{ user:{ ...first.user,colorLight:'#12345633' }, cursor:selection });
alice.setLocalState(null);
receivePresence(room,second,encodeAwarenessUpdate(alice,[a.clientID]));
assert.ok(peer());
bob.setLocalState({user:{}});
receivePresence(room,second,encodeAwarenessUpdate(bob,[b.clientID]));
assert.equal(hub.getStates().get(b.clientID).user.name,'Oak');
removeAwarenessStates(hub,[...room.conns.get(first)],'disconnect');
assert.equal(peer(),undefined);
for (const obj of [alice,bob,hub,a,b,relay]) obj.destroy();

const painted = [], ends = [];
const range = {setStart:(n,p)=>ends.push(p), setEnd:(n,p)=>ends.push(p),
  getClientRects:()=>[0,20].map(n=>({left:35,top:40+n,width:24,height:18}))};
drawCarets([{anchor:15,pos:4,...first.user}], {
  domAtPos:pos=>({node:null,offset:pos}), dom:{ownerDocument:{createRange:()=>range}},
  coordsAtPos:()=>({left:35,top:40,bottom:58})}, {append:node=>painted.push(node)}, {left:20,top:20,right:155},
  (tag,attrs,child)=>({tag,attrs,child}));
assert.deepEqual(ends,[4,15]);
assert.equal(painted.length,3);
assert.match(painted[1].attrs.style,/left:15px;top:40px;width:24px/);
assert.equal(painted[2].child.child,'Elm');
assert.ok(painted.every(n=>n.attrs['aria-hidden']==='true' && n.attrs.style.includes('#123456')));

const schema = new Schema({nodes:{doc:{content:'paragraph+'},paragraph:{content:'text*'},text:{}},marks:{strong:{}}});
const p = schema.node('paragraph',null,[schema.text('Blue '),schema.text('river',[schema.mark('strong')])]);
const plugin = quotePlugin();
let state = EditorState.create({doc:schema.node('doc',null,[p]),plugins:[plugin]});
const discussion = { paragraphs:[{anchor:'p-intro-1',text:'Blue river'}],
  threads:[{id:'one',author:'Elm',text:'Question',quote:'ue riv',anchor:'p-intro-1',state:'open',replies:[]}] };
const update = tr => { state = state.apply(tr); };
const ranges = () => plugin.getState(state).find().map(m=>[m.from,m.to]);
assert.deepEqual(quoteRange(p,1,'ue riv'),{from:3,to:9});
update(state.tr.setMeta('discussion',discussion));
assert.deepEqual(ranges(),[[3,9]]);
update(state.tr.insertText('A ',1));
assert.deepEqual(ranges(),[[5,11]]);
update(state.tr.insertText('-green',7));
assert.deepEqual(ranges(),[[5,17]]);
discussion.paragraphs[0].text = state.doc.textContent;
discussion.threads[0].match = 'fuzzy';
update(state.tr.setMeta('discussion',discussion));
assert.deepEqual(mappedQuote(state,'one'),{from:5,to:17});
assert.equal(addCommentMark('Same Same','Same','','c12345'),null);
assert.equal(addCommentMark('Same Same','Same','Same ','c12345'),'Same {==Same==}{>>c12345<<}');
const suggestion = {id:'two',author:'Oak',kind:'suggestion',status:'open',new:'River',messages:[],suggestion_reason:'Name'};
discussion.threads.push({...discussion.threads[0],inline:true});
let rows = reviewRows([suggestion],discussion);
assert.equal(rows.length,2);
assert.equal(rows[0].message,'Name');
assert.equal(rows[1].paragraph.text,'A Blue-green river');
discussion.threads[0].state='resolved';
update(state.tr.setMeta('discussion',discussion));
assert.deepEqual(ranges(),[]);
assert.equal(mappedQuote(state,'one'),null);
assert.deepEqual(reviewRows([{...suggestion,status:'accepted'}],discussion),[]);
