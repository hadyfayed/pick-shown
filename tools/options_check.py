#!/usr/bin/env python3
"""Options-gate presentation check (kit-original, stdlib only).

Why: Grok host v5 (2026-12-20) reached the Safa Works
design-options gate, detector PASS, and reported option names in
text — but never SHOWED the rendered options, so the user could
not choose. A gate the user cannot see is not a gate.

Contract (templates/OPTIONS.md): a project at an options gate
carries OPTIONS.md — the presentation manifest — with
  status: awaiting-pick | picked
  shown: yes — rendered images attached inline in the chat/report
  shown-evidence: sheet sha256:<64-hex of the sheet file shown>
  shown-at: YYYY-MM-DD (date shown inline; not future)
  sheet: <contact-sheet image path, exists>
  Template defaults are shown: no / *-consulted: no — a copied
  template floors until actually shown/consulted. Placeholder
  values (<...>, {{...}}, [PLACEHOLDER...]) in manifest fields or
  option-table cells floor. The evidence hash is verified against
  the sheet file when present: a sheet changed since it was shown
  (or never shown) mismatches and must be re-shown/re-recorded.
  recommendation: Option N (recommendation only)   [labelled]
  pick-prompt: <asks the user to pick by number>
  ## Typography options
| # | pairing | coverage | licence | rationale | specimen |
|---|---|---|---|---|---|
| 1 | Plex Sans + Plex Arabic | EN+AR | OFL | neutral register, matched Arabic companion | design/type-1.png |
| 2 | Fraunces + Noto Naskh | EN+AR | OFL | editorial serif voice, warmer headlines | design/type-2.png |

## Imagery options
| # | kind | rationale | image |
|---|---|---|---|
| 1 | vector diagram | exact geometry, licence-clean, no photo stock | design/imagery-1.png |
| 2 | photo | real material and people, needs licensed shoots | design/imagery-2.png |

## Design options / ## Mark options tables:
    | # | name | image |  numbered from 1, image files exist
Gate report must reference the sheet (report: field or the sheet
path appears in OPTIONS.md report section).

Consultation (hady 2026-12-20: agent never consulted on
colors/schemas): an identity/design gate ALSO requires, BEFORE
the design/mark pick —
  colors-consulted: yes — swatches shown inline
  schemas-consulted: yes — layout/schema options shown inline
  ## Color options: >=2 rows, each with hex value(s), a measured
     contrast ratio (N.N:1), rationale, and a swatch image that
     exists. ## Schema options: >=2 layout/content-schema rows,
     each with rationale and a rendered image that exists.
  Per axis: colors-pick/schemas-pick: N (human pick recorded) OR
  colors-recommendation/schemas-recommendation: Option N
  (recommendation only). pick-prompt asks color + schema numbers.
  '<axis>-pick: none' (Kit UI "None of these — deal again") is a
  valid settled answer on any axis: the axis re-deals next round.
  It is not a shipped pick — status: picked still requires a
  numbered design/mark (or generic-axis) pick.
Missing consultation = FLOOR: palette/schema are user decisions,
never agent defaults baked into design options unseen.

Same class, visual axes (2026-12-20 audit): typography and
imagery/art-direction were named variant axes with no consultation
gate — typography even had a silent default (Plex Sans + Arabic).
  typography-consulted: yes — specimens shown inline (EN+AR where
     bilingual). ## Typography options: >=2 pairings, each with
     EN/AR coverage, licence, rationale, specimen image that
     exists; typography-pick: N OR typography-recommendation:
     Option N (recommendation only). One pairing only if
     typography-accepted: yes — user explicitly accepted the
     labelled recommendation/default (specimen still shown).
     not-applicable only with a reason, and almost never: only a
     gate with no text at all (e.g. bare mark, no wordmark) —
     any design with words has a type decision.
  imagery-consulted: yes — art-direction options shown inline.
     ## Imagery options: >=2 rows (photo/vector/illustration/
     none/type-led...), rationale + image that exists;
     imagery-pick: N OR imagery-recommendation: Option N
     (recommendation only). OR imagery-consulted:
     not-applicable — <reason> (e.g. text-only brief).
  Bare not-applicable without a reason = FLOOR.
pick-prompt asks every consulted axis number. Voice/copy needs
no axis here: stage 3 already requires copy approved before
layout (AGENTS.md; copywriting-voice), so no duplicate gate.

Choice presentation (hady 2026-12-24, detector rule
choice.presentation): Kit UI is the primary pick surface, chat
is the recorded fallback — not the other way round. Every human
pick (any *-pick line, incl. "none", or status: picked) creates
a Kit UI session record, or the manifest records why chat was
used instead. A pick with neither floors:
  kit-ui-session: ui-events.jsonl — session record (journal)
  kit-ui-presented: screenshot <image path> + link <URL>
     (screenshot + reachable link presented to the user;
     record the link without its per-run token)
  kit-ui-event: seq N id <event-id>  (verified against
     ui-events.jsonl: the event exists and the journal's pick
     events cover every recorded *-pick value)
  OR chat-fallback: <explicit reason Kit UI was unreachable,
     e.g. harness has no background shell, user chat-only>
     (bare "yes"/"none"/placeholder is not a reason; the
     shown/shown-evidence inline gate still applies in full).
  Legacy projects picked through Kit UI before the kit-ui-*
  fields existed (issue #61): no kit-ui-* lines, but an existing
  ui-events.jsonl whose pick events cover every recorded pick is
  accepted as the session evidence — no hand-backfill. A manifest
  recording any kit-ui-* field must record all of them.

Generic decisions (non-design picks first-class): a project
whose human pick is not a design/mark gate carries CHOICE.md
(templates/CHOICE.md) instead of forcing OPTIONS.md design
axes: decision:, status, recommendation labelled, pick-prompt,
shown/shown-evidence/shown-at/sheet (Kit UI screenshot), one or
more "## Axis: slug — EN label / AR label" sections (>=2
numbered options each, rationale, image optional), slug-pick
lines, same kit-ui-*/chat-fallback choice gate. Both manifests
may coexist; each is checked, neither borrows the other's axes.

Usage: options_check.py PROJECT [--json] [--require]
       options_check.py --fixtures
--require floors a missing manifest (gate claimed without one).
Without it, a project with no manifest and no gate evidence
(options artefacts / awaiting-pick stage text) passes silent.
Exit 0 pass, 1 FLOOR findings, 2 usage.
"""
import hashlib
import json
import re
import struct
import zlib
from datetime import date
import sys
import tempfile
from pathlib import Path

IMG = {".png", ".jpg", ".jpeg", ".webp", ".svg", ".gif"}
GATE_HINT = re.compile(
    r"awaiting[- ]pick|design[- ]options gate|options gate|pick pending",
    re.I)


def _field(text, name):
    m = re.search(rf"(?im)^\s*{re.escape(name)}\s*:\s*(.+)$", text)
    return m.group(1).strip() if m else None


def _strip_comments_fences(text):
    """Blank HTML comments + fenced code (line count preserved).

    Manifest fields / option tables quoted in a comment or an
    example fence are not the gate record: template comments must
    never satisfy shown:/status:/*-pick: (first-field parsing then
    reads the real manifest, not the instructions about it)."""
    def blank(m):
        return "".join("\n" if c == "\n" else " " for c in m.group(0))
    text = re.sub(r"```.*?```|~~~.*?~~~", blank, text, flags=re.S)
    return re.sub(r"<!--.*?-->", blank, text, flags=re.S)


def _pick_num(value):
    """First field of a pick value: '2', 'Option 2', '2 — name'."""
    if not value:
        return None
    m = re.match(r"\s*(?:option\s*)?([A-Za-z]?\d+)\b", value, re.I)
    return m.group(1) if m else None


def _pick_set(value):
    """Pick value as a set: '2' -> ['2'], '2+3' -> ['2','3'],
    'none' -> [], 'Option 2+3' -> ['2','3']. None = malformed
    (none+number, duplicates, non-numeric member). Multi/mix
    picks (KIT-118) record every member; gates check them all."""
    if value and re.search(r"\+\s*none\b|\bnone\s*\+",
                           value, re.I):
        return None
    if not value or _is_none_pick(value):
        return []
    m = re.match(r"\s*(?:option\s*)?([A-Za-z]?\d+(?:\s*\+\s*"
                 r"[A-Za-z]?\d+)*)\b", value, re.I)
    if not m:
        return None
    vals = [v.strip() for v in m.group(1).split("+")]
    if len(set(vals)) != len(vals):
        return None
    if re.search(r"\+\s*none\b|\bnone\s*\+", value, re.I):
        return None
    return vals


