#!/usr/bin/env python3
"""Kit UI: thin localhost viewer + options picker + live loop.

Files + CLI stay truth. Renders one project from disk per request;
the ONLY browser write is a human pick: explicit Confirm POST,
bound to the OPTIONS.md sha256 the page was rendered from (stale
page = friendly 409 echoing the selections, never silent
overwrite), appended to ui-events.jsonl (seq/id/at, idempotent on
submit_id) + OPTIONS.md pick lines + ui-picks.json latest (atomic).
Agent wake-up is harness-agnostic: `kit_ui.py PROJECT --wait`
long-polls the journal, heartbeats ui-presence.json (page shows
agent-waiting vs amber no-agent), prints ONE JSON event line and
exits 0 (timeout = JSON line, exit 3); `--ack SEQ` records receipt
so a restarted agent resumes at the first unacked event, never
replays acked picks. `--status` / `--set-status` expose/post the
waiting-next banner (ui-status.json). Page live-reloads via
same-origin /app.js polling GET /state (sha changed + untouched =
reload, dirty = banner). No DB/build/CDN/fonts/telemetry, loopback
only, per-run token (never in JS source), Host + Origin check, CSP,
containment. EN/AR authored, dir=rtl. references/kit-ui.md.

Usage:
  kit_ui.py PROJECT [--port 0] [--idle 1800] [--exit-on-pick]
  kit_ui.py PROJECT --wait [--timeout N] [--since SEQ]
  kit_ui.py PROJECT --ack SEQ | --status
  kit_ui.py PROJECT --set-status STATE [--message-en S] [--message-ar S]
  kit_ui.py PROJECT --export FILE.html | --json | --fixtures
Agent flow: build options -> proof -> shown evidence -> serve
(background) -> --wait (blocks, prints pick JSON) -> --ack SEQ ->
gate.py -> --set-status working/done. UI never gates/commits.
Choice contract (hady 2026-12-24): Kit UI is the primary pick
surface for EVERY human pick, chat the recorded fallback
(OPTIONS.md/CHOICE.md chat-fallback reason; detector
choice.presentation). Generic (non-design) decisions are
first-class via CHOICE.md (templates/CHOICE.md): any
"## Axis: slug — EN label / AR label" section with numbered
rows is a pickable axis beside the six fixed design axes in
OPTIONS.md; both manifests may coexist, picks write back to
the manifest that declared the axis, one journal for both.
Navigation (hady pick 2026-12-28, options 2+3 mix): command
rail (axis TOC in the sidebar, `/` jump search, scrollspy,
settled axes collapse) + focus stage (axis tabs and an options
filmstrip on the preview pane, arrow keys flip the pair) +
sticky confirm bar naming the next open axis. Driven by the
vendored Alpine.js CSP build (tools/assets/, MIT, pinned,
offline, no unsafe-eval); the server-rendered form still works
with JS off — Alpine enhances, never gates the pick.
Pair preview: selected option vs next in its axis (wrap), real
image or sandboxed live HTML iframe (sandbox=allow-scripts,
no allow-same-origin) when the row cell is an .html file;
Prefer A/B sets the radio. Confirm carries an action:
continue (next batch) / pivot (pivot direction) / finish
(done — build this; default, back-compat) recorded in the
event + manifest kit-ui-action line, carried by --wait JSON.
"""
import argparse, hashlib, html, json, os, re, secrets, sys, tempfile
import threading, time, uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlencode, urlparse

KIT = Path(__file__).resolve().parent.parent
# axis, OPTIONS.md heading (parse key), pick field, EN label, AR label
AXES = [("colors", "Color options", "colors-pick", "Colors", "الألوان"),
        ("schemas", "Schema options", "schemas-pick", "Schemas", "البنية"),
        ("typography", "Typography options", "typography-pick", "Typography", "الخطوط"),
        ("imagery", "Imagery options", "imagery-pick", "Imagery", "الصور"),
        ("design", "Design options", "design-pick", "Design", "التصميم"),
        ("mark", "Mark options", "mark-pick", "Mark", "العلامة")]
MANIFESTS = ("OPTIONS.md", "CHOICE.md")
ACTIONS = ("continue", "pivot", "finish")
GENERIC_AXIS = re.compile(
    r"(?ims)^##\s+Axis:\s*([a-z][a-z0-9-]*)\s*[—-]\s*([^/\n]+?)"
    r"(?:\s*/\s*([^\n]+?))?\s*$(.*?)(?=^##\s|\Z)")

IMG_EXTS = ("png", "jpe?g", "svg", "webp", "gif")
def _ref(cell, exts):
    """Preview path from a manifest cell in any form agents write:
    bare path, `backticked`, ![alt](path), [label](path),
    ![alt](<path with spaces>), path "title". Bare-path-only parsing
    silently dropped the preview (and its hash binding) for every
    other form. Returns the decoded relative path or None."""
    c = cell.strip().strip("`").strip()
    m = re.search(r"\]\(\s*<([^>]+)>", c) or \
        re.search(r"\]\(\s*([^)\s]+)", c)
    if m:
        c = m.group(1)
    else:
        c = c.split()[0].strip("<>`'\"") if c.split() else ""
    c = unquote(c)
    return c if re.search(r"\.(" + "|".join(exts) + r")$", c, re.I) else None

def _rows(body):
    rows = []
    for line in body.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 2 and cells[0].isdigit():
            img = next((r for c in cells if (r := _ref(c, IMG_EXTS))), None)
            page = next((r for c in cells if (r := _ref(c, ("html?",)))),
                        None)
            rows.append(dict(n=int(cells[0]), name=cells[1],
                             cells=cells[2:], image=img, html=page))
    return rows

def manifest_axes(text, manifest):
    """Axes declared in one manifest: fixed six (OPTIONS.md
    headings) + generic ## Axis: slug sections (either file).
    Returns [{axis, pick, en, ar, manifest, rows}]."""
    clean = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    out, seen = [], set()
    for axis, heading, pk, en, ar in AXES:
        m = re.search(rf"(?ims)^##\s+{re.escape(heading)}\s*$"
                      rf"(.*?)(?=^##\s|\Z)", clean)
        rows = _rows(m.group(1)) if m else []
        if rows:
            out.append(dict(axis=axis, pick=pk, en=en, ar=ar,
                            manifest=manifest, rows=rows))
            seen.add(axis)
    for slug, en, ar, body in GENERIC_AXIS.findall(clean):
        if slug in seen:
            continue
        rows = _rows(body)
        if rows:
            out.append(dict(axis=slug, pick=f"{slug}-pick",
                            en=en.strip(),
                            ar=(ar or en).strip(),
                            manifest=manifest, rows=rows))
            seen.add(slug)
    return out

def project_axes(project):
    axes, texts = [], {}
    for name in MANIFESTS:
        f = project / name
        texts[name] = f.read_text(errors="ignore") if f.exists() else ""
        if texts[name]:
            have = {a["axis"] for a in axes}
            axes += [a for a in manifest_axes(texts[name], name)
                     if a["axis"] not in have]
    return axes, texts

def manifests_sha(project):
    """Stale-binding hash over present manifests AND the preview
    files their rows reference: a pick authorizes the exact
    artifact shown, so a preview changed (or deleted) since the
    page rendered invalidates the pick even when the manifest
    text is untouched. Single OPTIONS.md with no referenced
    previews keeps its plain file sha (back-compat)."""
    present = [n for n in MANIFESTS if (project / n).exists()]
    if not present:
        return None
    axes, _ = project_axes(project)
    previews = sorted({r[k] for a in axes for r in a["rows"]
                       for k in ("image", "html") if r.get(k)})
    if present == ["OPTIONS.md"] and not previews:
        return sha(project / "OPTIONS.md")
    h = hashlib.sha256()
    for n in present:
        h.update(n.encode()); h.update((project / n).read_bytes())
    root = project.resolve()
    for ref in previews:
        h.update(b"\0preview\0"); h.update(ref.encode())
        f = (project / ref).resolve()
        if root in f.parents and f.is_file():
            h.update(f.read_bytes())
        else:
            h.update(b"\0missing\0")
    return h.hexdigest()

STR = {
 "en": dict(title="Kit UI", status="Status", findings="Findings",
   options="Options — your pick", proof="Proof", confirm="Confirm picks",
   none="None of these", notes="Notes (optional)", rec="Recommendation only",
   axis_notes="Note on this axis (optional)", enlarge="Enlarge",
   stale="STALE: session stamp does not match this kit — picks disabled. Re-stamp the session (session_start.py --stamp) and this page reloads itself with the picker; or reload manually.",
   stale_options="OPTIONS.md changed since this page loaded — your picks were NOT saved. They are echoed below; reload and pick again on the fresh options.",
   invalid="That pick is not one of the shown options — nothing was saved.",
   readonly="Read-only snapshot — picks happen in the live viewer or chat.",
   picked="Pick recorded. The agent has been woken; it will read the journal and run gate.py.",
   root="Kit root", project="Project", open_="open", waiting="waiting-human",
   agent_waiting="Agent is waiting for your pick",
   agent_absent="No agent waiting right now — your pick still records and the agent reads it on return",
   settled="Settled", remaining="still to decide", all_settled="All axes settled",
   partial="Partial pick recorded — not done yet, remaining axes above.",
   echo="Your unsaved selections", reload="Reload fresh options",
   changed="Options changed on disk.", reload_now="Reload",
   keys="Tip: click a card, or focus an axis and press 1–9 (N = none).",
   dealt="Dealt by agents.", chosen="Chosen by a human.",
   select="Select an option — preview shows exactly what you are picking.",
   actual="Actual preview", as_ship="as it will ship", previewing="previewing",
   layout="Layout", recommendation="Recommendation", states="States", risk="Risk",
   confirm_pick="Confirm pick", deal_again="None of these — deal again",
   axis_of="Axis", no_preview="No image for this option — its exact name and details are shown.",
   pair="Side by side", prefer_a="Prefer A", prefer_b="Prefer B",
   next_batch="Next batch", pivot="Pivot direction",
   done_build="Done — build this", jump="Jump to axis",
   next_open="Next open", reopen="click heading to reopen",
   stage_keys="←/→ flip pair · / jump search"),
 "ar": dict(title="واجهة العدة", status="الحالة", findings="الملاحظات",
   options="الخيارات — اختيارك", proof="الأدلة", confirm="تأكيد الاختيار",
   none="لا شيء من هذه", notes="ملاحظات (اختياري)", rec="توصية فقط",
   axis_notes="ملاحظة على هذا المحور (اختياري)", enlarge="تكبير",
   stale="قديم: ختم الجلسة لا يطابق هذه العدة — الاختيار معطّل. أعد ختم الجلسة (session_start.py --stamp) وستعيد هذه الصفحة تحميل نفسها مع أداة الاختيار؛ أو أعد التحميل يدويًا.",
   stale_options="تغيّر ملف OPTIONS.md منذ تحميل الصفحة — لم يُحفظ اختيارك. اختيارك معروض أدناه؛ أعد التحميل واختر من جديد.",
   invalid="هذا الاختيار ليس من الخيارات المعروضة — لم يُحفظ شيء.",
   readonly="لقطة للقراءة فقط — الاختيار في العارض الحي أو المحادثة.",
   picked="سُجّل الاختيار. استُدعي الوكيل وسيقرأ السجل ويشغّل gate.py.",
   root="جذر العدة", project="المشروع", open_="مفتوح", waiting="بانتظار الإنسان",
   agent_waiting="الوكيل بانتظار اختيارك",
   agent_absent="لا وكيل بانتظارك الآن — سيُسجّل اختيارك وسيقرأه الوكيل عند عودته",
   settled="حُسم", remaining="ما زال بانتظار القرار", all_settled="حُسمت كل المحاور",
   partial="سُجّل اختيار جزئي — لم ينتهِ بعد، المحاور المتبقية أعلاه.",
   echo="اختياراتك غير المحفوظة", reload="إعادة تحميل الخيارات الجديدة",
   changed="تغيّرت الخيارات على القرص.", reload_now="إعادة التحميل",
   keys="تلميح: انقر بطاقة، أو ركّز على محور واضغط 1–9 (N = لا شيء).",
   dealt="يعرضها الوكلاء.", chosen="يختارها الإنسان.",
   select="اختر خيارًا — المعاينة تُظهر بالضبط ما تختاره.",
   actual="المعاينة الفعلية", as_ship="كما سيُشحن", previewing="قيد المعاينة",
   layout="التخطيط", recommendation="التوصية", states="الحالات", risk="المخاطرة",
   confirm_pick="تأكيد الاختيار", deal_again="لا شيء من هذه — اعرض من جديد",
   axis_of="المحور", no_preview="لا صورة لهذا الخيار — يظهر اسمه وتفاصيله بالضبط.",
   pair="جنبًا إلى جنب", prefer_a="أفضّل أ", prefer_b="أفضّل ب",
   next_batch="الدفعة التالية", pivot="تغيير الاتجاه",
   done_build="انتهى — ابنِ هذا", jump="الانتقال إلى محور",
   next_open="التالي المفتوح", reopen="انقر العنوان لإعادة الفتح",
   stage_keys="←/→ لتبديل الزوج · / للبحث والانتقال")}
