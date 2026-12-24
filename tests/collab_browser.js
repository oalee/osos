// All calls stay in this document. The real editor bundle handles the jump,
// places the cursor and opens Comment at the current selection.
const shared = 'Paper/sample.md', current = owner ? shared : 'Copy/sample.md';
const text = '# Heading\n\nAlpha and beta.\n\nThe other paragraph is here.\n';
const me = { role: owner ? 'author' : 'reviewer', id:'fixture', handle:'sample', name:'Blue Lake',
  roots:['Paper'], projects:{}, publish:[], features:{issue_lists:true,paragraph_comments:true},
  comment_papers:[shared], paper_work:{[shared]:'study'},
  proposals:owner ? null : {kind:'paper',copy:'Copy',slug:'study',of:'Paper',doc:'sample.md'} };
const row = { mine:true, id:'one', author:'Green Lake', text:'Question on the paragraph', kind:'question',
  quote:'The other paragraph is here.', anchor:'p-intro-2',state:'open',time:'2026-01-01',replies:[] };
const calls = [], posts = [];
window.fetch = async (url, options) => {
  if (url === 'api/comments' && options?.body) posts.push(JSON.parse(options.body));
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
  const fa = new URLSearchParams(location.hash.slice(1)).get('lang') === 'fa';
  const root = document.documentElement, paper = document.querySelector('#rich .ProseMirror');
  if (root.lang !== (fa ? 'fa' : 'en') || root.dir !== (fa ? 'rtl' : 'ltr') ||
      getComputedStyle(paper).direction !== 'ltr' || !paper.textContent.includes('Alpha and beta.') ||
      document.querySelector('#btn-more').textContent !== (fa ? 'بیشتر' : 'More')) return;
  if (!owner && document.querySelector('#btn-propose').textContent !== (fa ? 'این تغییرها را پیشنهاد کنید' : 'Propose these changes')) return;
  const buttons = document.querySelectorAll('.paper-comment');
  if (buttons.length !== 1 || !calls.includes('api/file?id='+encodeURIComponent(current))) return;
  buttons[0].click();
  for (let i=0; i<40; i++) await Promise.resolve();
  const panel = document.querySelector('dialog.paper-panel');
  if (!panel || panel.querySelectorAll('article').length !== 2 ||
      panel.querySelector('blockquote')?.textContent !== row.quote ||
      panel.scrollWidth > panel.clientWidth || document.documentElement.scrollWidth > innerWidth) return;
  panel.close();
  const editor = document.querySelector('#rich .ProseMirror');
  editor.focus();
  // Headless screenshot windows can update activeElement without a native focus event.
  editor.dispatchEvent(new FocusEvent('focus'));
  // The reader target can wrap text in a highlight.
  const words = document.createTreeWalker(editor.querySelectorAll('p')[1], NodeFilter.SHOW_TEXT);
  let node;
  while ((node = words.nextNode()) && !node.data.includes('other')) {}
  if (!node) return;
  const start = node.data.indexOf('other');
  getSelection().setBaseAndExtent(node, start, node, start + 5);
  document.dispatchEvent(new Event('selectionchange'));
  await new Promise(requestAnimationFrame);
  if (!buttons[0].getClientRects().length) return;
  buttons[0].click();
  for (let i=0; i<40; i++) await Promise.resolve();
  const selected = document.querySelector('dialog.paper-panel[open]');
  if (selected?.querySelector('blockquote')?.textContent !== 'other') return;
  const message = selected.querySelector('textarea');
  message.value = 'Check these words.';
  message.nextElementSibling.click();
  for (let i=0; i<40; i++) await Promise.resolve();
  const post = posts[0];
  if (posts.length !== 1 || post.id !== shared || post.paragraph !== 'p' ||
      post.quote !== 'other' || post.text !== message.value || post.kind !== 'comment') return;
  const flag = document.createElement('div');
  flag.style = 'position:fixed;top:0;left:0;width:10px;height:10px;background:lime';
  selected.append(flag);
}