def _axis_configs(raw_text):
    """{axis-or-heading-slug: {mode,max,parts}} from
    <!-- kit-ui: mode=mix max=3 parts=hero,colors --> comments
    under axis headings (comments are stripped elsewhere, so
    read the raw manifest). Keyed by fixed axis slug and by
    generic slug; heading text also mapped for OPTIONS axes."""
    out = {}
    heads = list(re.finditer(
        r"(?im)^##\s+(.+?)\s*$", raw_text))
    for i, h in enumerate(heads):
        body = raw_text[h.end(): heads[i + 1].start()
                        if i + 1 < len(heads) else len(raw_text)]
        m = re.search(r"<!--\s*kit-ui:\s*([^>]*?)-->", body)
        if not m:
            continue
        kv = dict(re.findall(r"(mode|max|parts)=([^\s]+)",
                             m.group(1)))
        if kv.get("mode") not in ("multi", "mix"):
            continue
        try:
            mx = max(1, int(kv.get("max", 3)))
        except ValueError:
            mx = 3
        cfg = dict(mode=kv["mode"], max=mx,
                   parts=[x for x in kv.get("parts", "").split(",")
                          if re.fullmatch(r"[a-z][a-z0-9-]*", x)])
        title = h.group(1).strip().lower()
        out[title] = cfg
        gm = re.match(r"axis:\s*([a-z][a-z0-9-]*)", title)
        if gm:
            out[gm.group(1)] = cfg
        for axis, heading in (
                ("colors", "color options"),
                ("schemas", "schema options"),
                ("typography", "typography options"),
                ("imagery", "imagery options"),
                ("design", "design options"),
                ("mark", "mark options")):
            if title == heading:
                out[axis] = cfg
    return out


def _check_pick_set(floor, axis, pick, rows, cfg, mix_value=None):
    """Floor a pick set: malformed, member not shown, multi on a
    single axis, over max, mix source outside the set / part
    undeclared. Returns the set (or [])."""
    vals = _pick_set(pick)
    if vals is None:
        floor(f"{axis}-pick {pick!r} is not among the presented "
              f"{axis} options / malformed — record one "
              "number, a set like '2+3' on a declared multi/mix "
              "axis, or 'none' alone (never none+number or "
              "duplicates)")
        return []
    shown = [r[0] for r in rows]
    bad = [v for v in vals if v not in shown]
    if bad:
        floor(f"{axis}-pick {pick!r}: member(s) {bad} is not among "
              f"the presented {axis} options {shown}")
    if len(vals) > 1 and not cfg:
        floor(f"{axis}-pick {pick!r} picks {len(vals)} options "
              "but the axis declares no multi/mix mode — add "
              "'<!-- kit-ui: mode=multi max=3 -->' under the "
              "axis heading or record a single pick")
    if cfg and len(vals) > cfg["max"]:
        floor(f"{axis}-pick {pick!r} exceeds declared "
              f"max={cfg['max']} for this axis")
    if mix_value:
        chosen = set(vals)
        for part, src in re.findall(
                r"([a-z][a-z0-9-]*)=(\d+)", mix_value):
            if cfg and cfg.get("parts") and \
                    part not in cfg["parts"]:
                floor(f"{axis}-mix part {part!r} not declared "
                      f"in parts={','.join(cfg['parts'])}")
            if src not in chosen:
                floor(f"{axis}-mix {part}={src} takes from an "
                      f"option outside the picked set {pick!r} "
                      "— mix sources must be picked options")
        if not vals:
            floor(f"{axis}-mix recorded with no numbered "
                  f"{axis}-pick set to take parts from")
    return vals


def _is_none_pick(value):
    """Kit UI's 'None of these — deal again' answer, recorded as
    '<axis>-pick: none'. A valid settled state for the round (the
    axis re-deals next round), never a shipped pick: status: picked
    still needs a numbered option on design/mark (issue #56)."""
    return bool(value) and bool(
        re.match(r"\s*none\b", value, re.I))


def _image_info(path):
    """(width, height) from a real PNG/JPEG/GIF/WebP/SVG header.

    Extension + existence is not an image: a text file renamed
    .png, a truncated header, or a 1x1 placeholder pixel floors.
    Returns None when the header does not parse / is too small."""
    try:
        data = path.read_bytes()
    except OSError:
        return None
    if len(data) < 32:
        return None
    wh = None
    suffix = path.suffix.lower()
    if data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR" \
            and suffix == ".png" and b"IDAT" in data \
            and data.rstrip().endswith(b"IEND\xaeB`\x82"):
        wh = struct.unpack(">II", data[16:24])
    elif suffix in (".jpg", ".jpeg") and data[:2] == b"\xff\xd8" \
            and data.rstrip().endswith(b"\xff\xd9"):
        # JPEG: scan for SOF0/1/2
        i = 2
        while i + 9 < len(data):
            if data[i] != 0xFF:
                break
            marker = data[i + 1]
            if marker in (0xC0, 0xC1, 0xC2):
                wh = struct.unpack(">HH", data[i + 5:i + 9])[::-1]
                break
            seg = struct.unpack(">H", data[i + 2:i + 4])[0]
            if seg < 2:
                break
            i += 2 + seg
    elif suffix == ".gif" and data[:6] in (b"GIF87a", b"GIF89a"):
        wh = struct.unpack("<HH", data[6:10])
    elif suffix == ".webp" and data[:4] == b"RIFF" \
            and data[8:12] == b"WEBP":
        wh = (64, 64) if len(data) >= 64 else None
    elif suffix == ".svg" and b"<svg" in data[:4096].lower():
        m = re.search(rb'width\s*=\s*"(\d+)', data[:4096])
        n = re.search(rb'height\s*=\s*"(\d+)', data[:4096])
        wh = (int(m.group(1)), int(n.group(1))) if m and n else (64, 64)
    if not wh or wh[0] < 16 or wh[1] < 16:
        return None
    return wh


def _contrast(hex_a, hex_b):
    def lum(h):
        h = h.lstrip("#")
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        rgb = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
               for c in rgb]
        return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]
    hi, lo = sorted((lum(hex_a), lum(hex_b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


PLACEHOLDER = re.compile(
    r"<[^>\n]{1,80}>|\{\{[^}\n]+\}\}|\[PLACEHOLDER[^\]\n]*\]",
    re.I)


def _placeholder(value):
    return bool(value and PLACEHOLDER.search(value))


def _sections(text):
    """{heading-lower: [(num, name, image, cells), ...]} tables."""
    out, cur = {}, None
    for line in text.splitlines():
        h = re.match(r"^#{1,3}\s+(.+options?)\s*$", line.strip(), re.I)
        if h:
            cur = h.group(1).strip().lower()
            out.setdefault(cur, [])
            continue
        if line.startswith("#"):
            cur = None
            continue
        if cur:
            cells = [c.strip().strip("`") for c in
                     line.strip().strip("|").split("|")]
            if len(cells) >= 3 and re.fullmatch(r"[A-Za-z]?\d+",
                                                cells[0]) and \
                    "---" not in line:
                out[cur].append((cells[0], cells[1], cells[-1],
                                 cells))
    return out


# axis: (field prefix, section headings, prompt regex, N/A allowed)
AXES = (
    ("colors", "color", ("color options", "colour options",
                         "palette options"), r"colou?r|palette", False),
    ("schemas", "schema", ("schema options", "layout options",
                           "layout/schema options"),
     r"schema|layout", False),
    ("typography", "typography",
     ("typography options", "type options", "font options"),
     r"typography|type|font", True),
    ("imagery", "imagery",
     ("imagery options", "art-direction options",
      "art direction options", "image options"),
     r"imagery|art[- ]direction|image", True),
)


def _na_reason(consulted):
    """Reason text after not-applicable, or None if not N/A."""
    m = re.match(r"not[- ]applicable\b\s*[—:\-]?\s*(.*)$",
                 consulted, re.I)
    return m.group(1).strip() if m else None


def gate_evidence(project):
    """True when project claims an options gate without a manifest."""
    for p in project.rglob("*"):
        if p.is_file() and "options" in p.name.lower() and \
                p.suffix.lower() in IMG | {".figcraft"}:
            return f"options artefact {p.relative_to(project)}"
    for name in ("STAGES.md", "DESIGN.md", "STATUS.md"):
        f = project / name
        if f.exists() and GATE_HINT.search(f.read_text(errors="ignore")):
            return f"{name} claims an options gate / awaiting pick"
    return None