APP_JS = """// Kit UI navigation (options 2+3 mix): Alpine CSP component.
// Registered before /alpine.js loads; CSP build = no eval, the
// page CSP (script-src 'self') is unchanged. State only enhances
// navigation — picks remain the server-rendered form POST.
document.addEventListener("alpine:init",function(){
 Alpine.data("kitUi",function(){return{
  query:"", active:"", nextLabel:"",
  sections:function(){return Array.prototype.slice.call(
    document.querySelectorAll("section[data-axis]"));},
  settledAxes:function(){var out=[];
    this.sections().forEach(function(sec){
      if(sec.querySelector('input[type="radio"]:checked'))
        out.push(sec.dataset.axis);});
    return out;},
  refreshBar:function(){
    var bar=document.getElementById("confirm-bar"); if(!bar)return;
    var secs=this.sections(), done=this.settledAxes();
    var next=secs.filter(function(s){
      return done.indexOf(s.dataset.axis)<0;})[0];
    this.nextLabel=done.length+"/"+secs.length+" "+bar.dataset.settledWord
      +(next?" · "+bar.dataset.nextWord+": "+next.getAttribute("aria-label")
             :" · "+bar.dataset.allWord);
    document.querySelectorAll("[data-rail-axis]").forEach(function(a){
      var mark=a.querySelector("[data-rail-mark]");
      if(mark)mark.textContent=
        done.indexOf(a.dataset.railAxis)>=0?"✓":"○";});
  },
  film:function(axis){
    var strip=document.getElementById("filmstrip"); if(!strip)return;
    var sec=document.querySelector('section[data-axis="'+axis+'"]');
    if(!sec)return;
    strip.innerHTML="";
    sec.querySelectorAll(".card").forEach(function(card){
      var r=card.querySelector('input[type="radio"]'); if(!r)return;
      var b=document.createElement("button");
      b.type="button"; b.className="film-item";
      b.dataset.filmAxis=axis; b.dataset.filmValue=r.value;
      b.setAttribute("x-on:click","filmPick");
      var thumb=card.querySelector(".thumb");
      if(thumb){var im=document.createElement("img");
        im.src=thumb.src; im.alt=""; b.appendChild(im);}
      var cap=document.createElement("span");
      var name=card.querySelector("b,.none-label");
      cap.textContent=(r.value==="none"?"—":r.value)+" "+
        (name?name.textContent:"");
      b.appendChild(cap);
      if(r.checked)b.classList.add("on");
      strip.appendChild(b);
    });
    document.querySelectorAll("[data-stage-axis]").forEach(function(tab){
      tab.classList.toggle("on",tab.dataset.stageAxis===axis);});
  },
  select:function(axis,value,focus){
    var r=document.querySelector('input[type="radio"][name="'+axis+
      '"][value="'+value+'"]');
    if(!r)return;
    r.checked=true;
    r.dispatchEvent(new Event("change",{bubbles:true}));
    if(focus)r.focus();
  },
  jumpTo:function(axis){
    var sec=document.querySelector('section[data-axis="'+axis+'"]');
    if(!sec)return;
    sec.classList.remove("collapsed");
    this.active=axis; this.film(axis);
    sec.scrollIntoView({behavior:"smooth",block:"start"});
    sec.focus({preventScroll:true});
  },
  jump:function(e){e.preventDefault();
    this.jumpTo(e.currentTarget.dataset.railAxis||
                e.currentTarget.dataset.stageAxis);},
  toggle:function(e){
    var sec=e.currentTarget.closest("section[data-axis]");
    if(sec){sec.classList.toggle("collapsed");
      this.active=sec.dataset.axis; this.film(sec.dataset.axis);}},
  filter:function(){
    var q=this.query.trim().toLowerCase();
    document.querySelectorAll("[data-rail-axis]").forEach(function(a){
      a.hidden=!!q&&a.textContent.toLowerCase().indexOf(q)<0;});
  },
  filmPick:function(e){
    var b=e.currentTarget;
    this.select(b.dataset.filmAxis,b.dataset.filmValue,false);
    this.film(b.dataset.filmAxis);},
  nextOpen:function(){
    var done=this.settledAxes();
    var next=this.sections().filter(function(s){
      return done.indexOf(s.dataset.axis)<0;})[0];
    if(next)this.jumpTo(next.dataset.axis);},
  keys:function(e){
    var t=e.target;
    if(t.tagName==="TEXTAREA"||t.tagName==="SELECT")return;
    if(e.key==="/"&&!(t.tagName==="INPUT"&&t.type!=="radio")){
      var s=document.getElementById("rail-search");
      if(s){e.preventDefault();s.focus();s.select();} return;}
    if(e.key!=="ArrowLeft"&&e.key!=="ArrowRight")return;
    if(t.tagName==="INPUT"&&t.type!=="radio")return;
    var prefer=document.querySelector("[data-prefer-a]");
    var axis=this.active||(prefer&&prefer.dataset.axis);
    if(!axis)return;
    var radios=Array.prototype.slice.call(document.querySelectorAll(
      'input[type="radio"][name="'+axis+'"]'))
      .filter(function(r){return r.value!=="none";});
    if(radios.length<2)return;
    var i=radios.findIndex(function(r){return r.checked;});
    var dir=(e.key==="ArrowRight"?1:-1)*
      (document.documentElement.dir==="rtl"?-1:1);
    var nxt=radios[(i+dir+radios.length)%radios.length];
    e.preventDefault();
    this.select(axis,nxt.value,true); this.film(axis);
  },
  init:function(){
    var self=this;
    // Settled axes collapse on load (server render stays expanded
    // so no-JS still shows every card); rail/heading reopens.
    this.sections().forEach(function(sec){
      if(sec.dataset.settled==="1")sec.classList.add("collapsed");});
    var first=this.sections()[0];
    if(first){this.active=first.dataset.axis;
      this.film(first.dataset.axis);}
    this.refreshBar();
    document.addEventListener("change",function(e){
      if(e.target.type==="radio"){self.active=e.target.name;
        self.film(e.target.name); self.refreshBar();}});
    if("IntersectionObserver" in window){
      var spy=new IntersectionObserver(function(entries){
        entries.forEach(function(en){
          if(!en.isIntersecting)return;
          var axis=en.target.dataset.axis;
          document.querySelectorAll("[data-rail-axis]").forEach(
            function(a){a.classList.toggle("on",
              a.dataset.railAxis===axis);});
        });},{rootMargin:"-20% 0px -70% 0px"});
      this.sections().forEach(function(sec){spy.observe(sec);});
    }
  }
 };});
});
// Kit UI live loop: poll /state, reload on change (banner if dirty),
// presence dot, keyboard picks. Token read from the page URL only.
(function(){
 var q=new URLSearchParams(location.search), token=q.get("token")||"";
 var sha=document.body.dataset.optionsSha||"", dirty=false;
 var renderedStale=document.body.dataset.stale==="1";
 var banner=document.getElementById("live-banner");
 var dot=document.getElementById("presence-dot"), ptxt=document.getElementById("presence-text");
 document.addEventListener("change",function(){dirty=true;});
 document.addEventListener("input",function(e){if(e.target.tagName==="TEXTAREA")dirty=true;});
 document.querySelectorAll("[data-reload]").forEach(function(b){
   b.addEventListener("click",function(){location.reload();});});
 document.addEventListener("keydown",function(e){
   var t=e.target; if(t.tagName==="TEXTAREA"||t.tagName==="INPUT"&&t.type==="text")return;
   var sec=t.closest?t.closest("section[data-axis]"):null; if(!sec)return;
   var v=/^[1-9]$/.test(e.key)?e.key:(e.key.toLowerCase()==="n"?"none":null); if(!v)return;
   var r=sec.querySelector('input[type="radio"][value="'+v+'"]');
   if(r){r.checked=true;dirty=true;r.focus();}
 });
 function poll(){
   fetch("/state?token="+encodeURIComponent(token)).then(function(r){return r.json();})
   .then(function(s){
     if(dot&&ptxt){dot.className="dot "+(s.agent_waiting?"ok":"amber");
       ptxt.textContent=s.agent_waiting?ptxt.dataset.waiting:ptxt.dataset.absent;}
     // A page rendered stale has no form/Confirm at all: once the
     // session is re-stamped it must reload itself, not sit read-only
     // forever looking like a picker with no submission (issue #55).
     if(renderedStale&&s.stale===false){location.reload();return;}
     if(!renderedStale&&s.stale===true&&!dirty){location.reload();return;}
     if(s.options_sha&&sha&&s.options_sha!==sha){
       if(dirty){if(banner)banner.hidden=false;}else{location.reload();}
     }
   }).catch(function(){});
 }
 function figure(fig,d,letter){
   if(!fig)return;
   fig.querySelector("[data-pv-cap]").textContent=letter+" — "+(d.title||"");
   var img=fig.querySelector("[data-pv-img]"), fr=fig.querySelector("[data-pv-frame]"),
       none=fig.querySelector("[data-pv-none]");
   if(d.html){fr.src=d.html;fr.title=d.title||"";fr.hidden=false;
     img.hidden=true;img.removeAttribute("src");none.hidden=true;}
   else if(d.image){img.src=d.image;img.alt=d.title||"";img.hidden=false;
     fr.hidden=true;fr.removeAttribute("src");none.hidden=true;}
   else{img.hidden=true;img.removeAttribute("src");fr.hidden=true;
     fr.removeAttribute("src");none.hidden=false;}
 }
 function preview(r){
   var pv=document.getElementById("preview"); if(!pv||!r)return;
   var d=r.dataset;
   pv.querySelector("[data-pv-kicker]").textContent=d.kicker||"";
   pv.querySelector("[data-pv-title]").textContent=d.title||"";
   pv.querySelector("[data-pv-sub]").textContent=d.sub||"";
   var pair=pv.querySelector("[data-pv-pair]");
   var radios=Array.prototype.slice.call(
     document.querySelectorAll('input[type="radio"][name="'+r.name+'"]'))
     .filter(function(x){return x.value!=="none";});
   var i=radios.indexOf(r);
   if(pair&&i>=0&&radios.length>1){
     var nxt=radios[(i+1)%radios.length];
     pair.hidden=false;
     pair.querySelector("[data-pv-fig-b]").hidden=false;
     figure(pair.querySelector("[data-pv-fig-a]"),d,"A");
     figure(pair.querySelector("[data-pv-fig-b]"),nxt.dataset,"B");
     var pa=pair.querySelector("[data-prefer-a]"), pb=pair.querySelector("[data-prefer-b]");
     if(pa){pa.hidden=false;pa.dataset.axis=r.name;pa.dataset.value=r.value;}
     if(pb){pb.hidden=false;pb.dataset.axis=r.name;pb.dataset.value=nxt.value;}
   }else if(pair){
     pair.hidden=false;
     figure(pair.querySelector("[data-pv-fig-a]"),d,"A");
     var figB=pair.querySelector("[data-pv-fig-b]"); if(figB)figB.hidden=true;
     var pa2=pair.querySelector("[data-prefer-a]"),
         pb2=pair.querySelector("[data-prefer-b]");
     if(pa2){pa2.hidden=i<0;pa2.dataset.axis=r.name;pa2.dataset.value=r.value;}
     if(pb2)pb2.hidden=true;
   }
   var btn=pv.querySelector("[data-pv-confirm]");
   if(btn)btn.textContent=d.confirm||btn.textContent;
   pv.classList.remove("pv-in"); void pv.offsetWidth; pv.classList.add("pv-in");
   document.querySelectorAll(".card .pv-tag").forEach(function(e){e.hidden=true;});
   var tag=r.closest(".card")&&r.closest(".card").querySelector(".pv-tag");
   if(tag)tag.hidden=false;
 }
 document.addEventListener("click",function(e){
   var b=e.target.closest?e.target.closest("[data-prefer-a],[data-prefer-b]"):null;
   if(!b||!b.dataset.axis)return;
   var r=document.querySelector('input[type="radio"][name="'+b.dataset.axis+
     '"][value="'+b.dataset.value+'"]');
   if(r){r.checked=true;dirty=true;preview(r);r.focus();}
 });
 document.addEventListener("change",function(e){
   if(e.target.type==="radio")preview(e.target);});
 document.querySelectorAll('input[type="radio"]:checked').forEach(preview);
 setInterval(poll,2000); poll();
})();
"""
_LOCK = threading.Lock()

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def now_iso(): return datetime.now(timezone.utc).isoformat()
def field(text, name):
    m = re.search(rf"(?im)^\s*{re.escape(name)}:\s*(.+?)\s*$", text)
    return m.group(1).strip() if m else None
