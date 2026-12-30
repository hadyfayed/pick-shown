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
only, per-run token under a session lease (idle + absolute expiry,
revoked on shutdown; never in JS source), Host + Origin check, CSP,
containment. EN/AR authored, dir=rtl. references/kit-ui.md.

Usage:
  kit_ui.py PROJECT [--port 0] [--idle 1800] [--lease 28800] [--exit-on-pick]
  kit_ui.py PROJECT --wait [--timeout N] [--since SEQ]
  kit_ui.py PROJECT --ack SEQ | --status
  kit_ui.py PROJECT --set-status STATE [--message-en S] [--message-ar S]
  kit_ui.py PROJECT --export FILE.html [--interactive] [--lang en|ar]
  kit_ui.py PROJECT --json | --fixtures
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
with JS off — Alpine enhances, never gates the pick. ONE Alpine
component owns all page state (pair preview/Prefer, presence,
dirty/stale, x-for tabs/filmstrip): draft autosave to
localStorage keyed by options_sha (cache, never truth), live
update swaps rail/main/preview in place preserving
picks/notes/scroll (no morph plugin), Cmd-K palette + axis
filters, ? shortcuts overlay, roving-tabindex tabs/filmstrip,
x-transition motion (reduced-motion honoured), live sidebar
progress, autogrow notes with rail dot + unsaved indicator,
toast + density/backdrop toggles.
Multi-pick / mix (hady pick 2026-12-29, option 1 tray): an axis
may declare <!-- kit-ui: mode=multi|mix max=3 parts=hero,colors -->
under its heading (default single, unchanged). Multi/mix axes
render checkboxes + a sticky mix tray (recipe + take-from part
selects); none stays exclusive. Manifest records design-pick: 2+3
and design-mix: hero=2 colors=3; journal adds pick_sets/mixes
additively (picks stays "2+3" for old consumers). Server enforces
distinct/1..max/valid rows/none-alone/mix sources in the set.
Pair preview: selected option vs next in its axis (wrap), real
image or sandboxed live HTML iframe (sandbox=allow-scripts,
no allow-same-origin) when the row cell is an .html file;
Prefer A/B sets the radio. Confirm carries an action:
continue (next batch) / pivot (pivot direction) / finish
(done — build this; default, back-compat) recorded in the
event + manifest kit-ui-action line, carried by --wait JSON.
Design picks (hady 2026-12-29, KIT-124): A1 confirm bottom
sheet over the dimmed stage (picks+notes+preview hashes+
Reopen per axis, open axis named, Done blocked, Esc/back
records nothing; no-JS submits directly as before) + B1/B2
preview lightbox (drag wipe default with arrow keys, toggle
to synced side-by-side zoom/pan with hold-Space blink,
actual-size + backdrop, focus trap/return) + C2 coal loser
tray (sticky under the axis, verdict chips + note<=280 per
non-picked option, stamps on cards; journal verdicts written
on confirm only — kill+note/pin semantics in
references/kit-ui.md) + D2/D1 mobile <=820px (preview bottom
sheet + sticky filmstrip/confirm, hamburger opens the command
rail as a drawer from inline-start) + F3 export (native
<details>, print stylesheet, 0KB script default; F1 inline
Alpine only via explicit --interactive, static script only,
all text escaped).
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

def _axis_config(body, rows):
    """Opt-in multi/mix declaration under an axis heading:
    <!-- kit-ui: mode=multi|mix max=3 parts=hero,colors -->.
    Default single; invalid values degrade to single, never guess
    a wider pick than declared."""
    cfg = dict(mode="single", max=1, parts=[])
    m = re.search(r"<!--\s*kit-ui:\s*([^>]*?)-->", body)
    if not m:
        return cfg
    kv = dict(re.findall(r"(mode|max|parts)=([^\s]+)", m.group(1)))
    if kv.get("mode") in ("multi", "mix"):
        cfg["mode"] = kv["mode"]
        try:
            cfg["max"] = max(1, min(int(kv.get("max", 3)), len(rows)))
        except ValueError:
            cfg["max"] = min(3, len(rows))
        cfg["parts"] = [x for x in kv.get("parts", "").split(",")
                        if re.fullmatch(r"[a-z][a-z0-9-]*", x)]
        if cfg["parts"] and cfg["mode"] == "multi":
            cfg["mode"] = "mix"
    return cfg

def manifest_axes(text, manifest):
    """Axes declared in one manifest: fixed six (OPTIONS.md
    headings) + generic ## Axis: slug sections (either file).
    Returns [{axis, pick, en, ar, manifest, rows, mode, max,
    parts}]."""
    out, seen = [], set()
    for axis, heading, pk, en, ar in AXES:
        m = re.search(rf"(?ims)^##\s+{re.escape(heading)}\s*$"
                      rf"(.*?)(?=^##\s|\Z)", text)
        body = m.group(1) if m else ""
        rows = _rows(re.sub(r"<!--.*?-->", "", body, flags=re.S))
        if rows:
            out.append(dict(axis=axis, pick=pk, en=en, ar=ar,
                            manifest=manifest, rows=rows,
                            **_axis_config(body, rows)))
            seen.add(axis)
    for slug, en, ar, body in GENERIC_AXIS.findall(text):
        if slug in seen:
            continue
        rows = _rows(re.sub(r"<!--.*?-->", "", body, flags=re.S))
        if rows:
            out.append(dict(axis=slug, pick=f"{slug}-pick",
                            en=en.strip(),
                            ar=(ar or en).strip(),
                            manifest=manifest, rows=rows,
                            **_axis_config(body, rows)))
            seen.add(slug)
    return out

def parse_pick_set(value):
    """'2' -> ['2'], '2+3' -> ['2','3'], 'none' -> ['none'],
    list passthrough; None when malformed/duplicated/none-mixed."""
    if value is None:
        return []
    vals = value if isinstance(value, (list, tuple)) else \
        str(value).split("+")
    vals = [str(v).strip() for v in vals if str(v).strip()]
    if not vals:
        return []
    if len(set(vals)) != len(vals):
        return None
    if "none" in vals and len(vals) > 1:
        return None
    if any(v != "none" and not v.isdigit() for v in vals):
        return None
    return vals

def parse_mix(value):
    """'hero=2 colors=3' -> {hero: '2', colors: '3'} ({} if bad)."""
    out = {}
    for part, src in re.findall(r"([a-z][a-z0-9-]*)=(\d+)",
                                value or ""):
        out[part] = src
    return out

VERDICTS = ("picked", "keep", "kill", "pin", "none")

def preview_hash(project, row):
    """sha256 of the exact preview file shown for a row (image
    or live HTML), None when the row has no preview on disk."""
    for k in ("image", "html"):
        rel = row.get(k)
        if rel and (project / rel).is_file():
            return hashlib.sha256(
                (project / rel).read_bytes()).hexdigest()
    return None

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
   stage_keys="←/→ flip pair · / jump search",
   palette="Jump to axis or option", palette_hint="↑↓ move · Enter go · Esc close",
   help="Keyboard shortcuts", close="Close",
   hide_rejected="Hide rejected", only_unsettled="Only unsettled",
   unsaved="Unsaved changes", draft_restored="Draft restored — not yet confirmed",
   updated="Options updated — your picks and notes were kept",
   updated_lost="Options updated — an option you picked is gone, please re-pick that axis",
   apply_update="Apply update", density="Compact density",
   backdrop="Light preview backdrop",
   sc_palette="Cmd/Ctrl-K — jump palette", sc_jump="/ — jump search",
   sc_flip="←/→ — flip the A/B pair", sc_pick="1–9 / N — pick in focused axis",
   sc_help="? — this overlay", sc_close="Esc — close overlay",
   multi_hint="Pick up to {max} — mix them", mix_tray="Mix tray",
   recipe="Recipe", take_from="Take {part} from",
   confirm_mix="Confirm mix", max_reached="Max {max} for this axis",
   mix_empty="Tick options to build the mix",
   review_kicker="Review before it ships",
   confirm_n="Confirm {n} picks", axis_open_n="{n} axis still open",
   all_ready="every axis settled", still_open="— still open —",
   reopen_word="Reopen", back_to="Back to {axis} (next open)",
   back="Back", sheet_hint="Hash-bound to the previews you saw. Esc closes, nothing recorded yet.",
   done_blocked="Done is blocked until {axis} is settled.",
   loser_tray="Loser tray — notes the agent must read",
   verdict_keep="Keep", verdict_kill="Kill", verdict_pin="Pin",
   verdict_none="No verdict", verdict_picked="Picked",
   stamp_keep="KEPT", stamp_kill="KILLED", stamp_pin="PINNED FOR NEXT BATCH",
   stamp_picked="KEEP · PICKED",
   vnote_ph="Why did it lose? (optional, ≤280)",
   wipe="Wipe", side_by_side="Side by side", blink="Blink: hold Space",
   zoom="Zoom", actual_size="Actual size", lightbox="Preview lightbox",
   wipe_hint="Drag / ← → keys move the wipe. Same pixels, same scale — difference is only the design.",
   blink_hint="hold Space to blink-compare", pan_synced="pan synced",
   menu="Menu", expand_preview="Full preview", shrink_preview="Shrink preview",
   export_kicker="Exported pick session", export_title="Chosen by a human.",
   export_title_i="Recorded exactly.", journal="Journal",
   export_hint="Collapse/expand + print stylesheet, still 0 KB script. No wipe/slider — pair shown stacked.",
   preview_note_hash="Preview, note & hash {hash} — native <details>, expands with zero JavaScript",
   interactive_hint="Interactive export — read-only, picks frozen, no submit, no network."),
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
   stage_keys="←/→ لتبديل الزوج · / للبحث والانتقال",
   palette="الانتقال إلى محور أو خيار", palette_hint="↑↓ للتنقل · Enter للذهاب · Esc للإغلاق",
   help="اختصارات لوحة المفاتيح", close="إغلاق",
   hide_rejected="إخفاء المرفوض", only_unsettled="غير المحسوم فقط",
   unsaved="تغييرات غير محفوظة", draft_restored="استُعيدت المسودة — لم تُؤكَّد بعد",
   updated="حُدّثت الخيارات — حُفظ اختيارك وملاحظاتك",
   updated_lost="حُدّثت الخيارات — خيار اخترته اختفى، أعد اختيار ذلك المحور",
   apply_update="تطبيق التحديث", density="كثافة مدمجة",
   backdrop="خلفية معاينة فاتحة",
   sc_palette="Cmd/Ctrl-K — لوحة الانتقال", sc_jump="/ — بحث الانتقال",
   sc_flip="←/→ — تبديل زوج أ/ب", sc_pick="1–9 / N — الاختيار في المحور المركّز",
   sc_help="? — هذه اللوحة", sc_close="Esc — إغلاق اللوحة",
   multi_hint="اختر حتى {max} — وامزج بينها", mix_tray="صينية المزج",
   recipe="الوصفة", take_from="خذ {part} من",
   confirm_mix="تأكيد المزج", max_reached="الحد الأقصى {max} لهذا المحور",
   mix_empty="علّم على الخيارات لبناء المزج",
   review_kicker="راجع قبل أن يُشحن",
   confirm_n="تأكيد {n} اختيارات", axis_open_n="{n} محور ما زال مفتوحًا",
   all_ready="حُسمت كل المحاور", still_open="— ما زال مفتوحًا —",
   reopen_word="إعادة فتح", back_to="عودة إلى {axis} (التالي المفتوح)",
   back="عودة", sheet_hint="مرتبط ببصمات المعاينات التي رأيتها. Esc يغلق، ولا يُسجَّل شيء بعد.",
   done_blocked="«انتهى» محظور حتى يُحسم {axis}.",
   loser_tray="صينية الخاسرين — ملاحظات يجب أن يقرأها الوكيل",
   verdict_keep="إبقاء", verdict_kill="استبعاد", verdict_pin="تثبيت",
   verdict_none="بلا حكم", verdict_picked="مُختار",
   stamp_keep="أُبقي", stamp_kill="استُبعد", stamp_pin="مثبّت للدفعة التالية",
   stamp_picked="إبقاء · مُختار",
   vnote_ph="لماذا خسر؟ (اختياري، ≤280)",
   wipe="مسح", side_by_side="جنبًا إلى جنب", blink="وميض: اضغط المسافة مطولًا",
   zoom="تكبير", actual_size="الحجم الفعلي", lightbox="عارض المعاينة",
   wipe_hint="اسحب / مفاتيح ← → تحرّك المسح. نفس البكسلات ونفس المقياس — الفرق هو التصميم فقط.",
   blink_hint="اضغط المسافة مطولًا للمقارنة بالوميض", pan_synced="تحريك متزامن",
   menu="القائمة", expand_preview="معاينة كاملة", shrink_preview="تصغير المعاينة",
   export_kicker="جلسة اختيار مُصدَّرة", export_title="اختارها إنسان.",
   export_title_i="وسُجّلت بالضبط.", journal="السجل",
   export_hint="طيّ/توسيع + ورقة طباعة، وبلا أي سكربت. لا مسح/منزلق — الزوج معروض مكدّسًا.",
   preview_note_hash="المعاينة والملاحظة والبصمة {hash} — عنصر <details> أصلي، يتوسع بلا جافاسكربت",
   interactive_hint="تصدير تفاعلي — للقراءة فقط، الاختيارات مجمّدة، بلا إرسال ولا شبكة.")}
