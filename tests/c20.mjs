import assert from 'node:assert/strict';
import { EventEmitter } from 'node:events';
import { Schema } from '@tiptap/pm/model';
import { EditorState, TextSelection } from '@tiptap/pm/state';
import * as Y from 'yjs';
import { Awareness, applyAwarenessUpdate, encodeAwarenessUpdate, removeAwarenessStates } from 'y-protocols/awareness';
import { positions, carets, drawCarets } from '../editor/src/rich-carets.js';
import { liveMarkdown } from '../editor/src/suggest.js';
import { splitBlocks, splitFront } from '../editor/src/docmodel.js';

const schema = new Schema({ nodes: {
  doc: {content:'paragraph+'}, paragraph: {content:'text*'}, text: {}
}, marks:{strong:{}} });
const prefix = '---\ntitle: repeated\n---\n\n';
const line = 'Bird 🐣 **blue** here.';
const source = prefix + line + '\n\n' + line;
function fixture(name, origin) {
  const d = new Y.Doc(), t = d.getText('t'), a = new Awareness(d);
  a.setLocalStateField('user', {name, color:'#456789'});
  if (origin) Y.applyUpdate(d, Y.encodeStateAsUpdate(origin.d));
  else t.insert(0,source);
  const editor = new EventEmitter();
  let model;
  function load(text) {
    const {front, body} = splitFront(text);
    model = {front, ok:true, raws:[], ...splitBlocks(body, body)};
    const nodes = model.blocks.map(({body}) => schema.node('paragraph', null,
      body.split('**').map((part,i) => schema.text(part, i%2 ? [schema.mark('strong')] : []))));
    editor.state = EditorState.create({doc:schema.node('doc',null,nodes)});
  }
  load(source);
  editor.view = { dispatch(tr) {
    editor.state = editor.state.apply(tr);
    editor.emit('selectionUpdate');
  }};
  const sync = liveMarkdown(editor, load, () => model.front + model.prefix +
    model.blocks.map(b=>b.body+b.trail).join(''), () => {});
  sync(t, () => positions(editor.state.doc, model));
  let redraws = 0;
  const c = carets(editor, () => model, t, a, () => redraws++);
  function select(index, offset) {
    const pos = (index ? editor.state.doc.firstChild.nodeSize : 0) + 1 + offset;
    editor.view.dispatch(editor.state.tr.setSelection(TextSelection.create(editor.state.doc,pos)));
  }
  return {d,t,a,c,select,editor, redraws:()=>redraws, close() { c.destroy(); sync(null); a.destroy(); d.destroy(); }};
}
async function run() {
  const x = fixture('Elm'), y = fixture('Oak',x), viewer = fixture('Pine',x);
  try {
    x.select(0,9); y.select(1,15);
    await Promise.resolve();
    for (const {a,d} of [x,y]) applyAwarenessUpdate(viewer.a,encodeAwarenessUpdate(a,[d.clientID]),'relay');
    const before = viewer.c.peers().map(p=>p.pos);
    assert.deepEqual(before,[10,16+x.editor.state.doc.firstChild.nodeSize]);
    // No fresh awareness message. Two insertions in one transaction
    // straddle the first cursor and both precede the second.
    viewer.d.transact(()=>{
      viewer.t.insert(source.lastIndexOf('here'), 'over ');
      viewer.t.insert(prefix.length, 'Two ');
    });
    assert.deepEqual(viewer.c.peers().map(p=>p.pos),[before[0]+4,before[1]+9]);
    for (const peer of [x,y]) Y.applyUpdate(peer.d,Y.encodeStateAsUpdate(viewer.d));
    assert.deepEqual([x,y].map(p=>p.editor.state.selection.head),[before[0]+4,before[1]+9]);
    const painted = [];
    drawCarets(viewer.c.peers(), {coordsAtPos: pos => ({left:pos+50, top:30, bottom:47})},
      {append: node => painted.push(node)}, {left:50, top:12},
      (tag, attrs, child) => ({tag, attrs, child}));
    assert.deepEqual(painted.map(node=>node.child.child), ['Elm','Oak']);
    assert.ok(painted[0].attrs.style.startsWith('left:14px;top:18px;height:17px;'));
    assert.ok(painted[1].attrs.style.startsWith('left:45px;'));
    const n = viewer.redraws();
    removeAwarenessStates(viewer.a,[x.d.clientID],'socket');
    assert.deepEqual(viewer.c.peers().map(p=>p.name),['Oak']);
    removeAwarenessStates(viewer.a,[y.d.clientID],'socket');
    assert.deepEqual(viewer.c.peers(),[]);
    assert.equal(viewer.redraws(),n+2);
    assert.equal(viewer.t.toString(),prefix+'Two '+line+'\n\n'+line.replace('here','over here'));
  } finally { x.close(); y.close(); viewer.close(); }
}
run().catch(e=>{ console.error(e); process.exitCode=1; });
