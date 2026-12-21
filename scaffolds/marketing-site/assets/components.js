const $=s=>document.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
$('.burger')?.addEventListener('click',e=>{const m=$('#menu'),o=m.classList.toggle('open');e.target.setAttribute('aria-expanded',o)});
$('#billing')?.addEventListener('change',e=>$$('[data-m]').forEach(b=>b.textContent=e.target.checked?b.dataset.y:b.dataset.m));
let i=0;const slides=$$('.slide');const show=n=>{i=(n+slides.length)%slides.length;slides.forEach((s,k)=>s.classList.toggle('active',k===i))};
$('#next')?.addEventListener('click',()=>show(i+1));$('#prev')?.addEventListener('click',()=>show(i-1));
// Scroll motion: [data-scroll] transform only, content visible at
// rest (no opacity-0 reveal, no generic motion — slop gate).
const RM=matchMedia('(prefers-reduced-motion: reduce)').matches;
document.documentElement.classList.add('js-anim');
$$('[data-stagger]').forEach(p=>{const step=+p.dataset.stagger||90;
 $$('[data-scroll]',p).forEach((el,k)=>{if(!el.dataset.delay)el.dataset.delay=k*step})});
$$('[data-scroll]').forEach(el=>{if(el.dataset.delay)el.style.transitionDelay=el.dataset.delay+'ms';
 if(el.dataset.duration)el.style.transitionDuration=el.dataset.duration+'ms'});
const io=new IntersectionObserver(es=>es.forEach(e=>{const el=e.target;
 if(e.isIntersecting){el.classList.add('in');
  if(!el.hasAttribute('data-scroll-repeat'))io.unobserve(el)}
 else if(el.hasAttribute('data-scroll-repeat'))el.classList.remove('in')}),
 {threshold:.12,rootMargin:'0px 0px -8% 0px'});
$$('.reveal,[data-scroll]').forEach(el=>RM?(el.classList.add('in')):io.observe(el));

// round2: mega-menu, tabs, carousel swipe/dots, modal, forms, analytics hook
$$('.has-mega>button,.has-mega>a').forEach(b=>b.addEventListener('click',e=>{const m=b.parentElement.querySelector('.mega');if(m){const o=m.classList.toggle('open');b.setAttribute('aria-expanded',o)}}));
$$('.tabs').forEach(tabs=>{const ts=$$('[role=tab]',tabs);const ps=$$('[role=tabpanel]',tabs);
 const sel=n=>{ts.forEach((t,k)=>{t.setAttribute('aria-selected',k===n);ps[k].hidden=k!==n})};
 ts.forEach((t,k)=>{t.addEventListener('click',()=>sel(k));t.addEventListener('keydown',e=>{if(e.key==='ArrowRight')sel((k+1)%ts.length);if(e.key==='ArrowLeft')sel((k-1+ts.length)%ts.length)})});sel(0)});
function $$in(root,s){return [...root.querySelectorAll(s)]}
$$('.carousel').forEach(car=>{const track=car.querySelector('.car-track'),slides=[...track.children],dots=car.querySelector('.dots');let n=0;
 const go=k=>{n=(k+slides.length)%slides.length;track.style.transform=`translateX(${(document.dir==='rtl'?1:-1)*n*100}%)`;
  dots&&[...dots.children].forEach((d,j)=>d.setAttribute('aria-current',j===n))};
 if(dots){slides.forEach((_,k)=>{const d=document.createElement('button');d.setAttribute('aria-label','Slide '+(k+1));d.addEventListener('click',()=>go(k));dots.append(d)})}
 car.querySelector('[data-car-prev]')?.addEventListener('click',()=>go(n-1));
 car.querySelector('[data-car-next]')?.addEventListener('click',()=>go(n+1));
 let x=null;car.addEventListener('pointerdown',e=>x=e.clientX);
 car.addEventListener('pointerup',e=>{if(x===null)return;const d=e.clientX-x;if(Math.abs(d)>40)go(n+(d<0?1:-1));x=null});go(0)});
$$('[data-modal]').forEach(b=>b.addEventListener('click',()=>document.getElementById(b.dataset.modal)?.showModal()));
$$('dialog.modal').forEach(d=>{d.querySelector('[data-close]')?.addEventListener('click',()=>d.close());
 d.addEventListener('click',e=>{if(e.target===d)d.close()})});