APP_JS = """// Kit UI: ONE Alpine CSP component owns all page state (nav 2+3,
// pair preview + Prefer, presence, dirty/stale, draft autosave,
// live update, Cmd-K palette, filters, keyboard/a11y, notes,
// toast/density/backdrop). Registered before /alpine.js loads;
// CSP build = no eval, page CSP (script-src 'self') unchanged.
// Alpine enhances only: picks remain the server-rendered form
// POST bound to options_sha; localStorage holds a draft cache
// keyed by that sha, never truth. No morph plugin: live update
// swaps three server-rendered regions (rail/main/preview) and
// re-inits Alpine on them, preserving picks/notes/scroll.
document.addEventListener("alpine:init", function () {
 Alpine.data("kitUi", function () { return {
  query: "", active: "", nextLabel: "", axes: [], picks: {},
  tabItems: [], filmItems: [],
  pvKicker: "", pvTitle: "", pvSub: "", pvConfirm: "",
  pvACap: "", pvAImage: null, pvAHtml: null, pvATitle: "",
  pvAShowFig: true, pvAShowImg: false, pvAShowFrame: false,
  pvAShowNone: true,
  pvBCap: "", pvBImage: null, pvBHtml: null, pvBTitle: "",
  pvBShowFig: false, pvBShowImg: false, pvBShowFrame: false,
  pvBShowNone: true,
  preferAxis: "", preferAValue: "", preferBValue: "",
  showPreferA: false, showPreferB: false,
  presenceText: "", presenceClass: "dot amber",
  dirty: false, changedBanner: false, pendingSha: "",
  toastText: "", toastOpen: false,
  paletteOpen: false, paletteQuery: "", paletteItems: [],
  paletteIndex: 0, helpOpen: false,
  hideRejected: false, onlyUnsettled: false,
  densityCompact: false, densityPressed: "false",
  backdropLight: false, backdropPressed: "false",
  sheetOpen: false, sheetItems: [], sheetTitle: "", sheetBlocked: "",
  pendingAction: "finish", sheetConfirmDisabled: false,
  sheetBackLabel: "", confirmLabel: "",
  lbOpen: false, lbMode: "wipe", lbTitle: "", lbKicker: "",
  wipe: 58, wipeStyle: "", wipeHandleStyle: "", lbZoom: 100,
  lbZoomStyle: "", blink: false, lbActual: false,
  lbActualPressed: "false", wipePressed: "true", sidePressed: "false",
  railOpen: false, railExpanded: "false", pvFull: false,
  pvExpanded: "false", dragging: false,
  settledCount: 0, totalCount: 0, progressStyle: "width:0%",
  progressAria: 0, settledLabel: "",
  sha: "", token: "", renderedStale: false, updating: false,
  lastFocus: null, toastTimer: null, draftTimer: null, str: {},

  sections: function () {
    return Array.prototype.slice.call(
      document.querySelectorAll("section[data-axis]")); },
  axisObj: function (axis) {
    return this.axes.filter(function (a) {
      return a.axis === axis; })[0] || null; },
  reduced: function () {
    return window.matchMedia &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches; },

  scan: function () {
    var self = this;
    this.axes = this.sections().map(function (sec) {
      var options = Array.prototype.slice.call(
        sec.querySelectorAll("input[data-kicker]")).map(function (r) {
        var card = r.closest(".card");
        var name = card && card.querySelector("b,.none-label");
        var thumb = card && card.querySelector(".thumb");
        return { value: r.value, name: name ? name.textContent : r.value,
          thumb: thumb ? thumb.src : null, kicker: r.dataset.kicker || "",
          title: r.dataset.title || "", sub: r.dataset.sub || "",
          image: r.dataset.image || "", html: r.dataset.html || "",
          hash: r.dataset.hash || "", optName: r.dataset.name || "",
          confirm: r.dataset.confirm || "" };
      });
      var checkedVals = Array.prototype.slice.call(
        sec.querySelectorAll("input[data-kicker]:checked")).map(function (r) {
        return r.value; });
      var note = sec.querySelector("textarea");
      return { axis: sec.dataset.axis,
        label: sec.getAttribute("aria-label") || sec.dataset.axis,
        options: options, pick: checkedVals.join("+"),
        mode: sec.dataset.mode || "single",
        max: parseInt(sec.dataset.max || "1", 10),
        note: note ? note.value : "" };
    });
    this.picks = {};
    this.axes.forEach(function (a) { self.picks[a.axis] = a.pick; });
  },

  buildTabs: function () {
    var self = this;
    this.tabItems = this.axes.map(function (a) {
      var on = a.axis === self.active;
      return { axis: a.axis,
        label: a.label + (a.pick ? " ✓" : ""),
        cls: "stage-tab" + (on ? " on" : ""),
        sel: on ? "true" : "false", tab: on ? 0 : -1 };
    });
  },
  buildFilm: function () {
    var a = this.axisObj(this.active);
    if (!a) { this.filmItems = []; return; }
    var picked = a.pick ? a.pick.split("+") : [];
    var roving = picked[0] || (a.options[0] && a.options[0].value);
    this.filmItems = a.options.map(function (o) {
      var on = picked.indexOf(o.value) >= 0;
      return { axis: a.axis, value: o.value,
        label: (o.value === "none" ? "—" : o.value) + " " + o.name,
        thumb: o.thumb, showThumb: !!o.thumb,
        cls: "film-item" + (on ? " on" : ""),
        sel: on ? "true" : "false",
        tab: o.value === roving ? 0 : -1 };
    });
  },

  setFigure: function (side, opt) {
    var p = side === "a" ? "pvA" : "pvB";
    this[p + "Cap"] = side.toUpperCase() + " — " + (opt ? opt.title : "");
    this[p + "Title"] = opt ? opt.title : "";
    this[p + "Image"] = opt && opt.image && !opt.html ? opt.image : null;
    this[p + "Html"] = opt && opt.html ? opt.html : null;
    this[p + "ShowImg"] = !!(opt && opt.image && !opt.html);
    this[p + "ShowFrame"] = !!(opt && opt.html);
    this[p + "ShowNone"] = !(opt && (opt.image || opt.html));
    this[p + "ShowFig"] = !!opt;
    // Alpine CSP forbids expressions on <iframe>: paint it from
    // state here (sandbox attrs stay server-rendered).
    var fig = document.querySelector(
      "[data-pv-fig-" + side + "] iframe");
    if (fig) {
      if (opt && opt.html) {
        if (fig.getAttribute("src") !== opt.html) fig.src = opt.html;
        fig.title = opt.title; fig.hidden = false;
      } else { fig.removeAttribute("src"); fig.hidden = true; }
    }
  },
  previewFor: function (axis, value) {
    var a = this.axisObj(axis);
    if (!a) return;
    var opt = a.options.filter(function (o) {
      return o.value === value; })[0] || a.options[0];
    if (!opt) return;
    this.pvKicker = opt.kicker; this.pvTitle = opt.title;
    this.pvSub = opt.sub; this.pvConfirm = opt.confirm;
    var numbered = a.options.filter(function (o) {
      return o.value !== "none"; });
    var i = numbered.indexOf(opt);
    var nxt = i >= 0 && numbered.length > 1
      ? numbered[(i + 1) % numbered.length] : null;
    this.setFigure("a", opt);
    this.setFigure("b", nxt);
    this.preferAxis = axis;
    this.preferAValue = opt.value;
    this.preferBValue = nxt ? nxt.value : "";
    this.showPreferA = i >= 0;
    this.showPreferB = !!nxt;
    document.querySelectorAll(".card .pv-tag").forEach(function (e) {
      e.hidden = true; });
    var r = document.querySelector('input[name="' + axis +
      '"][value="' + opt.value + '"]');
    var tag = r && r.closest(".card") &&
      r.closest(".card").querySelector(".pv-tag");
    if (tag) tag.hidden = false;
  },
  preferA: function () {
    this.select(this.preferAxis, this.preferAValue, true); },
  preferB: function () {
    this.select(this.preferAxis, this.preferBValue, true); },

  select: function (axis, value, focus, toggle) {
    var r = document.querySelector('input[name="' + axis +
      '"][value="' + value + '"]');
    if (!r) return;
    if (toggle && r.type === "checkbox") {
      r.checked = !r.checked;
      r.dispatchEvent(new Event("change", { bubbles: true }));
    } else if (!r.checked) {
      r.checked = true;
      r.dispatchEvent(new Event("change", { bubbles: true }));
    } else {
      this.active = axis; this.previewFor(axis, value);
      this.buildTabs(); this.buildFilm();
    }
    if (focus) r.focus();
  },
  refreshTray: function (axis) {
    var sec = document.querySelector(
      'section[data-axis="' + axis + '"]');
    if (!sec) return;
    var a = this.axisObj(axis);
    var picked = a && a.pick ? a.pick.split("+") : [];
    var recipe = sec.querySelector("[data-mix-recipe]");
    if (recipe) recipe.textContent = picked.length
      ? picked.join(" + ") : (sec.dataset.mixEmpty || "");
    sec.querySelectorAll("select[data-mix-part]").forEach(
      function (sel) {
        Array.prototype.forEach.call(sel.options, function (o) {
          o.disabled = !!o.value &&
            picked.indexOf(o.value) < 0;
        });
        if (sel.value && picked.indexOf(sel.value) < 0)
          sel.value = "";
      });
  },
  refreshTrays: function () {
    var self = this;
    this.axes.forEach(function (a) { self.refreshTray(a.axis); });
  },
  onChange: function (e) {
    if (e.target.name && e.target.name.indexOf("verdict-") === 0) {
      this.dirty = true; this.refreshVerdicts();
      this.saveDraftSoon(); return;
    }
    if (e.target.tagName === "SELECT" &&
        e.target.dataset.mixPart) {
      this.dirty = true; this.saveDraftSoon(); return;
    }
    if (e.target.type !== "radio" &&
        e.target.type !== "checkbox") return;
    var axis = e.target.name, a = this.axisObj(axis);
    if (e.target.type === "checkbox" && e.target.checked) {
      var sec = e.target.closest("section[data-axis]");
      var boxes = Array.prototype.slice.call(
        sec.querySelectorAll('input[type="checkbox"]:checked'));
      if (e.target.value === "none") {
        boxes.forEach(function (b) {
          if (b !== e.target) b.checked = false; });
      } else {
        boxes.forEach(function (b) {
          if (b.value === "none") b.checked = false; });
        var numbered = boxes.filter(function (b) {
          return b.value !== "none"; });
        if (a && numbered.length > a.max) {
          e.target.checked = false;
          this.toast((sec.dataset.maxReached || "")
            .replace("{max}", a.max));
        }
      }
    }
    this.scan();
    a = this.axisObj(axis);
    this.active = axis;
    this.dirty = true;
    this.previewFor(axis, e.target.value);
    this.buildTabs(); this.buildFilm(); this.refreshTray(axis);
    this.refreshProgress(); this.refreshRail(); this.applyFilters();
    this.refreshVerdicts();
    this.saveDraftSoon();
  },
  onInput: function (e) {
    if (e.target.name && e.target.name.indexOf("vnote-") === 0) {
      this.dirty = true; this.saveDraftSoon(); return;
    }
    if (e.target.tagName !== "TEXTAREA") return;
    this.dirty = true;
    this.autogrow(e.target);
    var sec = e.target.closest("section[data-axis]");
    if (sec) {
      var a = this.axisObj(sec.dataset.axis);
      if (a) a.note = e.target.value;
    }
    this.refreshRail();
    this.saveDraftSoon();
  },
  autogrow: function (el) {
    el.style.height = "auto";
    el.style.height = Math.min(el.scrollHeight, 180) + "px";
  },
  autogrowAll: function () {
    var self = this;
    document.querySelectorAll("textarea").forEach(function (t) {
      self.autogrow(t); });
  },

  refreshProgress: function () {
    var self = this;
    this.settledCount = this.axes.filter(function (a) {
      return !!a.pick; }).length;
    this.totalCount = this.axes.length;
    var pct = this.totalCount
      ? Math.round(100 * this.settledCount / this.totalCount) : 0;
    this.progressStyle = "width:" + pct + "%";
    this.progressAria = pct;
    this.settledLabel = (this.str.settled || "") + " " +
      this.settledCount + "/" + this.totalCount;
    var next = this.axes.filter(function (a) { return !a.pick; })[0];
    this.nextLabel = this.settledCount + "/" + this.totalCount + " " +
      (this.str.settled || "") + (next
        ? " · " + (this.str.next || "") + ": " + next.label
        : " · " + (this.str.all || ""));
  },
  refreshRail: function () {
    var self = this;
    document.querySelectorAll("[data-rail-axis]").forEach(function (link) {
      var a = self.axisObj(link.dataset.railAxis);
      if (!a) return;
      var mark = link.querySelector("[data-rail-mark]");
      if (mark) mark.textContent = a.pick ? "✓" : "○";
      var dot = link.querySelector("[data-note-dot]");
      if (dot) dot.hidden = !a.note;
    });
  },

  jumpTo: function (axis) {
    var sec = document.querySelector(
      'section[data-axis="' + axis + '"]');
    if (!sec) return;
    sec.classList.remove("collapsed");
    this.setExpanded(sec, true);
    this.active = axis;
    this.buildTabs(); this.buildFilm();
    var a = this.axisObj(axis);
    if (a) this.previewFor(axis,
      (a.pick || "").split("+")[0] || (a.options[0] && a.options[0].value));
    sec.scrollIntoView({ behavior: this.reduced() ? "auto" : "smooth",
      block: "start" });
    sec.focus({ preventScroll: true });
  },
  jump: function (e) {
    e.preventDefault();
    if (this.railOpen) this.closeRail();
    this.jumpTo(e.currentTarget.dataset.railAxis ||
      e.currentTarget.dataset.stageAxis);
  },
  setExpanded: function (sec, open) {
    var btn = sec.querySelector("[data-axis-toggle]");
    if (btn) btn.setAttribute("aria-expanded", open ? "true" : "false");
  },
  toggle: function (e) {
    var sec = e.currentTarget.closest("section[data-axis]");
    if (!sec) return;
    sec.classList.toggle("collapsed");
    this.setExpanded(sec, !sec.classList.contains("collapsed"));
    this.active = sec.dataset.axis;
    this.buildTabs(); this.buildFilm();
  },
  nextOpen: function () {
    var next = this.axes.filter(function (a) { return !a.pick; })[0];
    if (next) this.jumpTo(next.axis);
  },
  filmPick: function (e) {
    this.active = e.currentTarget.dataset.filmAxis;
    this.select(e.currentTarget.dataset.filmAxis,
      e.currentTarget.dataset.filmValue, false);
    this.buildFilm();
  },

  filter: function () { this.applyFilters(); },
  filterChange: function (e) {
    if (e.target.id === "filter-rejected")
      this.hideRejected = e.target.checked;
    if (e.target.id === "filter-unsettled")
      this.onlyUnsettled = e.target.checked;
    this.applyFilters();
  },
  applyFilters: function () {
    var q = this.query.trim().toLowerCase();
    var self = this;
    this.sections().forEach(function (sec) {
      var a = self.axisObj(sec.dataset.axis);
      var axisHit = !q || (a && a.label.toLowerCase().indexOf(q) >= 0);
      sec.hidden = !!(self.onlyUnsettled && a && a.pick);
      sec.querySelectorAll(".card").forEach(function (card) {
        var r = card.querySelector(
          'input[type="radio"],input[type="checkbox"]');
        var hide = false;
        if (self.hideRejected && a && a.pick && r &&
            a.pick.split("+").indexOf(r.value) < 0) hide = true;
        if (q && !axisHit &&
            card.textContent.toLowerCase().indexOf(q) < 0) hide = true;
        card.hidden = hide;
      });
    });
    document.querySelectorAll("[data-rail-axis]").forEach(function (link) {
      var a = self.axisObj(link.dataset.railAxis);
      link.hidden = !!((q && link.textContent.toLowerCase()
          .indexOf(q) < 0) ||
        (self.onlyUnsettled && a && a.pick));
    });
  },

  toast: function (msg) {
    if (!msg) return;
    var self = this;
    this.toastText = msg; this.toastOpen = true;
    clearTimeout(this.toastTimer);
    this.toastTimer = setTimeout(function () {
      self.toastOpen = false; }, 4000);
  },
  toggleDensity: function () {
    this.densityCompact = !this.densityCompact;
    this.densityPressed = this.densityCompact ? "true" : "false";
    document.querySelector(".shell").classList.toggle(
      "compact", this.densityCompact);
    try { localStorage.setItem("kitui-density",
      this.densityCompact ? "compact" : "comfortable"); } catch (e) {}
  },
  toggleBackdrop: function () {
    this.backdropLight = !this.backdropLight;
    this.backdropPressed = this.backdropLight ? "true" : "false";
    document.querySelector(".shell").classList.toggle(
      "pv-light", this.backdropLight);
    try { localStorage.setItem("kitui-backdrop",
      this.backdropLight ? "light" : "dark"); } catch (e) {}
  },

  draftKey: function () { return "kitui-draft:" + this.sha; },
  collectDraft: function () {
    var notes = document.querySelector('textarea[name="notes"]');
    var axisNotes = {};
    this.axes.forEach(function (a) { axisNotes[a.axis] = a.note; });
    var mixes = {};
    document.querySelectorAll("select[data-mix-part]").forEach(
      function (sel) {
        if (sel.value) mixes[sel.name] = sel.value; });
    var verdicts = {}, vnotes = {};
    document.querySelectorAll("input[name^='verdict-']:checked")
      .forEach(function (r) { verdicts[r.name] = r.value; });
    document.querySelectorAll("input[name^='vnote-']")
      .forEach(function (r) { if (r.value) vnotes[r.name] = r.value; });
    return { picks: this.picks, mixes: mixes,
      notes: notes ? notes.value : "", verdicts: verdicts,
      vnotes: vnotes, axisNotes: axisNotes, at: Date.now() };
  },
  saveDraftSoon: function () {
    var self = this;
    clearTimeout(this.draftTimer);
    this.draftTimer = setTimeout(function () { self.saveDraft(); }, 300);
  },
  saveDraft: function () {
    if (!this.sha || this.renderedStale) return;
    try { localStorage.setItem(this.draftKey(),
      JSON.stringify(this.collectDraft())); } catch (e) {}
  },
  pruneDrafts: function () {
    try {
      var now = Date.now(), keys = [];
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i);
        if (k && k.indexOf("kitui-draft:") === 0) keys.push(k);
      }
      var self = this;
      keys.map(function (k) {
        var at = 0;
        try { at = JSON.parse(localStorage.getItem(k)).at || 0; }
        catch (e) {}
        return { k: k, at: at };
      }).sort(function (x, y) { return y.at - x.at; })
        .forEach(function (row, idx) {
          if (row.k !== self.draftKey() &&
              (idx >= 5 || now - row.at > 7 * 24 * 3600 * 1000))
            localStorage.removeItem(row.k);
        });
    } catch (e) {}
  },
  restoreDraft: function () {
    var draft = null;
    try { draft = JSON.parse(localStorage.getItem(this.draftKey())); }
    catch (e) {}
    if (!draft) return false;
    var changed = false, self = this;
    Object.keys(draft.picks || {}).forEach(function (axis) {
      var value = draft.picks[axis];
      if (!value || self.picks[axis] === value) return;
      var any = false;
      value.split("+").forEach(function (v) {
        var r = document.querySelector('input[name="' +
          axis + '"][value="' + v + '"]');
        if (r) { r.checked = true; any = true; }
      });
      if (any) { self.picks[axis] = value;
        var a = self.axisObj(axis); if (a) a.pick = value;
        changed = true; }
    });
    Object.keys(draft.mixes || {}).forEach(function (name) {
      var sel = document.querySelector(
        'select[name="' + name + '"]');
      if (sel && sel.value !== draft.mixes[name]) {
        sel.value = draft.mixes[name]; changed = true; }
    });
    Object.keys(draft.axisNotes || {}).forEach(function (axis) {
      var t = document.querySelector(
        'textarea[name="notes-' + axis + '"]');
      if (t && draft.axisNotes[axis] &&
          t.value !== draft.axisNotes[axis]) {
        t.value = draft.axisNotes[axis];
        var a = self.axisObj(axis);
        if (a) a.note = t.value;
        changed = true;
      }
    });
    var notes = document.querySelector('textarea[name="notes"]');
    if (notes && draft.notes && notes.value !== draft.notes) {
      notes.value = draft.notes; changed = true;
    }
    Object.keys(draft.verdicts || {}).forEach(function (name) {
      var r = document.querySelector('input[name="' + name +
        '"][value="' + draft.verdicts[name] + '"]');
      if (r && !r.checked) { r.checked = true; changed = true; }
    });
    Object.keys(draft.vnotes || {}).forEach(function (name) {
      var r = document.querySelector('input[name="' + name + '"]');
      if (r && r.value !== draft.vnotes[name]) {
        r.value = draft.vnotes[name]; changed = true; }
    });
    if (changed) { this.dirty = true; this.toast(this.str.draft); }
    return changed;
  },

  openPalette: function () {
    this.lastFocus = document.activeElement;
    this.paletteOpen = true; this.paletteQuery = "";
    this.buildPalette();
    var self = this;
    this.$nextTick(function () {
      var input = document.getElementById("palette-input");
      if (input) { input.focus(); input.select(); }
    });
  },
  closePalette: function () {
    this.paletteOpen = false;
    if (this.lastFocus && this.lastFocus.focus) this.lastFocus.focus();
  },
  buildPalette: function () {
    var q = this.paletteQuery.trim().toLowerCase(), items = [];
    this.axes.forEach(function (a) {
      if (!q || a.label.toLowerCase().indexOf(q) >= 0 ||
          a.axis.indexOf(q) >= 0)
        items.push({ kind: "axis", axis: a.axis, value: "",
          label: "→ " + a.label + (a.pick ? " ✓" : "") });
      a.options.forEach(function (o) {
        if (o.value === "none") return;
        var text = (a.label + " " + o.value + " " + o.name).toLowerCase();
        if (!q || text.indexOf(q) >= 0)
          items.push({ kind: "option", axis: a.axis, value: o.value,
            label: a.label + " · " + o.value + " " + o.name });
      });
    });
    this.paletteItems = items.slice(0, 30);
    this.paletteIndex = 0;
    this.markPalette();
  },
  markPalette: function () {
    var self = this;
    this.paletteItems.forEach(function (item, i) {
      item.cls = "palette-item" + (i === self.paletteIndex ? " on" : "");
      item.sel = i === self.paletteIndex ? "true" : "false";
    });
    // Reassign so x-for re-renders the highlight.
    this.paletteItems = this.paletteItems.slice();
  },
  paletteFilter: function () { this.buildPalette(); },
  choosePalette: function (axis, value, kind) {
    this.closePalette();
    this.jumpTo(axis);
    if (kind === "option") this.select(axis, value, true);
  },
  palettePick: function (e) {
    var d = e.currentTarget.dataset;
    this.choosePalette(d.axis, d.value, d.kind);
  },
  paletteKeys: function (e) {
    if (e.key === "Escape") { e.preventDefault(); this.closePalette(); }
    else if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      var n = this.paletteItems.length;
      if (!n) return;
      this.paletteIndex = (this.paletteIndex +
        (e.key === "ArrowDown" ? 1 : -1) + n) % n;
      this.markPalette();
    } else if (e.key === "Enter") {
      e.preventDefault();
      var item = this.paletteItems[this.paletteIndex];
      if (item) this.choosePalette(item.axis, item.value, item.kind);
    }
  },
  openHelp: function () {
    this.lastFocus = document.activeElement;
    this.helpOpen = true;
    this.$nextTick(function () {
      var btn = document.getElementById("help-close");
      if (btn) btn.focus();
    });
  },
  closeHelp: function () {
    this.helpOpen = false;
    if (this.lastFocus && this.lastFocus.focus) this.lastFocus.focus();
  },

  rovingKeys: function (e, selector) {
    var items = Array.prototype.slice.call(
      e.currentTarget.querySelectorAll(selector));
    var i = items.indexOf(document.activeElement);
    if (i < 0 || !items.length) return false;
    var rtl = document.documentElement.dir === "rtl";
    var dir = 0;
    if (e.key === "ArrowRight") dir = rtl ? -1 : 1;
    else if (e.key === "ArrowLeft") dir = rtl ? 1 : -1;
    else if (e.key === "Home") dir = -items.length;
    else if (e.key === "End") dir = items.length;
    else return false;
    e.preventDefault();
    var next = e.key === "Home" ? items[0]
      : e.key === "End" ? items[items.length - 1]
      : items[(i + dir + items.length) % items.length];
    next.focus();
    return true;
  },
  tabKeys: function (e) {
    if (this.rovingKeys(e, "[data-stage-axis]") &&
        document.activeElement.dataset.stageAxis)
      this.jumpTo(document.activeElement.dataset.stageAxis);
  },
  filmKeys: function (e) { this.rovingKeys(e, ".film-item"); },

  keys: function (e) {
    var t = e.target;
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      if (this.paletteOpen) this.closePalette();
      else if (!this.renderedStale) this.openPalette();
      return;
    }
    if (e.key === "Escape") {
      if (this.lbOpen) { this.closeLightbox(); return; }
      if (this.sheetOpen) { this.closeSheet(); return; }
      if (this.railOpen) { this.closeRail(); return; }
      if (this.helpOpen) { this.closeHelp(); return; }
      if (this.paletteOpen) { this.closePalette(); return; }
    }
    if (e.key === "Tab") this.trapTab(e);
    if (this.lbOpen) {
      if (e.key === " " && this.lbMode === "side") {
        e.preventDefault(); this.blink = true; return; }
      if (this.lbMode === "wipe" &&
          (e.key === "ArrowLeft" || e.key === "ArrowRight")) {
        e.preventDefault();
        var rtlW = document.documentElement.dir === "rtl";
        var dW = (e.key === "ArrowRight" ? 2 : -2) * (rtlW ? -1 : 1);
        this.setWipe(this.wipe + dW); return;
      }
      return;
    }
    if (this.sheetOpen || this.paletteOpen || this.helpOpen) return;
    var typing = t.tagName === "TEXTAREA" || t.tagName === "SELECT" ||
      (t.tagName === "INPUT" && t.type !== "radio" &&
       t.type !== "checkbox");
    if (typing) return;
    if (e.key === "/") {
      var s = document.getElementById("rail-search");
      if (s) { e.preventDefault(); s.focus(); s.select(); }
      return;
    }
    if (e.key === "?") { e.preventDefault(); this.openHelp(); return; }
    if (t.closest && t.closest(".filmstrip,.stage-tabs")) return;
    if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
      var axis = this.active || this.preferAxis;
      var a = this.axisObj(axis);
      if (!a) return;
      var numbered = a.options.filter(function (o) {
        return o.value !== "none"; });
      if (numbered.length < 2) return;
      var i = numbered.findIndex(function (o) {
        return o.value === (a.pick || "").split("+")[0]; });
      var dir = (e.key === "ArrowRight" ? 1 : -1) *
        (document.documentElement.dir === "rtl" ? -1 : 1);
      var nxt = numbered[(i + dir + numbered.length) % numbered.length];
      e.preventDefault();
      this.select(axis, nxt.value, true);
      return;
    }
    var sec = t.closest ? t.closest("section[data-axis]") : null;
    if (!sec) return;
    var v = /^[1-9]$/.test(e.key) ? e.key
      : (e.key.toLowerCase() === "n" ? "none" : null);
    if (v) this.select(sec.dataset.axis, v, true, true);
  },

  reloadNow: function () { location.reload(); },
  applyPending: function () {
    this.changedBanner = false;
    if (this.pendingSha) this.liveUpdate(this.pendingSha);
  },
  poll: function () {
    var self = this;
    fetch("/state?token=" + encodeURIComponent(this.token))
      .then(function (r) { return r.json(); })
      .then(function (s) {
        self.presenceText = s.agent_waiting
          ? self.str.waiting : self.str.absent;
        self.presenceClass = "dot " + (s.agent_waiting ? "ok" : "amber");
        // A page rendered stale has no form at all: once the
        // session is re-stamped it reloads itself (issue #55).
        if (self.renderedStale && s.stale === false) {
          location.reload(); return; }
        if (!self.renderedStale && s.stale === true && !self.dirty) {
          location.reload(); return; }
        if (s.options_sha && self.sha && s.options_sha !== self.sha &&
            !self.updating) {
          var t = document.activeElement;
          var typing = t && (t.tagName === "TEXTAREA" ||
            (t.tagName === "INPUT" && t.type !== "radio" &&
             t.type !== "checkbox"));
          if (typing || self.paletteOpen || self.helpOpen) {
            self.pendingSha = s.options_sha;
            self.changedBanner = true;
          } else {
            self.liveUpdate(s.options_sha);
          }
        }
      }).catch(function () {});
  },
  liveUpdate: function (newSha) {
    if (this.updating) return;
    this.updating = true;
    var self = this;
    var keepPicks = Object.assign({}, this.picks);
    var keepNotes = this.collectDraft();
    var keepScroll = window.scrollY;
    var keepActive = this.active;
    var collapsed = this.sections().filter(function (sec) {
      return sec.classList.contains("collapsed");
    }).map(function (sec) { return sec.dataset.axis; });
    var lang = document.documentElement.lang || "en";
    fetch("/?token=" + encodeURIComponent(this.token) +
          "&lang=" + encodeURIComponent(lang))
      .then(function (r) { return r.text(); })
      .then(function (text) {
        var doc = new DOMParser().parseFromString(text, "text/html");
        var freshSha = doc.querySelector(
          'input[name="options_sha"]');
        if (!doc.querySelector("#kit-main") || !freshSha)
          throw new Error("unexpected page");
        ["#kit-rail", "#kit-main", "#preview"].forEach(function (sel) {
          var oldEl = document.querySelector(sel);
          var newEl = doc.querySelector(sel);
          if (!oldEl || !newEl) return;
          if (window.Alpine && Alpine.destroyTree)
            Alpine.destroyTree(oldEl);
          var imported = document.importNode(newEl, true);
          oldEl.replaceWith(imported);
          if (window.Alpine && Alpine.initTree)
            Alpine.initTree(imported);
        });
        var shaInput = document.querySelector(
          'input[name="options_sha"]');
        if (shaInput) shaInput.value = freshSha.value;
        var submit = document.querySelector(
          'input[name="submit_id"]');
        var freshSubmit = doc.querySelector(
          'input[name="submit_id"]');
        if (submit && freshSubmit) submit.value = freshSubmit.value;
        self.sha = freshSha.value;
        document.body.dataset.optionsSha = freshSha.value;
        self.scan();
        var serverPicks = Object.assign({}, self.picks);
        var lost = [];
        Object.keys(keepPicks).forEach(function (axis) {
          var value = keepPicks[axis];
          if (!value) return;
          var kept = [];
          value.split("+").forEach(function (v) {
            var r = document.querySelector(
              'input[name="' + axis + '"][value="' + v + '"]');
            if (r) { r.checked = true; kept.push(v); }
          });
          if (kept.length) {
            self.picks[axis] = kept.join("+");
            var a = self.axisObj(axis);
            if (a) a.pick = kept.join("+");
            if (kept.length < value.split("+").length)
              lost.push(axis);
          } else lost.push(axis);
        });
        Object.keys(keepNotes.mixes || {}).forEach(
          function (name) {
            var sel = document.querySelector(
              'select[name="' + name + '"]');
            if (sel) sel.value = keepNotes.mixes[name];
          });
        var notesEl = document.querySelector('textarea[name="notes"]');
        if (notesEl && keepNotes.notes) notesEl.value = keepNotes.notes;
        Object.keys(keepNotes.verdicts || {}).forEach(function (name) {
          var r = document.querySelector('input[name="' + name +
            '"][value="' + keepNotes.verdicts[name] + '"]');
          if (r) r.checked = true;
        });
        Object.keys(keepNotes.vnotes || {}).forEach(function (name) {
          var r = document.querySelector('input[name="' + name + '"]');
          if (r) r.value = keepNotes.vnotes[name];
        });
        Object.keys(keepNotes.axisNotes).forEach(function (axis) {
          var t = document.querySelector(
            'textarea[name="notes-' + axis + '"]');
          if (t && keepNotes.axisNotes[axis]) {
            t.value = keepNotes.axisNotes[axis];
            var a = self.axisObj(axis);
            if (a) a.note = t.value;
          }
        });
        self.dirty = Object.keys(keepPicks).some(function (axis) {
          return keepPicks[axis] &&
            keepPicks[axis] !== serverPicks[axis];
        }) || !!keepNotes.notes ||
          Object.keys(keepNotes.axisNotes).some(function (axis) {
            return !!keepNotes.axisNotes[axis]; });
        self.sections().forEach(function (sec) {
          var a = self.axisObj(sec.dataset.axis);
          var collapse = collapsed.indexOf(sec.dataset.axis) >= 0 ||
            (a && a.pick && sec.dataset.axis !== keepActive &&
             sec.dataset.settled === "1");
          sec.classList.toggle("collapsed", !!collapse);
          self.setExpanded(sec, !collapse);
        });
        self.active = self.axisObj(keepActive) ? keepActive
          : (self.axes[0] && self.axes[0].axis) || "";
        self.buildTabs(); self.buildFilm();
        var act = self.axisObj(self.active);
        if (act) self.previewFor(self.active,
          (act.pick || "").split("+")[0] || (act.options[0] && act.options[0].value));
        self.refreshProgress(); self.refreshRail();
        self.refreshTrays(); self.refreshVerdicts();
        self.applyFilters(); self.autogrowAll(); self.spy();
        window.scrollTo(0, keepScroll);
        self.changedBanner = false; self.pendingSha = "";
        self.toast(lost.length ? self.str.updatedLost
          : self.str.updated);
        if (self.dirty) self.saveDraftSoon();
      })
      .catch(function () {
        // Targeted update failed: fall back to the reload banner,
        // never a silent stale page.
        self.pendingSha = newSha;
        self.changedBanner = true;
      })
      .then(function () { self.updating = false; });
  },

  spy: function () {
    if (!("IntersectionObserver" in window)) return;
    if (this._spy) this._spy.disconnect();
    var spy = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) return;
        var axis = en.target.dataset.axis;
        document.querySelectorAll("[data-rail-axis]").forEach(
          function (link) {
            var on = link.dataset.railAxis === axis;
            link.classList.toggle("on", on);
            if (on) link.setAttribute("aria-current", "true");
            else link.removeAttribute("aria-current");
          });
      });
    }, { rootMargin: "-20% 0px -70% 0px" });
    this._spy = spy;
    this.sections().forEach(function (sec) { spy.observe(sec); });
  },

  // --- A1 confirm bottom sheet (review before it ships) ---
  confirmGate: function (e) {
    // JS only: review sheet first; Esc/back records nothing.
    // No-JS form submits directly exactly as before.
    e.preventDefault();
    this.pendingAction = e.currentTarget.value || "finish";
    this.openSheet();
  },
  openSheet: function () {
    this.scan();
    this.lastFocus = document.activeElement;
    var self = this, open = [];
    this.sheetItems = this.axes.map(function (a, i) {
      var vals = a.pick ? a.pick.split("+") : [];
      var names = vals.map(function (v) {
        var o = a.options.filter(function (x) {
          return x.value === v; })[0];
        return o ? (v === "none" ? o.name : v + " " + o.optName) : v;
      });
      var hashes = vals.map(function (v) {
        var o = a.options.filter(function (x) {
          return x.value === v; })[0];
        return o && o.hash ? o.hash.slice(0, 4) + "…" +
          o.hash.slice(-4) : "—";
      }).join(" ");
      var vnotes = [];
      a.options.forEach(function (o) {
        if (o.value === "none") return;
        var vn = document.querySelector(
          'input[name="vnote-' + a.axis + "-" + o.value + '"]');
        var vr = document.querySelector(
          'input[name="verdict-' + a.axis + "-" + o.value +
          '"]:checked');
        if (vn && vn.value)
          vnotes.push(o.value + " " + o.optName +
            (vr && vr.value !== "none" ? " [" + vr.value + "]" : "") +
            ": “" + vn.value + "”");
      });
      if (!a.pick) open.push(a);
      return { axis: a.axis, num: i + 1, label: a.label,
        pickLabel: a.pick ? names.join(" + ") : self.str.stillOpen,
        note: [a.note ? "“" + a.note + "”" : ""].concat(vnotes)
          .filter(Boolean).join(" · "),
        hash: a.pick ? hashes : "—", open: !a.pick };
    });
    var settled = this.axes.length - open.length;
    this.sheetTitle = (this.str.confirmN || "")
      .replace("{n}", settled) + " — " + (open.length
        ? (this.str.axisOpenN || "").replace("{n}", open.length)
        : this.str.allReady);
    this.sheetBlocked = (this.pendingAction === "finish" && open.length)
      ? (this.str.doneBlocked || "").replace("{axis}", open[0].label)
      : "";
    this.sheetConfirmDisabled = !!this.sheetBlocked;
    this.sheetBackLabel = open.length
      ? (this.str.backTo || "").replace("{axis}", open[0].label)
      : this.str.back;
    this.confirmLabel = e2label(this.pendingAction);
    function e2label(act) {
      var b = document.querySelector(
        ".actions button[value='" + act + "']") ||
        document.querySelector("button[name='action'][value='" +
          act + "']");
      return b ? b.textContent.trim() : act;
    }
    this.sheetOpen = true;
    this.$nextTick(function () {
      var el = document.getElementById("sheet-confirm");
      if (el && !el.disabled) el.focus();
      else {
        var back = document.getElementById("sheet-back");
        if (back) back.focus();
      }
    });
  },
  closeSheet: function () {
    this.sheetOpen = false;
    if (this.lastFocus && this.lastFocus.focus) this.lastFocus.focus();
  },
  sheetBack: function () {
    this.closeSheet(); this.nextOpen();
  },
  sheetReopen: function (e) {
    var axis = e.currentTarget.dataset.sheetAxis;
    this.sheetOpen = false;
    this.jumpTo(axis);
  },

  // --- C2 loser tray verdicts + stamps ---
  refreshVerdicts: function () {
    var self = this;
    this.sections().forEach(function (sec) {
      var a = self.axisObj(sec.dataset.axis);
      var picked = a && a.pick ? a.pick.split("+") : [];
      sec.querySelectorAll("[data-verdict-row]").forEach(function (row) {
        row.hidden = picked.indexOf(row.dataset.verdictRow) >= 0;
      });
      sec.querySelectorAll("[data-stamp]").forEach(function (st) {
        var v = st.dataset.stamp;
        var r = sec.querySelector('input[name="verdict-' +
          sec.dataset.axis + "-" + v + '"]:checked');
        var verdict = picked.indexOf(v) >= 0 ? "picked"
          : (r ? r.value : "none");
        var text = { picked: self.str.stampPicked,
          keep: self.str.stampKeep, kill: self.str.stampKill,
          pin: self.str.stampPin }[verdict] || "";
        st.textContent = text;
        st.hidden = !text;
        st.className = "stamp stamp-" + verdict;
      });
    });
  },

  // --- B1/B2 lightbox ---
  openLightbox: function (e) {
    if (e) e.preventDefault();
    var d = e && e.currentTarget.dataset;
    if (d && d.lbAxis) {
      this.active = d.lbAxis;
      this.previewFor(d.lbAxis, d.lbValue);
      this.buildTabs(); this.buildFilm();
    }
    this.lastFocus = document.activeElement;
    var a = this.axisObj(this.active);
    this.lbKicker = (a ? a.label : "");
    this.lbTitle = this.pvATitle + "  ·  " + this.pvBTitle;
    this.lbMode = "wipe"; this.wipePressed = "true";
    this.sidePressed = "false"; this.blink = false;
    this.setWipe(58); this.setZoom(100);
    this.lbOpen = true;
    var self = this;
    this.$nextTick(function () {
      var el = document.getElementById("lb-close");
      if (el) el.focus();
      self.paintLightbox();
    });
  },
  closeLightbox: function () {
    this.lbOpen = false; this.blink = false;
    if (this.lastFocus && this.lastFocus.focus) this.lastFocus.focus();
  },
  lbSetMode: function (e) {
    this.lbMode = e.currentTarget.dataset.lbMode;
    this.wipePressed = this.lbMode === "wipe" ? "true" : "false";
    this.sidePressed = this.lbMode === "side" ? "true" : "false";
    var self = this;
    this.$nextTick(function () { self.paintLightbox(); });
  },
  paintLightbox: function () {
    // Iframes get no Alpine expressions (CSP): paint src here,
    // sandbox attrs stay server-rendered, like the pair pane.
    var self = this;
    document.querySelectorAll("[data-lb-frame]").forEach(function (f) {
      var side = f.dataset.lbFrame;
      var html = side === "a" ? self.pvAHtml : self.pvBHtml;
      if (html) {
        if (f.getAttribute("src") !== html) f.src = html;
        f.hidden = false;
      } else { f.removeAttribute("src"); f.hidden = true; }
    });
  },
  setWipe: function (v) {
    this.wipe = Math.max(0, Math.min(100, Math.round(v)));
    var rtl = document.documentElement.dir === "rtl";
    // B revealed from inline-end; clip-path is physical.
    this.wipeStyle = rtl
      ? "clip-path:inset(0 " + this.wipe + "% 0 0)"
      : "clip-path:inset(0 0 0 " + this.wipe + "%)";
    this.wipeHandleStyle = (rtl ? "right:" : "left:") + this.wipe + "%";
  },
  wipeInput: function (e) { this.setWipe(parseFloat(e.target.value)); },
  wipePointer: function (e) {
    if (e.type === "pointerdown") this.dragging = true;
    if (e.type === "pointerup" || e.type === "pointercancel")
      this.dragging = false;
    if (!this.dragging && e.type !== "pointerdown") return;
    var stage = e.currentTarget;
    var r = stage.getBoundingClientRect();
    var pct = (e.clientX - r.left) / r.width * 100;
    if (document.documentElement.dir === "rtl") pct = 100 - pct;
    this.setWipe(pct);
  },
  setZoom: function (z) {
    this.lbZoom = Math.max(50, Math.min(300, z));
    this.lbZoomStyle = "transform:scale(" + (this.lbZoom / 100) +
      ");transform-origin:top " +
      (document.documentElement.dir === "rtl" ? "right" : "left");
  },
  zoomIn: function () { this.setZoom(this.lbZoom + 50); },
  zoomOut: function () { this.setZoom(this.lbZoom - 50); },
  syncPan: function (e) {
    if (this._syncing) return;
    this._syncing = true;
    var src = e.currentTarget;
    document.querySelectorAll("[data-lb-pane]").forEach(function (p) {
      if (p !== src) { p.scrollLeft = src.scrollLeft;
        p.scrollTop = src.scrollTop; }
    });
    this._syncing = false;
  },
  blinkOn: function () { this.blink = true; },
  blinkOff: function () { this.blink = false; },
  toggleActual: function () {
    this.lbActual = !this.lbActual;
    this.lbActualPressed = this.lbActual ? "true" : "false";
  },
  lbPreferA: function () { this.preferA(); this.refreshVerdicts(); },
  lbPreferB: function () { this.preferB(); this.refreshVerdicts(); },

  // --- D1 rail drawer + D2 preview sheet (mobile) ---
  toggleRail: function () {
    if (this.railOpen) this.closeRail(); else this.openRail();
  },
  openRail: function () {
    this.lastFocus = document.activeElement;
    this.railOpen = true; this.railExpanded = "true";
    document.querySelector(".shell").classList.add("rail-open");
    this.$nextTick(function () {
      var s = document.getElementById("rail-search");
      if (s) s.focus();
    });
  },
  closeRail: function () {
    this.railOpen = false; this.railExpanded = "false";
    document.querySelector(".shell").classList.remove("rail-open");
    if (this.lastFocus && this.lastFocus.focus) this.lastFocus.focus();
  },
  togglePvSheet: function () {
    this.pvFull = !this.pvFull;
    this.pvExpanded = this.pvFull ? "true" : "false";
    document.querySelector(".preview").classList.toggle(
      "pv-full", this.pvFull);
  },

  trapTab: function (e) {
    var dlg = null;
    if (this.lbOpen) dlg = document.getElementById("lightbox");
    else if (this.sheetOpen) dlg = document.getElementById("confirm-sheet");
    else if (this.paletteOpen || this.helpOpen)
      dlg = document.querySelector(".overlay:not([style*='none']) .palette");
    if (!dlg) return;
    var items = Array.prototype.slice.call(dlg.querySelectorAll(
      "button:not([disabled]),input,select,textarea,a[href],[tabindex]"))
      .filter(function (el) { return el.offsetParent !== null; });
    if (!items.length) return;
    var first = items[0], last = items[items.length - 1];
    if (e.shiftKey && document.activeElement === first) {
      e.preventDefault(); last.focus();
    } else if (!e.shiftKey && document.activeElement === last) {
      e.preventDefault(); first.focus();
    }
  },

  init: function () {
    var q = new URLSearchParams(location.search);
    this.token = q.get("token") || "";
    this.sha = document.body.dataset.optionsSha || "";
    this.renderedStale = document.body.dataset.stale === "1";
    var d = this.$el.dataset;
    this.str = { settled: d.strSettled || "", next: d.strNext || "",
      all: d.strAll || "", waiting: d.strWaiting || "",
      absent: d.strAbsent || "", draft: d.strDraft || "",
      updated: d.strUpdated || "", updatedLost: d.strUpdatedLost || "",
      confirmN: d.strConfirmN || "", axisOpenN: d.strAxisOpenN || "",
      allReady: d.strAllReady || "", stillOpen: d.strStillOpen || "",
      backTo: d.strBackTo || "", back: d.strBack || "",
      doneBlocked: d.strDoneBlocked || "",
      stampKeep: d.strStampKeep || "", stampKill: d.strStampKill || "",
      stampPin: d.strStampPin || "", stampPicked: d.strStampPicked || "" };
    this.presenceText = this.str.absent;
    this.$el.classList.add("js-on");
    try {
      if (localStorage.getItem("kitui-density") === "compact") {
        this.densityCompact = true; this.densityPressed = "true";
        this.$el.classList.add("compact");
      }
      if (localStorage.getItem("kitui-backdrop") === "light") {
        this.backdropLight = true; this.backdropPressed = "true";
        this.$el.classList.add("pv-light");
      }
      if (q.get("picked")) {
        for (var i = localStorage.length - 1; i >= 0; i--) {
          var k = localStorage.key(i);
          if (k && k.indexOf("kitui-draft:") === 0)
            localStorage.removeItem(k);
        }
      }
    } catch (e) {}
    this.pruneDrafts();
    this.scan();
    // Settled axes collapse on load (server render stays expanded
    // so no-JS still shows every card); rail/heading reopens.
    var self = this;
    this.sections().forEach(function (sec) {
      if (sec.dataset.settled === "1") {
        sec.classList.add("collapsed");
        self.setExpanded(sec, false);
      }
    });
    var firstOpen = this.axes.filter(function (a) {
      return !a.pick; })[0];
    this.active = (firstOpen || this.axes[0] || {}).axis || "";
    this.restoreDraft();
    this.buildTabs(); this.buildFilm();
    var act = this.axisObj(this.active);
    if (act) this.previewFor(this.active,
      (act.pick || "").split("+")[0] || (act.options[0] && act.options[0].value));
    this.refreshProgress(); this.refreshRail(); this.refreshTrays();
    this.refreshVerdicts(); this.setWipe(this.wipe);
    this.applyFilters(); this.autogrowAll(); this.spy();
    document.addEventListener("keyup", function (e) {
      if (e.key === " ") self.blink = false; });
    document.addEventListener("visibilitychange", function () {
      if (document.visibilityState === "hidden" && self.dirty)
        self.saveDraft();
    });
    setInterval(function () { self.poll(); }, 2000);
    this.poll();
  }
 };});
});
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
    mixes = {a["axis"]: parse_mix(field(
        texts[a["manifest"]], f"{a['axis']}-mix")) for a in axes}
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
                                         "manifest", "mode", "max",
                                         "parts")} for a in axes],
                options=options, picks=picks, mixes=mixes, findings=findings_counts(project),
                proof=proof, progress=progress(options, picks),
                agent_waiting=agent_waiting(project),
                agent_status=read_json(project / "ui-status.json"),
                verdicts=list({(v.get("axis_id"),
                                str(v.get("option_id"))): v
                               for e in ev
                               for v in e.get("verdicts") or []}.values()),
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
    bound = live and not s["stale"]
    def figure(row, letter, which):
        title = f'{row["name"]}, {s_["as_ship"]}' if row else "—"
        cap = "pvACap" if which == "a" else "pvBCap"
        if row and shown_ref(row.get("html")):
            media = (f'<iframe data-pv-frame sandbox="allow-scripts" '
                     f'src="{esc(img_src(row["html"]))}" '
                     f'title="{esc(title)}"'
                     + '></iframe>'
                     '<img data-pv-img hidden alt=""'
                     + (f' x-bind:src="pv{letter}Image"'
                        f' x-show="pv{letter}ShowImg"' if bound else "")
                     + '>')
            none_hidden = " hidden"
        elif row and shown_ref(row["image"]):
            media = (f'<img data-pv-img src="{esc(img_src(row["image"]))}" '
                     f'alt="{esc(row["name"])}"'
                     + (f' x-bind:src="pv{letter}Image"'
                        f' x-bind:alt="pv{letter}Title"'
                        f' x-show="pv{letter}ShowImg"' if bound else "")
                     + '>'
                     '<iframe data-pv-frame sandbox="allow-scripts" '
                     'hidden></iframe>')
            none_hidden = " hidden"
        else:
            media = ('<img data-pv-img hidden alt=""'
                     + (f' x-bind:src="pv{letter}Image"'
                        f' x-show="pv{letter}ShowImg"' if bound else "")
                     + '>'
                     '<iframe data-pv-frame sandbox="allow-scripts" '
                     'hidden></iframe>')
            none_hidden = ""
        prefer = ""
        if bound and row:
            prefer = (f'<button type="button" class=prefer data-prefer-{which} '
                      f'data-axis="{esc(_ax)}" data-value="{row["n"]}" '
                      f'x-on:click="prefer{letter}" '
                      f'x-show="showPrefer{letter}">'
                      f'{s_["prefer_a"] if which == "a" else s_["prefer_b"]}</button>')
        return (f'<figure class=pv-fig data-pv-fig-{which}'
                f'{" hidden" if row is None else ""}'
                + (f' x-show="pv{letter}ShowFig"' if bound else "")
                + f'>{media}'
                f'<p class=pv-none data-pv-none{none_hidden}'
                + (f' x-show="pv{letter}ShowNone"' if bound else "")
                + f'>{s_["no_preview"]}</p>'
                f'<figcaption data-pv-cap'
                + (f' x-text="{cap}"' if bound else "")
                + f'>{letter} — {esc(title)}</figcaption>'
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
            f'{figure(nxt, "B", "b")}</div>'
            + (f'<button type="button" class="prefer lb-open" '
               f'x-on:click="openLightbox">{s_["enlarge"]} ⤢ '
               f'{esc(s_["lightbox"])}</button>' if bound else ""))
    # Focus stage: axis tabs + options filmstrip for the default
    # axis (Alpine rebuilds the strip per axis live; export keeps
    # the static strip so the actual options stay visible).
    tabs = "".join(
        f'<button type="button" role="tab" class="stage-tab'
        f'{" on" if default and m["axis"] == default[0] else ""}" '
        f'aria-selected="{"true" if default and m["axis"] == default[0] else "false"}" '
        f'tabindex="{"0" if default and m["axis"] == default[0] else "-1"}" '
        f'data-stage-axis="{esc(m["axis"])}"'
        + (' x-on:click="jump"' if bound else "")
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
                + (' x-on:click="filmPick"' if bound else "")
                + f'>{th}<span>{r["n"]} {esc(r["name"])}</span></button>')
    stage = ""
    if tabs:
        stage = (f'<div class=stage-static>'
                 f'<nav class=stage-tabs role="tablist" '
                 f'aria-label="{esc(s_["jump"])}">{tabs}</nav>'
                 f'<div class=filmstrip id="filmstrip" role="listbox" '
                 f'aria-label="{esc(s_["options"])}">{film_items}</div></div>')
        if bound:
            stage += (
                f'<div class=stage-live x-cloak>'
                f'<nav class=stage-tabs role="tablist" '
                f'aria-label="{esc(s_["jump"])}" x-on:keydown="tabKeys">'
                f'<template x-for="item in tabItems" x-bind:key="item.axis">'
                f'<button type="button" role="tab" x-bind:class="item.cls" '
                f'x-bind:aria-selected="item.sel" '
                f'x-bind:tabindex="item.tab" '
                f'x-bind:data-stage-axis="item.axis" x-on:click="jump" '
                f'x-text="item.label"></button></template></nav>'
                f'<div class=filmstrip role="listbox" '
                f'aria-label="{esc(s_["options"])}" '
                f'x-on:keydown="filmKeys">'
                f'<template x-for="item in filmItems" '
                f'x-bind:key="item.value">'
                f'<button type="button" role="option" '
                f'x-bind:class="item.cls" x-bind:aria-selected="item.sel" '
                f'x-bind:tabindex="item.tab" '
                f'x-bind:data-film-axis="item.axis" '
                f'x-bind:data-film-value="item.value" '
                f'x-on:click="filmPick">'
                f'<img alt="" x-show="item.showThumb" '
                f'x-bind:src="item.thumb">'
                f'<span x-text="item.label"></span></button></template>'
                f'</div></div>')
        stage += f'<span class=keys>{s_["stage_keys"]}</span>' 

    meta = (f'<div class=meta>'
            f'<div><b>{s_["layout"].upper()}</b>{esc(dsub or "—")}</div>'
            f'<div><b>{s_["recommendation"].upper()}</b>{esc(rec or "—")}</div>'
            f'<div><b>{s_["states"].upper()}</b><span'
            + (' x-text="settledLabel"' if bound else "")
            + f'>{s_["settled"]} {pr["settled"]}/{pr["total"]}</span></div>' 
            f'<div><b>{s_["risk"].upper()}</b>{s_["findings"]}: '
            f'{s["findings"].get("open", 0)} {s_["open_"]}</div></div>')
    confirm_btn = ""
    if live and not s["stale"] and has_sections:
        confirm_btn = (
            f'<div class=actions>'
            f'<button class="btn alt" name="action" value="continue" x-on:click="confirmGate">{s_["next_batch"]}</button>'
            f'<button class="btn alt" name="action" value="pivot" x-on:click="confirmGate">{s_["pivot"]}</button>'
            f'<button class=btn name="action" value="finish" x-on:click="confirmGate">{s_["done_build"]} · '
            f'<span data-pv-confirm x-text="pvConfirm">'
            f'{esc(pv_confirm)}</span></button></div>'
            f'<span class=keys>{s_["keys"]}</span>')
    elif not live:
        confirm_btn = f'<p class=readonly>{s_["readonly"]}</p>'
    bk = ' x-text="pvKicker"' if bound else ""
    bt = ' x-text="pvTitle"' if bound else ""
    bs = ' x-text="pvSub"' if bound else ""
    preview = (f'<aside class=preview id=preview aria-live="polite">'
               + (f'<button type="button" class=pv-sheet-toggle '
                  f'x-on:click="togglePvSheet" '
                  f'x-bind:aria-expanded="pvExpanded" '
                  f'aria-controls="preview">'
                  f'<span class=pv-grab aria-hidden="true"></span>'
                  f'{esc(s_["expand_preview"])}</button>' if bound else "")
               + f'<p class="axis amber" data-pv-kicker{bk}>'
               f'{esc(pv_kicker.upper())}</p>'
               f'<h2 data-pv-title{bt}>{esc(pv_title)}</h2>{stage}{pair}'
               f'<p class=pv-sub data-pv-sub{bs}>{esc(dsub)}</p>'
               f'{meta}{confirm_btn}</aside>')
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
            f'<span class=unsaved x-show="dirty" x-cloak>'
            f'● {esc(s_["unsaved"])}</span>' 
            f'<button type="button" class="btn alt dark" '
            f'x-on:click="nextOpen">{s_["next_open"]} ↓</button>'
            f'<button class=btn name="action" value="finish" '
            f'x-on:click="confirmGate">'
            f'{s_["confirm"]}</button></div>')
    rail = ""
    if sections:
        links = "".join(
            f'<a class=rail-link href="#axis-{esc(m["axis"])}" '
            f'data-rail-axis="{esc(m["axis"])}"'
            + (' x-on:click="jump"' if live and not s["stale"] else "")
            + f'><span data-rail-mark>'
            f'{"✓" if s["picks"].get(m["axis"]) else "○"}</span> '
            f'{i + 1}. {esc(m["ar"] if lang == "ar" else m["en"])}'
            f'<span class=note-dot data-note-dot hidden '
            f'title="{esc(s_["axis_notes"])}">●</span></a>'
            for i, m in enumerate(s["axes"]) if s["options"].get(m["axis"]))
        search = ""
        if live and not s["stale"]:
            search = (f'<input id="rail-search" class=rail-search '
                      f'type="search" x-model="query" x-on:input="filter" '
                      f'placeholder="{esc(s_["jump"])}…  /" '
                      f'aria-label="{esc(s_["jump"])}">'
                      f'<div class=rail-tools>'
                      f'<button type="button" class=rail-btn '
                      f'x-on:click="openPalette">⌘K '
                      f'{esc(s_["palette"])}</button>'
                      f'<button type="button" class=rail-btn '
                      f'x-on:click="openHelp" '
                      f'aria-label="{esc(s_["help"])}">? '
                      f'{esc(s_["help"])}</button>'
                      f'<label class=rail-check>'
                      f'<input type="checkbox" id="filter-rejected" '
                      f'x-model="hideRejected" '
                      f'x-on:change="filterChange"> '
                      f'{esc(s_["hide_rejected"])}</label>'
                      f'<label class=rail-check>'
                      f'<input type="checkbox" id="filter-unsettled" '
                      f'x-model="onlyUnsettled" '
                      f'x-on:change="filterChange"> '
                      f'{esc(s_["only_unsettled"])}</label>'
                      f'<button type="button" class=rail-btn '
                      f'x-on:click="toggleDensity" '
                      f'x-bind:aria-pressed="densityPressed">'
                      f'{esc(s_["density"])}</button>'
                      f'<button type="button" class=rail-btn '
                      f'x-on:click="toggleBackdrop" '
                      f'x-bind:aria-pressed="backdropPressed">'
                      f'{esc(s_["backdrop"])}</button></div>')
        rail_close = ""
        if live and not s["stale"]:
            rail_close = (f'<button type="button" class="rail-btn rail-close" '
                          f'x-on:click="closeRail">{esc(s_["close"])} ✕</button>')
        rail = (f'<nav class=rail id="kit-rail" '
                f'aria-label="{esc(s_["jump"])}">{rail_close}{search}{links}</nav>')
    return rail, confirm_bar

def _overlays(s_):
    """Cmd-K palette + ? shortcuts + toast (live only, Alpine
    x-show/x-transition; absent from export/no-JS markup)."""
    esc = html.escape
    shortcuts = "".join(f"<li>{esc(s_[k])}</li>" for k in
                        ("sc_palette", "sc_jump", "sc_flip", "sc_pick",
                         "sc_help", "sc_close"))
    return (
        f'<div class=overlay x-show="paletteOpen" x-cloak x-transition '
        f'role="dialog" aria-modal="true" '
        f'aria-label="{esc(s_["palette"])}">'
        f'<div class=palette>'
        f'<input id="palette-input" type="search" '
        f'x-model="paletteQuery" x-on:input="paletteFilter" '
        f'x-on:keydown="paletteKeys" '
        f'placeholder="{esc(s_["palette"])}…" '
        f'aria-label="{esc(s_["palette"])}">'
        f'<div class=palette-list role="listbox" '
        f'aria-label="{esc(s_["palette"])}">'
        f'<template x-for="item in paletteItems" '
        f'x-bind:key="item.axis + item.value">'
        f'<button type="button" role="option" '
        f'x-bind:class="item.cls" x-bind:aria-selected="item.sel" '
        f'x-bind:data-axis="item.axis" x-bind:data-value="item.value" '
        f'x-bind:data-kind="item.kind" x-on:click="palettePick" '
        f'x-text="item.label"></button></template></div>'
        f'<p class=keys>{esc(s_["palette_hint"])}</p></div></div>'
        f'<div class=overlay x-show="helpOpen" x-cloak x-transition '
        f'role="dialog" aria-modal="true" '
        f'aria-label="{esc(s_["help"])}">'
        f'<div class=palette><h2>{esc(s_["help"])}</h2>'
        f'<ul class=shortcuts>{shortcuts}</ul>'
        f'<button type="button" id="help-close" class=rail-btn dark '
        f'x-on:click="closeHelp">{esc(s_["close"])}</button>'
        f'</div></div>'
        f'<div class=toast role="status" aria-live="polite" '
        f'x-show="toastOpen" x-cloak x-transition '
        f'x-text="toastText"></div>'
        + _sheet_lightbox(s_))

def _lb_media(letter, which):
    """Lightbox media layer for pair side A/B: image bound to the
    pair state, or sandboxed iframe painted by paintLightbox()
    (Alpine CSP forbids expressions on <iframe>)."""
    return (
        f'<img class=lb-img alt="" x-bind:src="pv{letter}Image" '
        f'x-bind:alt="pv{letter}Title" x-show="pv{letter}ShowImg">'
        f'<iframe class=lb-frame data-lb-frame="{which}" '
        f'sandbox="allow-scripts" hidden></iframe>'
        f'<p class=pv-none x-show="pv{letter}ShowNone">—</p>'
        f'<span class=lb-tag>{letter}</span>')

def _sheet_lightbox(s_):
    """A1 confirm bottom sheet + B1/B2 lightbox + D1 rail backdrop
    (live only). Sheet confirm is the form submit; opening the
    sheet records nothing, Esc/back records nothing."""
    esc = html.escape
    sheet = (
        f'<div class="overlay sheet-overlay" x-show="sheetOpen" x-cloak '
        f'x-transition.opacity>'
        f'<div class=sheet id="confirm-sheet" role="dialog" '
        f'aria-modal="true" aria-label="{esc(s_["review_kicker"])}">'
        f'<span class=sheet-grab aria-hidden="true"></span>'
        f'<p class=axis>{esc(s_["review_kicker"].upper())}</p>'
        f'<h2 class=sheet-title x-text="sheetTitle"></h2>'
        f'<template x-for="item in sheetItems" x-bind:key="item.axis">'
        f'<div class=sheet-row>'
        f'<span class=sheet-axis x-text="item.num + \' · \' + item.label"></span>'
        f'<span class=sheet-pick><b x-text="item.pickLabel"></b>'
        f'<span class=sheet-note x-text="item.note"></span></span>'
        f'<span class=sheet-hash x-text="item.hash"></span>'
        f'<button type="button" class=sheet-reopen '
        f'x-bind:data-sheet-axis="item.axis" x-on:click="sheetReopen">'
        f'{esc(s_["reopen_word"])}</button></div></template>'
        f'<p class=sheet-blocked role="alert" x-show="sheetBlocked" '
        f'x-text="sheetBlocked"></p>'
        f'<div class=sheet-actions>'
        f'<button class=btn id="sheet-confirm" name="action" '
        f'x-bind:value="pendingAction" '
        f'x-bind:disabled="sheetConfirmDisabled" '
        f'x-text="confirmLabel"></button>'
        f'<button type="button" class="btn sheet-back" id="sheet-back" '
        f'x-on:click="sheetBack" x-text="sheetBackLabel"></button>'
        f'<span class=sheet-hint>{esc(s_["sheet_hint"])}</span>'
        f'</div></div></div>')
    lightbox = (
        f'<div class="overlay lb-overlay" x-show="lbOpen" x-cloak '
        f'x-transition.opacity>'
        f'<div class=lightbox id="lightbox" role="dialog" '
        f'aria-modal="true" aria-label="{esc(s_["lightbox"])}">'
        f'<div class=lb-head><div>'
        f'<p class="axis amber">{esc(s_["lightbox"].upper())} · '
        f'<span x-text="lbKicker"></span></p>'
        f'<h2 class=lb-title x-text="lbTitle"></h2></div>'
        f'<div class=lb-tools role="group" aria-label="{esc(s_["lightbox"])}">'
        f'<button type="button" class=lb-btn data-lb-mode="wipe" '
        f'x-on:click="lbSetMode" x-bind:aria-pressed="wipePressed">'
        f'{esc(s_["wipe"])}</button>'
        f'<button type="button" class=lb-btn data-lb-mode="side" '
        f'x-on:click="lbSetMode" x-bind:aria-pressed="sidePressed">'
        f'{esc(s_["side_by_side"])}</button>'
        f'<button type="button" class=lb-btn x-on:click="toggleActual" '
        f'x-bind:aria-pressed="lbActualPressed">'
        f'{esc(s_["actual_size"])}</button>'
        f'<button type="button" class=lb-btn x-on:click="toggleBackdrop" '
        f'x-bind:aria-pressed="backdropPressed">'
        f'{esc(s_["backdrop"])}</button>'
        f'<button type="button" class=lb-btn id="lb-close" '
        f'x-on:click="closeLightbox">{esc(s_["close"])} ✕</button>'
        f'</div></div>'
        # B1 drag wipe (default)
        f'<div class=lb-stage x-show="lbMode === \'wipe\'" '
        f'x-on:pointerdown="wipePointer" x-on:pointermove="wipePointer" '
        f'x-on:pointerup="wipePointer" x-on:pointercancel="wipePointer">'
        f'<div class=lb-layer>{_lb_media("A", "a")}</div>'
        f'<div class="lb-layer lb-layer-b" x-bind:style="wipeStyle">'
        f'{_lb_media("B", "b")}</div>'
        f'<div class=lb-handle x-bind:style="wipeHandleStyle" '
        f'aria-hidden="true"><span>↔</span></div></div>'
        f'<div class=lb-wipe-row x-show="lbMode === \'wipe\'">'
        f'<input type="range" min="0" max="100" step="1" '
        f'x-bind:value="wipe" x-on:input="wipeInput" '
        f'aria-label="{esc(s_["wipe"])}">'
        f'<span class=keys>{esc(s_["wipe_hint"])}</span></div>'
        # B2 synced side-by-side + blink
        f'<div class=lb-side x-show="lbMode === \'side\'">'
        f'<div class=lb-pane data-lb-pane x-on:scroll="syncPan">'
        f'<div class=lb-zoom x-bind:style="lbZoomStyle">'
        f'{_lb_media("A", "a")}'
        f'<div class="lb-layer lb-blink" x-show="blink">'
        f'{_lb_media("B", "b")}</div></div></div>'
        f'<div class=lb-pane data-lb-pane x-on:scroll="syncPan">'
        f'<div class=lb-zoom x-bind:style="lbZoomStyle">'
        f'{_lb_media("B", "b")}</div></div></div>'
        f'<div class=lb-foot x-show="lbMode === \'side\'">'
        f'<span class=lb-zoomctl>{esc(s_["zoom"])} '
        f'<button type="button" class=lb-btn x-on:click="zoomOut" '
        f'aria-label="{esc(s_["zoom"])} −">−</button> '
        f'<span x-text="lbZoom + \'%\'"></span> '
        f'<button type="button" class=lb-btn x-on:click="zoomIn" '
        f'aria-label="{esc(s_["zoom"])} +">+</button> · '
        f'{esc(s_["pan_synced"])}</span>'
        f'<button type="button" class=lb-btn x-on:pointerdown="blinkOn" '
        f'x-on:pointerup="blinkOff" x-on:pointerleave="blinkOff">'
        f'{esc(s_["blink"])}</button>'
        f'<span class=keys>{esc(s_["blink_hint"])}</span></div>'
        f'<div class=lb-actions>'
        f'<button type="button" class="btn alt" x-on:click="lbPreferB" '
        f'x-show="showPreferB">{esc(s_["prefer_b"])}</button>'
        f'<button type="button" class=btn x-on:click="lbPreferA" '
        f'x-show="showPreferA">{esc(s_["prefer_a"])} ✓</button>'
        f'</div></div></div>')
    backdrop = (f'<div class=rail-backdrop x-show="railOpen" x-cloak '
                f'x-on:click="closeRail" aria-hidden="true"></div>')
    return backdrop + sheet + lightbox

def _axis_sections(s, s_, lang, live, latest, rec, preselect,
                   img_src, shown_ref, enlarge, project=None):
    """Axis sections + default preview row. Split from render()
    for the complexity floor."""
    esc = html.escape
    # default preview: first settled pick, else recommended, else first
    default = None
    sections = []
    for idx, meta in enumerate(s["axes"]):
        axis, en, ar = meta["axis"], meta["en"], meta["ar"]
        rows = s["options"][axis]
        if not rows: continue
        label = ar if lang == "ar" else en
        mode = meta.get("mode", "single")
        multi = mode in ("multi", "mix")
        pick_set = parse_pick_set(s["picks"].get(axis)) or []
        cards = []
        for r in rows:
            sub = " · ".join(c for c in r["cells"]
                             if not _ref(c, IMG_EXTS + ("html?",)))
            is_rec = bool(re.search(rf"(?i)option\s*{r['n']}\b|^\s*{r['n']}\b", rec))
            # preselect (axis, n): presentation only (pair preview
            # opens on A vs next); never a pick until human Confirm.
            checked = (preselect == (axis, r["n"])) if preselect else \
                str(r["n"]) in pick_set
            if preselect and checked:
                default = (axis, label, r, sub, rows)
            elif default is None and (checked or is_rec):
                default = (axis, label, r, sub, rows)
            radio = (f'<input type="{"checkbox" if multi else "radio"}" '
                     f'name="{axis}" value="{r["n"]}"'
                     f'{" checked" if checked else ""} '
                     f'data-kicker="{esc(s_["actual"])} — {r["n"]}" '
                     f'data-title="{esc(r["name"])}, {esc(s_["as_ship"])}" '
                     f'data-sub="{esc(sub)}" '
                     f'data-image="{esc(img_src(shown_ref(r["image"]))) if shown_ref(r["image"]) else ""}" '
                     f'data-html="{esc(img_src(shown_ref(r.get("html")))) if shown_ref(r.get("html")) else ""}" '
                     f'data-name="{esc(r["name"])}" '
                     f'data-hash="{preview_hash(project, r) or ""}" '
                     f'data-confirm="{esc(s_["confirm_pick"])} {r["n"]} →">'
                     if live and not s["stale"] else "")
            thumb = (f'<img class=thumb loading="lazy" '
                     f'src="{esc(img_src(shown_ref(r["image"])))}" '
                     f'alt="{esc(r["name"])}">'
                     if shown_ref(r["image"]) else "")
            prev_v = next((v for v in s.get("verdicts") or []
                           if v.get("axis_id") == axis
                           and str(v.get("option_id")) == str(r["n"])),
                          {})
            stamp_text = {"picked": s_["stamp_picked"],
                          "keep": s_["stamp_keep"],
                          "kill": s_["stamp_kill"],
                          "pin": s_["stamp_pin"]}.get(
                              prev_v.get("verdict"), "")
            stamp = (f'<span class="stamp stamp-{prev_v.get("verdict", "none")}" '
                     f'data-stamp="{r["n"]}"'
                     f'{" hidden" if not stamp_text else ""}>'
                     f'{esc(stamp_text)}</span>')
            cards.append(
                f'<div class="card"><label>{radio}<span class=num>{r["n"]}</span>'
                f'<span class=card-body><b>{esc(r["name"])}</b>'
                f'<span class=sub>{esc(sub)}</span></span>'
                + (f'<em>{s_["rec"].upper()}</em>' if is_rec else "")
                + f'<span class=pv-tag hidden>◉ {s_["previewing"]}</span>'
                + thumb
                + f'</label>{stamp}{enlarge(shown_ref(r.get("html")) or shown_ref(r["image"]), axis, r["n"])}</div>')
        none_checked = not preselect and "none" in pick_set
        if live and not s["stale"]:
            cards.append(
                f'<div class="card none-card"><label>'
                f'<input type="{"checkbox" if multi else "radio"}" '
                f'name="{axis}" value="none"'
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
        picked_names = [r["name"] for r in rows
                        if str(r["n"]) in pick_set]
        settled_line = ""
        if pick_val:
            settled_line = (
                f'<p class=settled-line>✓ {esc(label)} — '
                f'{esc(" + ".join(picked_names) or s_["none"])} '
                f'<span>({s_["reopen"]})</span></p>')
        tray = ""
        if multi and live and not s["stale"]:
            recipe = " + ".join(v for v in pick_set) or s_["mix_empty"]
            part_selects = ""
            cur_mix = (s.get("mixes") or {}).get(axis) or {}
            for part in meta.get("parts") or []:
                opts = f'<option value="">—</option>' + "".join(
                    f'<option value="{r["n"]}"'
                    f'{" selected" if cur_mix.get(part) == str(r["n"]) else ""}'
                    f'>{r["n"]} {esc(r["name"])}</option>'
                    for r in rows)
                part_selects += (
                    f'<label class=mix-part>'
                    f'{esc(s_["take_from"].format(part=part))} '
                    f'<select name="mix-{axis}-{part}" '
                    f'data-mix-part="{esc(part)}">{opts}</select></label>')
            tray = (
                f'<div class=mix-tray data-mix-tray>'
                f'<b>{esc(s_["mix_tray"])}</b> '
                f'<span>{esc(s_["multi_hint"].format(max=meta.get("max", 3)))}</span> '
                f'<span class=mix-recipe>{esc(s_["recipe"])}: '
                f'<span data-mix-recipe>{esc(recipe)}</span></span>'
                f'{part_selects}'
                f'<button class="btn mix-confirm" name="action" '
                f'value="continue" x-on:click="confirmGate">'
                f'{esc(s_["confirm_mix"])}</button>'
                f'</div>')
        loser = ""
        if live and not s["stale"]:
            vrows = ""
            for r in rows:
                prev_v = next((v for v in s.get("verdicts") or []
                               if v.get("axis_id") == axis
                               and str(v.get("option_id")) == str(r["n"])),
                              {})
                cur = prev_v.get("verdict") or "none"
                if cur == "picked":
                    cur = "none"
                chips = "".join(
                    f'<label class=vchip><input type="radio" '
                    f'name="verdict-{axis}-{r["n"]}" value="{v}"'
                    f'{" checked" if cur == v else ""}> '
                    f'{esc(s_["verdict_" + v])}</label>'
                    for v in ("keep", "kill", "pin", "none"))
                vrows += (
                    f'<div class=verdict-row data-verdict-row="{r["n"]}">'
                    f'<b>{r["n"]} · {esc(r["name"])}</b>'
                    f'<span class=vchips role="radiogroup" '
                    f'aria-label="{esc(r["name"])}">{chips}</span>'
                    f'<input class=vnote name="vnote-{axis}-{r["n"]}" '
                    f'maxlength="280" value="{esc(prev_v.get("note") or "")}" '
                    f'placeholder="{esc(s_["vnote_ph"])}" '
                    f'aria-label="{esc(r["name"])} — {esc(s_["vnote_ph"])}">'
                    f'</div>')
            loser = (f'<div class=loser-tray data-loser-tray>'
                     f'<p class="axis amber">{esc(s_["loser_tray"].upper())}</p>'
                     f'{vrows}</div>')
        heading = (
            f'<button type="button" class="axis axis-toggle" '
            f'aria-expanded="true" data-axis-toggle="{axis}"'
            + (' x-on:click="toggle"' if live and not s["stale"] else "")
            + f'>{s_["axis_of"]} {idx + 1}/{len(s["axes"])} — '
            f'{esc(label.upper())}'
            f'{" ✓" if pick_val else ""}</button>')
        sections.append(
            f'<section data-axis="{axis}" id="axis-{axis}" tabindex="0" '
            f'data-settled="{"1" if pick_val else "0"}" '
            f'data-mode="{mode}" data-max="{meta.get("max", 1)}" '
            f'data-mix-empty="{esc(s_["mix_empty"])}" '
            f'data-max-reached="{esc(s_["max_reached"])}" '
            f'aria-label="{esc(label)}">'
            + heading + settled_line + "".join(cards) + loser + tray
            + note + "</section>")
    if default is None and s["axes"] and s["options"][s["axes"][0]["axis"]]:
        m0 = s["axes"][0]; r0 = s["options"][m0["axis"]][0]
        default = (m0["axis"], m0["ar"] if lang == "ar" else m0["en"], r0,
                   " · ".join(c for c in r0["cells"]
                              if not _ref(c, IMG_EXTS + ("html?",))),
                   s["options"][m0["axis"]])
    return sections, default

EXPORT_JS = """// F1 interactive export (explicit --interactive only): static
// code, no user/agent text is ever inlined into this script;
// picks frozen, no submit, no network. Alpine CSP build inlined
// after this registration; default F3 export stays 0KB script.
document.addEventListener("alpine:init", function () {
 Alpine.data("exportUi", function () { return {
  wipe: 58,
  setAll: function (open) {
    document.querySelectorAll("details.export-axis").forEach(
      function (d) { d.open = open; });
  },
  expandAll: function () { this.setAll(true); },
  collapseAll: function () { this.setAll(false); },
  wipeInput: function (e) {
    this.wipe = parseFloat(e.target.value);
    var fig = document.querySelector("[data-pv-fig-b]");
    if (fig) fig.style.clipPath =
      "inset(0 0 0 " + this.wipe + "%)";
  }
 };});
});
"""

def _export_details(project, s, s_, lang, latest):
    """F3 export body: native <details> per axis (0KB script),
    verdicts/notes/hashes frozen from the journal, all text
    escaped; pair stays stacked in the preview pane."""
    esc = html.escape
    verdicts = {(v.get("axis_id"), str(v.get("option_id"))): v
                for v in s.get("verdicts") or []}
    blocks, journal = [], []
    for idx, meta in enumerate(s["axes"]):
        axis, rows = meta["axis"], s["options"][meta["axis"]]
        if not rows:
            continue
        label = meta["ar"] if lang == "ar" else meta["en"]
        pick_set = parse_pick_set(s["picks"].get(axis)) or []
        picked = [r["name"] for r in rows
                  if str(r["n"]) in pick_set]
        summary_pick = " + ".join(picked) or (
            s_["none"] if "none" in pick_set else s_["still_open"])
        first_hash = next((preview_hash(project, r) for r in rows
                           if str(r["n"]) in pick_set), None)
        hash_txt = (f"{first_hash[:4]}…{first_hash[-4:]}"
                    if first_hash else "—")
        items = ""
        for r in rows:
            v = verdicts.get((axis, str(r["n"]))) or {}
            stamp = {"picked": s_["stamp_picked"],
                     "keep": s_["stamp_keep"],
                     "kill": s_["stamp_kill"],
                     "pin": s_["stamp_pin"]}.get(v.get("verdict"), "")
            h = preview_hash(project, r)
            items += (
                f'<li><b>{r["n"]} · {esc(r["name"])}</b> '
                + (f'<span class="stamp stamp-{v.get("verdict")}">'
                   f'{esc(stamp)}</span> ' if stamp else "")
                + (f'<span class=export-note>“{esc(v.get("note") or "")}”</span> '
                   if v.get("note") else "")
                + f'<span class=export-hash>'
                  f'{esc(h[:4] + "…" + h[-4:] if h else "—")}</span></li>')
            if v.get("verdict") in ("keep", "kill", "pin"):
                journal.append(
                    f'<span class="stamp stamp-{v["verdict"]}">'
                    f'{r["n"]} {esc(stamp)}'
                    + (f' — {esc(v["note"])}' if v.get("note") else "")
                    + '</span>')
        axis_note = (latest.get("axis_notes") or {}).get(axis, "")
        blocks.append(
            f'<details class=export-axis{" open" if picked else ""}>'
            f'<summary><b>{idx + 1} · {esc(label)} — '
            f'{esc(summary_pick)}</b><span>'
            f'{esc(s_["preview_note_hash"].format(hash=hash_txt))}'
            f'</span></summary><ul class=export-options>{items}</ul>'
            + (f'<p class=export-note>“{esc(axis_note)}”</p>'
               if axis_note else "")
            + '</details>')
    journal_html = ""
    if journal or latest.get("notes"):
        journal_html = (
            f'<div class=export-journal><b>{esc(s_["journal"])}:</b> '
            + " ".join(journal)
            + (f' <span class=export-note>“{esc(latest["notes"])}”</span>'
               if latest.get("notes") else "")
            + '</div>')
    return (f'<p class=axis>{esc(s_["export_kicker"].upper())} · '
            f'{esc(Path(s["project"]).name.upper())}</p>'
            f'<h2 class=export-h>{esc(s_["options"])}</h2>'
            + "".join(blocks)
            + f'<p class=export-hint>{esc(s_["export_hint"])}</p>'
            + journal_html)

def render(project, lang="en", token="", live=True, msg="", echo=None,
           preselect=None, interactive=False):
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
    def enlarge(rel, axis="", value=""):
        if not (live and rel): return ""
        return (f'<a class=enlarge target="_blank" rel="noopener" '
                f'data-lb-axis="{esc(axis)}" data-lb-value="{esc(str(value))}" '
                f'x-on:click="openLightbox" '
                f'href="/asset?token={token}&path={quote(rel)}">{s_["enlarge"]} ↗</a>')
    sections, default = _axis_sections(
        s, s_, lang, live, latest, rec, preselect,
        img_src, shown_ref, enlarge, project)
    pr = s["progress"]
    pct = int(100 * pr["settled"] / pr["total"]) if pr["total"] else 0
    w = s["agent_waiting"]
    presence = ""
    if live:
        presence = (f'<p class=presence><span id="presence-dot" '
                    f'class="dot {"ok" if w else "amber"}" '
                    f'x-bind:class="presenceClass"></span>'
                    f'<span id="presence-text" x-text="presenceText">'
                    f'{s_["agent_waiting"] if w else s_["agent_absent"]}'
                    f'</span></p>')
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
    live_banner = ""
    if live and not s["stale"]:
        live_banner = (
            f'<p id="live-banner" x-show="changedBanner" x-cloak '
            f'x-transition role="alert">{s_["changed"]} '
            f'<button type="button" x-on:click="applyPending">'
            f'{s_["apply_update"]}</button> '
            f'<button id="live-reload" type="button" '
            f'x-on:click="reloadNow">{s_["reload_now"]}</button></p>')
    if live:
        main_body = ("".join(sections) or "<p>—</p>") + notes_field \
            + confirm_bar
        h1 = f'{s_["dealt"]}<br><i>{s_["chosen"]}</i>'
        lede = s_["select"]
    else:
        main_body = _export_details(project, s, s_, lang, latest)
        if interactive:
            main_body = (
                f'<div class=export-tools>'
                f'<button type="button" class=rail-btn dark '
                f'x-on:click="expandAll">+</button>'
                f'<button type="button" class=rail-btn dark '
                f'x-on:click="collapseAll">−</button>'
                f'<label>{esc(s_["wipe"])} <input type="range" '
                f'min="0" max="100" value="58" x-on:input="wipeInput" '
                f'aria-label="{esc(s_["wipe"])}"></label>'
                f'<span>{esc(s_["interactive_hint"])}</span></div>'
                + main_body)
        h1 = f'{s_["export_title"]}<br><i>{s_["export_title_i"]}</i>'
        lede = s_["readonly"]
    main = (f'<main id="kit-main"><h1>{h1}</h1>'
            f'<p class=lede>{lede}</p>{banner}{agent_status}'
            f'{f"<p class=msg role=status>{esc(msg)}</p>" if msg else ""}{echo_html}'
            + live_banner + main_body + "</main>")
    hamburger = ""
    if live and not s["stale"] and sections:
        hamburger = (f'<button type="button" class=hamburger '
                     f'x-on:click="toggleRail" '
                     f'x-bind:aria-expanded="railExpanded" '
                     f'aria-controls="kit-rail" '
                     f'aria-label="{esc(s_["menu"])}">☰</button>')
    sidebar = (f'<aside class=side><div class=side-top>{hamburger}'
               f'<h2 class=brand>{s_["title"]}</h2></div>'
               f'<p>{s_["project"].upper()}<br>{esc(Path(s["project"]).name)}</p>'
               f'<p>{s_["status"].upper()}<br>{esc(str(s["status"] or s_["waiting"]))}</p>'
               f'<p><span x-text="settledLabel">'
               f'{s_["settled"]} {pr["settled"]}/{pr["total"]}</span></p>'
               f'<div class=bar role=progressbar aria-valuenow="{pct}" '
               f'aria-valuemin="0" aria-valuemax="100"'
               + (' x-bind:aria-valuenow="progressAria"' if live else "")
               + f'><i style="width:{pct}%"'
               + (' x-bind:style="progressStyle"' if live else "")
               + f'></i></div>'
               + (f'<p class=unsaved-side x-show="dirty" x-cloak>'
                  f'● {esc(s_["unsaved"])}</p>' if live else "")
               + f'{presence}{rail}<p class=lang>EN · عربي {lang_link}</p>'
               f'<p class=side-meta>v{esc(s["version"])} · {esc(str(s["fingerprint"]))}<br>'
               f'{s_["findings"]}: {s["findings"].get("open", 0)} {s_["open_"]}, '
               f'{s["findings"].get("waiting-human", 0)} {s_["waiting"]}</p></aside>')
    if live:
        shell_attrs = (
            f' x-data="kitUi" x-on:keydown.window="keys" '
            f'x-on:change="onChange" x-on:input="onInput" '
            f'data-str-settled="{esc(s_["settled"])}" '
            f'data-str-next="{esc(s_["next_open"])}" '
            f'data-str-all="{esc(s_["all_settled"])}" '
            f'data-str-waiting="{esc(s_["agent_waiting"])}" '
            f'data-str-absent="{esc(s_["agent_absent"])}" '
            f'data-str-draft="{esc(s_["draft_restored"])}" '
            f'data-str-updated="{esc(s_["updated"])}" '
            f'data-str-updated-lost="{esc(s_["updated_lost"])}" '
            f'data-str-confirm-n="{esc(s_["confirm_n"])}" '
            f'data-str-axis-open-n="{esc(s_["axis_open_n"])}" '
            f'data-str-all-ready="{esc(s_["all_ready"])}" '
            f'data-str-still-open="{esc(s_["still_open"])}" '
            f'data-str-back-to="{esc(s_["back_to"])}" '
            f'data-str-back="{esc(s_["back"])}" '
            f'data-str-done-blocked="{esc(s_["done_blocked"])}" '
            f'data-str-stamp-keep="{esc(s_["stamp_keep"])}" '
            f'data-str-stamp-kill="{esc(s_["stamp_kill"])}" '
            f'data-str-stamp-pin="{esc(s_["stamp_pin"])}" '
            f'data-str-stamp-picked="{esc(s_["stamp_picked"])}"')
        overlays = _overlays(s_) if not s["stale"] and sections else ""
        if not s["stale"] and sections:
            body = (f'<div class=shell{shell_attrs}>{sidebar}'
                    f'<form class=work method="post" '
                    f'action="/pick?token={token}">'
                    f'<input type="hidden" name="options_sha" '
                    f'value="{s["options_sha"]}">'
                    f'<input type="hidden" name="lang" value="{lang}">'
                    f'<input type="hidden" name="submit_id" '
                    f'value="{uuid.uuid4().hex}">'
                    f'{main}{preview}{overlays}</form></div>')
        else:
            body = (f'<div class=shell{shell_attrs}>{sidebar}'
                    f'<div class=work>{main}{preview}</div>'
                    f'{overlays}</div>')
    else:
        body = (f'<div class="shell export"'
                + (' x-data="exportUi"' if interactive else "")
                + f'>{sidebar}'
                f'<div class=work>{main}{preview}</div></div>')
    # app.js first (registers the Alpine component on alpine:init),
    # then the vendored Alpine CSP build; both same-origin, defer
    # preserves order. Export stays script-free read-only.
    if live:
        script = (f'<script src="/app.js?token={token}" defer></script>'
                  f'<script src="/alpine.js?token={token}" defer></script>')
    elif interactive:
        # F1: inline the vendored Alpine CSP build + static
        # EXPORT_JS. Neither contains user text; the build has no
        # </script> sequence (fixture-proven), notes stay escaped
        # in the HTML body where they belong.
        alpine = (KIT / "tools" / "assets" /
                  "alpine-csp-3.17.6.min.js").read_text()
        assert "</script" not in alpine and "</script" not in EXPORT_JS
        script = f"<script>{EXPORT_JS}</script><script>{alpine}</script>"
    else:
        script = ""  # F3 default: 0KB script
    return f"""<!doctype html><html lang="{lang}"{rtl}><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{s_['title']} — {esc(Path(s['project']).name)}</title><style>