def _consultation(text, sections, accepted, floor, configs=None):
    """Axis consultation floors; returns ask list."""
    ask = []  # axes the pick-prompt must ask numbers for
    for prefix, axis, names, prompt_rx, na_ok in AXES:
        rows = next((sections[n] for n in names if n in sections),
                    None)
        consulted = (_field(text, f"{prefix}-consulted") or
                     _field(text, f"{axis}-consulted") or "").lower()
        na = _na_reason(consulted) if na_ok else None
        if na is not None:
            if len(na) < 12:
                floor(f"{prefix}-consulted: not-applicable needs a "
                      "reason (e.g. 'not-applicable — text-only "
                      "brief, no imagery'); bare N/A is a silent "
                      "choice")
            continue
        if not consulted.startswith("yes"):
            floor(f"{prefix} not consulted: {prefix}-consulted: "
                  "must be 'yes — shown inline' before the design "
                  f"pick; {axis} is a user decision, not an agent "
                  "default baked into options unseen")
        # Explicit acceptance of one labelled typography default
        # replaces the >=2-pairings + pick requirement (specimen
        # section still required below).
        typo_accepted = axis == "typography" and \
            accepted.startswith("yes") and len(accepted) > 12
        if axis == "typography" and accepted.startswith("yes") \
                and not typo_accepted:
            floor("typography-accepted: yes needs who/what was "
                  "accepted (e.g. 'yes — user accepted labelled "
                  "recommendation Plex Sans + Arabic, 2026-12-20')")
        if not typo_accepted:
            ask.append((prefix, prompt_rx))
        if rows is None:
            floor(f"no ## {axis.capitalize()} options section — "
                  f"present >=2 {axis} options and consult the "
                  "user before asking for a design/mark pick")
            continue
        for num, _label, _image, cells in rows:
            joined = " | ".join(cells)
            if axis == "color":
                hexes = re.findall(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b",
                                   joined)
                claimed = re.search(r"(\d+(?:\.\d+)?)\s*:\s*1\b",
                                    joined)
                if len(hexes) < 2:
                    floor(f"color option {num}: need fg/bg hex pair "
                          "— swatches shown with hex, not names, so "
                          "contrast can be recomputed")
                if not claimed:
                    floor(f"color option {num}: no measured "
                          "contrast ratio (N.N:1)")
                elif len(hexes) >= 2:
                    actual = _contrast(hexes[0], hexes[1])
                    if abs(actual - float(claimed.group(1))) > \
                            max(0.25, actual * 0.03):
                        floor(f"color option {num}: claimed contrast "
                              f"{claimed.group(1)}:1 does not recompute "
                              f"from {hexes[0]} / {hexes[1]} "
                              f"(actual {actual:.1f}:1) — measured, "
                              "not asserted")
            if axis == "typography":
                if not re.search(r"\bEN\b", joined) or not (
                        re.search(r"\bAR\b", joined) or
                        re.search(r"latin[- ]only|monolingual",
                                  joined, re.I)):
                    floor(f"typography option {num}: no EN/AR "
                          "coverage stated — specimens cover both "
                          "scripts where bilingual (or state "
                          "Latin-only/monolingual explicitly)")
                if not re.search(
                        r"OFL|Apache|MIT|proprietary|licensed|"
                        r"commercial|free", joined, re.I):
                    floor(f"typography option {num}: no licence "
                          "stated (OFL/Apache/proprietary/...)")
            if axis == "imagery" and not re.search(
                    r"photo|vector|illustrat|none|type[- ]led|"
                    r"diagram|icon|render|3d", joined, re.I):
                floor(f"imagery option {num}: no art-direction "
                      "kind stated (photo/vector/illustration/"
                      "none/type-led/...)")
            rationale = max((len(c) for c in cells[1:-1]),
                            default=0)
            if rationale < 12:
                floor(f"{axis} option {num}: no rationale — say "
                      "why this option, in the table")
        if typo_accepted:
            continue
        pick = _field(text, f"{prefix}-pick") or \
            _field(text, f"{axis}-pick")
        axis_rec = _field(text, f"{prefix}-recommendation") or \
            _field(text, f"{axis}-recommendation") or ""
        if pick:
            if _pick_set(pick) != []:
                _check_pick_set(
                    floor, prefix, pick, rows,
                    (configs or {}).get(prefix)
                    or (configs or {}).get(axis),
                    _field(text, f"{prefix}-mix")
                    or _field(text, f"{axis}-mix"))
        elif "recommendation only" in axis_rec.lower():
            m = re.search(r"option\s*([A-Za-z]?\d+)", axis_rec, re.I)
            if not m or m.group(1) not in [r[0] for r in rows]:
                floor(f"{prefix}-recommendation must name a "
                      f"presented {axis} option")
        else:
            floor(f"no {prefix}-pick recorded and no labelled "
                  f"{prefix}-recommendation (recommendation only) "
                  f"— consult the user on {prefix}, do not decide "
                  "for them")
    return ask


def _inside(project, path):
    try:
        path.resolve().relative_to(Path(project).resolve())
        return True
    except (ValueError, OSError):
        return False


CHOICE_FIELDS = ("kit-ui-session", "kit-ui-presented",
                 "kit-ui-event", "chat-fallback")
PICK_AXES = ("colors", "schemas", "typography", "imagery",
             "design", "mark")


def _choice_gate(project, text, status, floor,
                 pick_axes=PICK_AXES, file="OPTIONS.md"):
    """choice.presentation: a recorded human pick needs Kit UI
    session/event evidence or a recorded chat-fallback reason."""
    picks = {}
    for axis in pick_axes:
        raw = _field(text, f"{axis}-pick")
        if not raw or _placeholder(raw):
            continue
        vals = _pick_set(raw)
        picks[axis] = "none" if _is_none_pick(raw) else (
            "+".join(vals) if vals else raw.strip())
    if not picks and status != "picked":
        return  # no human pick yet: nothing to evidence
    fallback = _field(text, "chat-fallback") or ""
    reason = re.sub(r"^(yes|fallback)\s*[—:-]\s*", "",
                    fallback.strip(), flags=re.I)
    if (fallback and not _placeholder(fallback)
            and not fallback.strip().lower().startswith(
                ("none", "no ", "no—", "no -"))
            and len(reason.split()) >= 4):
        return  # recorded fallback: explicit reason, chat counts
    def cfloor(msg):
        floor("choice presentation: " + msg, file=file,
              rule="choice.presentation")
    if fallback and not fallback.strip().lower().startswith(
            ("none", "no ", "no—", "no -")):
        cfloor(f"chat-fallback {fallback!r} is not an explicit "
               "reason — say why Kit UI was unreachable (harness "
               "limit, chat-only user, ...), or present via Kit UI")
        return
    session = _field(text, "kit-ui-session") or ""
    presented = _field(text, "kit-ui-presented") or ""
    event_f = _field(text, "kit-ui-event") or ""
    journal = project / "ui-events.jsonl"
    events, journal_bad = [], False
    if journal.exists():
        for line in journal.read_text(errors="ignore").splitlines():
            if not line.strip():
                continue
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError:
                journal_bad = True
    covered = {}
    for e in events:
        if isinstance(e, dict):
            for axis, val in (e.get("picks") or {}).items():
                vals = _pick_set(str(val))
                covered[axis] = ("none" if _is_none_pick(str(val))
                                 else "+".join(vals or [])
                                 or str(val))
            # pick_sets (KIT-118) is authoritative when present;
            # legacy journals without it compare via picks above.
            for axis, vals in (e.get("pick_sets") or {}).items():
                covered[axis] = "+".join(str(v) for v in vals)
    uncovered = [f"{a}-pick {v}" for a, v in picks.items()
                 if covered.get(a) != str(v)]
    # Legacy (pre-kit-ui-* fields, issue #61): a project picked
    # through Kit UI before the manifest fields existed carries
    # the journal but no kit-ui-* lines. A journal whose pick
    # events cover every recorded pick IS the session evidence —
    # accept it instead of flooring until hand-backfilled. A
    # manifest that starts recording kit-ui-* fields must record
    # all of them (strict path below); new picks record fields.
    if not any((session, presented, event_f)):
        if picks and journal.exists() and not journal_bad \
                and not uncovered:
            return
        if journal.exists() and journal_bad:
            cfloor("ui-events.jsonl has an unparseable line — "
                   "session record is corrupt, re-serve/re-pick")
        elif picks and journal.exists() and uncovered:
            cfloor("recorded pick(s) " + ", ".join(uncovered)
                   + " not covered by ui-events.jsonl pick events "
                   f"(journal covers {covered or 'nothing'}) — "
                   "pick through Kit UI, or record chat-fallback "
                   "reason")
        else:
            cfloor("human pick recorded with no Kit UI session "
                   "record and no chat-fallback reason — every "
                   "pick creates a session record: kit-ui-session: "
                   "ui-events.jsonl (references/kit-ui.md), or "
                   "record chat-fallback: <explicit reason>")
        return
    if "ui-events.jsonl" not in session or _placeholder(session):
        cfloor("human pick recorded with no Kit UI session record "
               "and no chat-fallback reason — every pick creates "
               "a session record: kit-ui-session: ui-events.jsonl "
               "(references/kit-ui.md), or record chat-fallback: "
               "<explicit reason>")
        return
    shot = next((t.strip("`,") for t in presented.split()
                 if Path(t.strip("`,")).suffix.lower() in IMG),
                None)
    sp = project / shot if shot else None
    if (not shot or not sp.exists() or not _inside(project, sp)
            or not _image_info(sp)
            or not re.search(r"https?://\S+", presented)):
        cfloor("kit-ui-presented must record screenshot + link "
               "presented to the user (screenshot image path that "
               "exists + reachable URL, token omitted); got "
               f"{presented!r} — or record chat-fallback reason")
    m = re.search(r"seq\s*(\d+)\b.*\bid\s*[:=]?\s*([\w-]+)",
                  event_f, re.I)
    if journal_bad:
        cfloor("ui-events.jsonl has an unparseable line — "
               "session record is corrupt, re-serve/re-pick")
        return
    if not m:
        cfloor("kit-ui-event must name the pick event: "
               "kit-ui-event: seq N id <event-id> from "
               "ui-events.jsonl — a pick line alone is not "
               "session/event evidence")
        return
    seq, eid = int(m.group(1)), m.group(2)
    if not any(e.get("seq") == seq and str(e.get("id")) == eid
               for e in events):
        cfloor(f"kit-ui-event seq {seq} id {eid} not found in "
               "ui-events.jsonl — evidence must verify against "
               "the session journal, not be typed from memory")
        return
    if uncovered:
        cfloor("recorded pick(s) " + ", ".join(uncovered)
               + " not covered by ui-events.jsonl pick events "
               f"(journal covers {covered or 'nothing'}) — pick "
               "through Kit UI, or record chat-fallback reason")