def atomic_json(path, obj):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False))
    os.replace(tmp, path)
def read_json(path, default=None):
    try: return json.loads(Path(path).read_text())
    except Exception: return default

def parse_options(text):
    out = {axis: [] for axis, *_ in AXES}
    for a in manifest_axes(text, "OPTIONS.md"):
        out[a["axis"]] = a["rows"]
    return out

def findings_counts(project):
    f, counts = project / "FINDINGS.md", {}
    if f.exists():
        for line in f.read_text(errors="ignore").splitlines():
            if line.startswith("|") and "---" not in line:
                for s in ("open", "fixed", "waiting-human", "waived-human"):
                    if re.search(rf"\|\s*{s}\s*\|", line):
                        counts[s] = counts.get(s, 0) + 1
    return counts

def fingerprint():
    try:
        sys.path.insert(0, str(KIT / "tools"))
        import session_start
        return session_start.fingerprint(KIT)[1]
    except Exception:
        return "unknown"

def stale():
    stamp = KIT / ".kit-session.json"
    if not stamp.exists(): return False
    try:
        return json.loads(stamp.read_text()).get("fingerprint") not in (None, fingerprint())
    except Exception:
        return True

def events(project):
    p, out = project / "ui-events.jsonl", []
    if p.exists():
        for line in p.read_text(errors="ignore").splitlines():
            try: out.append(json.loads(line))
            except Exception: pass
    return out

def acked_seq(project, default=0):
    a = read_json(project / "ui-ack.json", {})
    return a.get("acked_seq", default) if isinstance(a, dict) else default

def agent_waiting(project):
    p = read_json(project / "ui-presence.json", {})
    return bool(isinstance(p, dict) and p.get("agent_waiting")
                and time.time() - float(p.get("at_epoch", 0)) < 8)

def progress(options, picks):
    axes = [a for a in options if options.get(a)]
    settled = [a for a in axes if picks.get(a)]
    return dict(settled=len(settled), total=len(axes),
                remaining=[a for a in axes if a not in settled],
                complete=bool(axes) and len(settled) == len(axes))

def state(project):
    axes, texts = project_axes(project)
    text = texts["OPTIONS.md"] or texts["CHOICE.md"]
    options = {a["axis"]: a["rows"] for a in axes}
    picks = {a["axis"]: field(texts[a["manifest"]], a["pick"])
             for a in axes}
    ev = events(project)
    proof = sorted(str(p.relative_to(project)) for p in project.rglob("*")
                   if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")
                   and "node_modules" not in p.parts)[:60]
    return dict(kit_root=str(KIT), version=(KIT / "VERSION").read_text().strip()
                if (KIT / "VERSION").exists() else "?",
                fingerprint=fingerprint(), stale=stale(),
                project=str(project), status=field(text, "status"),
                shown=field(text, "shown"), recommendation=field(text, "recommendation"),
                options_sha=manifests_sha(project),
                manifests=[n for n in MANIFESTS if texts[n]],
                axes=[{k: a[k] for k in ("axis", "pick", "en", "ar",
                                         "manifest")} for a in axes],
                options=options, picks=picks, findings=findings_counts(project),
                proof=proof, progress=progress(options, picks),
                agent_waiting=agent_waiting(project),
                agent_status=read_json(project / "ui-status.json"),
                last_seq=ev[-1]["seq"] if ev else 0,
                acked_seq=acked_seq(project),
                latest_event=ev[-1] if ev else None)

def axis_label(axis, lang, axes=None):
    for a in axes or []:
        if a["axis"] == axis:
            return a["ar"] if lang == "ar" else a["en"]
    row = next((r for r in AXES if r[0] == axis), None)
    if row:
        return row[4] if lang == "ar" else row[3]
    return axis

def _preview_pane(project, s, s_, lang, live, token, default, rec,
                  has_sections):
    """Coal actual-preview pane (Mix A): pair A/B figures, meta,
    confirm actions. Split from render() for the complexity floor."""
    esc = html.escape
    pr = s["progress"]
    def img_src(rel):
        return f"/asset?token={token}&path={quote(rel)}" if live else esc(quote(rel))
    def shown_ref(rel):
        return rel if rel and (project / rel).is_file() else None
    # preview pane: pair actual preview (selected vs next, wrap);
    # each figure is the real image or a sandboxed live HTML iframe
    # (allow-scripts only, never allow-same-origin) for .html rows.
    def figure(row, letter, which):
        title = f'{row["name"]}, {s_["as_ship"]}' if row else "—"
        if row and shown_ref(row.get("html")):
            media = (f'<iframe data-pv-frame sandbox="allow-scripts" '
                     f'src="{esc(img_src(row["html"]))}" '
                     f'title="{esc(title)}"></iframe>'
                     '<img data-pv-img hidden alt="">')
            none_hidden = " hidden"
        elif row and shown_ref(row["image"]):
            media = (f'<img data-pv-img src="{esc(img_src(row["image"]))}" '
                     f'alt="{esc(row["name"])}">'
                     '<iframe data-pv-frame sandbox="allow-scripts" hidden></iframe>')
            none_hidden = " hidden"
        else:
            media = ('<img data-pv-img hidden alt="">'
                     '<iframe data-pv-frame sandbox="allow-scripts" hidden></iframe>')
            none_hidden = ""
        prefer = ""
        if live and not s["stale"] and row:
            prefer = (f'<button type="button" class=prefer data-prefer-{which} '
                      f'data-axis="{esc(_ax)}" data-value="{row["n"]}">'
                      f'{s_["prefer_a"] if which == "a" else s_["prefer_b"]}</button>')
        return (f'<figure class=pv-fig data-pv-fig-{which}'
                f'{" hidden" if row is None else ""}>{media}'
                f'<p class=pv-none data-pv-none{none_hidden}>{s_["no_preview"]}</p>'
                f'<figcaption data-pv-cap>{letter} — {esc(title)}</figcaption>'
                f'{prefer}</figure>')
    if default:
        _ax, _lab, dr, dsub, drows = default
        pv_kicker = f'{s_["actual"]} — {dr["n"]}'
        pv_title = f'{dr["name"]}, {s_["as_ship"]}'
        nxt = drows[(drows.index(dr) + 1) % len(drows)] if len(drows) > 1 else None
        pv_confirm = f'{s_["confirm_pick"]} {dr["n"]} →'
    else:
        _ax, dr, nxt = "", None, None
        pv_kicker, pv_title, dsub = s_["actual"], "—", ""
        pv_confirm = s_["confirm"]
    pair = (f'<p class="axis amber">{esc(s_["pair"].upper())}</p>'
            f'<div class=pv-pair data-pv-pair>{figure(dr, "A", "a")}'
            f'{figure(nxt, "B", "b")}</div>')
    # Focus stage: axis tabs + options filmstrip for the default
    # axis (Alpine rebuilds the strip per axis live; export keeps
    # the static strip so the actual options stay visible).
    tabs = "".join(
        f'<button type="button" class="stage-tab'
        f'{" on" if default and m["axis"] == default[0] else ""}" '
        f'data-stage-axis="{esc(m["axis"])}"'
        + (' x-on:click="jump"' if live and not s["stale"] else "")
        + f'>{esc(m["ar"] if lang == "ar" else m["en"])}'
        f'{" ✓" if s["picks"].get(m["axis"]) else ""}</button>'
        for m in s["axes"] if s["options"].get(m["axis"]))
    film_items = ""
    if default:
        for r in default[4]:
            th = (f'<img src="{esc(img_src(shown_ref(r["image"])))}" alt="">'
                  if shown_ref(r["image"]) else "")
            film_items += (
                f'<button type="button" class="film-item'
                f'{" on" if dr and r["n"] == dr["n"] else ""}" '
                f'data-film-axis="{esc(default[0])}" '
                f'data-film-value="{r["n"]}"'
                + (' x-on:click="filmPick"' if live and not s["stale"] else "")
                + f'>{th}<span>{r["n"]} {esc(r["name"])}</span></button>')
    stage = (f'<nav class=stage-tabs aria-label="{esc(s_["jump"])}">{tabs}</nav>'
             f'<div class=filmstrip id="filmstrip">{film_items}</div>'
             f'<span class=keys>{s_["stage_keys"]}</span>') if tabs else ""

    meta = (f'<div class=meta>'
            f'<div><b>{s_["layout"].upper()}</b>{esc(dsub or "—")}</div>'
            f'<div><b>{s_["recommendation"].upper()}</b>{esc(rec or "—")}</div>'
            f'<div><b>{s_["states"].upper()}</b>{s_["settled"]} {pr["settled"]}/{pr["total"]}</div>'
            f'<div><b>{s_["risk"].upper()}</b>{s_["findings"]}: '
            f'{s["findings"].get("open", 0)} {s_["open_"]}</div></div>')
    confirm_btn = ""
    if live and not s["stale"] and has_sections:
        confirm_btn = (
            f'<div class=actions>'
            f'<button class="btn alt" name="action" value="continue">{s_["next_batch"]}</button>'
            f'<button class="btn alt" name="action" value="pivot">{s_["pivot"]}</button>'
            f'<button class=btn name="action" value="finish">{s_["done_build"]} · '
            f'<span data-pv-confirm>{esc(pv_confirm)}</span></button></div>'
            f'<span class=keys>{s_["keys"]}</span>')
    elif not live:
        confirm_btn = f'<p class=readonly>{s_["readonly"]}</p>'
    preview = (f'<aside class=preview id=preview aria-live="polite">'
               f'<p class="axis amber" data-pv-kicker>{esc(pv_kicker.upper())}</p>'
               f'<h2 data-pv-title>{esc(pv_title)}</h2>{stage}{pair}'
               f'<p class=pv-sub data-pv-sub>{esc(dsub)}</p>{meta}{confirm_btn}</aside>')
    return preview

