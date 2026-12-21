// CMS hook: fetch('/content.json') or replace with CMS endpoint.
const $$=(s,r=document)=>[...r.querySelectorAll(s)];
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