def gate_started(project):
    """True when a project's options/choice gate has real
    activity (shown claim, recorded pick, Kit UI fields/journal
    picks, status picked). An untouched copied template/example
    (placeholder values, shown: no, no picks) is not started:
    doctor skips it instead of flooring bootstrap on it (issue
    #59); gate.py/detector on the project itself still floor."""
    project = Path(project)
    if not (project / "OPTIONS.md").exists() and \
            not (project / "CHOICE.md").exists():
        return bool(gate_evidence(project))
    journal = project / "ui-events.jsonl"
    if journal.exists():
        for line in journal.read_text(errors="ignore").splitlines():
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(e, dict) and e.get("picks"):
                return True
    for name in ("OPTIONS.md", "CHOICE.md"):
        manifest = project / name
        if not manifest.exists():
            continue
        text = _strip_comments_fences(
            manifest.read_text(errors="ignore"))
        if (_field(text, "status") or "").lower() == "picked":
            return True
        if (_field(text, "shown") or "").lower().startswith("yes"):
            return True
        for fname in CHOICE_FIELDS:
            val = _field(text, fname)
            if val and not _placeholder(val) and not \
                    val.strip().lower().startswith("none"):
                return True
        for m in re.finditer(r"(?im)^\s*[\w-]+-pick\s*:\s*(.+)$",
                             text):
            if not _placeholder(m.group(1)):
                return True
    return False


def _floor_fn(out):
    def floor(msg, file="OPTIONS.md", rule="options.presentation"):
        out.append({"severity": "FLOOR", "message": msg, "file": file,
                    "rule": rule})
    return floor


def _options_findings(project):
    out = []
    floor = _floor_fn(out)
    manifest = project / "OPTIONS.md"
    raw_text = manifest.read_text(errors="ignore")
    text = _strip_comments_fences(raw_text)
    configs = _axis_configs(raw_text)
    # Duplicate manifest fields are ambiguous (first-field parsing
    # would silently keep the earlier status:/pick:); floor them.
    for fname in ("status", "round", "shown", "shown-evidence",
                  "shown-at", "sheet", "recommendation",
                  "pick-prompt", *CHOICE_FIELDS,
                  *(f"{a}-{k}" for a in ("colors", "schemas",
                                         "typography", "imagery",
                                         "design", "mark")
                    for k in ("consulted", "recommendation", "pick",
                              "mix"))):
        hits = re.findall(rf"(?im)^\s*{re.escape(fname)}\s*:", text)
        if len(hits) > 1:
            floor(f"{fname}: recorded {len(hits)} times — one "
                  "manifest field, one value; delete the stale line")
    status = (_field(text, "status") or "").lower()
    if status not in ("awaiting-pick", "picked"):
        floor(f"OPTIONS.md status must be awaiting-pick|picked, "
              f"got {status!r}")
    rnd = (_field(text, "round") or "").lower()
    axes = [a.strip() for a in (_field(text, "axes-varied") or "").split(",") if a.strip()]
    locked = (_field(text, "schema-locked") or "").lower()
    if rnd not in ("a-directions", "b-refinements"):
        floor("round: must be A-directions (before schema lock, >=2 axes) or B-refinements (labelled refinements of locked skeleton)")
    elif rnd == "a-directions" and len(axes) < 2:
        floor("Round A directions vary <2 axes — three skins of one skeleton = one direction; axes-varied: list >=2")
    elif rnd == "b-refinements" and not locked.startswith("yes"):
        floor("Round B refinements require schema-locked: yes — <skeleton name, date>; refinements are not fresh directions")
    # Manifest-field placeholders (copied template) never pass.
    for fname in ("status", "round", "axes-varied", "schema-locked",
                  "shown", "shown-evidence", "shown-at", "sheet",
                  "recommendation", "pick-prompt", *CHOICE_FIELDS,
                  *(f"{a}-{k}" for a in ("colors", "schemas",
                                         "typography", "imagery",
                                         "design", "mark")
                    for k in ("consulted", "recommendation", "pick"))):
        if _placeholder(_field(text, fname)):
            floor(f"{fname}: placeholder value — fill it from the "
                  "actual gate (template placeholders are not evidence)")
    shown = (_field(text, "shown") or "").lower()
    if not shown.startswith("yes"):
        floor("options not shown: shown: must be 'yes — rendered "
              "images attached inline' before asking for a pick; "
              "naming options in text is not presenting them "
              "(template default shown: no floors until shown)")
    evidence = _field(text, "shown-evidence") or ""
    ev = re.search(r"sheet\s+sha256:([0-9a-fA-F]{64})\b", evidence)
    if not ev:
        floor("shown-evidence: must be 'sheet sha256:<64-hex>' of "
              "the sheet actually shown inline (sha256sum the sheet "
              "file) — 'shown: yes' alone is an unverifiable claim")
    shown_at = (_field(text, "shown-at") or "").strip()
    try:
        shown_date = date.fromisoformat(shown_at.split()[0])
        if shown_date > date.today():
            floor(f"shown-at: {shown_at!r} is in the future — record "
                  "the date the sheet was actually shown")
    except (ValueError, IndexError):
        floor("shown-at: must be the YYYY-MM-DD date the sheet was "
              "shown inline")
    sheet = _field(text, "sheet")
    seen_images = {}  # content hash -> first label (distinctness)
    if not sheet:
        floor("OPTIONS.md has no sheet: contact-sheet image — the "
              "gate report must reference a rendered options sheet")
    else:
        sp = project / sheet.strip("`").split()[0]
        if sp.suffix.lower() not in IMG or not sp.exists() or \
                not _inside(project, sp) or not _image_info(sp):
            floor(f"options sheet {sheet!r} missing, outside the "
                  "project, or not a valid image (real PNG/JPEG "
                  "header + size, not a renamed/truncated file)")
        elif ev and hashlib.sha256(sp.read_bytes()).hexdigest() \
                != ev.group(1).lower():
            floor("shown-evidence hash does not match the sheet file "
                  "— sheet changed since shown (or was never shown); "
                  "re-show inline and re-record sha256 + shown-at")
        if sp.exists() and _inside(project, sp):
            seen_images[hashlib.sha256(sp.read_bytes()).hexdigest()] \
                = "sheet"
        if sheet.strip("`").split()[0] not in text.split("sheet:", 1)[-1]:
            floor("gate report does not reference the options sheet")
    rec = _field(text, "recommendation") or ""
    if "recommendation only" not in rec.lower():
        floor("recommendation must be labelled 'recommendation only' "
              "(selection is the user's eye, never pre-committed)")
    prompt = _field(text, "pick-prompt") or ""
    if not re.search(r"pick|choose|reply", prompt, re.I) or \
            not re.search(r"number|#|\d", prompt):
        floor("pick-prompt missing: ask the user to pick by number "
              "(e.g. 'Reply with design number + mark number')")
    sections = _sections(text)
    if not sections:
        floor("OPTIONS.md lists no option sections "
              "(## Design options / ## Mark options tables)")
    for needed in ("design options", "mark options"):
        if needed not in sections:
            floor(f"no ## {needed.title()} section — the gate "
                  "presents design AND mark variants (templates/"
                  "OPTIONS.md); a missing section is a pick the "
                  "user was never offered")
    # Sections exempt from >=2: axis declared not-applicable, or a
    # single typography pairing the user explicitly accepted.
    exempt = set()
    for prefix, _axis, names, _rx, na_ok in AXES:
        consulted = (_field(text, f"{prefix}-consulted") or "").lower()
        if na_ok and _na_reason(consulted) is not None:
            exempt.update(names)
    accepted = (_field(text, "typography-accepted") or "").lower()
    if accepted.startswith("yes"):
        exempt.update(AXES[2][2])
    for name, rows in sections.items():
        if len(rows) < 2 and name not in exempt:
            floor(f"{name}: {len(rows)} option(s) — a gate needs "
                  ">=2 fairly-tested variants to choose between")
        nums = [r[0] for r in rows]
        expect = [str(i) for i in range(1, len(rows) + 1)]
        plain = [re.sub(r"^[A-Za-z]", "", n) for n in nums]
        if plain != expect or len(set(nums)) != len(nums):
            floor(f"{name}: numbering {nums} not sequential from 1")
        for num, _label, image, _cells in rows:
            if any(_placeholder(c) for c in _cells):
                floor(f"{name} option {num}: placeholder cell — "
                      "template rows are not presented options")
            ip = project / image.split()[0]
            if ip.suffix.lower() not in IMG or not ip.exists() or \
                    not _inside(project, ip) or not _image_info(ip):
                floor(f"{name} option {num}: rendered image "
                      f"{image!r} missing, outside the project, or "
                      "not a valid image (real PNG/JPEG header + "
                      "size) — every option shown as an image, "
                      "not a name")
            else:
                digest = hashlib.sha256(ip.read_bytes()).hexdigest()
                if digest in seen_images:
                    floor(f"{name} option {num}: image is identical "
                          f"to {seen_images[digest]} — variants must "
                          "be distinct renders, not one file "
                          "presented twice")
                else:
                    seen_images[digest] = f"{name} option {num}"
    for axis_name in ("design", "mark"):
        rows = sections.get(f"{axis_name} options", [])
        pick = _field(text, f"{axis_name}-pick")
        if status == "picked" and not pick:
            floor(f"status: picked but no {axis_name}-pick recorded "
                  "— picked means the human picked design AND mark "
                  "by number")
        elif status == "picked" and _is_none_pick(pick):
            floor(f"status: picked but {axis_name}-pick is 'none' "
                  "— none means deal again, not a shipped pick; "
                  "re-deal the axis and record a numbered pick "
                  "before status: picked")
        elif pick and _pick_set(pick) != []:
            _check_pick_set(floor, axis_name, pick, rows,
                            configs.get(axis_name),
                            _field(text, f"{axis_name}-mix"))
    ask = _consultation(text, sections, accepted, floor, configs)
    missing_ask = [prefix for prefix, rx in ask
                   if prompt and not re.search(rx, prompt, re.I)]
    if missing_ask:
        floor("pick-prompt must ask for "
              + " + ".join(p for p, _ in ask)
              + " numbers as well as design/mark (consultation "
              "before pick); missing: " + ", ".join(missing_ask))
    if rec:
        m = re.search(r"option\s*([A-Za-z]?\d+)", rec, re.I)
        if m and sections and not any(
                m.group(1) in [r[0] for r in rows]
                for rows in sections.values()):
            floor(f"recommendation Option {m.group(1)} is not among "
                  "the presented options")
    _choice_gate(project, text, status, floor)
    return out