// Forms: wired to placeholder endpoints (data-placeholder-endpoint, labelled
// in the page) with real status handling. Contract (kit launch-recipes):
// 2xx {message?} ok · 422 {errors:{field:msg}} · 429 rate-limited ·
// other 4xx/5xx shown with status · network/timeout distinct. Never
// fake-succeeds: an unconfigured backend returns a real error status.
const AR=document.documentElement.lang==='ar';
const MSG=AR?{sending:'جارٍ الإرسال…',ok:'تم الاستلام.',invalid:'تحقق من الحقول المعلَّمة وحاول مجددًا.',
 rate:'محاولات كثيرة — انتظر قليلًا ثم حاول مجددًا.',failed:'فشل الإرسال: ',network:'فشل الإرسال: لا اتصال بالشبكة.',
 timeout:'انتهت مهلة الإرسال — حاول مجددًا.',placeholder:'[مؤقت: نقطة نهاية النموذج غير مُهيّأة]'}
 :{sending:'Sending…',ok:'Received.',invalid:'Check the marked fields and try again.',
 rate:'Too many attempts — wait a moment and try again.',failed:'Failed: ',network:'Failed: network',
 timeout:'Timed out — try again.',placeholder:'[PLACEHOLDER: form endpoint not configured]'};
$$('form[data-endpoint]').forEach(f=>f.addEventListener('submit',async e=>{e.preventDefault();
 const st=f.querySelector('[role=status]'),ep=f.dataset.endpoint,btn=f.querySelector('[type=submit]');
 window.kitTrack&&kitTrack('lead_submit_attempt');
 if(!ep){st&&(st.textContent=MSG.placeholder);return}
 $$('[aria-invalid]',f).forEach(el=>el.removeAttribute('aria-invalid'));
 st&&(st.textContent=MSG.sending);if(btn)btn.disabled=true;
 const ctl=new AbortController(),timer=setTimeout(()=>ctl.abort(),15000);
 try{const r=await fetch(ep,{method:'POST',body:new FormData(f),signal:ctl.signal,
   headers:{Accept:'application/json'}});
  let data=null;try{data=await r.json()}catch(_){/* non-JSON body: status only */}
  if(r.ok){st&&(st.textContent=(data&&data.message)||MSG.ok);
   if(!/auth/.test(ep))f.reset()}
  else if(r.status===422&&data&&data.errors){
   Object.entries(data.errors).forEach(([name,msg])=>{const el=f.elements[name];
    if(el){el.setAttribute('aria-invalid','true');el.title=msg}});
   st&&(st.textContent=MSG.invalid);
   const first=f.querySelector('[aria-invalid]');first&&first.focus()}
  else if(r.status===429){st&&(st.textContent=MSG.rate)}
  else{st&&(st.textContent=MSG.failed+r.status+((data&&data.message)?' — '+data.message:''))}}
 catch(err){st&&(st.textContent=err&&err.name==='AbortError'?MSG.timeout:MSG.network)}
 finally{clearTimeout(timer);if(btn)btn.disabled=false}}));
window.kitTrack=(name,data={})=>{if(window.__KIT_ANALYTICS__)window.__KIT_ANALYTICS__(name,data);
 else console.info('[analytics placeholder]',name,data)};
$$('[data-event]').forEach(el=>el.addEventListener('click',()=>kitTrack(el.dataset.event)));

// Navigation patterns (references/navigation.md). Static markup is
// truth — aria-current belongs in the HTML (detector reads it);
// this only repairs a stamped page whose nav forgot it.
$$('.nav nav a, footer nav a').forEach(a=>{
  const here=location.pathname.replace(/\/$/,'/index.html');
  if(!document.querySelector('.nav [aria-current]')&&a.pathname===here)
    a.setAttribute('aria-current','page')});
$$('.has-mega>button,.has-mega>a').forEach(b=>
  b.addEventListener('keydown',e=>{if(e.key==='Escape'){
    b.parentElement.querySelector('.mega')?.classList.remove('open');
    b.setAttribute('aria-expanded','false');b.focus()}}));
addEventListener('keydown',e=>{if(e.key==='Escape'){
  const m=$('#menu.open');if(m){m.classList.remove('open');
    const b=$('.burger');b?.setAttribute('aria-expanded','false');b?.focus()}}});
// Listing search/filter: progressive enhancement over the GET form.
// Filters [data-filter-item] cards by [data-tags] + title text; the
// form still submits (URL state) when JS is off or endpoint exists.
$$('form.listing-tools').forEach(f=>{
  const items=$$('[data-filter-item]');
  if(!items.length)return;
  const apply=()=>{const q=(f.querySelector('[name=q]')?.value||'').toLowerCase();
    const t=f.querySelector('[name=topic]')?.value||'';
    let shown=0;
    items.forEach(it=>{const ok=(!q||it.textContent.toLowerCase().includes(q))
      &&(!t||(it.dataset.tags||'').split(' ').includes(t));
      it.hidden=!ok;if(ok)shown++});
    const empty=f.parentElement.querySelector('.listing-empty');
    if(empty)empty.hidden=shown>0};
  f.addEventListener('input',apply);
  f.addEventListener('submit',e=>{if(!f.action||f.action.endsWith(location.pathname)){e.preventDefault();apply()}})});
