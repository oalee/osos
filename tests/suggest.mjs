// Exercise the transaction layer without a browser or websocket.
import assert from 'node:assert/strict';
import { Schema } from '@tiptap/pm/model';
import { EditorState, TextSelection } from '@tiptap/pm/state';
import { MarkdownSerializer } from 'prosemirror-markdown';
import * as Y from 'yjs';
import { suggestionMode, liveMarkdown } from '../editor/src/suggest.js';
import { collectItems, resolveSuggestion } from '../editor/src/rich.js';
import { findCritic } from '../editor/src/critic.js';

const schema = new Schema({
  nodes: {
    doc: {content:'paragraph+'}, paragraph: {content:'inline*'},
    commentPoint: {inline:true, group:'inline', attrs:{text:{}}},
    text: {group:'inline'}
  },
  marks: {suggestAdd:{}, suggestDel:{}, comment:{}}
});
const serializer = new MarkdownSerializer({
  paragraph(s,n) { s.renderInline(n); s.closeBlock(n); },
  text(s,n) { s.text(n.text); },
  commentPoint(s,n) { s.write('{>>'+n.attrs.text+'<<}'); }
}, {suggestAdd:{open:'{++',close:'++}'}, suggestDel:{open:'{--',close:'--}'}});
function fixture(shared) {
  const view = {props:{dispatchTransaction(tr) { view.state = view.state.apply(tr); if(tr.docChanged) view.update(); }},
    setProps(p) { Object.assign(view.props,p); }, dispatch(tr) { view.props.dispatchTransaction(tr); },
    on(_,fn) { view.update = fn; }, get schema() { return schema; }};
  view.view = view;
  const mode = suggestionMode(() => true,collectItems,()=>false,()=>{view.blocked=true;});
  mode.bind(view);
  function load(text) {
    const nodes = [];
    let at = 0;
    for(const i of findCritic(text)) {
      if(i.start > at) nodes.push(schema.text(text.slice(at,i.start)));
      if(i.type === 'cmt') nodes.push(schema.nodes.commentPoint.create({text:i.comments[0]}));
      if(i.type === 'sub' || i.type === 'del') nodes.push(schema.text(i.old || i.text,[schema.marks.suggestDel.create()]));
      if(i.type === 'sub' || i.type === 'add') nodes.push(schema.text(i.new || i.text,[schema.marks.suggestAdd.create()]));
      at = i.end;
    }
    if(at < text.length) nodes.push(schema.text(text.slice(at)));
    view.state = EditorState.create({doc:schema.node('doc',null,[schema.node('paragraph',null,nodes)])});
  }
  load(shared.toString());
  view.commit = () => serializer.serialize(view.state.doc).replace(/\{--(.*?)--\}\{\+\+(.*?)\+\+\}/g,'{~~$1~>$2~~}');
  liveMarkdown(view,load,view.commit,()=>{})(shared);
  view.select = (a,b=a) => view.dispatch(view.state.tr.setSelection(TextSelection.create(view.state.doc,a,b)));
  view.type = text => view.dispatch(view.state.tr.insertText(text));
  view.key = key => mode.plugin.props.handleKeyDown(view,{key});
  view.paste = text => mode.plugin.props.handlePaste(view,{clipboardData:{getData:()=>text}});
  return view;
}
const x = new Y.Doc(), y = new Y.Doc();
x.getText('t').insert(0,'Old words 👋🏽');
const sync = (u,v) => Y.applyUpdate(v,Y.encodeStateAsUpdate(u,Y.encodeStateVector(v)));
sync(x,y);
const a = fixture(x.getText('t')), b = fixture(y.getText('t'));
a.select(1,4);
for(const c of 'New') a.type(c);
assert.match(a.commit(),/^\{~~Old~>New~~\}\{>>s/);
b.select(1+'Old words 👋🏽'.length);
b.key('Backspace');
sync(x,y); sync(y,x);
assert.equal(a.commit(), b.commit());
assert.match(a.commit(),/\{--👋🏽--\}/);
a.select(9);
a.paste('some ');
assert.match(a.commit(),/\{\+\+some \+\+\}/);
const marked = a.commit(), markedNode = a.state.doc.firstChild;
const r = fixture(x.getText('t'));
assert.equal(r.commit(),a.commit());
const items = collectItems(r);
assert.equal(items.length,3);
assert(items.every(i=>i.id));
r.select(2);
r.type('bad');
assert(r.blocked);
for(const i of items.reverse()) resolveSuggestion(r,i,i.del === 'Old' ? 'accept':'reject');
assert.equal(r.commit(),'New words 👋🏽');

// Reconcile a normalized Rich paragraph back into the original Markdown bytes.
import { splitFront, protect, splitBlocks, reconcile, joinPieces, expand } from '../editor/src/docmodel.js';
const source = '---\ntitle: Fixture\n---\n\n#   Title\n\nOld words 👋🏽\n\n\n*   untouched  math $x$\n\n```js\n{++literal++}\n```\n';
const { front, body } = splitFront(source);
const p = protect(body);
const base = splitBlocks(p.pre,p.html);
base.N = base.blocks.map(b=>b.body);
base.N[0] = '# Title';
const render = value => {
  const N = [...base.N];
  N[1] = value;
  return front + expand(joinPieces(base.prefix,reconcile(base,N)),p.raws);
};
assert.equal(render(base.N[1]),source);
assert.equal(render(marked),source.replace('Old words 👋🏽',marked));
assert.equal(render(r.commit()),source.replace('Old','New'));
const c = fixture(new Y.Doc().getText('t'));
c.type('abc');
c.key('Backspace');
assert.match(c.commit(),/^\{\+\+ab\+\+\}/);
c.key('Backspace');
c.key('Backspace');
assert.equal(c.commit(),'');

import { trackOwners } from '../editor/collab/owners.mjs';
const relay = new Y.Doc(), t = relay.getText('t');
t.insert(0,'{++existing++}{>>s0000<<}');
const owners = trackOwners(t);
relay.transact(()=>t.insert(0,'{++first++}{>>s1111<<}'),{uid:'a'});
relay.transact(()=>t.insert(t.length,'{--second--}{>>s2222<<}'),{uid:'b'});
assert.deepEqual(Object.fromEntries(owners),{s1111:'a',s2222:'b'});
relay.transact(()=>t.delete(0,'{++first++}{>>s1111<<}'.length),{uid:'a'});
assert.deepEqual(Object.fromEntries(owners),{s2222:'b'});

import { paragraphChanges } from '../editor/src/suggest.js';
const two = schema.node('doc',null,[markedNode,c.state.doc.firstChild]);
const multi = fixture(new Y.Doc().getText('t'));
multi.state = EditorState.create({doc:two});
multi.select(two.content.size - 1);
multi.type('Separate');
const changes = collectItems(multi);
assert.equal(changes.length,4);
const group = paragraphChanges(multi,changes,changes[1]);
assert.deepEqual(group,changes.slice(0,3));
for (const item of group.reverse()) resolveSuggestion(multi,item,'reject');
assert.equal(collectItems(multi).length,1);
assert.equal(multi.state.doc.firstChild.textContent,'Old words 👋🏽');