GENERIC_AXIS = re.compile(
    r"(?ims)^##\s+Axis:\s*([a-z][a-z0-9-]*)\s*[—-]\s*([^/\n]+?)"
    r"(?:\s*/\s*([^\n]+?))?\s*$(.*?)(?=^##\s|\Z)")


def _choice_manifest_findings(project):
    """CHOICE.md generic-axis manifest (non-design human picks)."""
    out = []
    base_floor = _floor_fn(out)
    def floor(msg, file="CHOICE.md", rule="choice.presentation"):
        base_floor(msg, file=file, rule=rule)
    raw_text = (project / "CHOICE.md").read_text(errors="ignore")
    text = _strip_comments_fences(raw_text)
    configs = _axis_configs(raw_text)
    axes = GENERIC_AXIS.findall(text)
    slugs = [a[0] for a in axes]
    for fname in ("status", "decision", "shown", "shown-evidence",
                  "shown-at", "sheet", "recommendation",
                  "pick-prompt", *CHOICE_FIELDS,
                  *(f"{s}-{k}" for s in slugs
                    for k in ("pick", "mix"))):
        if len(re.findall(rf"(?im)^\s*{re.escape(fname)}\s*:",
                          text)) > 1:
            floor(f"{fname}: recorded more than once in CHOICE.md "
                  "— one manifest field, one value")
        if _placeholder(_field(text, fname)):
            floor(f"{fname}: placeholder value in CHOICE.md — "
                  "fill it from the actual decision")
    status = (_field(text, "status") or "").lower()
    if status not in ("awaiting-pick", "picked"):
        floor(f"CHOICE.md status must be awaiting-pick|picked, "
              f"got {status!r}")
    if not _field(text, "decision"):
        floor("CHOICE.md decision: missing — name the human "
              "decision this manifest asks for")
    if not axes:
        floor("CHOICE.md declares no generic axis — add "
              "'## Axis: slug — EN label / AR label' with >=2 "
              "numbered options (templates/CHOICE.md); a generic "
              "decision never borrows OPTIONS.md design axes")
    if len(set(slugs)) != len(slugs):
        floor(f"CHOICE.md axis slugs duplicated: {slugs}")
    shown = (_field(text, "shown") or "").lower()
    if not shown.startswith("yes"):
        floor("choice not shown: shown: must be 'yes — Kit UI "
              "screenshot + link presented' (or chat fallback "
              "with rendered options inline)")
    evidence = _field(text, "shown-evidence") or ""
    ev = re.search(r"sheet\s+sha256:([0-9a-fA-F]{64})\b", evidence)
    if not ev:
        floor("shown-evidence: must be 'sheet sha256:<64-hex>' "
              "of the screenshot/sheet actually presented")
    shown_at = (_field(text, "shown-at") or "").strip()
    try:
        if date.fromisoformat(shown_at.split()[0]) > date.today():
            floor(f"shown-at: {shown_at!r} is in the future")
    except (ValueError, IndexError):
        floor("shown-at: must be the YYYY-MM-DD date presented")
    sheet = _field(text, "sheet")
    if not sheet:
        floor("CHOICE.md has no sheet: screenshot/sheet image "
              "presented to the user")
    else:
        sp = project / sheet.strip("`").split()[0]
        if (sp.suffix.lower() not in IMG or not sp.exists()
                or not _inside(project, sp) or not _image_info(sp)):
            floor(f"choice sheet {sheet!r} missing, outside the "
                  "project, or not a valid image")
        elif ev and hashlib.sha256(sp.read_bytes()).hexdigest() \
                != ev.group(1).lower():
            floor("shown-evidence hash does not match the sheet "
                  "file — re-present and re-record")
    rec = _field(text, "recommendation") or ""
    if "recommendation only" not in rec.lower():
        floor("recommendation must be labelled 'recommendation "
              "only' (selection is the user's eye)")
    prompt = _field(text, "pick-prompt") or ""
    if not re.search(r"pick|choose|reply", prompt, re.I) or \
            not re.search(r"number|#|\d", prompt):
        floor("pick-prompt missing: ask the user to pick by "
              "number per axis")
    for slug, _en, _ar, body in axes:
        if slug in PICK_AXES:
            floor(f"axis {slug!r} is a fixed design axis — it "
                  "belongs in OPTIONS.md, not CHOICE.md")
        rows = []
        for line in body.splitlines():
            cells = [c.strip() for c in
                     line.strip().strip("|").split("|")]
            if len(cells) >= 2 and cells[0].isdigit():
                rows.append(cells)
        if len(rows) < 2:
            floor(f"axis {slug}: {len(rows)} option(s) — a choice "
                  "needs >=2 fairly-presented options")
        if [r[0] for r in rows] != [str(i) for i in
                                    range(1, len(rows) + 1)]:
            floor(f"axis {slug}: numbering not sequential from 1")
        for cells in rows:
            if any(_placeholder(c) for c in cells):
                floor(f"axis {slug} option {cells[0]}: placeholder "
                      "cell — template rows are not options")
            for c in cells[2:]:
                if Path(c.split()[0]).suffix.lower() in IMG:
                    ip = project / c.split()[0]
                    if (not ip.exists() or not _inside(project, ip)
                            or not _image_info(ip)):
                        floor(f"axis {slug} option {cells[0]}: "
                              f"image {c!r} missing/invalid")
        pick = _field(text, f"{slug}-pick")
        if status == "picked" and not pick:
            floor(f"status: picked but no {slug}-pick recorded")
        elif status == "picked" and _is_none_pick(pick):
            floor(f"status: picked but {slug}-pick is 'none' — "
                  "none means deal again, not a shipped pick; "
                  "re-deal the axis and record a numbered pick "
                  "before status: picked")
        elif pick and _pick_set(pick) != []:
            _check_pick_set(floor, slug, pick, rows,
                            configs.get(slug),
                            _field(text, f"{slug}-mix"))
    _choice_gate(project, text, status, floor,
                 pick_axes=slugs, file="CHOICE.md")
    return out


def findings(project, require=False):
    project = Path(project)
    out = []
    if (project / "OPTIONS.md").exists():
        out += _options_findings(project)
    if (project / "CHOICE.md").exists():
        out += _choice_manifest_findings(project)
    if not out and not (project / "OPTIONS.md").exists() \
            and not (project / "CHOICE.md").exists():
        ev = gate_evidence(project)
        if require or ev:
            _floor_fn(out)(
                "options gate claimed "
                f"({ev or '--require'}) but no OPTIONS.md/CHOICE.md "
                "presentation manifest — options were never shown "
                "(templates/OPTIONS.md design gate, "
                "templates/CHOICE.md generic decision)")
    return out