*{{box-sizing:border-box}} [hidden]{{display:none!important}}
.card .thumb{{grid-column:1/-1;width:100%;max-height:240px;object-fit:contain;
background:#14161a;border:1px solid #e5ddcb;display:block}} body{{margin:0;background:#f3efe6;color:#14161a;
font-family:Inter,system-ui,-apple-system,sans-serif;line-height:1.5}}
.shell{{display:grid;grid-template-columns:230px 1fr;min-height:100vh}}
.work{{display:grid;grid-template-columns:minmax(0,1fr) 520px;min-height:100vh}}
.side{{background:#14161a;color:#f3efe6;padding:26px}}
.side .brand{{font-size:22px;margin:0 0 26px}} .side p{{color:#a7a49b;
font:12px ui-monospace,monospace;line-height:1.7;overflow-wrap:anywhere}}
.side a{{color:#e8a33d}} .bar{{height:8px;background:#333;margin:8px 0 18px}}
.bar i{{display:block;height:100%;background:#d63a2f;transition:width .4s ease}}
.dot{{display:inline-block;width:.7em;height:.7em;border-radius:50%;margin-inline-end:.4em}}
.dot.ok{{background:#2ea043}} .dot.amber{{background:#e8a33d}}
main{{padding:34px;min-width:0}} h1{{font-family:Georgia,'Times New Roman',serif;
font-weight:400;font-size:clamp(32px,4vw,46px);margin:8px 0;line-height:1.12}}
h1 i{{color:#d63a2f}} .lede{{color:#333}} .axis{{font:700 11px ui-monospace,monospace;
color:#b3261e;letter-spacing:.12em;text-transform:uppercase}} .axis.amber{{color:#e8a33d}}
.card{{background:#fffdf7;border-top:5px solid #14161a;padding:18px 20px;margin:14px 0;
box-shadow:0 10px 24px rgba(0,0,0,.07);transition:border-color .18s ease,transform .18s ease}}
.card:hover{{transform:translateY(-1px)}} .card:has(:checked){{border-top-color:#d63a2f;
outline:2px solid #d63a2f}} .card:has(:focus-visible),section:focus-visible{{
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
.preview{{background:#14161a;color:#f3efe6;padding:26px;min-width:0}}
.preview h2{{font-family:Georgia,serif;font-weight:400;font-size:30px;margin:6px 0 16px}}
.preview img{{width:100%;border:1px solid #444;display:block}}
.pv-pair{{display:grid;grid-template-columns:1fr 1fr;gap:12px}}
.pv-fig{{margin:0;min-width:0}} .pv-fig figcaption{{color:#a7a49b;font-size:13px;margin:8px 0;overflow-wrap:anywhere}}
.pv-fig iframe{{width:100%;height:260px;border:1px solid #444;background:#fff;display:block}}
.prefer{{background:transparent;color:#f3efe6;border:1px solid #e8a33d;padding:8px 14px;
font-weight:700;cursor:pointer}} .prefer:hover{{background:#e8a33d;color:#14161a}}
.prefer:focus-visible{{outline:3px solid #e8a33d;outline-offset:2px}}
.actions{{display:flex;flex-wrap:wrap;gap:10px}} .btn.alt{{background:transparent;
border:1px solid #f3efe6;color:#f3efe6}} .btn.alt:hover{{background:#333}}
.pv-sub{{color:#a7a49b;overflow-wrap:anywhere}} .pv-none{{border:1px dashed #555;padding:18px;color:#a7a49b}}
.meta{{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:16px 0;font-size:13px}}
.meta div{{border-top:1px solid #444;padding-top:8px;overflow-wrap:anywhere}}
.meta b{{color:#e8a33d;font:700 10px ui-monospace,monospace;display:block;letter-spacing:.1em}}
.btn{{background:#d63a2f;color:#fff;padding:14px 26px;font-weight:700;border:0;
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
color:#f3efe6;border:1px solid #444;font:inherit}}
.rail-search:focus-visible{{outline:3px solid #e8a33d;outline-offset:1px}}
.side .rail-link{{display:block;color:#d8d4c8;text-decoration:none;padding:8px 10px;
font-size:14px;border-inline-start:3px solid transparent}}
.side .rail-link:hover{{background:#1c2027}} .side .rail-link.on{{background:#d63a2f;
color:#fff;border-inline-start-color:#e8a33d}}
.rail-link:focus-visible{{outline:3px solid #e8a33d;outline-offset:1px}}
.axis-toggle{{background:none;border:0;padding:6px 0;cursor:pointer;text-align:start}}
.axis-toggle:focus-visible{{outline:3px solid #0969da;outline-offset:2px}}
section.collapsed .card,section.collapsed .axis-note,
section.collapsed .mix-tray{{display:none}}
.settled-line{{display:none;color:#2e7d32;font-weight:700}}
.settled-line span{{color:#777;font-weight:400;font-size:13px}}
section.collapsed .settled-line{{display:block}}
.confirm-bar{{position:sticky;bottom:0;z-index:5;display:flex;gap:12px;
align-items:center;flex-wrap:wrap;background:#14161a;color:#f3efe6;
padding:12px 16px;margin-top:18px;box-shadow:0 -8px 24px rgba(0,0,0,.18)}}
.confirm-bar span{{margin-inline-end:auto;font:13px ui-monospace,monospace}}
.btn.alt.dark{{border-color:#f3efe6}}
.stage-tabs{{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0}}
.stage-tab{{background:transparent;color:#d8d4c8;border:1px solid #555;
border-radius:999px;padding:6px 12px;cursor:pointer;font:inherit;font-size:13px}}
.stage-tab.on{{background:#d63a2f;border-color:#d63a2f;color:#fff;font-weight:700}}
.stage-tab:focus-visible,.film-item:focus-visible{{outline:3px solid #e8a33d;outline-offset:2px}}
.filmstrip{{display:grid;grid-template-columns:repeat(auto-fit,minmax(96px,1fr));
gap:8px;margin:10px 0}}
.film-item{{background:#1c2027;color:#f3efe6;border:1px solid #444;padding:8px;
cursor:pointer;text-align:start;font:inherit;font-size:12px;overflow-wrap:anywhere}}
.film-item img{{width:100%;height:56px;object-fit:cover;display:block;margin-bottom:6px}}
.film-item.on{{outline:2px solid #d63a2f;border-color:#d63a2f}}
.preview{{position:sticky;top:0;align-self:start;max-height:100vh;overflow:auto}}
.pv-fig iframe{{height:340px}}
@media (max-width:820px){{.preview{{position:static;max-height:none}}}}
[x-cloak]{{display:none!important}}
.stage-live{{display:none}} .shell.js-on .stage-live{{display:block}}
.shell.js-on .stage-static{{display:none}}
.rail-tools{{display:grid;gap:6px;margin:0 0 10px}}
.rail-btn{{background:#1c2027;color:#f3efe6;border:1px solid #444;
padding:8px 10px;cursor:pointer;font:inherit;font-size:13px;text-align:start}}
.rail-btn:hover{{background:#262c36}} .rail-btn.dark{{background:#14161a}}
.rail-btn:focus-visible,.palette-item:focus-visible{{
outline:3px solid #e8a33d;outline-offset:1px}}
.rail-check{{color:#d8d4c8;font-size:13px;display:flex;gap:8px;
align-items:center;padding:4px 2px;cursor:pointer}}
.note-dot{{color:#e8a33d;margin-inline-start:6px;font-size:10px}}
.unsaved{{color:#e8a33d}} .unsaved-side{{color:#e8a33d!important}}
.overlay{{position:fixed;inset:0;z-index:50;background:rgba(17,20,24,.62);
display:flex;align-items:flex-start;justify-content:center;padding:8vh 16px}}
.palette{{background:#fffdf7;color:#14161a;width:min(560px,100%);
padding:18px;box-shadow:0 24px 60px rgba(0,0,0,.35)}}
.palette h2{{margin:0 0 10px;font-size:20px}}
.palette input{{width:100%;font:inherit;padding:11px 12px;
border:1px solid #b9b09a;background:#fff}}
.palette input:focus-visible{{outline:3px solid #0969da;outline-offset:1px}}
.palette-list{{display:grid;gap:2px;margin-top:10px;max-height:46vh;overflow:auto}}
.palette-item{{background:transparent;border:0;padding:10px 12px;
text-align:start;font:inherit;cursor:pointer}}
.palette-item.on{{background:#14161a;color:#f3efe6}}
.palette .keys{{color:#555}} .shortcuts{{line-height:1.9;padding-inline-start:20px}}
.toast{{position:fixed;bottom:22px;inset-inline-start:50%;
transform:translateX(-50%);z-index:60;background:#14161a;color:#f3efe6;
padding:12px 18px;box-shadow:0 16px 40px rgba(0,0,0,.3);max-width:92vw}}
[dir=rtl] .toast{{transform:translateX(50%)}}
.shell.compact main{{padding:20px}} .shell.compact .card{{padding:10px 14px;margin:8px 0}}
.shell.compact .card .num{{font-size:24px}} .shell.compact h1{{font-size:30px}}
.shell.pv-light .pv-fig img,.shell.pv-light .pv-fig iframe{{background:#f3efe6}}
textarea{{resize:vertical;overflow:hidden}}
.mix-tray{{position:sticky;bottom:12px;z-index:4;display:flex;flex-wrap:wrap;
gap:10px;align-items:center;background:#14161a;color:#f3efe6;
padding:12px 16px;margin:14px 0;box-shadow:0 12px 28px rgba(0,0,0,.22)}}
.mix-tray b{{color:#e8a33d;font:700 11px ui-monospace,monospace;
letter-spacing:.1em;text-transform:uppercase}}
.mix-recipe{{font:13px ui-monospace,monospace}}
.mix-part{{display:flex;gap:6px;align-items:center;font-size:13px}}
.mix-part select{{font:inherit;padding:6px;background:#fffdf7;color:#14161a;
border:1px solid #555;max-width:220px}}
.mix-confirm{{padding:9px 16px;font-size:14px;margin-inline-start:auto}}
/* A1 confirm bottom sheet */
.sheet-overlay{{align-items:flex-end;padding:0;background:rgba(20,22,26,.62)}}
.sheet{{background:#fffdf7;color:#14161a;width:100%;max-height:88vh;overflow:auto;
padding:18px 34px 26px;box-shadow:0 -24px 60px rgba(0,0,0,.35)}}
.sheet-grab{{display:block;width:64px;height:6px;border-radius:3px;
background:#cfc7b4;margin:0 auto 14px}}
.sheet-title{{font-family:Georgia,serif;font-weight:400;
font-size:clamp(26px,3.4vw,38px);margin:4px 0 10px}}
.sheet-row{{display:grid;grid-template-columns:190px minmax(0,1fr) 110px auto;
gap:16px;align-items:baseline;padding:14px 6px;border-top:1px solid #e3dcc9}}
.sheet-axis{{font:700 11px ui-monospace,monospace;color:#b3261e;
letter-spacing:.12em;text-transform:uppercase}}
.sheet-pick b{{font-size:17px}} .sheet-note{{display:block;color:#555;
font-size:14px;overflow-wrap:anywhere}}
.sheet-hash{{font:13px ui-monospace,monospace;color:#666}}
.sheet-reopen{{background:none;border:0;color:#d63a2f;text-decoration:underline;
cursor:pointer;font:inherit;padding:4px}}
.sheet-reopen:focus-visible{{outline:3px solid #0969da;outline-offset:2px}}
.sheet-blocked{{background:#fff4e0;border:1px solid #b26a00;padding:10px 12px}}
.sheet-actions{{display:flex;flex-wrap:wrap;gap:12px;align-items:center;
margin-top:18px}} .sheet-back{{background:transparent;color:#14161a;
border:1px solid #14161a}} .sheet-back:hover{{background:#eee7d6}}
.btn[disabled]{{opacity:.45;cursor:not-allowed}}
.sheet-hint{{color:#666;font-size:14px}}
/* B1/B2 lightbox */
.lb-overlay{{padding:0;background:#14161a;align-items:stretch}}
.lightbox{{color:#f3efe6;width:100%;max-height:100vh;overflow:auto;
padding:22px 34px 28px;display:flex;flex-direction:column;gap:12px}}
.lb-head{{display:flex;flex-wrap:wrap;gap:14px;align-items:flex-start;
justify-content:space-between}}
.lb-title{{font-family:Georgia,serif;font-weight:400;font-size:30px;margin:4px 0}}
.lb-tools,.lb-actions,.lb-foot{{display:flex;flex-wrap:wrap;gap:10px;
align-items:center}} .lb-actions{{justify-content:flex-end}}
.lb-btn{{background:transparent;color:#f3efe6;border:1px solid #666;
border-radius:999px;padding:8px 16px;cursor:pointer;font:inherit;font-size:14px}}
.lb-btn[aria-pressed="true"]{{background:#d63a2f;border-color:#d63a2f;
color:#fff;font-weight:700}}
.lb-btn:focus-visible{{outline:3px solid #e8a33d;outline-offset:2px}}
.lb-stage{{position:relative;flex:1;min-height:52vh;border:1px solid #444;
overflow:hidden;touch-action:none;cursor:ew-resize;background:#0d0f12}}
.lb-layer{{position:absolute;inset:0}} .lb-layer-b{{z-index:2}}
.lb-img,.lb-frame{{width:100%;height:100%;object-fit:contain;display:block;
border:0;background:#0d0f12}} .lb-frame{{background:#fff}} .lb-tag{{position:absolute;top:12px;
inset-inline-start:12px;border:2px solid #d63a2f;color:#d63a2f;
font:700 12px ui-monospace,monospace;padding:2px 8px;transform:rotate(-3deg);
background:rgba(20,22,26,.55);z-index:3}}
.lb-handle{{position:absolute;top:0;bottom:0;width:3px;background:#d63a2f;
z-index:4;transform:translateX(-50%)}} [dir=rtl] .lb-handle{{transform:translateX(50%)}}
.lb-handle span{{position:absolute;top:50%;inset-inline-start:50%;
transform:translate(-50%,-50%);background:#d63a2f;color:#fff;width:44px;
height:44px;border-radius:50%;display:grid;place-items:center;font-size:18px}}
.lb-wipe-row{{display:flex;gap:16px;align-items:center;flex-wrap:wrap}}
.lb-wipe-row input[type=range]{{flex:1;min-width:180px;accent-color:#d63a2f}}
.lb-side{{display:grid;grid-template-columns:1fr 1fr;gap:14px;flex:1;min-height:52vh}}
.lb-pane{{position:relative;overflow:auto;border:1px solid #444;background:#0d0f12}}
.lb-zoom{{position:relative;min-height:100%}}
.lb-zoom .lb-img,.lb-zoom .lb-frame{{height:auto;min-height:52vh}}
.lb-blink{{z-index:2}} .lb-open{{margin-top:10px}}
.shell.lb-actual .lb-img{{width:auto;max-width:none}}
/* C2 loser tray + stamps */
.loser-tray{{position:sticky;bottom:64px;z-index:4;background:#14161a;
color:#f3efe6;padding:14px 18px;margin:14px 0;
box-shadow:0 12px 28px rgba(0,0,0,.25)}}
.loser-tray .axis{{margin:0 0 10px}}
.verdict-row{{display:grid;grid-template-columns:minmax(120px,170px) minmax(0,1fr);
gap:12px;align-items:center;padding:8px 0;border-top:1px solid #2c3038}}
.verdict-row b{{overflow-wrap:anywhere}}
.vchips{{display:flex;flex-wrap:wrap;gap:6px}}
.vchip{{border:1px solid #555;border-radius:999px;padding:5px 12px;
cursor:pointer;font-size:13px}} .vchip input{{accent-color:#d63a2f}}
.vchip:has(:checked){{background:#d63a2f;border-color:#d63a2f;color:#fff;
font-weight:700}} .vchip:has(:focus-visible){{outline:3px solid #e8a33d}}
.vnote{{font:inherit;padding:9px 11px;background:#1c2027;color:#f3efe6;
border:1px solid #444;width:100%;grid-column:2}}
.stamp{{display:inline-block;font:700 11px ui-monospace,monospace;
letter-spacing:.08em;border:2px solid currentColor;padding:3px 9px;
transform:rotate(-2deg);margin:8px 0}}
.stamp-picked,.stamp-keep{{color:#2e7d32}} .stamp-kill{{color:#d63a2f}}
.stamp-pin{{color:#9a6a00}} .card .stamp{{margin-inline-start:58px}}
section.collapsed .loser-tray{{display:none}}
/* D1/D2 mobile: rail drawer + preview bottom sheet */
.hamburger{{display:none;background:none;border:0;color:#f3efe6;
font-size:24px;cursor:pointer;padding:6px 10px}}
.hamburger:focus-visible{{outline:3px solid #e8a33d;outline-offset:2px}}
.side-top{{display:flex;align-items:center;gap:8px}}
.rail-close{{display:none}} .rail-backdrop{{display:none}}
.pv-sheet-toggle{{display:none}}
@media (max-width:820px){{
 .side{{padding:12px 16px}} .side .brand{{margin:0}}
 .side p,.side .lang,.side .side-meta,.side .presence{{display:none}}
 .side .bar{{margin:8px 0 2px}} .hamburger{{display:block}}
 .rail{{position:fixed;top:0;bottom:0;inset-inline-start:0;z-index:45;
 width:min(320px,86vw);background:#14161a;margin:0;padding:18px;
 overflow:auto;align-content:start;transform:translateX(-105%);transition:transform .25s ease;
 box-shadow:24px 0 60px rgba(0,0,0,.4)}}
 [dir=rtl] .rail{{transform:translateX(105%);box-shadow:-24px 0 60px rgba(0,0,0,.4)}}
 .shell.rail-open .rail{{transform:none}}
 .rail-close{{display:block;margin-bottom:10px}}
 .rail-backdrop{{display:block;position:fixed;inset:0;z-index:44;
 background:rgba(20,22,26,.55)}}
 .work{{display:flex;flex-direction:column;min-width:0}}
 main,.preview{{min-width:0;max-width:100vw}} body{{overflow-x:hidden}}
 main{{padding:18px 16px 96px}}
 .preview{{position:sticky;bottom:64px;z-index:6;order:2;
 max-height:52vh;overflow:auto;border-top:3px solid #d63a2f;
 padding:10px 16px 16px;box-shadow:0 -16px 40px rgba(0,0,0,.3)}}
 .preview.pv-full{{max-height:92vh}}
 .pv-sheet-toggle{{display:flex;flex-direction:column;align-items:center;
 gap:4px;width:100%;background:none;border:0;color:#f3efe6;cursor:pointer;
 font:700 11px ui-monospace,monospace;letter-spacing:.12em;
 text-transform:uppercase;padding:4px}}
 .pv-grab{{width:56px;height:5px;border-radius:3px;background:#8a8578}}
 .filmstrip{{display:flex;overflow-x:auto;padding-bottom:6px}}
 .film-item{{flex:0 0 104px}}
 .confirm-bar{{position:fixed;bottom:0;inset-inline:0;z-index:7;margin:0}}
 .loser-tray{{position:static}} .verdict-row{{grid-template-columns:1fr}}
 .vnote{{grid-column:1}}
 .confirm-bar{{flex-wrap:nowrap;padding:10px 12px}}
 .confirm-bar .btn.alt{{display:none}}
 .confirm-bar .btn{{padding:11px 16px;font-size:15px}}
 .confirm-bar span{{font-size:12px;overflow:hidden;text-overflow:ellipsis;
 white-space:nowrap}}
 .sheet{{padding:14px 18px 22px}}
 .sheet-row{{grid-template-columns:1fr auto}}
 .sheet-hash{{display:none}}
 .lb-side{{grid-template-columns:1fr}} .lightbox{{padding:16px}}
}}
/* F3 export: native details, stacked pair, print */
.shell.export .pv-pair{{grid-template-columns:1fr}}
.export-axis{{background:#fffdf7;border:1px solid #e3dcc9;margin:12px 0;
padding:14px 18px}} .export-axis summary{{cursor:pointer}}
.export-axis summary b{{font-size:18px}}
.export-axis summary span{{display:block;color:#666;font-size:14px;margin-top:4px}}
.export-options{{list-style:none;padding:0;margin:12px 0 4px;display:grid;gap:8px}}
.export-hash{{font:12px ui-monospace,monospace;color:#777}}
.export-note{{color:#555;overflow-wrap:anywhere}}
.export-journal{{background:#fffdf7;border:1px solid #e3dcc9;padding:14px 18px;
margin:14px 0;display:flex;flex-wrap:wrap;gap:10px;align-items:center}}
.export-hint{{color:#666}} .export-h{{font-family:Georgia,serif;font-weight:400}}
.export-tools{{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:12px 0}}
@media print{{
 .side,.confirm-bar,.rail,.export-tools,.lb-open{{display:none!important}}
 .shell,.work{{display:block}} .preview{{position:static;max-height:none}}
 details.export-axis{{break-inside:avoid}} body{{background:#fff}}
}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important;transition:none!important}}}}
</style></head><body data-options-sha="{s['options_sha'] or ''}" data-stale="{'1' if s['stale'] else '0'}">{body}{script}
</body></html>"""


def apply_pick(project, picks, notes, expect_sha, _stale=None,
               axis_notes=None, submit_id=None, action="finish",
               mixes=None, verdicts=None):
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
        meta = {a["axis"]: a for a in axes}
        norm, pick_sets = {}, {}
        for a, v in (picks or {}).items():
            vals = parse_pick_set(v)
            if vals == []:
                continue
            m = meta.get(a)
            if (vals is None or not m
                    or any(x not in valid[a] for x in vals)
                    or len(vals) > m.get("max", 1)):
                return 400, "invalid pick", None
            norm[a] = "+".join(vals)
            pick_sets[a] = [int(x) if x.isdigit() else x
                            for x in vals]
        picks = norm
        if not picks:
            return 400, "invalid pick", None
        # C2 verdicts: {axis: {option_id: {verdict, note}}},
        # validated here, written to the journal on confirm only.
        # Picked options are forced verdict=picked; a verdict for
        # an unshown option or a note over 280 chars refuses all.
        verdict_rows = []
        for a, per in (verdicts or {}).items():
            m = meta.get(a)
            if not m:
                return 400, "invalid verdict", None
            if a not in picks:
                continue  # unconfirmed axis: verdicts stay draft
            for oid, rec in (per or {}).items():
                rec = rec or {}
                if (str(oid) not in valid[a] or str(oid) == "none"
                        or rec.get("verdict", "none") not in VERDICTS
                        or len(str(rec.get("note") or "")) > 280):
                    return 400, "invalid verdict", None
        mixes = {a: {k: str(v) for k, v in (mv or {}).items() if v}
                 for a, mv in (mixes or {}).items()}
        mixes = {a: mv for a, mv in mixes.items() if mv}
        for a, mv in mixes.items():
            m = meta.get(a)
            chosen = {str(x) for x in pick_sets.get(a, [])}
            if (not m or m.get("mode") != "mix"
                    or any(k not in (m.get("parts") or [])
                           for k in mv)
                    or any(v not in chosen for v in mv.values())):
                return 400, "invalid mix", None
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
                mix_field = f"{a['axis']}-mix"
                mv = mixes.get(a["axis"])
                if mv:
                    mline = mix_field + ": " + " ".join(
                        f"{k}={mv[k]}" for k in
                        (a.get("parts") or list(mv)) if k in mv)
                    text = re.sub(
                        rf"(?im)^\s*{re.escape(mix_field)}:.*$",
                        mline, text, count=1) \
                        if field(text, mix_field) else \
                        text.rstrip() + f"\n{mline}\n"
                elif field(text, mix_field):
                    text = re.sub(
                        rf"(?im)^\s*{re.escape(mix_field)}:.*\n?",
                        "", text, count=1)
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
        batch_id = submit_id or uuid.uuid4().hex
        ts = now_iso()
        for a in axes:
            if a["axis"] not in picks:
                continue
            chosen = {str(x) for x in pick_sets.get(a["axis"], [])}
            per = (verdicts or {}).get(a["axis"]) or {}
            for r in a["rows"]:
                rec = per.get(str(r["n"])) or per.get(r["n"]) or {}
                verdict = "picked" if str(r["n"]) in chosen else \
                    rec.get("verdict", "none")
                if verdict == "picked" and str(r["n"]) not in chosen:
                    verdict = "none"
                verdict_rows.append(dict(
                    axis_id=a["axis"], option_id=r["n"],
                    verdict=verdict,
                    note=str(rec.get("note") or "")[:280],
                    preview_hash=preview_hash(project, r),
                    batch_id=batch_id, ts=ts))
        ev = dict(seq=(events(project)[-1]["seq"] + 1) if events(project) else 1,
                  id=batch_id, type="pick", at=ts,
                  verdicts=verdict_rows,
                  picks=picks, pick_sets=pick_sets,
                  mixes={a: {k: int(v) for k, v in mv.items()}
                         for a, mv in mixes.items()},
                  notes=notes or "", action=action,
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
          preselect=None, lease=28800):
    # Session lease: the per-run token dies at min(idle deadline,
    # absolute lease deadline) and is revoked on shutdown. Only
    # authenticated requests count as activity — an unauthenticated
    # probe (or a leaked URL being polled by someone else) cannot
    # keep the session alive, and an open tab's /state heartbeat
    # cannot extend it past the absolute lease.
    if idle <= 0 or lease <= 0:
        raise ValueError("idle and lease must be positive seconds")
    token = secrets.token_urlsafe(24)
    started = time.monotonic()
    last = [started]
    revoked = [False]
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
            now = time.monotonic()
            if revoked[0] or now - started >= lease or now - last[0] >= idle:
                return False
            if not secrets.compare_digest(q.get("token", [""])[0], token):
                return False
            last[0] = now  # authenticated activity only
            return True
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
            u = urlparse(self.path); q = parse_qs(u.query)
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
            u = urlparse(self.path); q = parse_qs(u.query)
            # Read the (bounded) body before refusing: closing with
            # unread input resets the connection and loses the 403.
            try: size = int(self.headers.get("Content-Length", 0))
            except ValueError: size = 0
            body = self.rfile.read(max(0, min(size, 65536)))
            if u.path != "/pick" or not self._ok(q): return self._send(403, "forbidden")
            raw = parse_qs(body.decode())
            f = {k: v[0] for k, v in raw.items()}
            lang = f.get("lang", "en") if f.get("lang") in STR else "en"
            axes_meta = project_axes(project)[0]
            declared = [a["axis"] for a in axes_meta]
            picks = {a: raw.get(a, []) for a in declared}
            mixes = {a["axis"]: {part: f.get(
                        f"mix-{a['axis']}-{part}", "")
                        for part in a.get("parts") or []}
                     for a in axes_meta}
            axis_notes = {a: f.get(f"notes-{a}", "") for a in declared}
            verdicts = {}
            for a in axes_meta:
                per = {}
                for r in a["rows"]:
                    v = f.get(f"verdict-{a['axis']}-{r['n']}")
                    note = f.get(f"vnote-{a['axis']}-{r['n']}", "")
                    if v or note:
                        per[str(r["n"])] = dict(
                            verdict=v or "none", note=note)
                if per:
                    verdicts[a["axis"]] = per
            code, _msg, ev = apply_pick(project, picks, f.get("notes", ""),
                                        f.get("options_sha", ""),
                                        axis_notes=axis_notes,
                                        submit_id=f.get("submit_id") or None,
                                        action=f.get("action") or "finish",
                                        mixes=mixes, verdicts=verdicts)
            if code != 200:
                s_ = STR[lang]
                msg = {409: s_["stale_options"], 403: s_["stale"],
                       400: s_["invalid"]}.get(code, _msg)
                return self._send(code, render(
                    project, lang, token, msg=msg,
                    echo=dict(picks={a: "+".join(v) for a, v in
                                     picks.items() if v},
                              notes=f.get("notes", ""),
                              axis_notes=axis_notes)))
            loc = "/?" + urlencode(dict(token=token, lang=lang, picked=ev["seq"]))
            self._send(303, "", extra={"Location": loc})
            if exit_on_pick:
                threading.Thread(target=srv.revoke, daemon=True).start()
    srv = ThreadingHTTPServer(("127.0.0.1", port), H); srv.token = token
    srv.url = f"http://127.0.0.1:{srv.server_address[1]}/?token={token}"
    srv.lease_expires_at = time.time() + lease
    def revoke():
        revoked[0] = True
        srv.shutdown(); srv.server_close()
    srv.revoke = revoke
    def watchdog():
        while not revoked[0]:
            remaining = min(idle - (time.monotonic() - last[0]),
                            lease - (time.monotonic() - started))
            if remaining <= 0: break
            time.sleep(min(5, remaining))
        if not revoked[0]: revoke()
    threading.Thread(target=watchdog, daemon=True).start()
    if not quiet:  # MCP wrapper: stdout is the protocol channel
        print(f"kit-ui: {srv.url} (session lease: idle {idle:g}s, "
              f"max {lease:g}s, token revoked on shutdown)", flush=True)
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

def _fixtures_alpine(check, td):
    """Alpine foundation (KIT-114): unified state, draft, live
    update, palette/filters, a11y, motion, progress, notes,
    toast/density/backdrop. Static + JS-source assertions here;
    behaviour proven in headless Chromium (see FINDINGS)."""
    h = Path(td) / "alpine"; h.mkdir()
    (h / "OPTIONS.md").write_text(
        "status: awaiting-pick\nrecommendation: Option 1 (recommendation only)\n\n"
        "## Color options\n| # | name | hex |\n|---|---|---|\n"
        "| 1 | Olive | #556B2F |\n| 2 | Teal | #008080 |\n\n"
        "## Design options\n| # | name |\n|---|---|\n"
        "| 1 | Split |\n| 2 | Stacked |\n")
    page = render(h, "en", token="t")
    ar = render(h, "ar", token="t")
    check("one Alpine component, no vanilla IIFE, no innerHTML rebuild",
          page.count('x-data="kitUi"') == 1
          and "strip.innerHTML" not in APP_JS
          and "(function(){" not in APP_JS
          and 'Alpine.data("kitUi"' in APP_JS)
    check("x-for tabs + filmstrip, static no-JS stage kept",
          'x-for="item in tabItems"' in page
          and 'x-for="item in filmItems"' in page
          and "stage-static" in page and "stage-live" in page
          and 'data-film-value="2"' in page)
    check("preview pair + Prefer bound to Alpine state",
          'x-text="pvTitle"' in page and 'x-bind:src="pvAImage"' in page
          and "forbids expressions on <iframe>" in APP_JS
          and 'x-on:click="preferA"' in page
          and 'x-on:click="preferB"' in page
          and "previewFor" in APP_JS)
    check("presence + dirty/stale in Alpine state",
          'x-bind:class="presenceClass"' in page
          and 'x-text="presenceText"' in page
          and 'x-show="dirty"' in page
          and 'x-show="changedBanner"' in page)
    check("draft autosave localStorage keyed by options_sha + restore",
          '"kitui-draft:" + this.sha' in APP_JS
          and "restoreDraft" in APP_JS and "pruneDrafts" in APP_JS
          and "Draft restored" in page)
    check("live update swaps regions preserving picks/notes/scroll",
          "DOMParser" in APP_JS and "Alpine.initTree" in APP_JS
          and "keepScroll" in APP_JS and "keepPicks" in APP_JS
          and 'id="kit-main"' in page and 'id="kit-rail"' in page
          and "morph" not in APP_JS.lower().replace(
              "no morph plugin", ""))
    check("Cmd-K palette axes+options EN/AR",
          'id="palette-input"' in page
          and 'x-for="item in paletteItems"' in page
          and "openPalette" in APP_JS and '"k"' in APP_JS
          and "Jump to axis or option" in page
          and "الانتقال إلى محور أو خيار" in ar)
    check("within-axis filters hide-rejected/only-unsettled/search",
          'id="filter-rejected"' in page
          and 'id="filter-unsettled"' in page
          and "applyFilters" in APP_JS
          and "Hide rejected" in page and "إخفاء المرفوض" in ar
          and "غير المحسوم فقط" in ar)
    check("a11y: ? overlay, roving tabs/filmstrip, focus return",
          'role="tablist"' in page and 'role="tab"' in page
          and 'x-bind:aria-selected="item.sel"' in page
          and 'x-bind:tabindex="item.tab"' in page
          and 'role="listbox"' in page and "rovingKeys" in APP_JS
          and "lastFocus" in APP_JS and "Keyboard shortcuts" in page
          and "اختصارات لوحة المفاتيح" in ar
          and 'aria-expanded="true"' in page)
    check("x-transition motion + reduced-motion honoured",
          page.count("x-transition") >= 3
          and "prefers-reduced-motion" in page
          and "prefers-reduced-motion: reduce" in APP_JS)
    check("live sidebar progress bound",
          'x-text="settledLabel"' in page
          and 'x-bind:style="progressStyle"' in page
          and 'x-bind:aria-valuenow="progressAria"' in page)
    check("notes autogrow + rail dot + unsaved indicator",
          "autogrow" in APP_JS and "data-note-dot" in page
          and "Unsaved changes" in page
          and "تغييرات غير محفوظة" in ar)
    check("toast + density/backdrop toggles persisted",
          'class=toast' in page and "toggleDensity" in APP_JS
          and "toggleBackdrop" in APP_JS
          and "kitui-density" in APP_JS
          and 'x-bind:aria-pressed="densityPressed"' in page
          and "Compact density" in page and "كثافة مدمجة" in ar)
    export = render(h, "en", live=False)
    check("export script-free, no Alpine markup, options visible",
          "<script" not in export and "x-data" not in export
          and "x-for" not in export and "Olive" in export
          and "stage-static" in export)
    check("form POST + hash binding + CSP unchanged",
          'method="post" action="/pick?token=t"' in page
          and 'name="options_sha"' in page
          and "unsafe-eval" not in page
          and "http://" not in APP_JS and "https://" not in APP_JS)

def _fixtures_multi(check, req, td):
    """Multi-pick + mix tray (hady option 1, KIT-120)."""
    m = Path(td) / "multi"; m.mkdir()
    (m / "OPTIONS.md").write_text(
        "status: awaiting-pick\n"
        "recommendation: Option 2 (recommendation only)\n\n"
        "## Design options\n"
        "<!-- kit-ui: mode=mix max=2 parts=hero,colors,typography -->\n"
        "| # | name |\n|---|---|\n"
        "| 1 | Split |\n| 2 | Stacked |\n| 3 | Grid |\n\n"
        "## Mark options\n| # | name |\n|---|---|\n"
        "| 1 | Gate |\n| 2 | Ring |\n")
    axes = {a["axis"]: a for a in project_axes(m)[0]}
    check("multi schema parsed, single default unchanged",
          axes["design"]["mode"] == "mix"
          and axes["design"]["max"] == 2
          and axes["design"]["parts"] == ["hero", "colors", "typography"]
          and axes["mark"]["mode"] == "single")
    page = render(m, "en", token="<redacted>")
    ar = render(m, "ar", token="<redacted>")
    check("mix tray checkboxes + recipe + take-from EN/AR",
          page.count('type="checkbox" name="design"') == 4
          and 'type="radio" name="mark"' in page
          and "data-mix-tray" in page and "Mix tray" in page
          and "Pick up to 2" in page
          and 'name="mix-design-hero"' in page
          and "Take hero from" in page and "Confirm mix" in page
          and "صينية المزج" in ar and "تأكيد المزج" in ar
          and "refreshTray" in APP_JS)
    code, _, ev = apply_pick(
        m, {"design": ["2", "3"]}, "", manifests_sha(m),
        _stale=False, action="continue",
        mixes={"design": {"hero": "2", "colors": "3",
                          "typography": "2"}})
    text = (m / "OPTIONS.md").read_text()
    check("mix pick manifest + journal pick_sets/mixes",
          code == 200 and ev["picks"] == {"design": "2+3"}
          and ev["pick_sets"] == {"design": [2, 3]}
          and ev["mixes"] == {"design": {"hero": 2, "colors": 3,
                                         "typography": 2}}
          and "design-pick: 2+3" in text
          and "design-mix: hero=2 colors=3 typography=2" in text
          and state(m)["mixes"]["design"]["colors"] == "3")
    settled = render(m, "en", token="<redacted>")
    check("settled mix line + checkboxes rechecked",
          "Stacked + Grid" in settled
          and settled.count('type="checkbox" name="design"') == 4
          and settled.count("checked") >= 2)
    for label, picks, mixes in (
            ("over-max refused", {"design": ["1", "2", "3"]}, None),
            ("none+number refused", {"design": ["none", "2"]}, None),
            ("duplicate refused", {"design": ["2", "2"]}, None),
            ("single axis multi refused", {"mark": ["1", "2"]}, None),
            ("mix source outside set refused",
             {"design": ["2"]}, {"design": {"hero": "3"}}),
            ("undeclared part refused",
             {"design": ["2"]}, {"design": {"footer": "2"}})):
        code, _, _ = apply_pick(m, picks, "", manifests_sha(m),
                                _stale=False, mixes=mixes)
        check(label + " 400", code == 400)
    # HTTP form: repeated checkbox fields + part selects
    srv = serve(m, idle=60)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    body = urlencode([("design", "1"), ("design", "3"),
                      ("mix-design-hero", "1"),
                      ("mix-design-colors", "3"),
                      ("action", "continue"),
                      ("options_sha", manifests_sha(m)),
                      ("lang", "en"), ("submit_id", "multi-1")])
    import urllib.request
    rq = urllib.request.Request(
        f"{base}/pick?token=" + srv.token, data=body.encode(),
        method="POST")
    try:
        with urllib.request.urlopen(rq, timeout=5) as resp:
            code = resp.status
    except Exception as e:
        code = getattr(e, "code", 0)
    srv.shutdown(); t.join(5)
    check("HTTP checkbox POST records mix",
          code in (200, 303)
          and events(m)[-1]["picks"] == {"design": "1+3"}
          and events(m)[-1]["mixes"]["design"] ==
          {"hero": 1, "colors": 3})


def _fixtures_generic(check, td):
    """Generic-axis CHOICE.md fixtures."""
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
    return gev

def _fixtures_design(check, req, td):
    """Design picks A1/B1+B2/C2/D2+D1/F3 (+F1 flag), KIT-124."""
    d = Path(td) / "designpicks"; (d / "design").mkdir(parents=True)
    (d / "design" / "a.png").write_bytes(b"\x89PNG-a")
    (d / "design" / "b.png").write_bytes(b"\x89PNG-b")
    (d / "OPTIONS.md").write_text(
        "status: awaiting-pick\n"
        "recommendation: Option 1 (recommendation only)\n\n"
        "## Color options\n| # | name | image |\n|---|---|---|\n"
        "| 1 | Coal / red | design/a.png |\n"
        "| 2 | Paper / ink | design/b.png |\n"
        "| 3 | Split stage | design/a.png |\n\n"
        "## Design options\n| # | name | image |\n|---|---|---|\n"
        "| 1 | Serif editorial | design/a.png |\n"
        "| 2 | Grotesque | design/b.png |\n")
    page = render(d, "en", token="t")
    ar = render(d, "ar", token="t")
    check("A1 sheet markup + gate + blocked Done + Esc records nothing",
          'id="confirm-sheet"' in page and "sheet-overlay" in page
          and 'x-on:click="confirmGate"' in page
          and 'x-bind:disabled="sheetConfirmDisabled"' in page
          and "Review before it ships" in page
          and "nothing recorded yet" in page
          and "sheetReopen" in APP_JS and "closeSheet" in APP_JS
          and "راجع قبل أن يُشحن" in ar)
    check("B lightbox wipe default + side toggle + blink + trap/return",
          'id="lightbox"' in page and 'data-lb-mode="wipe"' in page
          and 'data-lb-mode="side"' in page and "wipePointer" in APP_JS
          and "syncPan" in APP_JS and "hold Space" in page
          and "trapTab" in APP_JS and "closeLightbox" in APP_JS
          and 'x-on:click="openLightbox"' in page
          and "عارض المعاينة" in ar)
    check("C2 loser tray chips+note280+stamps EN/AR",
          "data-loser-tray" in page and 'name="verdict-colors-2"' in page
          and 'name="vnote-colors-2"' in page and 'maxlength="280"' in page
          and "data-stamp=" in page and "LOSER TRAY" in page
          and "صينية الخاسرين" in ar and "refreshVerdicts" in APP_JS)
    check("D mobile drawer+sheet CSS/aria EN/AR",
          'aria-controls="kit-rail"' in page and "hamburger" in page
          and "inset-inline-start:0" in page
          and "[dir=rtl] .rail" in page and "pv-sheet-toggle" in page
          and "@media (max-width:820px)" in page
          and 'aria-label="القائمة"' in ar)
    # verdict journal: confirm-only schema, forced picked, hashes
    code, _, ev = apply_pick(
        d, {"colors": "1"}, "note </script> x", manifests_sha(d),
        _stale=False, submit_id="batch-1",
        verdicts={"colors": {
            "1": dict(verdict="kill", note="picked anyway"),
            "2": dict(verdict="kill", note="too quiet"),
            "3": dict(verdict="pin", note="retry serif")},
            "design": {"1": dict(verdict="keep", note="draft only")}})
    rows = {r["option_id"]: r for r in ev["verdicts"]}
    check("C2 journal schema picked-forced kill/pin hash batch ts",
          code == 200 and len(ev["verdicts"]) == 3
          and rows[1]["verdict"] == "picked"
          and rows[2]["verdict"] == "kill"
          and rows[2]["note"] == "too quiet"
          and rows[3]["verdict"] == "pin"
          and rows[2]["preview_hash"] == preview_hash(
              d, {"image": "design/b.png"})
          and all(r["batch_id"] == "batch-1" and r["ts"] == ev["at"]
                  and r["axis_id"] == "colors"
                  for r in ev["verdicts"]))
    code, _, _ = apply_pick(
        d, {"design": "1"}, "", manifests_sha(d), _stale=False,
        verdicts={"design": {"2": dict(verdict="kill",
                                       note="x" * 281)}})
    check("C2 note over 280 refused 400", code == 400)
    code, _, _ = apply_pick(
        d, {"design": "1"}, "", manifests_sha(d), _stale=False,
        verdicts={"design": {"9": dict(verdict="kill", note="")}})
    check("C2 verdict for unshown option refused 400", code == 400)
    # stamps + tray prefill from journal on re-render
    page2 = render(d, "en", token="t")
    check("C2 stamps/prefill from latest journal",
          "KILLED" in page2 and "PINNED FOR NEXT BATCH" in page2
          and 'value="too quiet"' in page2)
    # HTTP POST verdict fields compose with multi-pick form fields
    srv = serve(d, idle=60)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    code, _, _ = req(f"{base}/pick?token={srv.token}", dict(
        design="1", options_sha=manifests_sha(d), lang="en",
        submit_id="batch-2", **{"verdict-design-2": "keep",
                                "vnote-design-2": "alternate </script>"}))
    srv.shutdown(); th.join(5)
    ev2 = events(d)[-1]
    check("C2 HTTP POST verdicts recorded on confirm",
          code == 303 and ev2["verdicts"][1]["verdict"] == "keep"
          and ev2["verdicts"][1]["note"] == "alternate </script>")
    # F3 export: details, 0KB script, stacked, verdicts, escaped
    export = render(d, "en", live=False)
    check("F3 export details+print+0KB+verdicts+escaped note",
          "<details" in export and "<script" not in export
          and "@media print" in export and "KILLED" in export
          and "too quiet" in export and "0 KB script" in export
          and "&lt;/script&gt;" in export
          and "Chosen by a human" in export)
    export_ar = render(d, "ar", live=False)
    check("F3 export AR RTL details",
          'dir="rtl"' in export_ar and "<details" in export_ar
          and "اختارها إنسان" in export_ar)
    # F1 only via explicit interactive flag: inline Alpine, static
    inter = render(d, "en", live=False, interactive=True)
    check("F1 interactive inline Alpine, escaped, no network code",
          'x-data="exportUi"' in inter
          and 'Alpine.data("exportUi"' in inter
          and "&lt;/script&gt;" in inter and "fetch(" not in EXPORT_JS
          and len(inter) > len(export) + 50000)

def _fixtures_lease(check, req, td):
    """Session lease: absolute expiry + authenticated-only idle."""
    proj = Path(td) / "lease"; proj.mkdir()
    (proj / "OPTIONS.md").write_text(
        "status: awaiting-pick\nshown: yes\n\n"
        "## Design options\n| # | name |\n|---|---|\n| 1 | Split |\n")
    # Absolute lease: heartbeat cannot extend past it.
    srv = serve(proj, idle=60, lease=0.6, quiet=True)
    t = threading.Thread(target=srv.serve_forever, daemon=True); t.start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    code, _, _ = req(base + "/state?token=" + srv.token)
    check("lease: token works inside lease", code == 200)
    time.sleep(0.35)
    code, _, _ = req(base + "/state?token=" + srv.token)
    check("lease: heartbeat inside lease ok", code == 200)
    t.join(5)
    check("lease: absolute expiry stops server despite heartbeat",
          not t.is_alive())
    # Idle: unauthenticated probes do not count as activity.
    srv = serve(proj, idle=0.6, lease=60, quiet=True)
    t = threading.Thread(target=srv.serve_forever, daemon=True); t.start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    for _ in range(3):
        code, _, _ = req(base + "/state?token=wrong")
        assert code == 403
        time.sleep(0.25)
    t.join(5)
    check("lease: unauthenticated probes cannot extend idle",
          not t.is_alive())
    # Revocation: token refused immediately, server stops.
    srv = serve(proj, idle=60, lease=60, quiet=True)
    t = threading.Thread(target=srv.serve_forever, daemon=True); t.start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    code, _, _ = req(base + "/state?token=" + srv.token)
    assert code == 200
    threading.Thread(target=srv.revoke, daemon=True).start()
    t.join(5)
    check("lease: revoke stops server", not t.is_alive())
    try:
        serve(proj, idle=0, quiet=True); bad = False
    except ValueError:
        bad = True
    check("lease: non-positive idle/lease refused", bad)


def _raw_refused_post(port):
    """Tokenless POST whose body arrives after its headers (as urllib
    and browsers may send it): True only if the whole 403 arrives. A
    server that refuses and closes before reading the body makes the
    kernel answer that body with RST, destroying the response."""
    import socket
    body = b"x" * 2000
    with socket.create_connection(("127.0.0.1", port), timeout=5) as c:
        try:
            c.sendall(b"POST /pick HTTP/1.1\r\nHost: 127.0.0.1\r\n"
                      b"Content-Length: %d\r\n\r\n" % len(body))
            time.sleep(0.05)
            c.sendall(body)
            time.sleep(0.05)
            reply = b""
            while chunk := c.recv(4096):
                reply += chunk
        except (ConnectionResetError, BrokenPipeError):
            return False
    return b" 403 " in reply.split(b"\r\n", 1)[0] and reply.endswith(b"forbidden")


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
        check("refused POST still delivers its 403 (body read first)",
              all(_raw_refused_post(srv.server_address[1]) for _ in range(5)))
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
              and srv.token not in js and "setInterval" in js
              and "self.poll()" in js)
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
              and "renderedStale && s.stale === false" in APP_JS)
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
        gev = _fixtures_generic(check, td)
        _fixtures_pair(check, req, td, gev)
        _fixtures_alpine(check, td)
        _fixtures_multi(check, req, td)
        _fixtures_design(check, req, td)
        _fixtures_lease(check, req, td)
        print(f"kit_ui fixtures: {len(checks)}/{len(checks)} passed "
              f"({'; '.join(checks)}; loopback+token+Host+CSP in code)")
    return 0

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("project", nargs="?")
    ap.add_argument("--port", type=int, default=0)
    ap.add_argument("--idle", type=float, default=1800)
    ap.add_argument("--lease", type=float, default=28800,
                    help="absolute session-lease seconds; token expires "
                         "and the server stops even if the tab stays open")
    ap.add_argument("--exit-on-pick", action="store_true")
    ap.add_argument("--wait", action="store_true")
    ap.add_argument("--timeout", type=float, default=0)
    ap.add_argument("--since", type=int, default=None)
    ap.add_argument("--ack", type=int, default=None)
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--set-status")
    ap.add_argument("--message-en", default=""); ap.add_argument("--message-ar", default="")
    ap.add_argument("--export"); ap.add_argument("--json", action="store_true")
    ap.add_argument("--interactive", action="store_true",
                    help="with --export: F1 inline-Alpine snapshot "
                         "(default F3 native details, 0KB script)")
    ap.add_argument("--lang", choices=("en", "ar"), default="en")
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
        Path(a.export).write_text(render(
            project, a.lang, live=False, interactive=a.interactive))
        kind = "interactive (F1 inline Alpine)" if a.interactive \
            else "native details, 0KB script (F3)"
        print(f"exported read-only snapshot [{kind}]: {a.export}")
        return 0
    if a.idle <= 0 or a.lease <= 0:
        ap.error("--idle and --lease must be positive seconds")
    srv = serve(project, a.port, a.idle, exit_on_pick=a.exit_on_pick,
                lease=a.lease)
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
