// All calls stay in this document. The real editor bundle handles the jump,
// places the cursor and opens Comment at the current selection.
const shared = 'Paper/sample.md', current = owner ? shared : 'Copy/sample.md';
const text = '# Heading\n\nAlpha and beta.\n\nThe other paragraph is here.\n';
const me = { role: owner ? 'author' : 'reviewer', id:'fixture', handle:'sample', name:'Blue Lake',
  roots:['Paper'], projects:{}, publish:[], features:{issue_lists:true,paragraph_comments:true},
  comment_papers:[shared], paper_work:{[shared]:'study'},
  proposals:owner ? null : {kind:'paper',copy:'Copy',slug:'study',of:'Paper',doc:'sample.md'} };
const row = { id:'one', author:'Green Lake', text:'Question on the paragraph', kind:'question',
  quote:'The other paragraph is here.', anchor:'p-intro-2',state:'open',time:'2026-01-01',replies:[] };
const calls = [];
window.fetch = async url => {
  calls.push(url);
  const data = {
    'api/me': me,
    'api/files': {roots:['Paper','Copy'],files:[{id:current,path:'sample.md',root:owner?'Paper':'Copy',title:'Paper'}]},
    'api/file': {text,version:'a',threads:[],copy:owner?null:{label:'Copy',of:'Paper'}},
    'api/copy': {changes:[]},
    'api/paper-work': {mode:owner?'shared':'copy'},
    'api/comments': {paragraphs:[{id:'p',text:row.quote,anchor:'p-intro-2'}],
      threads:[row,{...row,kind:'comment',id:'two',inline:true,quote:'other',text:'Reply on selected words'}]}
  }[url.split('?')[0]];
  return {ok:!!data || url.includes('/en/papers/'),json:async()=>data||{},
    text:async()=>'<div id="reading"><p id="p-intro-2">'+row.quote+'</p></div>'};
};

async function checkComment() {
  for (let i=0; i<120; i++) await Promise.resolve();
  const buttons = document.querySelectorAll('.paper-comment');
  if (buttons.length !== 1 || !calls.includes('api/file?id='+encodeURIComponent(current))) return;
  buttons[0].click();
  for (let i=0; i<40; i++) await Promise.resolve();
  const panel = document.querySelector('dialog.paper-panel');
  if (!panel || panel.querySelectorAll('article').length !== 2 ||
      panel.querySelector('blockquote')?.textContent !== row.quote ||
      panel.scrollWidth > panel.clientWidth || document.documentElement.scrollWidth > innerWidth) return;
  const flag = document.createElement('div');
  flag.style = 'position:fixed;top:0;left:0;width:10px;height:10px;background:lime';
  panel.append(flag);
}