def _png(seed):
    """Distinct valid 64x48 PNG per seed (header + size real)."""
    w, h = 64, 48
    rgb = bytes(hashlib.sha256(seed.encode()).digest()[:3])
    raw = b"".join(b"\x00" + rgb * w for _ in range(h))
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff))
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw))
            + chunk(b"IEND", b""))


def _fixture(root, manifest, images=("design/option-1.png",
                                     "design/option-2.png",
                                     "design/mark-1.png",
                                     "design/mark-2.png",
                                     "design/sheet.png",
                                     "design/color-1.png",
                                     "design/color-2.png",
                                     "design/schema-1.png",
                                     "design/schema-2.png",
                                     "design/type-1.png",
                                     "design/type-2.png",
                                     "design/imagery-1.png",
                                     "design/imagery-2.png",
                                     "design/kit-ui.png")):
    p = Path(root)
    for img in images:
        f = p / img
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(_png(img))
    if manifest is not None:
        sheet_hash = hashlib.sha256(
            _png("design/sheet.png")).hexdigest()
        (p / "OPTIONS.md").write_text(
            manifest.replace("__SHEET_SHA__", sheet_hash))
        (p / "ui-events.jsonl").write_text(json.dumps(dict(
            seq=1, id="fixture-event-1", type="pick",
            at="2026-12-20T00:00:00+00:00",
            picks={"schemas": "2", "imagery": "1"},
            settled=2, total=6, remaining=[], complete=False))
            + "\n")
    return p


GOOD = """# Options gate
status: awaiting-pick
round: A-directions
axes-varied: schema, palette, typography
schema-locked: no
shown: yes — rendered images attached inline in chat
shown-evidence: sheet sha256:__SHEET_SHA__
shown-at: 2026-12-20
sheet: design/sheet.png
recommendation: Option 1 (recommendation only)
pick-prompt: Reply with color number + schema number + typography number + imagery number + design number + mark number
colors-consulted: yes — swatches shown inline in chat
schemas-consulted: yes — layout/schema options shown inline
colors-recommendation: Option 1 (recommendation only)
schemas-pick: 2
typography-consulted: yes — specimens shown inline EN+AR
imagery-consulted: yes — art-direction options shown inline
typography-recommendation: Option 1 (recommendation only)
imagery-pick: 1
kit-ui-session: ui-events.jsonl — Kit UI session record (journal)
kit-ui-presented: screenshot design/kit-ui.png + link http://127.0.0.1:8765/ presented to user (token omitted)
kit-ui-event: seq 1 id fixture-event-1
chat-fallback: none — Kit UI reachable, no fallback used

## Color options
| # | name | hex | contrast | rationale | swatch |
|---|---|---|---|---|---|
| 1 | Warm paper | #FAF6EF / #1C1917 | 16.2:1 | warm ground, ink text, calm register | design/color-1.png |
| 2 | Olive split | #F4F6EE / #3F6212 | 6.5:1 | olive accent carries identity | design/color-2.png |

## Schema options
| # | name | rationale | image |
|---|---|---|---|
| 1 | Single column | type-led, one reading path, fastest scan | design/schema-1.png |
| 2 | Split copy+facts | facts rail beside copy, denser proof | design/schema-2.png |

## Typography options
| # | pairing | coverage | licence | rationale | specimen |
|---|---|---|---|---|---|
| 1 | Plex Sans + Plex Arabic | EN+AR | OFL | neutral register, matched Arabic companion | design/type-1.png |
| 2 | Fraunces + Noto Naskh | EN+AR | OFL | editorial serif voice, warmer headlines | design/type-2.png |

## Imagery options
| # | kind | rationale | image |
|---|---|---|---|
| 1 | vector diagram | exact geometry, licence-clean, no photo stock | design/imagery-1.png |
| 2 | photo | real material and people, needs licensed shoots | design/imagery-2.png |

## Design options
| # | name | image |
|---|---|---|
| 1 | Single column | design/option-1.png |
| 2 | Split | design/option-2.png |

## Mark options
| # | name | image |
|---|---|---|
| 1 | Hexagon | design/mark-1.png |
| 2 | Bars | design/mark-2.png |

## Report
Sheet shown to user: design/sheet.png — pick pending.
"""


def _fixture_cases_extra(td):
    """Design/mark, picks, image validity, contrast, stripping."""
    cases = []
    no_mark = _fixture(
        Path(td) / "nmk",
        GOOD.split("## Mark options")[0] + "## Report\n"
        + GOOD.split("## Report", 1)[1])
    cases.append(("missing mark section floors",
                  any("Mark Options" in f["message"]
                      for f in findings(no_mark))))
    picked_no_pick = _fixture(
        Path(td) / "pnp",
        GOOD.replace("status: awaiting-pick", "status: picked"))
    cases.append(("status picked without design/mark picks floors",
                  sum("no design-pick" in f["message"]
                      or "no mark-pick" in f["message"]
                      for f in findings(picked_no_pick)) == 2))
    bad_pick = _fixture(
        Path(td) / "bp",
        GOOD.replace("status: awaiting-pick", "status: picked")
        + "\ndesign-pick: 9\nmark-pick: banana\n")
    cases.append(("picked numbers not presented floor",
                  sum("is not among" in f["message"]
                      for f in findings(bad_pick)) >= 2))
    # Kit UI 'None of these' records '<axis>-pick: none' (issue #56):
    # settled for the round on consultation + design/mark axes alike
    none_pick = _fixture(
        Path(td) / "np",
        GOOD.replace("colors-recommendation: Option 1 "
                     "(recommendation only)",
                     "colors-pick: none")
        + "\ndesign-pick: none\nmark-pick: none\n")
    with open(none_pick / "ui-events.jsonl", "a") as fh:
        fh.write(json.dumps(dict(
            seq=2, id="fixture-event-2", type="pick",
            picks={"colors": "none", "design": "none",
                   "mark": "none"})) + "\n")
    cases.append(("'none' picks (deal again) pass awaiting-pick",
                  findings(none_pick) == []))
    picked_none = _fixture(
        Path(td) / "pn",
        GOOD.replace("status: awaiting-pick", "status: picked")
        + "\ndesign-pick: none\nmark-pick: 1\n")
    cases.append(("status picked + design-pick none floors "
                  "(re-deal, not shipped)",
                  any("deal again" in f["message"]
                      for f in findings(picked_none))))
    dup_img = _fixture(
        Path(td) / "dup",
        GOOD.replace("design/option-2.png", "design/option-1.png"))
    cases.append(("same image presented twice floors",
                  any("identical" in f["message"]
                      for f in findings(dup_img))))
    fake = _fixture(Path(td) / "fake", GOOD)
    (fake / "design/option-1.png").write_bytes(
        b"not an image, just renamed text padding padding")
    cases.append(("renamed text file as PNG floors",
                  any("not a valid image" in f["message"]
                      for f in findings(fake))))
    tiny = _fixture(Path(td) / "tiny", GOOD)
    (tiny / "design/option-1.png").write_bytes(_png("x")[:40])
    cases.append(("truncated PNG header floors",
                  any("not a valid image" in f["message"]
                      for f in findings(tiny))))
    lie = _fixture(Path(td) / "lie",
                   GOOD.replace("16.2:1", "4.6:1"))
    cases.append(("contrast claim that does not recompute floors",
                  any("does not recompute" in f["message"]
                      for f in findings(lie))))
    commented = _fixture(
        Path(td) / "cmt",
        "<!--\nstatus: picked\ndesign-pick: 1\nmark-pick: 1\n-->\n"
        + GOOD.replace("status: awaiting-pick\n", "")
        + "\n```\nstatus: picked\n```\n")
    cases.append(("status/picks in comment+fence do not count",
                  any("status must be" in f["message"]
                      for f in findings(commented))))
    dup_field = _fixture(Path(td) / "df",
                         GOOD + "\nstatus: picked\n")
    cases.append(("duplicate status field floors",
                  any("recorded 2 times" in f["message"]
                      for f in findings(dup_field))))
    outside = _fixture(
        Path(td) / "out",
        GOOD.replace("design/option-1.png", "../outside.png"))
    (Path(td) / "outside.png").write_bytes(_png("outside"))
    cases.append(("option image outside project floors",
                  any("outside the project" in f["message"]
                      for f in findings(outside))))
    jpg = _fixture(Path(td) / "jpg",
                   GOOD.replace("design/option-1.png",
                                "design/option-1.jpg"))
    sof = (b"\xff\xd8\xff\xc0" + struct.pack(">H", 17)
           + bytes([8]) + struct.pack(">HH", 48, 64)
           + bytes([3, 1, 0x22, 0, 2, 0x11, 1, 3, 0x11, 1])
           + b"\xff\xda" + b"\x00" * 20 + b"\xff\xd9")
    (jpg / "design/option-1.jpg").write_bytes(sof)
    cases.append(("valid JPEG header+size passes",
                  findings(jpg) == []))
    # Multi/mix picks (KIT-118): set + recipe, journal pick_sets.
    def multi_manifest(declare=True, pick="1+2",
                       mix="hero=1 colors=2", maxv=2):
        text = GOOD.replace("status: awaiting-pick",
                            "status: picked").replace(
            "kit-ui-event: seq 1 id fixture-event-1",
            "kit-ui-event: seq 2 id fixture-event-2")
        if declare:
            text = text.replace(
                "## Design options\n",
                "## Design options\n<!-- kit-ui: mode=mix "
                f"max={maxv} parts=hero,colors -->\n")
        return text + f"\ndesign-pick: {pick}\n" + \
            (f"design-mix: {mix}\n" if mix else "") + \
            "mark-pick: 1\n"
    def multi_fixture(name, manifest):
        proj = _fixture(Path(td) / name, manifest)
        with open(proj / "ui-events.jsonl", "a") as fh:
            fh.write(json.dumps(dict(
                seq=2, id="fixture-event-2", type="pick",
                picks={"design": "1+2", "mark": "1"},
                pick_sets={"design": [1, 2], "mark": [1]},
                mixes={"design": {"hero": 1, "colors": 2}}))
                + "\n")
        return proj
    cases.append(("multi/mix pick + recipe + journal set passes",
                  findings(multi_fixture(
                      "multi-good", multi_manifest())) == []))
    cases.append(("multi pick without declared mode floors",
                  any("declares no multi/mix" in f["message"]
                      for f in findings(multi_fixture(
                          "multi-undeclared",
                          multi_manifest(declare=False))))))
    cases.append(("multi pick over declared max floors",
                  any("exceeds declared max" in f["message"]
                      for f in findings(multi_fixture(
                          "multi-over",
                          multi_manifest(maxv=1))))))
    cases.append(("mix source outside picked set floors",
                  any("outside the picked set" in f["message"]
                      for f in findings(multi_fixture(
                          "multi-outside",
                          multi_manifest(pick="1",
                                         mix="hero=2"))))))
    cases.append(("none+number pick floors",
                  any("none" in f["message"]
                      for f in findings(multi_fixture(
                          "multi-none",
                          multi_manifest(pick="none+2",
                                         mix=""))))))
    return cases