def _nav_chrome(s, s_, lang, live, sections, pr):
    """Command rail (option 2) + sticky confirm bar: sidebar axis
    TOC with jump search, and the next-open bar. Split from
    render() for the complexity floor."""
    esc = html.escape
    confirm_bar = ""
    if live and not s["stale"] and sections:
        nxt_axis = next((m for m in s["axes"]
                         if not s["picks"].get(m["axis"])), None)
        nxt_label = (f'{pr["settled"]}/{pr["total"]} {s_["settled"]}'
                     + (f' · {s_["next_open"]}: '
                        f'{esc(nxt_axis["ar"] if lang == "ar" else nxt_axis["en"])}'
                        if nxt_axis else f' · {s_["all_settled"]}'))
        confirm_bar = (
            f'<div class=confirm-bar id="confirm-bar" '
            f'data-settled-word="{esc(s_["settled"])}" '
            f'data-next-word="{esc(s_["next_open"])}" '
            f'data-all-word="{esc(s_["all_settled"])}">'
            f'<span x-text="nextLabel">{nxt_label}</span>'
            f'<button type="button" class="btn alt dark" '
            f'x-on:click="nextOpen">{s_["next_open"]} ↓</button>'
            f'<button class=btn name="action" value="finish">'
            f'{s_["confirm"]}</button></div>')
    rail = ""
    if sections:
        links = "".join(
            f'<a class=rail-link href="#axis-{esc(m["axis"])}" '
            f'data-rail-axis="{esc(m["axis"])}"'
            + (' x-on:click="jump"' if live and not s["stale"] else "")
            + f'><span data-rail-mark>'
            f'{"✓" if s["picks"].get(m["axis"]) else "○"}</span> '
            f'{i + 1}. {esc(m["ar"] if lang == "ar" else m["en"])}</a>'
            for i, m in enumerate(s["axes"]) if s["options"].get(m["axis"]))
        search = ""
        if live and not s["stale"]:
            search = (f'<input id="rail-search" class=rail-search '
                      f'type="search" x-model="query" x-on:input="filter" '
                      f'placeholder="{esc(s_["jump"])}…  /" '
                      f'aria-label="{esc(s_["jump"])}">')
        rail = (f'<nav class=rail aria-label="{esc(s_["jump"])}">'
                f'{search}{links}</nav>')
    return rail, confirm_bar

