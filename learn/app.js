(function(){
'use strict';
var LADDER=['simple','teen','adult','expert'];
function researchUrl(){return '/'+lang+'/osos-overview/'} // same site, current language
var main=document.getElementById('main'),live=document.getElementById('live'),
    langBtn=document.getElementById('langBtn'),homeBtn=document.getElementById('homeBtn');
var lang=null,data={},state={view:'home',level:'simple',i:0};
var media={};
function $(t,c,txt){var e=document.createElement(t);if(c)e.className=c;if(txt!=null)e.textContent=txt;return e}
function num(n){return lang==='fa'?String(n).replace(/\d/g,function(d){return '۰۱۲۳۴۵۶۷۸۹'[d]}):String(n)}
function ui(){return data[lang].ui}
function stored(){try{return localStorage.getItem('osos-lang')}catch(e){return null}}
function store(v){try{localStorage.setItem('osos-lang',v)}catch(e){}}
function load(l){return data[l]?Promise.resolve():fetch('content/osos.'+l+'.json').then(function(r){return r.json()}).then(function(j){data[l]=j})}
function exists(url){return fetch(url,{method:'HEAD'}).then(function(r){return r.ok}).catch(function(){return false})}
function probe(){
  var names=['card-osos-en.png','card-osos-fa.png','osos-intro-en.mp4','osos-intro-fa.mp4','osos-intro-en.vtt','osos-intro-fa.vtt'];
  return Promise.all(names.map(function(n){return exists('media/'+n).then(function(ok){media[n]=ok})}));
}
function figSrc(key,l){ // try svg then png: media/<key>-<lang>.svg
  return ['media/'+key+'-'+l+'.svg','media/'+key+'-'+l+'.png'];
}
function setLang(l){
  lang=l;store(l);
  document.documentElement.lang=l;document.documentElement.dir=ui().dir;
  document.title=ui().title;
  var other=l==='fa'?'en':'fa';
  langBtn.textContent=ui().switch;langBtn.setAttribute('aria-label',ui().switch_label);
  langBtn.lang=other;langBtn.dir=other==='fa'?'rtl':'ltr';
  homeBtn.textContent=ui().home;
  render();
}
function announce(t){live.textContent='';setTimeout(function(){live.textContent=t},30)}
function focusMain(){main.focus({preventScroll:true});window.scrollTo(0,0)}

function go(view,opts){
  state.view=view;if(opts)for(var k in opts)state[k]=opts[k];
  render();focusMain();
}
function render(){
  main.textContent='';
  homeBtn.hidden=state.view==='home';
  if(state.view==='home')home();else if(state.view==='story')story();else end();
}
function home(){
  var u=ui();
  var h=$('h1',null,u.title==='Learn'?'Welcome':'خوش آمدید');
  // short heading + greeting
  h.textContent=lang==='fa'?'خوش آمدید':'Welcome';
  main.appendChild(h);
  var g=$('p','greet',u.greet);
  g.textContent=u.greet.replace(/^(Welcome\. |خوش آمدید\. )/,'');
  main.appendChild(g);
  main.appendChild($('h2',null,u.home_h));
  var ul=$('ul','cards');
  ul.appendChild(card('osos',true));
  ul.appendChild(card('wlf',false));
  main.appendChild(ul);
  announce(u.title);
}
function card(id,active){
  var u=ui(),c=u.cards[id];
  var li=$('li','card'+(active?'':' soon'));
  var picName='card-'+id+'-'+lang+'.png';
  if(active&&media[picName]){var im=$('img','pic');im.src='media/'+picName;im.alt='';li.appendChild(im)}
  else{var d=$('div','pic');d.setAttribute('aria-hidden','true');li.appendChild(d)}
  var b=$('div','body');
  if(!active)b.appendChild($('span','badge',u.soon));
  b.appendChild($('h2',null,c.title));
  b.appendChild($('p',null,c.text));
  if(active){
    var r=$('button','btn primary big',u.read1);
    r.addEventListener('click',function(){go('story',{level:'simple',i:0})});
    b.appendChild(r);
    var k=$('button','btn big',u.kids_btn);
    k.addEventListener('click',function(){go('story',{level:'kids',i:0})});
    b.appendChild(k);
  }else{
    var s=$('button','btn big',u.soon);s.disabled=true;b.appendChild(s);
  }
  li.appendChild(b);return li;
}
function screens(){return data[lang].levels[state.level]}
function story(){
  var u=ui(),list=screens(),s=list[state.i],n=list.length;
  var w=$('section','story');
  w.setAttribute('aria-label',u.levels[state.level]);
  w.appendChild($('p','level',u.levels[state.level]));
  var dots=$('ol','dots');dots.setAttribute('aria-hidden','true');
  for(var d=0;d<n;d++){dots.appendChild($('li',d<=state.i?'done':''))}
  w.appendChild(dots);
  w.appendChild($('p','stepline',u.step.replace('{n}',num(state.i+1)).replace('{m}',num(n))));
  if(s.img)w.appendChild(figure(s.img));
  var t=$('div','text');
  if(s.h)t.appendChild($('h2',null,s.h));
  s.t.split('\n').forEach(function(line){t.appendChild($('p',null,line))});
  w.appendChild(t);
  // depth
  var idx=LADDER.indexOf(state.level),dp=$('div','depth');
  var sp=$('button','btn',u.simpler),mo=$('button','btn',u.more);
  if(state.level==='kids'){sp.disabled=true;mo.addEventListener('click',function(){switchLevel('simple')})}
  else{
    if(idx<=0)sp.disabled=true;else sp.addEventListener('click',function(){switchLevel(LADDER[idx-1])});
    if(idx>=LADDER.length-1)mo.disabled=true;else mo.addEventListener('click',function(){switchLevel(LADDER[idx+1])});
  }
  dp.appendChild(sp);dp.appendChild(mo);w.appendChild(dp);
  var nav=$('div','nav');
  var bk=$('button','btn',(lang==='fa'?'→ ':'← ')+u.back);
  bk.addEventListener('click',prev);
  var nx=$('button','btn primary',u.next+(lang==='fa'?' ←':' →'));
  nx.addEventListener('click',next);
  nav.appendChild(bk);nav.appendChild(nx);w.appendChild(nav);
  main.appendChild(w);
  announce(u.levels[state.level]+'. '+u.step.replace('{n}',num(state.i+1)).replace('{m}',num(n))+'. '+(s.h?s.h+'. ':'')+s.t.replace(/\n/g,' '));
}
function figure(key){
  var srcs=figSrc(key,lang),im=$('img','fig'),k=0;
  im.alt='';im.src=srcs[0];
  im.addEventListener('error',function(){
    k++;if(k<srcs.length){im.src=srcs[k]}
    else{var ph=$('div','fig');ph.setAttribute('aria-hidden','true');if(im.parentNode)im.parentNode.replaceChild(ph,im)}
  });
  return im;
}
function switchLevel(l){
  var n=screens().length,frac=n>1?state.i/(n-1):0;
  state.level=l;var m=screens().length;
  state.i=Math.round(frac*(m-1));
  render();focusMain();
}
function next(){
  if(state.i<screens().length-1){state.i++;render();focusMain()}else go('end');
}
function prev(){
  if(state.view==='end'){go('story',{i:screens().length-1});return}
  if(state.i>0){state.i--;render();focusMain()}else go('home');
}
function end(){
  var u=ui(),w=$('section','story');
  w.appendChild($('h1',null,u.end_h));
  var b=$('div','endbtns');
  var panel=$('div');panel.setAttribute('aria-live','polite');
  if(media['osos-intro-'+lang+'.mp4']){
    var v=$('button','btn primary big',u.video);
    v.addEventListener('click',function(){showVideo(panel)});b.appendChild(v);
  }else{
    var v2=$('button','btn big',u.video);v2.addEventListener('click',function(){panel.textContent='';var p=$('div','panel');p.appendChild($('p',null,u.novideo));panel.appendChild(p)});b.appendChild(v2);
  }
  var a=$('button','btn big',u.ask);a.addEventListener('click',function(){showAsk(panel)});b.appendChild(a);
  var s=$('button','btn big',u.share);s.addEventListener('click',function(){showShare(panel)});b.appendChild(s);
  w.appendChild(b);w.appendChild(panel);
  var nav=$('div','nav');
  var bk=$('button','btn',(lang==='fa'?'→ ':'← ')+u.back);bk.addEventListener('click',prev);
  var ag=$('button','btn primary',u.again);ag.addEventListener('click',function(){go('story',{level:'simple',i:0})});
  nav.appendChild(bk);nav.appendChild(ag);w.appendChild(nav);
  var q=$('p','quietlink');var l=$('a',null,u.research);l.href=researchUrl();q.appendChild(l);w.appendChild(q);
  main.appendChild(w);announce(u.end_h);
}
function showVideo(panel){
  var u=ui();panel.textContent='';var p=$('div','panel');p.appendChild($('h2',null,u.video_h));
  var v=document.createElement('video');v.controls=true;v.playsInline=true;v.preload='metadata';
  v.src='media/osos-intro-'+lang+'.mp4';
  if(media['osos-intro-'+lang+'.vtt']){var t=document.createElement('track');t.kind='captions';t.src='media/osos-intro-'+lang+'.vtt';t.srclang=lang;t.label=lang==='fa'?'فارسی':'English';t.default=true;v.appendChild(t)}
  p.appendChild(v);panel.appendChild(p);v.focus();
}
function showAsk(panel){
  var u=ui();panel.textContent='';var p=$('div','panel');
  p.appendChild($('h2',null,u.ask_h));
  var f=document.createElement('form');
  var l=$('label',null,u.ask_label);l.htmlFor='q';
  var ta=document.createElement('textarea');ta.id='q';ta.required=true;
  var go_=$('button','btn primary big',u.ask_send);go_.type='submit';go_.style.marginTop='12px';
  f.appendChild(l);f.appendChild(ta);f.appendChild(go_);
  f.addEventListener('submit',function(e){e.preventDefault();ta.value='';panel.textContent='';var t=$('div','panel');var m=$('p',null,u.ask_thanks);m.tabIndex=-1;t.appendChild(m);panel.appendChild(t);m.focus()});
  p.appendChild(f);panel.appendChild(p);ta.focus();
}
function showShare(panel){
  var u=ui();panel.textContent='';var p=$('div','panel');
  p.appendChild($('h2',null,u.share));
  var url=location.href.split('#')[0],txt=u.share_text,box=$('div','endbtns');
  var wa=$('a','btn big','' +u.wa);wa.href='https://wa.me/?text='+encodeURIComponent(txt+' '+url);wa.target='_blank';wa.rel='noopener';
  var tg=$('a','btn big',u.tg);tg.href='https://t.me/share/url?url='+encodeURIComponent(url)+'&text='+encodeURIComponent(txt);tg.target='_blank';tg.rel='noopener';
  box.appendChild(wa);box.appendChild(tg);
  if(navigator.share){var nb=$('button','btn big',u.native);nb.addEventListener('click',function(){navigator.share({title:u.title,text:txt,url:url}).catch(function(){})});box.appendChild(nb)}
  var cp=$('button','btn big',u.copy);cp.addEventListener('click',function(){
    var done=function(){cp.textContent=u.copied};
    if(navigator.clipboard)navigator.clipboard.writeText(url).then(done,done);else done();
  });box.appendChild(cp);
  p.appendChild(box);panel.appendChild(p);
}
// swipe
var sx=null,sy=null;
main.addEventListener('touchstart',function(e){var t=e.changedTouches[0];sx=t.clientX;sy=t.clientY},{passive:true});
main.addEventListener('touchend',function(e){
  if(sx==null||state.view!=='story')return;
  var t=e.changedTouches[0],dx=t.clientX-sx,dy=t.clientY-sy;sx=null;
  if(Math.abs(dx)<60||Math.abs(dx)<Math.abs(dy)*1.5)return;
  // physical swipe left = next in LTR; in RTL swipe right = next
  var fwd=ui().dir==='rtl'?dx>0:dx<0;
  if(fwd)next();else prev();
},{passive:true});
langBtn.addEventListener('click',function(){setLang(lang==='fa'?'en':'fa')});
homeBtn.addEventListener('click',function(){go('home')});
var first=stored()||((navigator.language||'').toLowerCase().indexOf('fa')===0?'fa':'en');
Promise.all([load('en'),load('fa'),probe()]).then(function(){
  var h={};location.hash.slice(1).split('&').forEach(function(x){var a=x.split('=');if(a[0])h[a[0]]=a[1]});
  if(h.view==='story'||h.view==='end'){state.view=h.view;if(h.level&&data.en.levels[h.level])state.level=h.level;state.i=Math.max(0,Math.min(+h.i||0,screens_len()-1))}
  setLang(h.lang==='fa'||h.lang==='en'?h.lang:first);
});
function screens_len(){return data.en.levels[state.level].length}
})();