def _fixture_cases_choice(td):
    """choice.presentation: pick needs Kit UI evidence or fallback."""
    cases = []
    strip_ui = "\n".join(
        ln for ln in GOOD.splitlines()
        if not ln.startswith(("kit-ui-", "chat-fallback:"))) + "\n"
    no_ev = _fixture(Path(td) / "ch-noev", strip_ui)
    (no_ev / "ui-events.jsonl").unlink()
    cases.append(("pick without kit-ui evidence/fallback floors",
                  any(f["rule"] == "choice.presentation"
                      for f in findings(no_ev))))
    legacy = _fixture(Path(td) / "ch-legacy", strip_ui)
    cases.append(("legacy pre-fields project: journal covering "
                  "picks passes without kit-ui-* backfill (#61)",
                  findings(legacy) == []))
    legacy_bad = _fixture(Path(td) / "ch-legacy-bad",
                          strip_ui.replace("schemas-pick: 2",
                                           "schemas-pick: 1"))
    cases.append(("legacy journal not covering pick floors",
                  any("not covered by ui-events.jsonl"
                      in f["message"]
                      for f in findings(legacy_bad))))
    partial = _fixture(Path(td) / "ch-partial", strip_ui
                       + "kit-ui-session: ui-events.jsonl\n")
    cases.append(("partial kit-ui-* fields stay strict",
                  any(f["rule"] == "choice.presentation"
                      for f in findings(partial))))
    fb = _fixture(Path(td) / "ch-fb", strip_ui
                  + "chat-fallback: harness has no background shell "
                    "and user is chat-only on mobile\n")
    (fb / "ui-events.jsonl").unlink()
    cases.append(("pick with recorded chat-fallback reason passes",
                  findings(fb) == []))
    bare = _fixture(Path(td) / "ch-bare",
                    strip_ui + "chat-fallback: yes\n")
    cases.append(("bare chat-fallback without reason floors",
                  any("not an explicit reason" in f["message"]
                      for f in findings(bare))))
    fake = _fixture(Path(td) / "ch-fake", GOOD.replace(
        "id fixture-event-1", "id invented-event"))
    cases.append(("kit-ui-event not in journal floors",
                  any("not found in ui-events.jsonl" in f["message"]
                      for f in findings(fake))))
    mismatch = _fixture(Path(td) / "ch-mismatch", GOOD.replace(
        "schemas-pick: 2", "schemas-pick: 1"))
    cases.append(("pick not covered by journal events floors",
                  any("not covered by ui-events.jsonl" in f["message"]
                      for f in findings(mismatch))))
    nolink = _fixture(Path(td) / "ch-nolink", GOOD.replace(
        " + link http://127.0.0.1:8765/ presented to user "
        "(token omitted)", " presented to user"))
    cases.append(("kit-ui presented without screenshot+link floors",
                  any("screenshot + link" in f["message"]
                      for f in findings(nolink))))
    awaiting = _fixture(Path(td) / "ch-await", strip_ui
        .replace("schemas-pick: 2",
                 "schemas-recommendation: Option 2 "
                 "(recommendation only)")
        .replace("imagery-pick: 1",
                 "imagery-recommendation: Option 1 "
                 "(recommendation only)"))
    (awaiting / "ui-events.jsonl").unlink()
    cases.append(("awaiting-pick, no pick yet, no evidence needed",
                  findings(awaiting) == []))
    picked = _fixture(Path(td) / "ch-picked", GOOD.replace(
        "status: awaiting-pick", "status: picked").replace(
        "kit-ui-event: seq 1 id fixture-event-1",
        "kit-ui-event: seq 2 id fixture-event-2")
        + "\ndesign-pick: 1\nmark-pick: 2\n")
    with open(picked / "ui-events.jsonl", "a") as fh:
        fh.write(json.dumps(dict(
            seq=2, id="fixture-event-2", type="pick",
            picks={"design": "1", "mark": "2"},
            settled=4, total=6, remaining=[], complete=False))
            + "\n")
    cases.append(("picked complete: journal union covers all picks",
                  findings(picked) == []))
    return cases


CHOICE_GOOD = """# Choice gate — generic decision
status: picked
decision: runtime for the worker service
shown: yes — Kit UI screenshot + link presented to user
shown-evidence: sheet sha256:__SHEET_SHA__
shown-at: 2026-12-20
sheet: design/kit-ui.png
recommendation: Option 1 (recommendation only)
pick-prompt: Reply with runtime number
runtime-pick: 2
kit-ui-session: ui-events.jsonl — Kit UI session record (journal)
kit-ui-presented: screenshot design/kit-ui.png + link http://127.0.0.1:8765/ presented to user (token omitted)
kit-ui-event: seq 1 id fixture-event-1
chat-fallback: none — Kit UI reachable, no fallback used

## Axis: runtime — Runtime / بيئة التشغيل
| # | name | rationale |
|---|---|---|
| 1 | Rust | one binary, low memory |
| 2 | Python | fastest to ship, team knows it |
"""


def _choice_fixture(root, manifest, journal_picks=None):
    p = Path(root)
    (p / "design").mkdir(parents=True, exist_ok=True)
    (p / "design/kit-ui.png").write_bytes(_png("design/kit-ui.png"))
    sheet_hash = hashlib.sha256(_png("design/kit-ui.png")).hexdigest()
    (p / "CHOICE.md").write_text(
        manifest.replace("__SHEET_SHA__", sheet_hash))
    if journal_picks is not None:
        (p / "ui-events.jsonl").write_text(json.dumps(dict(
            seq=1, id="fixture-event-1", type="pick",
            picks=journal_picks)) + "\n")
    return p


