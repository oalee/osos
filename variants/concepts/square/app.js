(function(){
"use strict";
var app=document.getElementById('app'),toast=document.getElementById('toast');
// Copied from site/problems/truth-about-iran-online.yml (served as the page /en/problems/truth-about-iran-online/).
var P1={id:"truth-about-iran-online",title:"I can't tell what is true about Iran online",
plain:"Many people who want to understand Iran cannot tell what is true online. During the Woman Life Freedom protests the same hashtags carried very different messages, and organised groups were pushing some of them. Readers cannot check who was pushing what, because the data behind the first study has no human labels.",
stageNote:"The problem is written down. Reactions open when messages can be received (question A-018).",
owner:"the maintainer of OSOS (not confirmed by the author yet, question A-021)",
facts:[["The first study found three small groups that stood out on Persian Twitter; most users were in no group.","paper 5.86","/en/case/wlf-propaganda/"],
["No tweet in the dataset has a human label for propaganda technique or ideology. Only a few hundred hashtags were labelled by hand.","decision wlf-propaganda/P-001","/en/decisions/#wlf-propaganda-p-001"],
["An attempt to label tweets with a ChatGPT-assisted tool labelled about 350 tweets in three weeks and was dropped, because several labellers must agree and there were not enough resources.","decision wlf-propaganda/P-001","/en/decisions/#wlf-propaganda-p-001"],
["Without labelled Persian tweets, no model can be trained or tested on them.","decision wlf-propaganda/P-001","/en/decisions/#wlf-propaganda-p-001"]],
needs:{"proposal/wlf-research-methodology":"An ethics approval and legal check, researcher time, and funding (none yet).","proposal/wlf-labelling":"Trained Persian-speaking labellers, an expert adjudicator, and funding (none yet)."},
things:["wlf-propaganda","proposal/wlf-research-methodology","proposal/wlf-labelling"]};
var STAGES=["Raised","Reactions","Synthesis","Answer"];
var fin={},rec,graph,nodes={},items=[],byKey={};
function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
function ls(k,d){try{var v=localStorage.getItem('osos.square.'+k);return v?JSON.parse(v):d}catch(e){return d}}
function ss(k,v){try{localStorage.setItem('osos.square.'+k,JSON.stringify(v))}catch(e){}}
function say(m){toast.textContent=m;toast.style.display='block';clearTimeout(say.t);say.t=setTimeout(function(){toast.style.display='none'},4500)}
var PROTO="Prototype — nothing is sent. This stays in your browser.";
function key(id){return id.replace(/\//g,'~')}
function node(id){return nodes[id]||{id:id,title:id,summary:''}}
function isWork(t){return t.kind==='proposal'||t.kind==='project'||t.kind==='case-study'}
function finCost(id){var f=fin[id];if(!f)return null;return '€'+Math.round(f.total.amount)+' so far (estimate: '+f.total.hours+' hours of author and AI time in the repository'+(f.total.unknown?'; one line, the shared server cost, is not given yet':'')+')'}
function thingsFor(id){var out=[],seen={};graph.links.forEach(function(l){if(l.to===id&&l.type==='addresses'&&!seen[l.from]&&nodes[l.from]){seen[l.from]=1;out.push(nodes[l.from])}});return out}
function prop(id){return (rec.proposals||[]).filter(function(p){return p.id===id})[0]}
function build(){
 graph.nodes.forEach(function(n){nodes[n.id]=n});
 var recDate={};rec.records.forEach(function(r){recDate[r.id]=r.date});
 items.push({key:P1.id,said:P1.title,plain:P1.plain,kind:'problem',stage:0,stageNote:P1.stageNote,owner:P1.owner,facts:P1.facts,things:P1.things.map(node),url:'/en/problems/'+P1.id+'/',src:'problem record',date:null,group:'a'});
 var b=rec.bugs[0];
 items.push({key:key(b.id),said:b.title,plain:b.summary,kind:'bug',stage:0,owner:null,facts:[],things:thingsFor(b.id),url:'/explore/#/map?focus='+b.id,src:'bug in the map',date:null,group:'a'});
 rec.records.filter(function(r){return r.kind==='question'&&r.audience==='general'&&r.status==='open'&&(r.id==='osos/Q-012'||r.id==='osos/Q-013')}).forEach(function(r){
  items.push({key:key(r.id),said:r.title,plain:r.summary,kind:'question',stage:0,owner:null,facts:[],things:thingsFor(r.id),url:r.url,src:'open question about OSOS, '+r.display_id,date:r.date,group:'b'});});
 items.forEach(function(i){byKey[i.key]=i});
 // order: things being done first (no due dates exist yet, so nothing sorts by date)
 items.sort(function(a,b){return (a.group>b.group?1:a.group<b.group?-1:0)||(a.group==='b'?b.things.length-a.things.length:0)});
}
function stages(n){return '<ol class="stages" aria-label="Stage">'+STAGES.map(function(s,i){return '<li'+(i===n?' class="here" aria-current="step"':'')+'>'+s+'</li>'}).join('')+'</ol>'}
function ownerLine(i){return 'answers: '+(i.owner?esc(i.owner):'nobody named yet')+' · by '+(i.answerBy||'not set yet')}
function metoo(i){var m=ls('metoo',{});return m[i.key]}
function count(i){return metoo(i)?'Me too · 1 (you, only in this browser)':'Me too · be the first'}
function card(i){
 var n=i.things.filter(isWork).length,bg=i.things.length-n;
 return '<article class="card"><a class="main" href="'+openHref(i)+'"><'+(i.kind==='problem'?'q':'span class="said"')+'>'+esc(i.said)+'</'+(i.kind==='problem'?'q':'span')+'></a>'+
 '<div class="meta"><span>'+esc(count(i))+'</span><span>Stage: '+STAGES[i.stage]+'</span></div>'+
 '<div class="meta"><span>'+ownerLine(i)+'</span><span>'+(n?n+(n===1?' thing':' things')+' being done':'nothing being done yet')+(bg?' · '+bg+' background':'')+'</span></div>'+
 '<div class="row"><button class="'+(metoo(i)?'done':'')+'" data-metoo="'+esc(i.key)+'">'+(metoo(i)?'You said me too':'Me too')+'</button><a class="btn" href="'+openHref(i)+'">Open</a></div></article>'}
function openHref(i){return '#/p/'+encodeURIComponent(i.key)}
function sinceBlock(){
 var last=ls('last',null),today=new Date().toISOString().slice(0,10);
 var dated=items.filter(function(i){return i.date}).map(function(i){return i.date}).sort();
 var newest=dated.length?dated[dated.length-1]:null,out;
 if(!last){out='First visit in this browser. The newest dated record on this square is from '+esc(newest)+'.'}
 else{var nw=items.filter(function(i){return i.date&&i.date>last});
  out=nw.length?'Since your last visit ('+esc(last)+'): '+nw.length+' changed: '+nw.map(function(i){return esc(i.said)}).join('; '):'Nothing new since your last visit ('+esc(last)+'). The newest record is from '+esc(newest)+'.'}
 ss('last',today);return '<p class="since">'+out+'</p>'}
function home(){
 var a=items.filter(function(i){return i.group==='a'}),b=items.filter(function(i){return i.group==='b'});
 var mine=ls('drafts',[]);
 app.innerHTML='<h1>Problems raised so far</h1><p class="muted">Each is written down by the project. Say "me too" if it is yours too. Research hangs under a problem as what is being done about it.</p>'+
 sinceBlock()+
 (mine.length?'<h2>Yours (only in this browser)</h2>'+mine.map(function(d){return '<article class="card"><span class="said">'+esc(d.title)+'</span><p>'+esc(d.text)+'</p><div class="meta"><span>Stage: not raised, prototype</span><span>answers: nobody, nothing was sent</span></div></article>'}).join(''):'')+
 '<h2>Problems</h2><div class="grid">'+a.map(card).join('')+'</div>'+
 '<h2>Raised about OSOS itself</h2><p class="muted small">Two open questions the project itself has written down, the ones a newcomer would ask: who decides, and how can I be heard. No ranking by popularity.</p><div class="grid">'+b.map(card).join('')+'</div>'+
 '<p class="muted small">The square is small today: '+a.length+' problems and '+b.length+' questions about OSOS itself, no outside voices yet.</p>';
}
function thingRow(t,i){var p=prop(t.id),need=i&&i.key===P1.id&&P1.needs[t.id];
 return '<article class="card"><h3><a href="#/thing/'+encodeURIComponent(key(t.id))+'">'+esc(t.title)+'</a></h3><p>'+esc(t.summary)+'</p><div class="meta"><span class="tag">'+esc(label(t))+'</span>'+(p&&p.cost?'<span>Cost: '+esc(p.cost)+'</span>':finCost(t.id)?'<span>Cost: '+esc(finCost(t.id))+'</span>':'')+'</div>'+(need?'<p><b>Needs:</b> '+esc(need)+'</p>':'')+'</article>'}
function label(t){if(t.id==='wlf-propaganda')return 'Study: first paper done, revised in the open';if(t.kind==='proposal')return 'Proposal, '+(t.status==='proposal'?'not started':t.status);if(t.kind==='idea')return 'Idea, '+(t.status||'');return t.kind+(t.status?', '+t.status:'')}
function problem(k){
 var i=byKey[k];if(!i){app.innerHTML='<p>No such problem. <a href="#/">Back to the square</a></p>';return}
 var work=i.things.filter(isWork),bgd=i.things.filter(function(t){return !isWork(t)});
 app.innerHTML='<p class="crumb"><a href="#/">The square</a> › problem</p><h1>“'+esc(i.said)+'”</h1>'+stages(i.stage)+
 '<p>'+esc(i.plain)+'</p>'+(i.stageNote?'<p class="note">'+esc(i.stageNote)+'</p>':'<p class="note">The problem is written down. Reactions open when messages can be received, so for now they stay in your browser.</p>')+
 '<div class="card"><b>'+esc(count(i))+'</b><div class="row"><button class="'+(metoo(i)?'done':'')+'" data-metoo="'+esc(i.key)+'">'+(metoo(i)?'You said me too':'Me too')+'</button><a class="btn" href="#/vote/'+encodeURIComponent(i.key)+'">See who else, and agree or disagree</a></div></div>'+
 '<h2>Who answers, and by when</h2><p>Owner: '+(i.owner?esc(i.owner):'nobody named yet')+'.<br>Answer date: not set yet. Nobody has promised a date, so nothing is late.<br>The answer will be one of Adopt, Partly adopt, Set aside, Reject, with the reasons written down.</p>'+
 (i.facts.length?'<h2>What we know</h2><ul class="facts">'+i.facts.map(function(f){return '<li>'+esc(f[0])+' <a href="'+esc(f[2])+'">'+esc(f[1])+'</a></li>'}).join('')+'</ul>':'')+
 '<h2>What is being done about it</h2>'+(work.length?work.map(function(t){return thingRow(t,i)}).join(''):'<p class="muted">Nothing yet. Somebody could write the first proposal.</p>')+
 (bgd.length?'<h2>Background</h2><p class="muted small">Ideas and topic definitions that touch this problem. They are reading, not work being done.</p><ul class="facts">'+bgd.map(function(t){return '<li><a href="'+esc(t.url)+'">'+esc(t.title)+'</a> <span class="tag">'+esc(t.kind)+'</span></li>'}).join('')+'</ul>':'')+
 '<p><a href="'+esc(i.url)+'">See the live page for this '+esc(i.src)+'</a></p>';
}
function thing(k){
 var id=decodeURIComponent(k).replace(/~/g,'/'),t=nodes[id];
 if(!t){app.innerHTML='<p>Not found. <a href="#/">Back</a></p>';return}
 var p=prop(id),addr=graph.links.filter(function(l){return l.from===id&&l.type==='addresses'}).map(function(l){return byKey[key(l.to)]||(l.to===P1.id?null:null)});
 var for_=items.filter(function(i){return i.things.some(function(x){return x.id===id})});
 var need=null;if(P1.needs[id])need=P1.needs[id];
 var h='<p class="crumb"><a href="#/">The square</a> › something being done</p><h1>'+esc(t.title)+'</h1><p><span class="tag">'+esc(label(t))+'</span></p><p>'+esc(t.summary)+'</p>'+
 '<h2>It answers</h2>'+(for_.length?for_.map(function(i){return '<p>“<a href="#/p/'+encodeURIComponent(i.key)+'">'+esc(i.said)+'</a>”</p>'}).join(''):'<p class="muted">No problem on this square links to it yet.</p>')+
 '<h2>What it needs</h2><p>'+(need?esc(need):'The record does not say yet. Not stated: people, time.')+'</p>'+
 '<h2>What it cost so far</h2><p>'+(p&&p.cost?'Estimate: '+esc(p.cost):finCost(id)?esc(finCost(id)):'No cost is recorded.')+'</p>'+
 '<div class="row"><button data-proto="I can help">I can help</button><button data-proto="Build on this">Build on this</button></div>'+
 '<p><a href="'+esc(t.url)+'">Open the full page</a></p>';
 app.innerHTML=h;
}
function vote(k){
 var i=byKey[k];if(!i){app.innerHTML='<p><a href="#/">Back</a></p>';return}
 var st=[i.plain].concat(i.facts.map(function(f){return f[0]})).slice(0,5),v=ls('votes',{})[i.key]||{};
 var done=st.every(function(_,n){return v[n]});
 app.innerHTML='<p class="crumb"><a href="#/">The square</a> › <a href="#/p/'+encodeURIComponent(i.key)+'">problem</a> › people with the same problem</p><h1>Do you agree?</h1>'+
 '<p class="note">'+PROTO+' The statements are the problem\'s own sentences'+(st.length<5?'; this record has only '+st.length+'':'')+'.</p>'+
 st.map(function(s,n){return '<div class="card"><p>'+esc(s)+'</p><div class="vote" data-s="'+n+'">'+['Agree','Disagree','Pass'].map(function(o){return '<button data-vote="'+esc(i.key)+'|'+n+'|'+o+'" class="'+(v[n]===o?'on':'')+'">'+o+'</button>'}).join('')+'</div></div>'}).join('')+
 (done?'<h2>You and the others</h2><div class="card"><p>You, and nobody else yet. Other people\'s approved views appear here, under pseudonyms, once messages can be received and read by a person.</p><p class="muted">Opinion groups appear only from about 30 voters. Here there is '+1+' ('+'you), so the page shows none.</p><p>Your answers: '+st.map(function(_,n){return (n+1)+' '+esc(v[n])}).join(' · ')+'</p></div>':'<p class="muted">Answer all '+st.length+' to see who else is here.</p>');
}
function answers(){
 app.innerHTML='<h1>The answer book</h1><p>Every problem with the owner\'s outcome, the reasons, the date promised and the date given. A late answer is shown as late.</p>'+
 '<p class="note">Four possible outcomes: <b>Adopt</b>, <b>Partly adopt</b>, <b>Set aside</b>, <b>Reject</b>. Today no problem has an answer, none has a promised date, so nothing is late.</p>'+
 '<div class="grid">'+items.map(function(i){var n=i.things.filter(isWork).length;return '<article class="card"><a class="main" href="'+openHref(i)+'"><span class="said">'+esc(i.said)+'</span></a>'+
 '<table><tbody><tr><th scope="row">Outcome</th><td>No answer yet</td></tr><tr><th scope="row">Owner</th><td>'+(i.owner?esc(i.owner):'nobody named yet')+'</td></tr><tr><th scope="row">Promised</th><td>not set yet</td></tr><tr><th scope="row">Given</th><td>not given</td></tr><tr><th scope="row">Reasons</th><td>none yet</td></tr><tr><th scope="row">Status</th><td>Not late: no date was promised</td></tr><tr><th scope="row">Being done</th><td>'+(n?n+(n===1?' thing: ':' things: ')+i.things.filter(isWork).slice(0,3).map(function(t){return esc(t.title)}).join('; ')+(n>3?'; and '+(n-3)+' more':''):'nothing yet')+'</td></tr></tbody></table></article>'}).join('')+'</div>'+
 '<p class="muted small">One earlier question, Q-001 "Which method defines audience levels?", is marked answered in the project records (by decision D-001, interim). It was not raised as a problem here, so it has no outcome word.</p>';
}
function raise(){
 app.innerHTML='<h1>Raise a problem</h1><p class="note">'+PROTO+'</p><form id="f"><label for="t">Title (a few words)</label><input id="t" maxlength="90" required><label for="x">The problem, in one sentence, in your own words</label><textarea id="x" maxlength="300" required></textarea><p class="row"><button class="pri" type="submit">Raise it</button></p></form><div id="after"></div>';
 document.getElementById('f').onsubmit=function(e){e.preventDefault();var t=document.getElementById('t').value.trim(),x=document.getElementById('x').value.trim();if(!t||!x)return;
  var d=ls('drafts',[]);d.unshift({title:t,text:x});ss('drafts',d);say('Prototype — nothing is sent');
  document.getElementById('f').style.display='none';
  document.getElementById('after').innerHTML='<div class="card"><span class="said">'+esc(t)+'</span><p>'+esc(x)+'</p></div><p class="note"><b>Prototype — nothing was sent.</b> It is saved only in this browser and shows on the square under "Yours".</p><h2>What would happen to it</h2>'+stages(0)+'<ol><li><b>Raised.</b> A person reads it and writes it down as a problem record with an owner.</li><li><b>Reactions.</b> People say me too and agree or disagree with short statements.</li><li><b>Synthesis.</b> The views are put together; groups show only from about 30 voters.</li><li><b>Answer.</b> The owner answers by a date: Adopt, Partly adopt, Set aside or Reject, with reasons.</li></ol><p class="muted">Today the owner is not named and there is no way to receive messages yet (questions A-021, A-018), so the real version cannot start.</p><p><a class="btn pri" href="#/">See the square</a></p>'};
}
function nav(r){[].forEach.call(document.querySelectorAll('[data-nav]'),function(a){a.classList.toggle('on',a.dataset.nav===r)})}
function route(){
 var h=location.hash.replace(/^#\/?/,''),p=h.split('/'),r=p[0]||'home';nav(r);
 try{
  if(r==='p')problem(decodeURIComponent(p[1]));else if(r==='vote')vote(decodeURIComponent(p[1]));else if(r==='thing')thing(p[1]);
  else if(r==='answers')answers();else if(r==='raise')raise();else home();
 }catch(e){app.innerHTML='<p>Something went wrong showing this page. <a href="#/">Back to the square</a></p>'}
 window.scrollTo(0,0);
}
document.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;
 if(b.dataset.metoo){var m=ls('metoo',{});if(m[b.dataset.metoo])delete m[b.dataset.metoo];else m[b.dataset.metoo]=1;ss('metoo',m);say(PROTO);route()}
 else if(b.dataset.proto){say('Prototype — nothing is sent ("'+b.dataset.proto+'")')}
 else if(b.dataset.vote){var a=b.dataset.vote.split('|'),v=ls('votes',{});v[a[0]]=v[a[0]]||{};v[a[0]][a[1]]=a[2];ss('votes',v);var y=window.scrollY;route();window.scrollTo(0,y)}});
window.addEventListener('hashchange',route);
Promise.all([fetch('/api/records.json').then(function(r){return r.json()}),fetch('/api/graph.json').then(function(r){return r.json()})]).then(function(d){rec=d[0];graph=d[1];return fetch('/api/finances.json').then(function(r){return r.json()}).then(function(f){f.projects.forEach(function(p){fin[p.slug]=p})},function(){})}).then(function(){build();route()}).catch(function(){app.innerHTML='<p>Could not load the records. This prototype needs the live JSON.</p>'});
})();