def render(project, lang="en", token="", live=True, msg="", echo=None,
           preselect=None):
    """Mix A (hady pick 2026-12-24): Instrument coal sidebar +
    Atelier paper editorial cards + coal actual-preview pane.
    Preview shows the selected option's real image/content."""
    s, s_ = state(project), STR.get(lang, STR["en"])
    rtl = ' dir="rtl"' if lang == "ar" else ""
    esc = html.escape
    latest = s["latest_event"] or {}
    rec = str(s["recommendation"] or "")
    def img_src(rel):
        return f"/asset?token={token}&path={quote(rel)}" if live else esc(quote(rel))
    def shown_ref(rel):
        # A referenced-but-missing preview must read as no preview,
        # never a broken-image icon; hash binding still covers the
        # ref (manifests_sha hashes the missing marker).
        return rel if rel and (project / rel).is_file() else None
    def enlarge(rel):
        if not (live and rel): return ""
        return (f'<a class=enlarge target="_blank" rel="noopener" '
                f'href="/asset?token={token}&path={quote(rel)}">{s_["enlarge"]} ↗</a>')
    # default preview: first settled pick, else recommended, else first
    default = None
    sections = []
    for idx, meta in enumerate(s["axes"]):
        axis, en, ar = meta["axis"], meta["en"], meta["ar"]
        rows = s["options"][axis]
        if not rows: continue
        label = ar if lang == "ar" else en
        cards = []
        for r in rows:
            sub = " · ".join(c for c in r["cells"]
                             if not _ref(c, IMG_EXTS + ("html?",)))
            is_rec = bool(re.search(rf"(?i)option\s*{r['n']}\b|^\s*{r['n']}\b", rec))
            # preselect (axis, n): presentation only (pair preview
            # opens on A vs next); never a pick until human Confirm.
            checked = (preselect == (axis, r["n"])) if preselect else \
                s["picks"].get(axis) == str(r["n"])
            if preselect and checked:
                default = (axis, label, r, sub, rows)
            elif default is None and (checked or is_rec):
                default = (axis, label, r, sub, rows)
            radio = (f'<input type="radio" name="{axis}" value="{r["n"]}"'
                     f'{" checked" if checked else ""} '
                     f'data-kicker="{esc(s_["actual"])} — {r["n"]}" '
                     f'data-title="{esc(r["name"])}, {esc(s_["as_ship"])}" '
                     f'data-sub="{esc(sub)}" '
                     f'data-image="{esc(img_src(shown_ref(r["image"]))) if shown_ref(r["image"]) else ""}" '
                     f'data-html="{esc(img_src(shown_ref(r.get("html")))) if shown_ref(r.get("html")) else ""}" '
                     f'data-confirm="{esc(s_["confirm_pick"])} {r["n"]} →">'
                     if live and not s["stale"] else "")
            thumb = (f'<img class=thumb loading="lazy" '
                     f'src="{esc(img_src(shown_ref(r["image"])))}" '
                     f'alt="{esc(r["name"])}">'
                     if shown_ref(r["image"]) else "")
            cards.append(
                f'<div class="card"><label>{radio}<span class=num>{r["n"]}</span>'
                f'<span class=card-body><b>{esc(r["name"])}</b>'
                f'<span class=sub>{esc(sub)}</span></span>'
                + (f'<em>{s_["rec"].upper()}</em>' if is_rec else "")
                + f'<span class=pv-tag hidden>◉ {s_["previewing"]}</span>'
                + thumb
                + f'</label>{enlarge(shown_ref(r.get("html")) or shown_ref(r["image"]))}</div>')
        none_checked = not preselect and s["picks"].get(axis) == "none"
        if live and not s["stale"]:
            cards.append(
                f'<div class="card none-card"><label>'
                f'<input type="radio" name="{axis}" value="none"'
                f'{" checked" if none_checked else ""} '
                f'data-kicker="{esc(s_["actual"])} — {esc(s_["none"])}" '
                f'data-title="{esc(s_["deal_again"])}" data-sub="" data-image="" data-html="" '
                f'data-confirm="{esc(s_["confirm_pick"])}: {esc(s_["none"])} →">'
                f'<span class=none-label>{s_["deal_again"]}</span></label></div>')
        note = ""
        if live and not s["stale"]:
            prev = esc((latest.get("axis_notes") or {}).get(axis, ""))
            note = (f'<label class=axis-note>{s_["axis_notes"]}'
                    f'<textarea name="notes-{axis}" rows="1">{prev}</textarea></label>')
        pick_val = s["picks"].get(axis)
        picked_name = next((r["name"] for r in rows
                            if str(r["n"]) == pick_val), None)
        settled_line = ""
        if pick_val:
            settled_line = (
                f'<p class=settled-line>✓ {esc(label)} — '
                f'{esc(picked_name or s_["none"])} '
                f'<span>({s_["reopen"]})</span></p>')
        heading = (
            f'<button type="button" class="axis axis-toggle" '
            f'data-axis-toggle="{axis}"'
            + (' x-on:click="toggle"' if live and not s["stale"] else "")
            + f'>{s_["axis_of"]} {idx + 1}/{len(s["axes"])} — '
            f'{esc(label.upper())}'
            f'{" ✓" if pick_val else ""}</button>')
        sections.append(
            f'<section data-axis="{axis}" id="axis-{axis}" tabindex="0" '
            f'data-settled="{"1" if pick_val else "0"}" '
            f'aria-label="{esc(label)}">'
            + heading + settled_line + "".join(cards) + note + "</section>")
    if default is None and s["axes"] and s["options"][s["axes"][0]["axis"]]:
        m0 = s["axes"][0]; r0 = s["options"][m0["axis"]][0]
        default = (m0["axis"], m0["ar"] if lang == "ar" else m0["en"], r0,
                   " · ".join(c for c in r0["cells"]
                              if not _ref(c, IMG_EXTS + ("html?",))),
                   s["options"][m0["axis"]])
    pr = s["progress"]
    pct = int(100 * pr["settled"] / pr["total"]) if pr["total"] else 0
    w = s["agent_waiting"]
    presence = ""
    if live:
        presence = (f'<p class=presence><span id="presence-dot" class="dot {"ok" if w else "amber"}"></span>'
                    f'<span id="presence-text" data-waiting="{esc(s_["agent_waiting"])}" '
                    f'data-absent="{esc(s_["agent_absent"])}">'
                    f'{s_["agent_waiting"] if w else s_["agent_absent"]}</span></p>')
    other = "ar" if lang == "en" else "en"
    lang_link = (f'<a href="/?token={token}&lang={other}">'
                 f'{"عربي" if other == "ar" else "EN"}</a>') if live else ""
    banner = (f'<p class=stale role=alert>{s_["stale"]} '
              f'<button type="button" data-reload>{s_["reload_now"]}'
              f'</button></p>') if s["stale"] and live else (
              f'<p class=stale role=alert>{s_["stale"]}</p>'
              if s["stale"] else "")
    agent_status = ""
    st = s["agent_status"]
    if isinstance(st, dict) and st.get("state"):
        message = st.get(f"message_{lang}") or st.get("message_en") or st.get("message_ar") or ""
        agent_status = (f'<p class=agent-status>{esc(str(st["state"]))}'
                        + (f' — {esc(str(message))}' if message else "") + "</p>")
    echo_html = ""
    if echo:
        items = "".join(f'<li>{esc(axis_label(a, lang, s["axes"]))}: {esc(str(v))}</li>'
                        for a, v in (echo.get("picks") or {}).items() if v)
        notes = "".join(f'<p>{esc(n)}</p>' for n in
                        [echo.get("notes", "")] + list((echo.get("axis_notes") or {}).values()) if n)
        echo_html = (f'<div class=echo><b>{s_["echo"]}</b><ul>{items}</ul>{notes}'
                     f'<a href="/?token={token}&lang={lang}">{s_["reload"]}</a></div>')
    preview = _preview_pane(project, s, s_, lang, live, token,
                            default, rec, bool(sections))
    notes_field = ""
    if live and not s["stale"] and sections:
        notes_field = (f'<label class=notes>{s_["notes"]}'
                       f'<textarea name="notes" rows="2">{esc(latest.get("notes", ""))}</textarea></label>')
    rail, confirm_bar = _nav_chrome(s, s_, lang, live, sections, pr)
    main = (f'<main><h1>{s_["dealt"]}<br><i>{s_["chosen"]}</i></h1>'
            f'<p class=lede>{s_["select"]}</p>{banner}{agent_status}'
            f'{f"<p class=msg role=status>{esc(msg)}</p>" if msg else ""}{echo_html}'
            f'<p id="live-banner" hidden>{s_["changed"]} '
            f'<button id="live-reload" type="button" data-reload>{s_["reload_now"]}</button></p>'
            + ("".join(sections) or "<p>—</p>") + notes_field
            + confirm_bar + "</main>")
    sidebar = (f'<aside class=side><h2 class=brand>{s_["title"]}</h2>'
               f'<p>{s_["project"].upper()}<br>{esc(Path(s["project"]).name)}</p>'
               f'<p>{s_["status"].upper()}<br>{esc(str(s["status"] or s_["waiting"]))}</p>'
               f'<p>{s_["settled"].upper()} {pr["settled"]}/{pr["total"]}</p>'
               f'<div class=bar role=progressbar aria-valuenow="{pct}" '
               f'aria-valuemin="0" aria-valuemax="100"><i style="width:{pct}%"></i></div>'
               f'{presence}{rail}<p class=lang>EN · عربي {lang_link}</p>'
               f'<p class=side-meta>v{esc(s["version"])} · {esc(str(s["fingerprint"]))}<br>'
               f'{s_["findings"]}: {s["findings"].get("open", 0)} {s_["open_"]}, '
               f'{s["findings"].get("waiting-human", 0)} {s_["waiting"]}</p></aside>')
    if live and not s["stale"] and sections:
        body = (f'<div class=shell x-data="kitUi" '
                f'x-on:keydown.window="keys">{sidebar}'
                f'<form class=work method="post" action="/pick?token={token}">'
                f'<input type="hidden" name="options_sha" value="{s["options_sha"]}">'
                f'<input type="hidden" name="lang" value="{lang}">'
                f'<input type="hidden" name="submit_id" value="{uuid.uuid4().hex}">'
                f'{main}{preview}</form></div>')
    else:
        body = f'<div class=shell>{sidebar}<div class=work>{main}{preview}</div></div>'
    # app.js first (registers the Alpine component on alpine:init),
    # then the vendored Alpine CSP build; both same-origin, defer
    # preserves order. Export stays script-free read-only.
    script = (f'<script src="/app.js?token={token}" defer></script>'
              f'<script src="/alpine.js?token={token}" defer></script>'
              if live else "")
    return f"""<!doctype html><html lang="{lang}"{rtl}><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{s_['title']} — {esc(Path(s['project']).name)}</title><style>
*{{box-sizing:border-box}} [hidden]{{display:none!important}}
.card .thumb{{grid-column:1/-1;width:100%;max-height:240px;object-fit:contain;
background:#111418;border:1px solid #e5ddcb;display:block}} body{{margin:0;background:#f6f1e7;color:#111418;
font-family:Inter,system-ui,-apple-system,sans-serif;line-height:1.5}}
.shell{{display:grid;grid-template-columns:230px 1fr;min-height:100vh}}
.work{{display:grid;grid-template-columns:minmax(0,1fr) 520px;min-height:100vh}}
.side{{background:#111418;color:#f6f1e7;padding:26px}}
.side .brand{{font-size:22px;margin:0 0 26px}} .side p{{color:#a7a49b;
font:12px ui-monospace,monospace;line-height:1.7;overflow-wrap:anywhere}}
.side a{{color:#e8a33d}} .bar{{height:8px;background:#333;margin:8px 0 18px}}
.bar i{{display:block;height:100%;background:#e63b2e;transition:width .4s ease}}
.dot{{display:inline-block;width:.7em;height:.7em;border-radius:50%;margin-inline-end:.4em}}
.dot.ok{{background:#2ea043}} .dot.amber{{background:#e8a33d}}
main{{padding:34px;min-width:0}} h1{{font-family:Georgia,'Times New Roman',serif;
font-weight:400;font-size:clamp(32px,4vw,46px);margin:8px 0;line-height:1.12}}
h1 i{{color:#e63b2e}} .lede{{color:#333}} .axis{{font:700 11px ui-monospace,monospace;
color:#b3261e;letter-spacing:.12em;text-transform:uppercase}} .axis.amber{{color:#e8a33d}}
.card{{background:#fffdf7;border-top:5px solid #111418;padding:18px 20px;margin:14px 0;
box-shadow:0 10px 24px rgba(0,0,0,.07);transition:border-color .18s ease,transform .18s ease}}
.card:hover{{transform:translateY(-1px)}} .card:has(:checked){{border-top-color:#e63b2e;
outline:2px solid #e63b2e}} .card:has(:focus-visible),section:focus-visible{{
outline:3px solid #0969da;outline-offset:2px}}
.card label{{display:grid;grid-template-columns:44px minmax(0,1fr) auto;gap:14px;
align-items:center;cursor:pointer}} .card input{{position:absolute;opacity:0}}
.card .num{{font-family:Georgia,serif;font-size:34px}} .card b{{font-size:20px;display:block}}
.card .sub{{color:#555;font-size:14px;overflow-wrap:anywhere}}
.card em{{font:700 10px ui-monospace,monospace;color:#b3261e;font-style:normal}}
.pv-tag{{color:#555;font-size:13px}} .none-card{{background:transparent;box-shadow:none;
border-top:1px solid #d8d0bf}} .none-label{{color:#555}} .none-card label{{grid-template-columns:1fr}}
.enlarge{{font-size:.85em}} .axis-note,.notes{{display:block;margin:12px 0;font-size:.9em}}
textarea{{width:100%;font:inherit;padding:8px;border:1px solid #b9b09a;background:#fffdf7}}
.preview{{background:#111418;color:#f6f1e7;padding:26px;min-width:0}}
.preview h2{{font-family:Georgia,serif;font-weight:400;font-size:30px;margin:6px 0 16px}}
.preview img{{width:100%;border:1px solid #444;display:block}}
.pv-pair{{display:grid;grid-template-columns:1fr 1fr;gap:12px}}
.pv-fig{{margin:0;min-width:0}} .pv-fig figcaption{{color:#a7a49b;font-size:13px;margin:8px 0;overflow-wrap:anywhere}}
.pv-fig iframe{{width:100%;height:260px;border:1px solid #444;background:#fff;display:block}}
.prefer{{background:transparent;color:#f6f1e7;border:1px solid #e8a33d;padding:8px 14px;
font-weight:700;cursor:pointer}} .prefer:hover{{background:#e8a33d;color:#111418}}
.prefer:focus-visible{{outline:3px solid #e8a33d;outline-offset:2px}}
.actions{{display:flex;flex-wrap:wrap;gap:10px}} .btn.alt{{background:transparent;
border:1px solid #f6f1e7;color:#f6f1e7}} .btn.alt:hover{{background:#333}}
.pv-sub{{color:#a7a49b;overflow-wrap:anywhere}} .pv-none{{border:1px dashed #555;padding:18px;color:#a7a49b}}
.meta{{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:16px 0;font-size:13px}}
.meta div{{border-top:1px solid #444;padding-top:8px;overflow-wrap:anywhere}}
.meta b{{color:#e8a33d;font:700 10px ui-monospace,monospace;display:block;letter-spacing:.1em}}
.btn{{background:#e63b2e;color:#fff;padding:14px 26px;font-weight:700;border:0;
font-size:16px;cursor:pointer;transition:transform .15s ease,background .15s ease}}
.btn:hover{{background:#c92f23}} .btn:active{{transform:scale(.98)}}
.btn:focus-visible{{outline:3px solid #e8a33d;outline-offset:2px}}
.keys{{display:block;color:#a7a49b;font-size:12px;margin-top:12px}}
.stale{{background:#b00020;color:#fff;padding:12px}} .msg{{background:#e6f4ea;padding:10px}}
.echo{{background:#fff4e0;border:1px solid #b26a00;padding:12px}}
.agent-status{{background:#eef2ff;padding:8px}} #live-banner{{background:#fff4e0;padding:10px}}
@keyframes pv-in{{from{{opacity:.4;transform:translateY(6px)}}to{{opacity:1;transform:none}}}}
.preview.pv-in img,.preview.pv-in h2{{animation:pv-in .25s ease}}
@keyframes rise{{from{{opacity:0;transform:translateY(10px)}}to{{opacity:1;transform:none}}}}
main section{{animation:rise .35s ease both}}
@media (max-width:1100px){{.work{{grid-template-columns:minmax(0,1fr) 400px}}}}
@media (max-width:820px){{.shell{{grid-template-columns:1fr}} .work{{grid-template-columns:1fr}}
.side{{padding:18px 22px}} main{{padding:22px}} .preview{{order:2}}}}
.rail{{margin:16px 0;display:grid;gap:2px}}
.rail-search{{width:100%;padding:9px 10px;margin-bottom:8px;background:#1c2027;
color:#f6f1e7;border:1px solid #444;font:inherit}}
.rail-search:focus-visible{{outline:3px solid #e8a33d;outline-offset:1px}}
.side .rail-link{{display:block;color:#d8d4c8;text-decoration:none;padding:8px 10px;
font-size:14px;border-inline-start:3px solid transparent}}
.side .rail-link:hover{{background:#1c2027}} .side .rail-link.on{{background:#e63b2e;
color:#fff;border-inline-start-color:#e8a33d}}
.rail-link:focus-visible{{outline:3px solid #e8a33d;outline-offset:1px}}
.axis-toggle{{background:none;border:0;padding:6px 0;cursor:pointer;text-align:start}}
.axis-toggle:focus-visible{{outline:3px solid #0969da;outline-offset:2px}}
section.collapsed .card,section.collapsed .axis-note{{display:none}}
.settled-line{{display:none;color:#2e7d32;font-weight:700}}
.settled-line span{{color:#777;font-weight:400;font-size:13px}}
section.collapsed .settled-line{{display:block}}
.confirm-bar{{position:sticky;bottom:0;z-index:5;display:flex;gap:12px;
align-items:center;flex-wrap:wrap;background:#111418;color:#f6f1e7;
padding:12px 16px;margin-top:18px;box-shadow:0 -8px 24px rgba(0,0,0,.18)}}
.confirm-bar span{{margin-inline-end:auto;font:13px ui-monospace,monospace}}
.btn.alt.dark{{border-color:#f6f1e7}}
.stage-tabs{{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0}}
.stage-tab{{background:transparent;color:#d8d4c8;border:1px solid #555;
border-radius:999px;padding:6px 12px;cursor:pointer;font:inherit;font-size:13px}}
.stage-tab.on{{background:#e63b2e;border-color:#e63b2e;color:#fff;font-weight:700}}
.stage-tab:focus-visible,.film-item:focus-visible{{outline:3px solid #e8a33d;outline-offset:2px}}
.filmstrip{{display:grid;grid-template-columns:repeat(auto-fit,minmax(96px,1fr));
gap:8px;margin:10px 0}}
.film-item{{background:#1c2027;color:#f6f1e7;border:1px solid #444;padding:8px;
cursor:pointer;text-align:start;font:inherit;font-size:12px;overflow-wrap:anywhere}}
.film-item img{{width:100%;height:56px;object-fit:cover;display:block;margin-bottom:6px}}
.film-item.on{{outline:2px solid #e63b2e;border-color:#e63b2e}}
.preview{{position:sticky;top:0;align-self:start;max-height:100vh;overflow:auto}}
.pv-fig iframe{{height:340px}}
@media (max-width:820px){{.preview{{position:static;max-height:none}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important;transition:none!important}}}}
</style></head><body data-options-sha="{s['options_sha'] or ''}" data-stale="{'1' if s['stale'] else '0'}">{body}{script}
</body></html>"""