def _fixture_cases_generic(td):
    """CHOICE.md: non-design pick first-class, no design floors."""
    cases = []
    good = _choice_fixture(Path(td) / "gen-good", CHOICE_GOOD,
                           {"runtime": "2"})
    cases.append(("generic CHOICE picked + kit-ui evidence passes, "
                  "zero design-axis floors", findings(good) == []))
    strip = "\n".join(ln for ln in CHOICE_GOOD.splitlines()
                      if not ln.startswith(("kit-ui-",
                                            "chat-fallback:"))) + "\n"
    no_ev = _choice_fixture(Path(td) / "gen-noev", strip)
    cases.append(("generic pick without evidence/fallback floors",
                  any(f["rule"] == "choice.presentation"
                      and f["file"] == "CHOICE.md"
                      for f in findings(no_ev))))
    legacy = _choice_fixture(Path(td) / "gen-legacy", strip,
                             {"runtime": "2"})
    cases.append(("generic legacy journal covering pick passes "
                  "without kit-ui-* backfill (#61)",
                  findings(legacy) == []))
    fb = _choice_fixture(Path(td) / "gen-fb", strip
                         + "chat-fallback: user reachable in chat "
                           "only, no localhost access this session\n")
    cases.append(("generic pick with chat-fallback reason passes",
                  findings(fb) == []))
    one = _choice_fixture(Path(td) / "gen-one", CHOICE_GOOD.replace(
        "| 2 | Python | fastest to ship, team knows it |\n", ""),
        {"runtime": "2"})
    cases.append(("generic axis with one option floors",
                  any(">=2 fairly-presented" in f["message"]
                      for f in findings(one))))
    fixed = _choice_fixture(Path(td) / "gen-fixed", CHOICE_GOOD
                            .replace("Axis: runtime", "Axis: design")
                            .replace("runtime-pick", "design-pick"),
                            {"design": "2"})
    cases.append(("fixed design axis in CHOICE.md floors",
                  any("belongs in OPTIONS.md" in f["message"]
                      for f in findings(fixed))))
    awaiting = _choice_fixture(Path(td) / "gen-await", strip
                               .replace("status: picked",
                                        "status: awaiting-pick")
                               .replace("runtime-pick: 2\n", ""))
    cases.append(("generic awaiting-pick passes pre-pick",
                  findings(awaiting) == []))
    none_await = _choice_fixture(
        Path(td) / "gen-none", CHOICE_GOOD
        .replace("status: picked", "status: awaiting-pick")
        .replace("runtime-pick: 2", "runtime-pick: none"),
        {"runtime": "none"})
    cases.append(("generic 'none' pick passes awaiting-pick",
                  findings(none_await) == []))
    none_picked = _choice_fixture(
        Path(td) / "gen-none-picked", CHOICE_GOOD
        .replace("runtime-pick: 2", "runtime-pick: none"),
        {"runtime": "none"})
    cases.append(("generic status picked + none floors",
                  any("deal again" in f["message"]
                      for f in findings(none_picked))))
    return cases


def fixtures():
    cases = []
    with tempfile.TemporaryDirectory() as td:
        good = _fixture(Path(td) / "good", GOOD)
        cases.append(("good manifest passes", findings(good) == []))
        bad = _fixture(Path(td) / "bad",
                       GOOD.replace("shown: yes", "shown: no"))
        cases.append(("not shown floors", len(findings(bad)) == 1))
        no_ev = _fixture(Path(td) / "nev", GOOD.replace(
            "shown-evidence: sheet sha256:__SHEET_SHA__\n", ""))
        cases.append(("shown without evidence hash floors",
                      any("shown-evidence" in f["message"]
                          for f in findings(no_ev))))
        bad_hash = _fixture(Path(td) / "bh", GOOD.replace(
            "sha256:__SHEET_SHA__", "sha256:" + "0" * 64))
        cases.append(("evidence hash mismatch vs sheet floors",
                      any("does not match" in f["message"]
                          for f in findings(bad_hash))))
        no_date = _fixture(Path(td) / "nd", GOOD.replace(
            "shown-at: 2026-12-20", "shown-at: none"))
        cases.append(("shown without shown-at date floors",
                      any("shown-at" in f["message"]
                          for f in findings(no_date))))
        tmpl = _fixture(Path(td) / "tmpl", GOOD.replace(
            "shown: yes", "shown: no")
            .replace("colors-consulted: yes", "colors-consulted: no")
            .replace("Warm paper", "<palette name>"))
        cases.append(("template defaults/placeholders floor",
                      len(findings(tmpl)) >= 3))
        missing_img = _fixture(
            Path(td) / "mi",
            GOOD.replace("design/option-2.png", "design/gone.png"))
        cases.append(("missing option image floors",
                      any("gone.png" in f["message"]
                          for f in findings(missing_img))))
        unlabelled = _fixture(
            Path(td) / "ul",
            GOOD.replace(" (recommendation only)", "", 1))
        cases.append(("unlabelled recommendation floors",
                      len(findings(unlabelled)) == 1))
        no_manifest = _fixture(Path(td) / "nm", None)
        (no_manifest / "STAGES.md").write_text(
            "design-options gate: awaiting pick\n")
        cases.append(("gate claimed, no manifest floors",
                      len(findings(no_manifest)) == 1))
        no_consult = _fixture(
            Path(td) / "nc",
            GOOD.replace("colors-consulted: yes", "colors-consulted: no")
                .replace("schemas-consulted: yes",
                         "schemas-consulted: no"))
        cases.append(("colors/schemas not consulted floors",
                      len(findings(no_consult)) == 2))
        no_hex = _fixture(Path(td) / "nh",
                          GOOD.replace("#FAF6EF / #1C1917", "cream")
                              .replace("16.2:1", "high"))
        cases.append(("color without hex/contrast floors",
                      len(findings(no_hex)) == 2))
        no_schema = _fixture(
            Path(td) / "ns",
            GOOD.split("## Schema options")[0] +
            "## Typography options" +
            GOOD.split("## Typography options", 1)[1])
        cases.append(("missing schema section floors",
                      any("Schema options" in f["message"]
                          for f in findings(no_schema))))
        silent_type = _fixture(
            Path(td) / "st",
            GOOD.replace("typography-consulted: yes",
                         "typography-consulted: no"))
        cases.append(("silent typography default floors",
                      any("typography not consulted" in f["message"]
                          for f in findings(silent_type))))
        no_imagery = _fixture(
            Path(td) / "ni",
            GOOD.replace("imagery-consulted: yes",
                         "imagery-consulted: no"))
        cases.append(("imagery not consulted floors",
                      any("imagery not consulted" in f["message"]
                          for f in findings(no_imagery))))
        na_ok = _fixture(
            Path(td) / "naok",
            GOOD.replace(
                "imagery-consulted: yes — art-direction options shown inline",
                "imagery-consulted: not-applicable — text-only brief, no imagery")
                .replace("imagery-pick: 1\n", "")
                .replace(" + imagery number", "")
                .split("## Imagery options")[0] +
            "## Design options" +
            GOOD.split("## Design options", 1)[1])
        cases.append(("imagery N/A with reason passes",
                      findings(na_ok) == []))
        na_bare = _fixture(
            Path(td) / "nab",
            GOOD.replace(
                "imagery-consulted: yes — art-direction options shown inline",
                "imagery-consulted: not-applicable")
                .replace("imagery-pick: 1\n", "")
                .replace(" + imagery number", "")
                .split("## Imagery options")[0] +
            "## Design options" +
            GOOD.split("## Design options", 1)[1])
        cases.append(("imagery N/A without reason floors",
                      any("needs a reason" in f["message"]
                          for f in findings(na_bare))))
        typo_na = _fixture(
            Path(td) / "tna",
            GOOD.replace(
                "typography-consulted: yes — specimens shown inline EN+AR",
                "typography-consulted: not-applicable — bare mark gate, no text or wordmark")
                .replace(
                    "typography-recommendation: Option 1 (recommendation only)\n",
                    "")
                .replace(" + typography number", "")
                .split("## Typography options")[0] +
            "## Imagery options" +
            GOOD.split("## Imagery options", 1)[1])
        cases.append(("typography N/A with reason passes",
                      findings(typo_na) == []))
        accepted = _fixture(
            Path(td) / "acc",
            GOOD.replace(
                "typography-recommendation: Option 1 (recommendation only)",
                "typography-accepted: yes — user accepted labelled recommendation Plex Sans + Arabic")
                .replace(" + typography number", "")
                .replace(
                    "| 2 | Fraunces + Noto Naskh | EN+AR | OFL | editorial serif voice, warmer headlines | design/type-2.png |\n",
                    ""))
        cases.append(("accepted labelled typography default passes",
                      findings(accepted) == []))
        cases += _fixture_cases_extra(td)
        cases += _fixture_cases_choice(td)
        cases += _fixture_cases_generic(td)
        quiet = Path(td) / "quiet"
        quiet.mkdir()
        cases.append(("no gate, no manifest silent",
                      findings(quiet) == []))
    ok = True
    for name, passed in cases:
        print(f"{'ok  ' if passed else 'FAIL'} {name}")
        ok = ok and passed
    print(f"options_check fixtures: "
          f"{sum(p for _, p in cases)}/{len(cases)} passed")
    return 0 if ok else 1


def main(argv):
    if "--help" in argv or "-h" in argv:
        print(__doc__)
        return 0
    if "--fixtures" in argv:
        return fixtures()
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 1 or not Path(args[0]).is_dir():
        print("Usage: options_check.py PROJECT [--json] [--require] "
              "| --fixtures", file=sys.stderr)
        return 2
    found = findings(args[0], require="--require" in argv)
    if "--json" in argv:
        print(json.dumps(found))
    else:
        for f in found:
            print(f"FLOOR: {f['message']}")
        print(f"options_check: {len(found)} floor")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
