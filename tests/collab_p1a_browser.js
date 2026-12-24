
// Extend the file-only editor fixture. Every mutation is intercepted here.
Object.assign(me.features, {assignments:true, proposal_links:true, paragraph_restore:true});
const baseFetch = window.fetch;
const issue = {...row, kind:'error', mine:false, item:'key', assignee:null, assigned_to_me:false,
  changes:[{id:'proposal',text:'Correct the count',can_close:owner}]};
const proposal = {id:'proposal',kind:'change',uid:'sample',author:'Blue Lake',summary:'Correct the count',
  fixes:'key',status:'decided',created:row.time,claims:[],affects:[],messages:[]};
let restored = false, linked = false;
window.fetch = async (url, opts) => {
  const request = opts?.body ? JSON.parse(opts.body) : {};
  const result = data => ({ok:true,json:async()=>data});
  if (url.startsWith('api/paper-work?list')) return result({combined:true,paragraphs:[],threads:[issue],
    people:owner ? [{handle:'lake',name:'Blue Lake'}] : null});
  if (url.startsWith('api/copy?')) return result({fingerprint:'abc', outstanding:['edit'],
    changes:[{key:'edit',state:'new',n:1,before:'one',after:'two'}]});
  if (url === 'api/copy' && request.action === 'send') {
    linked = request.copy === 'Copy' && request.fixes === 'key';
    return result({id:'proposal'});
  }
  if (url.startsWith('api/file?')) {
    const file = await (await baseFetch(url,opts)).json();
    const inCopy = url.includes(encodeURIComponent('Copy/'));
    return result({...file,git:true,copy:inCopy?file.copy:null,threads:inCopy?[]:[proposal]});
  }
  if (url === 'api/assignment' && request.id === shared && request.item === issue.item &&
      request.person === (owner?'lake':'me')) {
    Object.assign(issue,{assignee:'Blue Lake',assigned_to_me:true});
    return result({});
  }
  if (url.startsWith('api/history?')) return result({commits:[{hash:'save',author:'Lake',date:row.time,subject:'First'}]});
  if (url.startsWith('api/diff?')) return result({author:'Lake',date:row.time,changes:[]});
  if (url.startsWith('api/paragraph-restore?')) return result({version:'pin',paragraphs:[{n:2,before:'Now',after:'Then'}]});
  if (url === 'api/paragraph-restore') {
    restored = request.version === 'pin' && request.id === shared && request.rev === 'save' && request.n === 2;
    return result({});
  }
  return baseFetch(url,opts);
};
async function checkTasks() {
  const tick = async () => { for (let i=0;i<180;i++) await Promise.resolve(); };
  await tick();
  const fa = location.hash.includes('lang=fa');
  const dialog = () => document.querySelector('.paper-panel[open]');
  const button = (root, label) => [...root.querySelectorAll('button')].find(b=>b.textContent.includes(label));
  if (!owner) {
    document.querySelector('#btn-propose').click();
    await tick();
    const summary = document.querySelector('#fr-summary');
    summary.value = 'Correct the count';
    summary.nextElementSibling.querySelector('select').value = 'key';
    document.querySelector('#fr-wording').click();
    document.querySelector('#fr-send').click();
    await tick();
    if (!linked) return;
  }
  if (owner) document.querySelector('#paper-tools button').click();
  else {
    document.querySelector('#btn-more').click();
    button(document.querySelector('.modal.more'), fa ? 'باز در این مقاله' : 'Open on this paper').click();
    await new Promise(resolve => setTimeout(resolve, 0));
  }
  await tick();
  dialog().querySelector('details').open = true;
  if (owner) dialog().querySelector('select').value = 'lake';
  button(dialog(),owner ? (fa?'تغییر مسئول':'Update assignment') : (fa?'من انجامش':'I am on it')).click();
  await tick();
  button(dialog(),fa?'از من':'Mine').click();
  if (!dialog().querySelector('summary')?.textContent.includes('Blue Lake')) return;
  dialog().querySelector('details').open = true;
  if (dialog().scrollWidth > dialog().clientWidth) return;
  button(dialog(),'Correct the count').click();
  await tick();
  button(document.querySelector('#changes-box'),'Question on the paragraph').click();
  await tick();
  if (!dialog().querySelector('details[open]')) return;
  if (owner) {
    if (!button(dialog(),fa?'تأیید رفع':'Confirm this fixes')) return;
    dialog().close();
    document.querySelector('#btn-history').click();
    await tick();
    const history = document.querySelector('#pane-history');
    button(history,fa?'مقایسهٔ بندها':'Compare paragraphs').click();
    await tick();
    button(history,fa?'پیشنهاد بازگرداندن':'Propose restoring').click();
    await tick();
    if (!restored) return;
  }
  const flag = document.createElement('div');
  flag.style = 'position:fixed;top:0;left:0;width:10px;height:10px;background:lime;z-index:99999';
  (dialog() || document.body).append(flag);
}