def apply_pick(project, picks, notes, expect_sha, _stale=None,
               axis_notes=None, submit_id=None, action="finish"):
    """Returns (code, msg, event|None). Idempotent on submit_id:
    a retried/double submit returns the recorded event, no re-apply.
    Picks write back to the manifest declaring each axis
    (OPTIONS.md fixed axes, CHOICE.md generic axes)."""
    with _LOCK:
        if submit_id:
            for ev in events(project):
                if ev.get("id") == submit_id:
                    return 200, "duplicate — already recorded", ev
        axes, texts = project_axes(project)
        if not axes or manifests_sha(project) != expect_sha:
            return 409, "stale OPTIONS.md/CHOICE.md — reload", None
        if (stale() if _stale is None else _stale):
            return 403, "stale session — restart in kit folder", None
        if action not in ACTIONS:
            return 400, "invalid action", None
        valid = {a["axis"]: {str(r["n"]) for r in a["rows"]} | {"none"}
                 for a in axes}
        picks = {a: v for a, v in picks.items() if v}
        if not picks or any(v not in valid.get(a, set()) for a, v in picks.items()):
            return 400, "invalid pick", None
        by_manifest = {}
        for a in axes:
            if a["axis"] in picks:
                by_manifest.setdefault(a["manifest"], []).append(a)
        for name, group in by_manifest.items():
            text = texts[name]
            for a in group:
                line = f"{a['pick']}: {picks[a['axis']]}"
                text = re.sub(rf"(?im)^\s*{re.escape(a['pick'])}:.*$",
                              line, text, count=1) \
                    if field(text, a["pick"]) else \
                    text.rstrip() + f"\n{line}\n"
            aline = f"kit-ui-action: {action}"
            text = re.sub(r"(?im)^\s*kit-ui-action:.*$", aline, text, count=1) \
                if field(text, "kit-ui-action") else \
                text.rstrip() + f"\n{aline}\n"
            tmp = (project / name).with_suffix(".md.tmp")
            tmp.write_text(text); os.replace(tmp, project / name)
            texts[name] = text
        options = {a["axis"]: a["rows"] for a in axes}
        merged = {a["axis"]: field(texts[a["manifest"]], a["pick"])
                  for a in axes}
        pr = progress(options, merged)
        ev = dict(seq=(events(project)[-1]["seq"] + 1) if events(project) else 1,
                  id=submit_id or uuid.uuid4().hex, type="pick", at=now_iso(),
                  picks=picks, notes=notes or "", action=action,
                  axis_notes={a: n for a, n in (axis_notes or {}).items() if n},
                  settled=pr["settled"], total=pr["total"],
                  remaining=pr["remaining"], complete=pr["complete"],
                  manifests=sorted(by_manifest),
                  options_sha_before=expect_sha,
                  options_sha_after=manifests_sha(project),
                  fingerprint=fingerprint())
        with open(project / "ui-events.jsonl", "a") as fh:
            fh.write(json.dumps(ev, ensure_ascii=False) + "\n"); fh.flush()
            os.fsync(fh.fileno())
        atomic_json(project / "ui-picks.json", ev)
        return 200, "recorded", ev

def heartbeat(project, waiting):
    atomic_json(project / "ui-presence.json",
                dict(agent_waiting=waiting, at=now_iso(),
                     at_epoch=time.time(), pid=os.getpid()))

def wait_for_pick(project, timeout=0, since=None, cancel=None):
    """Block for first event seq>since (default: first unacked).
    Returns (event_dict, exit_code): pick=0, timeout=3."""
    if since is None: since = acked_seq(project, default=-1)
    deadline = time.time() + timeout if timeout else None
    heartbeat(project, True); last_beat = time.time()
    try:
        while True:
            ev = [e for e in events(project) if e.get("seq", 0) > since]
            if ev: return ev[0], 0
            if since < 0 and not events(project):
                legacy = read_json(project / "ui-picks.json")
                if isinstance(legacy, dict) and legacy.get("picks"):
                    return dict(seq=0, id="legacy", type="pick", legacy=True,
                                picks=legacy["picks"], notes=legacy.get("notes", "")), 0
            if cancel is not None and cancel.is_set():
                return dict(type="cancelled", since=since,
                            last_seq=state(project)["last_seq"]), 4
            if deadline and time.time() >= deadline:
                return dict(type="timeout", since=since,
                            last_seq=state(project)["last_seq"]), 3
            if time.time() - last_beat > 2:
                heartbeat(project, True); last_beat = time.time()
            time.sleep(0.25)
    finally:
        heartbeat(project, False)

def ack(project, seq):
    atomic_json(project / "ui-ack.json", dict(acked_seq=seq, at=now_iso()))
    return dict(acked_seq=seq)

def set_status(project, status, message_en="", message_ar=""):
    rec = dict(state=status, message_en=message_en,
               message_ar=message_ar, at=now_iso())
    atomic_json(project / "ui-status.json", rec)
    return rec

def status_report(project):
    s = state(project)
    return dict(agent_waiting=s["agent_waiting"], agent_status=s["agent_status"],
                acked_seq=s["acked_seq"], last_seq=s["last_seq"],
                progress=s["progress"], picks=s["picks"],
                latest_event=s["latest_event"], stale=s["stale"])

def serve(project, port=0, idle=1800, exit_on_pick=False, quiet=False,
          preselect=None):
    token = secrets.token_urlsafe(24)
    last = [time.time()]
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def _ok(self, q):
            host = self.headers.get("Host", "")
            if host.split(":")[0] not in ("127.0.0.1", "localhost"):
                return False
            # Localhost is not trust: a cross-site page (or sandboxed
            # iframe, Origin: null) must not reach the picker even if it
            # somehow learned the URL. Browsers always send Origin on
            # POST; headerless non-browser clients still need the token.
            origin = self.headers.get("Origin")
            if origin is not None and origin not in (
                    f"http://{host}", f"http://127.0.0.1:{srv.server_address[1]}",
                    f"http://localhost:{srv.server_address[1]}"):
                return False
            if self.headers.get("Sec-Fetch-Site") == "cross-site":
                return False
            return secrets.compare_digest(q.get("token", [""])[0], token)
        def _send(self, code, body, ctype="text/html; charset=utf-8", extra=None,
                  csp=None):
            b = body if isinstance(body, bytes) else body.encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Security-Policy", csp or
                "default-src 'none'; script-src 'self'; connect-src 'self'; "
                "img-src 'self'; frame-src 'self'; style-src 'unsafe-inline'; form-action 'self'; "
                "base-uri 'none'; frame-ancestors 'none'")
            self.send_header("X-Content-Type-Options", "nosniff")
            for k, v in (extra or {}).items(): self.send_header(k, v)
            self.end_headers(); self.wfile.write(b)
        def do_GET(self):
            last[0] = time.time(); u = urlparse(self.path); q = parse_qs(u.query)
            if not self._ok(q): return self._send(403, "forbidden")
            lang = q.get("lang", ["en"])[0]
            if lang not in STR: lang = "en"
            if u.path == "/app.js":
                return self._send(200, APP_JS, "text/javascript; charset=utf-8")
            if u.path == "/alpine.js":
                # Vendored Alpine.js CSP build (MIT, pinned 3.17.6,
                # tools/assets/ + LICENSE-alpine.md): same-origin,
                # offline, no unsafe-eval. Missing file = picker
                # still works server-rendered, navigation unenhanced.
                f = KIT / "tools" / "assets" / "alpine-csp-3.17.6.min.js"
                if not f.is_file():
                    return self._send(404, "not found")
                return self._send(200, f.read_bytes(),
                                  "text/javascript; charset=utf-8")
            if u.path == "/state":
                s = state(project)
                return self._send(200, json.dumps(dict(
                    options_sha=s["options_sha"], last_seq=s["last_seq"],
                    acked_seq=s["acked_seq"], agent_waiting=s["agent_waiting"],
                    agent_status=s["agent_status"], progress=s["progress"],
                    stale=s["stale"])), "application/json")
            if u.path == "/asset":
                rel = unquote(q.get("path", [""])[0])
                p = (project / rel).resolve()
                if project.resolve() not in p.parents or not p.is_file():
                    return self._send(404, "not found")
                types = {".png": "image/png", ".jpg": "image/jpeg",
                         ".jpeg": "image/jpeg", ".webp": "image/webp", ".gif": "image/gif",
                         ".svg": "image/svg+xml", ".html": "text/html; charset=utf-8",
                         ".htm": "text/html; charset=utf-8"}
                # Live HTML preview: sandboxed opaque origin even when
                # opened directly; inline script/style may run, but it
                # can never reach the picker page or its token.
                csp = ("sandbox allow-scripts" if p.suffix.lower()
                       in (".html", ".htm") else None)
                return self._send(200, p.read_bytes(),
                                  types.get(p.suffix.lower(), "application/octet-stream"),
                                  csp=csp)
            if u.path == "/":
                msg = ""
                if q.get("picked", [""])[0].isdigit():
                    s_ = STR[lang]; pr = state(project)["progress"]
                    msg = s_["picked"] + ("" if pr["complete"] else " " + s_["partial"])
                return self._send(200, render(project, lang, token, msg=msg,
                                              preselect=preselect))
            return self._send(404, "not found")
        def do_POST(self):
            last[0] = time.time(); u = urlparse(self.path); q = parse_qs(u.query)
            if u.path != "/pick" or not self._ok(q): return self._send(403, "forbidden")
            body = self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 65536))
            f = {k: v[0] for k, v in parse_qs(body.decode()).items()}
            lang = f.get("lang", "en") if f.get("lang") in STR else "en"
            declared = [a["axis"] for a in project_axes(project)[0]]
            picks = {a: f.get(a) for a in declared}
            axis_notes = {a: f.get(f"notes-{a}", "") for a in declared}
            code, _msg, ev = apply_pick(project, picks, f.get("notes", ""),
                                        f.get("options_sha", ""),
                                        axis_notes=axis_notes,
                                        submit_id=f.get("submit_id") or None,
                                        action=f.get("action") or "finish")
            if code != 200:
                s_ = STR[lang]
                msg = {409: s_["stale_options"], 403: s_["stale"],
                       400: s_["invalid"]}.get(code, _msg)
                return self._send(code, render(
                    project, lang, token, msg=msg,
                    echo=dict(picks=picks, notes=f.get("notes", ""),
                              axis_notes=axis_notes)))
            loc = "/?" + urlencode(dict(token=token, lang=lang, picked=ev["seq"]))
            self._send(303, "", extra={"Location": loc})
            if exit_on_pick:
                threading.Thread(target=srv.shutdown, daemon=True).start()
    srv = ThreadingHTTPServer(("127.0.0.1", port), H); srv.token = token
    srv.url = f"http://127.0.0.1:{srv.server_address[1]}/?token={token}"
    def watchdog():
        while time.time() - last[0] < idle: time.sleep(5)
        srv.shutdown()
    threading.Thread(target=watchdog, daemon=True).start()
    if not quiet:  # MCP wrapper: stdout is the protocol channel
        print(f"kit-ui: {srv.url}", flush=True)
        print("loopback only; Ctrl-C to stop. Agent: kit_ui.py PROJECT --wait "
              "(blocks, prints pick JSON, exit 0; timeout exit 3), then --ack SEQ.", flush=True)
    return srv

