// Pick Shown MIX — picker demo, compare slider, copy, palette, filters, search
(function(){
"use strict";
document.documentElement.classList.add("js");
setTimeout(()=>document.querySelectorAll(".reveal").forEach(el=>el.classList.add("in")),2500);
const $=(s,c=document)=>c.querySelector(s), $$=(s,c=document)=>[...c.querySelectorAll(s)];
/* reveal */
const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target)}}),{threshold:.12});
$$('.reveal').forEach((el,i)=>{el.style.setProperty('--d',(i%3)*70+'ms');io.observe(el)});
/* picker demo */
const opts=$$('.opt'), none=$('.none-btn'), confirm=$('#confirm-pick'), status=$('#pick-status'), log=$('#gate-log');
let picked=null;
function setPick(v,label){
  picked=v;
  opts.forEach(o=>o.setAttribute('aria-pressed',String(o.dataset.pick===v)));
  if(none)none.setAttribute('aria-pressed',String(v==='none'));
  if(confirm)confirm.disabled=!v;
  if(status){status.textContent=v?('Selected: '+label+' — not committed until you confirm.'):'Nothing selected yet. The agent waits.';status.classList.remove('pop');void status.offsetWidth;status.classList.add('pop');}
  if(log&&v)log.innerHTML='gate: WAITING-HUMAN\npick received: <span class="a">'+label+'</span>\ncommit: <span class="r">blocked</span> until Confirm\nrecommendation: labelled only, never pre-picked';
}
opts.forEach(o=>o.addEventListener('click',()=>setPick(o.dataset.pick,'Option '+o.dataset.pick+' · '+o.dataset.name)));
if(none)none.addEventListener('click',()=>setPick('none','None of these'));
if(confirm)confirm.addEventListener('click',()=>{
  if(!picked)return;
  const label=picked==='none'?'None of these — back to directions':'Option '+picked;
  if(status)status.textContent='Confirmed: '+label+'. In the real kit this writes ui-picks.json and wakes the agent.';
  if(log)log.innerHTML='gate: <b>HUMAN PICKED</b>\npick: <span class="a">'+label+'</span>\nui-picks.json written · agent wakes\nnext stage unlocked by your call, not the model\'s';
  confirm.textContent='Picked ✓ — pick again to change';
});
document.addEventListener('keydown',e=>{
  if(e.target.matches('input,textarea,select'))return;
  if(['1','2','3'].includes(e.key)&&opts.length){const o=opts[+e.key-1];if(o)setPick(o.dataset.pick,'Option '+o.dataset.pick+' · '+o.dataset.name);}
});
/* compare slider */
const cmp=$('.compare'), range=$('.cmp-range');
if(cmp&&range){const set=v=>cmp.style.setProperty('--split',v+'%');range.addEventListener('input',()=>set(range.value));set(range.value);}
/* copy buttons */
$$('[data-copy]').forEach(b=>b.addEventListener('click',async()=>{
  const t=b.dataset.copy;
  try{await navigator.clipboard.writeText(t);b.textContent='Copied ✓';}
  catch(_){const ta=document.createElement('textarea');ta.value=t;document.body.appendChild(ta);ta.select();document.execCommand('copy');ta.remove();b.textContent='Copied ✓';}
  setTimeout(()=>b.textContent='Copy',1800);
}));
/* command palette */
const pal=$('#palette'), palInput=$('#pal-input'), palList=$('#pal-list');
const pages=window.PS_PAGES||[];
function renderPal(q=''){
  if(!palList)return;
  const hits=pages.filter(p=>(p.t+' '+p.h).toLowerCase().includes(q.toLowerCase()));
  palList.innerHTML=hits.map(p=>'<li><a href="'+p.h+'"><span>'+p.t+'</span><span class="hint">'+p.h+'</span></a></li>').join('')||'<li><a href="#">No match — try “proof”</a></li>';
}
function openPal(){if(!pal)return;pal.classList.add('open');renderPal();palInput.value='';palInput.focus();}
function closePal(){if(pal)pal.classList.remove('open');}
$$('[data-open-palette]').forEach(b=>b.addEventListener('click',openPal));
if(pal){pal.addEventListener('click',e=>{if(e.target===pal)closePal();});palInput.addEventListener('input',()=>renderPal(palInput.value));}
document.addEventListener('keydown',e=>{
  if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='k'){e.preventDefault();pal&&pal.classList.contains('open')?closePal():openPal();}
  if(e.key==='Escape')closePal();
});
/* filter buttons (skills/tools/catalog) */
$$('[data-filter-group]').forEach(group=>{
  const btns=$$('.fbtn',group), targetSel=group.dataset.filterGroup;
  btns.forEach(b=>b.addEventListener('click',()=>{
    btns.forEach(x=>x.setAttribute('aria-pressed',String(x===b)));
    const f=b.dataset.filter;
    $$(targetSel).forEach(el=>{el.style.display=(f==='all'||el.dataset.cat===f)?'':'none';});
    $$('[data-group-wrap]').forEach(w=>{
      const any=$$('[data-cat]',w).some(el=>el.style.display!=='none');
      w.style.display=any?'':'none';
    });
  }));
});
/* live search with facets */
const sq=$('#search-q'), sf=$('#search-facet'), sres=$('#search-results'), scount=$('#search-count');
if(sq&&window.PS_INDEX){
  function run(){
    const q=sq.value.trim().toLowerCase(), f=sf?sf.value:'all';
    const hits=window.PS_INDEX.filter(it=>(f==='all'||it.kind===f)&&(!q||(it.name+' '+it.desc+' '+it.cat).toLowerCase().includes(q)));
    if(scount)scount.textContent=hits.length+' result'+(hits.length===1?'':'s');
    sres.innerHTML=hits.map(it=>'<article class="row-item"><h3>'+it.name+'</h3><p>'+it.desc+'</p><div class="meta">'+it.kind+'<br>'+it.cat+'</div></article>').join('')||'<article class="row-item"><h3>No match</h3><p>Try a shorter word — “design”, “copy”, “deploy”.</p><div class="meta">0</div></article>';
  }
  sq.addEventListener('input',run); if(sf)sf.addEventListener('change',run); run();
}
})();