def _fixtures_pair(check, req, td, gev):
    """Pair preview + sandboxed HTML + confirm actions."""
    # pair preview + sandboxed HTML + confirm actions
    h = Path(td) / "pair"; (h / "design").mkdir(parents=True)
    (h / "design" / "a.html").write_text("<h1>A</h1><script>1</script>")
    (h / "design" / "b.html").write_text("<h1>B</h1>")
    (h / "OPTIONS.md").write_text(
        "status: awaiting-pick\nrecommendation: Option 1 (recommendation only)\n\n"
        "## Design options\n| # | name | preview |\n|---|---|---|\n"
        "| 1 | Split hero | design/a.html |\n"
        "| 2 | Stacked hero | design/b.html |\n"
        "| 3 | Grid hero | design/a.html |\n")
    srv3 = serve(h, idle=60)
    t3 = threading.Thread(target=srv3.serve_forever, daemon=True); t3.start()
    base3 = f"http://127.0.0.1:{srv3.server_address[1]}"
    code, hdrs, pair_page = req(f"{base3}/?token={srv3.token}")
    check("pair A/B actual preview + Prefer A/B",
          code == 200 and "data-pv-pair" in pair_page
          and "A — Split hero" in pair_page and "B — Stacked hero" in pair_page
          and "Prefer A" in pair_page and "Prefer B" in pair_page
          and 'data-prefer-b' in pair_page)
    check("html iframe sandbox allow-scripts, no same-origin, frame-src self",
          'sandbox="allow-scripts"' in pair_page
          and "allow-same-origin" not in pair_page
          and "frame-src 'self'" in hdrs.get("Content-Security-Policy", "")
          and "/asset?token=" in pair_page and "design/a.html" in pair_page)
    code, hdrs, asset = req(f"{base3}/asset?token={srv3.token}&path=design/a.html")
    check("html asset served sandboxed opaque-origin",
          code == 200 and "<h1>A</h1>" in asset
          and hdrs.get("Content-Security-Policy") == "sandbox allow-scripts")
    check("three confirm actions EN + AR",
          all(f'name="action" value="{a}"' in pair_page for a in ACTIONS)
          and "Next batch" in pair_page and "Pivot direction" in pair_page
          and "Done — build this" in pair_page
          and "أفضّل أ" in render(h, "ar", token="t")
          and "انتهى — ابنِ هذا" in render(h, "ar", token="t"))
    check("recommendation labelled Recommendation, not Changes (issue #60)",
          "<b>RECOMMENDATION</b>Option 1" in pair_page
          and "<b>CHANGES</b>" not in pair_page
          and "<b>التوصية</b>" in render(h, "ar")
          and "<b>التغييرات</b>" not in render(h, "ar"))
    code, hdrs, _ = req(f"{base3}/pick?token={srv3.token}", dict(
        design="2", action="pivot", options_sha=manifests_sha(h),
        lang="en", submit_id="pair-1"))
    hev = events(h)
    check("action pivot recorded event + manifest line",
          code == 303 and hev[0]["action"] == "pivot"
          and "kit-ui-action: pivot" in (h / "OPTIONS.md").read_text())
    ev_w, code_w = wait_for_pick(h, timeout=1, since=0)
    check("--wait JSON carries action", code_w == 0 and ev_w["action"] == "pivot")
    srv3.shutdown(); t3.join(5)
    code, _, ev_c = apply_pick(h, {"design": "1"}, "", manifests_sha(h),
                               _stale=False, action="continue")
    check("action continue recorded, line replaced",
          code == 200 and ev_c["action"] == "continue"
          and "kit-ui-action: continue" in (h / "OPTIONS.md").read_text()
          and "kit-ui-action: pivot" not in (h / "OPTIONS.md").read_text())
    code, _, _ = apply_pick(h, {"design": "1"}, "", manifests_sha(h),
                            _stale=False, action="ship-it")
    check("invalid action refused 400, no event",
          code == 400 and len(events(h)) == 2)
    code, _, ev_f = apply_pick(h, {"design": "3"}, "", manifests_sha(h),
                               _stale=False)
    check("default action finish (back-compat)",
          code == 200 and ev_f["action"] == "finish"
          and gev["action"] == "finish")
    # preview refs in every form agents write must preview + bind
    q = Path(td) / "refs"; (q / "design").mkdir(parents=True)
    for n in ("a.png", "b.png", "d.gif"):
        (q / "design" / n).write_bytes(b"\x89PNG")
    (q / "design" / "c.html").write_text("<h1>C</h1>")
    (q / "OPTIONS.md").write_text(
        "status: awaiting-pick\n\n## Design options\n"
        "| # | name | preview |\n|---|---|---|\n"
        "| 1 | Md image | ![one](design/a.png) |\n"
        "| 2 | Backtick | `design/b.png` |\n"
        "| 3 | Link html | [preview](design/c.html) |\n"
        "| 4 | Gif | design/d.gif |\n"
        "| 5 | Missing | design/nope.png |\n")
    rows = project_axes(q)[0][0]["rows"]
    check("preview refs markdown/backtick/link/gif parsed",
          [r["image"] or r["html"] for r in rows[:4]] ==
          ["design/a.png", "design/b.png", "design/c.html", "design/d.gif"])
    qpage = render(q, "en", token="t")
    check("card thumbnails + hidden-media CSS + missing=no broken img",
          qpage.count("class=thumb") == 3
          and "[hidden]{display:none!important}" in qpage
          and "nope.png" not in qpage.split("data-pv-pair")[0].split("Missing")[1][:400])
    sha_before = manifests_sha(q)
    (q / "design" / "a.png").write_bytes(b"changed")
    check("markdown-ref preview bytes hash-bound",
          manifests_sha(q) != sha_before)
    one = Path(td) / "one"; one.mkdir()
    (one / "OPTIONS.md").write_text(
        "status: awaiting-pick\n\n## Design options\n"
        "| # | name | preview |\n|---|---|---|\n| 1 | Only |  |\n")
    check("single-option axis hides pair figure B",
          "data-pv-fig-b hidden" in render(one, "en", token="t"))
    nav = render(h, "en", token="t")
    check("command rail + jump search + scrollspy hooks (option 2)",
          'data-rail-axis="design"' in nav and 'id="rail-search"' in nav
          and 'x-model="query"' in nav and 'href="#axis-design"' in nav
          and 'id="axis-design"' in nav and "IntersectionObserver" in APP_JS)
    check("focus stage tabs + filmstrip + arrow flip (option 3)",
          'data-stage-axis="design"' in nav and 'id="filmstrip"' in nav
          and 'data-film-value="2"' in nav and "ArrowRight" in APP_JS
          and "filmPick" in nav)
    check("sticky confirm bar names next open axis",
          'id="confirm-bar"' in nav and "Next open" in nav
          and 'x-text="nextLabel"' in nav
          and "position:sticky" in nav)
    check("Alpine CSP vendored, no eval, script order app->alpine",
          'x-data="kitUi"' in nav and 'alpine:init' in APP_JS
          and nav.index("/app.js") < nav.index("/alpine.js")
          and "unsafe-eval" not in nav)
    alpine_file = KIT / "tools" / "assets" / "alpine-csp-3.17.6.min.js"
    check("vendored alpine file pinned sha256 + licence present",
          alpine_file.is_file()
          and sha(alpine_file) ==
          "4f1fac7f289fcd8ef4d00f8d0d99a002afe0bcc98c8807bc585b0992bf7fc892"
          and b"eval(" not in alpine_file.read_bytes()
          and (KIT / "tools" / "assets" / "LICENSE-alpine.md").is_file())
    check("settled axis collapsible + summary line, no-JS expanded",
          'data-settled="1"' in nav and "settled-line" in nav
          and "section.collapsed .card" in nav
          and 'class="card" hidden' not in nav)
    check("nav EN/AR strings",
          "Jump to axis" in nav
          and "الانتقال إلى محور" in render(h, "ar", token="t")
          and "التالي المفتوح" in render(h, "ar", token="t"))

def fixtures():
    import urllib.request, urllib.error
    checks = []
    def check(name, cond):
        checks.append(name); assert cond, name
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k): return None
    opener = urllib.request.build_opener(NoRedirect)
    def req(url, data=None, headers=None):
        try:
            rq = urllib.request.Request(url, data=urlencode(data).encode() if data else None,
                                        headers=headers or {})
            r = opener.open(rq)
            return r.status, dict(r.headers), r.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, dict(e.headers), e.read().decode()
    globals()["stale"] = lambda: False  # fixtures independent of live stamp
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "proj"; (p / "design").mkdir(parents=True)
        (p / "design" / "c1.png").write_bytes(b"\x89PNG")
        (p / "OPTIONS.md").write_text(
            "status: awaiting-pick\nshown: yes\nrecommendation: Option 1 (recommendation only)\n\n"
            "## Color options\n| # | name | hex | image |\n|---|---|---|---|\n"
            "| 1 | Olive | #556B2F | design/c1.png |\n| 2 | Teal | #008080 | design/c1.png |\n\n"
            "## Design options\n| # | name | image |\n|---|---|---|\n| 1 | Split | design/c1.png |\n")
        (p / "FINDINGS.md").write_text("| K-1 | x | open |\n| K-2 | y | waiting-human |\n")
        srv = serve(p, idle=60)
        t = threading.Thread(target=srv.serve_forever, daemon=True); t.start()
        base = f"http://127.0.0.1:{srv.server_address[1]}"
        code, hdrs, page = req(f"{base}/?token={srv.token}")
        check("HTTP page + cards", code == 200 and "Olive" in page)
        check("CSP script-src self", "script-src 'self'" in hdrs.get("Content-Security-Policy", ""))
        check("presence amber + progress 0/2", "dot amber" in page and "Settled 0/2" in page)
        check("Mix A shell + actual preview + motion",
              "Dealt by agents" in page and "Actual preview" in page
              and "data-pv-img" in page and "prefers-reduced-motion" in page
              and "Confirm pick" in page)
        check("card :has + enlarge + axis notes + keys",
              ":has(:checked)" in page and "Enlarge" in page
              and 'name="notes-colors"' in page and "1–9" in page)
        code, _, _ = req(f"{base}/"); check("no-token 403", code == 403)
        for label, hdrs in (("cross-site Origin 403", {"Origin": "https://evil.example"}),
                            ("opaque null Origin 403", {"Origin": "null"}),
                            ("cross-site Sec-Fetch 403", {"Sec-Fetch-Site": "cross-site"})):
            code, _, _ = req(f"{base}/pick?token={srv.token}",
                             dict(colors="1", options_sha="x"), headers=hdrs)
            check(label, code == 403)
        code, _, _ = req(f"{base}/?token={srv.token}",
                         headers={"Origin": base, "Sec-Fetch-Site": "same-origin"})
        check("same-origin Origin ok", code == 200)
        code, _, _ = req(f"{base}/asset?token={srv.token}&path=../OPTIONS.md")
        check("traversal 404", code == 404)
        code, _, js = req(f"{base}/app.js?token={srv.token}")
        check("/app.js poll, token not in JS", code == 200 and "/state" in js
              and srv.token not in js and "setInterval(poll,2000)" in js)
        code, _, alp = req(f"{base}/alpine.js?token={srv.token}")
        check("/alpine.js vendored CSP build served same-origin",
              code == 200 and len(alp) > 50000 and srv.token not in alp)
        code, _, _ = req(f"{base}/alpine.js")
        check("/alpine.js no-token 403", code == 403)
        code, _, stj = req(f"{base}/state?token={srv.token}")
        sj = json.loads(stj)
        check("/state JSON", code == 200 and sj["progress"]["total"] == 2
              and sj["agent_waiting"] is False and sj["options_sha"])
        submit_id = re.search(r'name="submit_id" value="([0-9a-f]+)"', page).group(1)
        code, hdrs, _ = req(f"{base}/pick?token={srv.token}", dict(
            colors="2", notes="warm please", **{"notes-colors": "teal ok"},
            options_sha=sj["options_sha"], lang="ar", submit_id=submit_id))
        check("PRG 303 lang preserved", code == 303
              and "lang=ar" in hdrs.get("Location", "") and "picked=1" in hdrs["Location"])
        code, _, page_ar = req(base + hdrs["Location"])
        check("AR picked + partial + axis heading AR",
              "سُجّل الاختيار" in page_ar and "جزئي" in page_ar and "الألوان" in page_ar)
        ev = events(p)
        check("journal seq/id/axis-notes/partial", len(ev) == 1 and ev[0]["seq"] == 1
              and ev[0]["id"] == submit_id and ev[0]["axis_notes"] == {"colors": "teal ok"}
              and ev[0]["complete"] is False and ev[0]["remaining"] == ["design"])
        check("ui-picks latest compat", json.loads((p / "ui-picks.json").read_text())["seq"] == 1)
        code, _, dup = apply_pick(p, {"colors": "1"}, "", "stale-sha",
                                  _stale=False, submit_id=submit_id)
        check("idempotent duplicate returns recorded", code == 200 and dup["seq"] == 1
              and len(events(p)) == 1)
        code, _, body = req(f"{base}/pick?token={srv.token}", dict(
            design="1", notes="keep me", options_sha=sj["options_sha"],
            lang="ar", submit_id="other"))
        check("stale 409 friendly AR echo + reload", code == 409 and "keep me" in body
              and "لم يُحفظ" in body and "lang=ar" in body and "التصميم" in body)
        srv.shutdown(); t.join(5)
        st = state(p)
        check("parse + findings + progress partial",
              st["options"]["colors"][0]["name"] == "Olive"
              and st["findings"] == {"open": 1, "waiting-human": 1}
              and st["progress"] == dict(settled=1, total=2, remaining=["design"], complete=False))
        code, _, ev2 = apply_pick(p, {"design": "none"}, "", manifests_sha(p), _stale=False)
        check("second pick seq2 complete + OPTIONS line", code == 200 and ev2["seq"] == 2
              and ev2["complete"] and "design-pick: none" in (p / "OPTIONS.md").read_text())
        check("none radio rechecked", 'value="none" checked' in render(p, "en", token="x"))
        code, _, _ = apply_pick(p, {"colors": "99"}, "", manifests_sha(p), _stale=False)
        check("invalid 400", code == 400)
        ack(p, 2)
        check("ack recorded", acked_seq(p) == 2 and status_report(p)["last_seq"] == 2)
        result = {}
        wt = threading.Thread(target=lambda: result.update(
            zip(("ev", "code"), wait_for_pick(p, timeout=10))), daemon=True)
        wt.start(); time.sleep(0.4)
        check("presence heartbeat while waiting", agent_waiting(p) is True
              and "Agent is waiting" in render(p, "en", token="x"))
        apply_pick(p, {"colors": "1"}, "changed mind", manifests_sha(p), _stale=False)
        wt.join(5)
        check("--wait wakes with one event exit 0", result["code"] == 0
              and result["ev"]["seq"] == 3 and result["ev"]["picks"] == {"colors": "1"})
        check("presence cleared after wait", agent_waiting(p) is False)
        ack(p, 3)
        ev_t, code_t = wait_for_pick(p, timeout=0.3)
        check("--wait timeout distinct exit 3", code_t == 3 and ev_t["type"] == "timeout")
        set_status(p, "working", "Building your pick", "أبني اختيارك")
        check("ui-status banner EN/AR", "Building your pick" in render(p, "en", token="x")
              and "أبني اختيارك" in render(p, "ar", token="x"))
        html_ar = render(p, "ar", live=False)
        check("AR RTL + export read-only no JS", 'dir="rtl"' in html_ar
              and "الخيارات" in html_ar and "<script" not in html_ar
              and "Confirm" not in render(p, "en", live=False))
        globals()["stale"] = lambda: True
        stale_page = render(p, "en", token="x")
        globals()["stale"] = lambda: False
        check("stale session banner + picks disabled",
              "STALE" in stale_page and "<form" not in stale_page)
        check("stale page: no stray radios, reload button + hint, "
              "auto-reload on re-stamp (issue #55)",
              'type="radio"' not in stale_page
              and 'data-stale="1"' in stale_page
              and "data-reload" in stale_page
              and "reloads itself" in stale_page
              and 'data-stale="0"' in render(p, "en", token="t")
              and "renderedStale&&s.stale===false" in APP_JS)
        # legacy ui-picks (pre-journal) resume + ack suppresses replay
        q = Path(td) / "legacy"; q.mkdir()
        (q / "OPTIONS.md").write_text("status: awaiting-pick\n")
        atomic_json(q / "ui-picks.json", dict(picks={"colors": "1"}, notes="old"))
        ev_l, code_l = wait_for_pick(q, timeout=1)
        ack(q, 0)
        _, code_l2 = wait_for_pick(q, timeout=0.3)
        check("legacy pick delivered once, ack stops replay",
              code_l == 0 and ev_l["legacy"] and code_l2 == 3)
        # --exit-on-pick
        srv2 = serve(p, idle=60, exit_on_pick=True)
        t2 = threading.Thread(target=srv2.serve_forever, daemon=True); t2.start()
        base2 = f"http://127.0.0.1:{srv2.server_address[1]}"
        code, _, _ = req(f"{base2}/pick?token={srv2.token}", dict(
            colors="2", options_sha=manifests_sha(p), lang="en",
            submit_id="exit-test"))
        t2.join(5)
        check("--exit-on-pick shuts server", code == 303 and not t2.is_alive())
        # preview-bound pick: changing a shown preview invalidates
        bound = manifests_sha(p)
        (p / "design" / "c1.png").write_bytes(b"\x89PNG-changed")
        code, _, _ = apply_pick(p, {"colors": "1"}, "", bound,
                                _stale=False)
        check("changed preview refuses pick 409 (re-ask)",
              code == 409 and manifests_sha(p) != bound)
        (p / "design" / "c1.png").write_bytes(b"\x89PNG")
        check("restored preview restores binding",
              manifests_sha(p) == bound)
        # generic-axis CHOICE.md: non-design pick, no OPTIONS.md
        g = Path(td) / "generic"; g.mkdir()
        (g / "CHOICE.md").write_text(
            "status: awaiting-pick\ndecision: runtime + database\n"
            "recommendation: Option 1 (recommendation only)\n\n"
            "## Axis: runtime — Runtime / بيئة التشغيل\n"
            "| # | name | rationale |\n|---|---|---|\n"
            "| 1 | Rust | one binary, low memory |\n"
            "| 2 | Python | fastest to ship |\n\n"
            "## Axis: database — Database / قاعدة البيانات\n"
            "| # | name | rationale |\n|---|---|---|\n"
            "| 1 | SQLite | embedded, zero ops |\n"
            "| 2 | Postgres | concurrent writers |\n")
        gst = state(g)
        check("generic axes parsed EN/AR, no design axis forced",
              [a["axis"] for a in gst["axes"]] == ["runtime", "database"]
              and gst["axes"][0]["ar"] == "بيئة التشغيل"
              and "Runtime" in render(g, "en", token="t")
              and "بيئة التشغيل" in render(g, "ar", token="t"))
        code, _, gev = apply_pick(g, {"runtime": "2", "database": "none"},
                                  "", manifests_sha(g), _stale=False)
        check("generic pick writes CHOICE.md + journal event",
              code == 200 and gev["complete"]
              and gev["picks"] == {"runtime": "2", "database": "none"}
              and "runtime-pick: 2" in (g / "CHOICE.md").read_text()
              and events(g)[0]["manifests"] == ["CHOICE.md"])
        code, _, _ = apply_pick(g, {"design": "1"}, "",
                                manifests_sha(g), _stale=False)
        check("undeclared axis pick refused 400", code == 400)
        _fixtures_pair(check, req, td, gev)
        print(f"kit_ui fixtures: {len(checks)}/{len(checks)} passed "
              f"({'; '.join(checks)}; loopback+token+Host+CSP in code)")
    return 0

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("project", nargs="?")
    ap.add_argument("--port", type=int, default=0)
    ap.add_argument("--idle", type=int, default=1800)
    ap.add_argument("--exit-on-pick", action="store_true")
    ap.add_argument("--wait", action="store_true")
    ap.add_argument("--timeout", type=float, default=0)
    ap.add_argument("--since", type=int, default=None)
    ap.add_argument("--ack", type=int, default=None)
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--set-status")
    ap.add_argument("--message-en", default=""); ap.add_argument("--message-ar", default="")
    ap.add_argument("--export"); ap.add_argument("--json", action="store_true")
    ap.add_argument("--fixtures", action="store_true")
    a = ap.parse_args(argv)
    if a.fixtures: return fixtures()
    if not a.project: ap.error("PROJECT required")
    project = Path(a.project).resolve()
    if not project.is_dir(): print(f"no project dir: {project}"); return 2
    if a.wait:
        ev, code = wait_for_pick(project, timeout=a.timeout, since=a.since)
        print(json.dumps(ev, ensure_ascii=False), flush=True); return code
    if a.ack is not None:
        print(json.dumps(ack(project, a.ack))); return 0
    if a.set_status:
        print(json.dumps(set_status(project, a.set_status,
                                    a.message_en, a.message_ar), ensure_ascii=False))
        return 0
    if a.status: print(json.dumps(status_report(project), indent=2, ensure_ascii=False)); return 0
    if a.json: print(json.dumps(state(project), indent=2, ensure_ascii=False)); return 0
    if a.export:
        Path(a.export).write_text(render(project, live=False))
        print(f"exported read-only snapshot: {a.export}"); return 0
    srv = serve(project, a.port, a.idle, exit_on_pick=a.exit_on_pick)
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
