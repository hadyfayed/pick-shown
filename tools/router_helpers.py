#!/usr/bin/env python3
"""Executable helpers for the 8 conditional router skills (stdlib only).

One CLI, subcommand per router; each generates the artefact skeleton or
lints the artefact/input the skill names. Mechanical checks only: no
helper invents users, clearance, scores, limits, or SLA promises —
generated defaults are labelled [PLACEHOLDER: ...] / UNVERIFIED and the
human decisions in each SKILL.md still gate the verdict.

  discovery [--segment S] [--problem P] | discovery --check DISCOVERY.md
  naming NAME... [--tlds com,sa] [--classes 9,42]   (screen, NOT clearance)
  api SPEC.json|SPEC.yaml          OpenAPI/contract lint
  aso LISTING.json | aso --template
  admin MATRIX.json | admin --generate --roles a,b --resources x,y
  ai-evals CASES.jsonl [--outputs OUT.jsonl] [--threshold 0.9]
  i18n EN.json AR.json             locale parity (any two locales)
  support "ticket text" [--lang ar]
  <sub> --fixtures | --fixtures    embedded good/bad self-tests

Global: --json anywhere. Exit 1 on FLOOR findings, 2 on usage/input
errors, 0 otherwise (REFLEX findings print but do not block).
"""
import json, re, sys
from pathlib import Path
from urllib.parse import quote

FLOOR, REFLEX = "FLOOR", "REFLEX"


def fnd(sev, msg):
    return {"severity": sev, "message": msg}


def opt(args, name, default=None):
    if name in args:
        i = args.index(name)
        return args[i + 1] if i + 1 < len(args) else default
    return default


def positional(args, valued=()):
    out, skip = [], False
    for a in args:
        if skip:
            skip = False
        elif a in valued:
            skip = True
        elif not a.startswith("--"):
            out.append(a)
    return out


def load_json(path):
    return json.loads(Path(path).read_text(errors="ignore"))


# ---------------------------------------------------------------- discovery
SEGMENTS = {
    "consumer": ["Walk me through the last time this happened, start to finish.",
                 "What did you try first? What did it cost (time/money/embarrassment)?",
                 "What would you stop using/paying for if this were solved?"],
    "smb": ["Who on the team feels this weekly, and what does it block?",
            "What is the current workaround and its monthly cost in hours?",
            "Who signs off spend like this, and what proof do they need?"],
    "enterprise": ["Which team owns this pain and which budget pays to fix it?",
                   "What compliance/procurement gates would a fix have to pass?",
                   "What breaks at your scale that a small pilot would not show?"],
    "developer": ["Show me the last time you hit this in real code/workflow.",
                  "What did you hack together, and where does the hack hurt?",
                  "What would make you switch from your current tool/library?"],
    "internal": ["Which recurring task eats the most staff time each week?",
                 "Where do errors enter, and who catches them today?",
                 "What would you do with the hours if this disappeared?"],
}
GENERIC_Q = ["Tell me about the last time you faced this (past behaviour, not opinion).",
             "How often does it happen, and what does each occurrence cost?",
             "What have you already tried? Why did it fall short?",
             "Who else is affected? May I talk to them? (consent + intro)",
             "If we built nothing, what happens in 6 months?"]


def discovery_script(segment, problem):
    seg = segment if segment in SEGMENTS else "generic"
    lines = [f"# Interview script — segment: {seg}",
             f"Problem hypothesis: {problem or '[PLACEHOLDER: state the unvalidated problem]'}",
             "Rules: past behaviour over opinions; no pitching; record consent;",
             "label every quote with source/date; n is reported, never rounded up.",
             "", "## Questions (generic)"]
    lines += [f"{i}. {q}" for i, q in enumerate(GENERIC_Q, 1)]
    if seg in SEGMENTS:
        lines += ["", f"## Questions ({seg})"]
        lines += [f"{i}. {q}" for i, q in enumerate(SEGMENTS[seg], 1)]
    lines += ["", "## Evidence log (one row per interview/test)",
              "| date | segment | source | n | observed (verbatim-ish) | workaround+cost | consent |",
              "|---|---|---|---|---|---|---|",
              "| [PLACEHOLDER: date] | " + seg + " | [PLACEHOLDER: source] | 1 | | | yes/no |",
              "", "## Kill / pivot / persist criteria (agree BEFORE tests)",
              "- Kill if: [PLACEHOLDER: e.g. <3 of 8 interviewees report weekly pain with a paid workaround]",
              "- Pivot if: [PLACEHOLDER: pain real but segment/buyer differs from hypothesis]",
              "- Persist if: [PLACEHOLDER: threshold met + named next evidence step]",
              "- Decision owner + date: [PLACEHOLDER: human name, YYYY-MM-DD]",
              "Verdict stays UNVERIFIED until evidence meets the criteria above."]
    return lines


def check_discovery(text):
    low, out = text.lower(), []
    for label, pat in [("problem/segment", r"problem|segment"),
                       ("assumption map", r"assumption"),
                       ("evidence ledger", r"evidence|ledger"),
                       ("kill/pivot criteria", r"kill|pivot"),
                       ("decision owner/date", r"owner|decision")]:
        if not re.search(pat, low):
            out.append(fnd(FLOOR, f"discovery: missing {label}"))
    if re.search(r"interview", low) and not re.search(r"\bn\s*=\s*\d+|\|\s*\d+\s*\|", low):
        out.append(fnd(FLOOR, "discovery: interviews claimed with no n recorded"))
    m = re.search(r"kill[^\n]*", low)
    if m and not re.search(r"\d", m.group(0)):
        out.append(fnd(REFLEX, "discovery: kill criterion has no numeric threshold"))
    return out


def cmd_discovery(args):
    if "--check" in args:
        p = opt(args, "--check")
        if not p or not Path(p).exists():
            return 2, [f"discovery: file not found: {p}"], []
        found = check_discovery(Path(p).read_text(errors="ignore"))
        return (1 if any(x["severity"] == FLOOR for x in found) else 0), [], found
    seg = opt(args, "--segment", "generic")
    return 0, discovery_script(seg, opt(args, "--problem")), []


# ------------------------------------------------------------------- naming
def score_name(name):
    s, notes = 100, []
    n = len(name)
    if n < 3:
        s -= 20; notes.append("very short: hard to own/search")
    if n > 10:
        s -= 3 * (n - 10); notes.append(f"long ({n} chars): spelling/radio risk")
    letters = re.sub(r"[^a-z]", "", name.lower())
    vowels = sum(1 for c in letters if c in "aeiouy")
    ratio = vowels / len(letters) if letters else 0
    if letters and not 0.25 <= ratio <= 0.6:
        s -= 15; notes.append(f"vowel ratio {ratio:.2f}: pronounceability risk")
    cluster = max((len(m) for m in re.findall(r"[^aeiouy]+", letters)), default=0)
    if cluster >= 4:
        s -= 15; notes.append(f"{cluster}-consonant cluster: hard to say/spell")
    elif cluster == 3:
        s -= 6; notes.append("3-consonant cluster: say it aloud (EN+AR)")
    if re.search(r"\d", name):
        s -= 10; notes.append("contains digit: radio-test ambiguity")
    if "-" in name:
        s -= 8; notes.append("hyphen: domain/handle friction")
    if re.search(r"(.)\1\1", name.lower()):
        s -= 5; notes.append("triple repeated letter")
    syll = max(1, len(re.findall(r"[aeiouy]+", letters)))
    return max(0, s), syll, notes


def naming_lines(names, tlds, classes):
    lines = ["SCREEN ONLY — not legal clearance. Qualified counsel decides;",
             "record date/source/result per search in NAMING.md.", ""]
    found = []
    for name in names:
        score, syll, notes = score_name(name)
        slug = re.sub(r"[^a-z0-9-]", "", name.lower())
        lines.append(f"## {name} — heuristic score {score}/100, ~{syll} syllable(s)")
        lines += [f"- note: {x}" for x in notes] or ["- note: no heuristic flags (still screen below)"]
        if score < 45:
            found.append(fnd(FLOOR, f"naming: {name} heuristic score {score}/100 (<45)"))
        for tld in tlds:
            lines.append(f"- domain {slug}.{tld}: https://lookup.icann.org/rdap/domain/{slug}.{tld}")
        q = quote(name)
        lines += [f"- trademark USPTO: https://tmsearch.uspto.gov/search/search-information (enter: {name}; classes {classes})",
                  f"- trademark WIPO: https://branddb.wipo.int/en/quicksearch?q={q}",
                  f"- trademark EUIPO: https://euipo.europa.eu/eSearch/#basic/1+1+1+1/{q}",
                  "- trademark SAIP (Saudi): https://www.saip.gov.sa/en/ (find trademark search; verify path)",
                  f"- app store Apple: https://apps.apple.com/us/search?term={q}",
                  f"- app store Google: https://play.google.com/store/search?q={q}&c=apps",
                  "- handles: check each platform manually; record taken/available + date",
                  "- AR check: pronunciation + connotation by Arabic reviewer, else AR UNVERIFIED"]
    lines += ["", "Checklist per candidate: [ ] domains [ ] handles [ ] stores",
              "[ ] trademark same/adjacent class [ ] EN+AR meaning [ ] radio/spelling test",
              "[ ] counsel review status. Present numbered candidates; human picks."]
    return lines, found


def cmd_naming(args):
    names = positional(args, ("--tlds", "--classes"))
    if not names:
        return 2, ["usage: naming NAME... [--tlds com,sa] [--classes 9,42]"], []
    tlds = [t.strip().lstrip(".") for t in opt(args, "--tlds", "com,sa").split(",") if t.strip()]
    lines, found = naming_lines(names, tlds, opt(args, "--classes", "[PLACEHOLDER: classes]"))
    return (1 if found else 0), lines, found


# ---------------------------------------------------------------------- api
def _yaml_scalar(v):
    v = v.strip()
    if v in ("", "~", "null"):
        return None
    if v in ("true", "True"):
        return True
    if v in ("false", "False"):
        return False
    if re.fullmatch(r"-?\d+", v):
        return int(v)
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    if v.startswith("[") and v.endswith("]"):
        inner = v[1:-1].strip()
        return [_yaml_scalar(x) for x in inner.split(",")] if inner else []
    if v.startswith("{") and v.endswith("}"):
        inner = v[1:-1].strip()
        pairs = [p.split(":", 1) for p in inner.split(",")] if inner else []
        return {p[0].strip().strip("\"'"): _yaml_scalar(p[1]) for p in pairs if len(p) == 2}
    return v


def parse_yaml(text):
    """YAML subset: nested maps/lists/scalars/flow/block-scalars.

    Enough for OpenAPI specs; anchors/tags/multi-doc are unsupported
    (lint then reports what it could not see, never a silent pass)."""
    rows = []
    for raw in text.splitlines():
        if raw.strip() and not raw.strip().startswith("#") and raw.strip() != "---":
            rows.append((len(raw) - len(raw.lstrip()), raw.strip()))

    def block(i, indent):
        if i >= len(rows) or rows[i][0] < indent:
            return None, i
        if rows[i][1].startswith("- ") or rows[i][1] == "-":
            return seq(i, indent)
        return mapping(i, indent)

    def seq(i, indent):
        out = []
        while i < len(rows) and rows[i][0] == indent and rows[i][1].startswith("-"):
            rest = rows[i][1][1:].strip()
            if rest and re.match(r"^[^:\s][^:]*:(\s|$)", rest):
                rows[i] = (indent + 2, rest)  # inline map start under '-'
                val, i = mapping(i, indent + 2)
                out.append(val)
            elif rest:
                out.append(_yaml_scalar(rest)); i += 1
            else:
                val, i = block(i + 1, indent + 1)
                out.append(val)
        return out, i

    def mapping(i, indent):
        out = {}
        while i < len(rows) and rows[i][0] == indent and not rows[i][1].startswith("- "):
            m = re.match(r"^(.+?):(?:\s+(.*))?$", rows[i][1])
            if not m:
                i += 1
                continue
            key, val = m.group(1).strip().strip("\"'"), m.group(2)
            if val in ("|", ">", "|-", ">-"):
                parts, i = [], i + 1
                while i < len(rows) and rows[i][0] > indent:
                    parts.append(rows[i][1]); i += 1
                out[key] = " ".join(parts)
            elif val is None or val == "":
                nxt = rows[i + 1][0] if i + 1 < len(rows) else -1
                if nxt > indent:
                    out[key], i = block(i + 1, nxt)
                elif nxt == indent and i + 1 < len(rows) and rows[i + 1][1].startswith("-"):
                    out[key], i = seq(i + 1, indent)
                else:
                    out[key], i = None, i + 1
            else:
                out[key], i = _yaml_scalar(val), i + 1
        return out, i

    val, _ = block(0, rows[0][0]) if rows else (None, 0)
    return val


METHODS = ("get", "post", "put", "patch", "delete", "head", "options")
PAGE_PARAMS = {"limit", "cursor", "page", "offset", "per_page", "page_size"}


def _param_names(op, path_item):
    names = []
    for src in (path_item, op):
        for p in (src.get("parameters") or []) if isinstance(src, dict) else []:
            if isinstance(p, dict) and p.get("name"):
                names.append(str(p["name"]).lower())
    return names


def _op_findings(path, method, op, item, spec):
    out, where = [], f"{method.upper()} {path}"
    resp = op.get("responses") if isinstance(op, dict) else None
    if not isinstance(resp, dict) or not resp:
        out.append(fnd(FLOOR, f"api: {where} has no responses"))
        resp = {}
    codes = [str(c) for c in resp]
    if codes and not any(c.startswith(("4", "5")) or c == "default" for c in codes):
        out.append(fnd(FLOOR, f"api: {where} documents no error response (4xx/5xx/default)"))
    if not op.get("operationId"):
        out.append(fnd(REFLEX, f"api: {where} missing operationId"))
    if not (op.get("summary") or op.get("description")):
        out.append(fnd(REFLEX, f"api: {where} missing summary/description"))
    names = _param_names(op, item)
    for bad in ("password", "token", "secret", "api_key", "apikey"):
        if bad in names:
            out.append(fnd(FLOOR, f"api: {where} takes {bad} as a parameter (secrets/PII not in URLs)"))
    last = path.rstrip("/").rsplit("/", 1)[-1]
    if method == "get" and not last.startswith("{") and not PAGE_PARAMS.intersection(names):
        body = json.dumps(resp).lower()
        if not re.search(r'"(next|cursor|items|total)"', body):
            out.append(fnd(FLOOR, f"api: {where} list endpoint unpaginated (no limit/cursor/page param or paged response)"))
    if method in ("post", "put", "patch"):
        blob = json.dumps(op).lower() + json.dumps(spec.get("components") or {}).lower()
        if "idempot" not in blob:
            out.append(fnd(REFLEX, f"api: {where} unsafe method, no idempotency key documented"))
    return out


def lint_api(spec):
    if not isinstance(spec, dict):
        return [fnd(FLOOR, "api: spec did not parse to a mapping (unsupported YAML?)")]
    out = []
    if not (spec.get("openapi") or spec.get("swagger")):
        out.append(fnd(FLOOR, "api: missing openapi/swagger version field"))
    info = spec.get("info") if isinstance(spec.get("info"), dict) else {}
    if not info.get("version"):
        out.append(fnd(REFLEX, "api: info.version missing"))
    paths = spec.get("paths") if isinstance(spec.get("paths"), dict) else {}
    if not paths:
        out.append(fnd(FLOOR, "api: no paths defined"))
    servers = json.dumps(spec.get("servers") or [])
    if paths and not re.search(r"/v\d+\b", servers + " ".join(paths)):
        out.append(fnd(REFLEX, "api: no version in server/path (versioning/deprecation path unstated)"))
    schemes = ((spec.get("components") or {}).get("securitySchemes")
               if isinstance(spec.get("components"), dict) else None)
    any_security = bool(spec.get("security"))
    ops = 0
    for path, item in paths.items():
        if not isinstance(item, dict):
            continue
        for method in METHODS:
            op = item.get(method)
            if isinstance(op, dict):
                ops += 1
                any_security = any_security or bool(op.get("security"))
                out += _op_findings(path, method, op, item, spec)
    if ops and not any_security and not spec.get("x-public"):
        out.append(fnd(FLOOR, "api: no auth (security) on any operation; mark x-public: true if truly public"))
    if any_security and not schemes and not spec.get("securityDefinitions"):
        out.append(fnd(REFLEX, "api: security referenced but no securitySchemes defined"))
    blob = json.dumps(spec).lower()
    schemas = ((spec.get("components") or {}).get("schemas") or {}) \
        if isinstance(spec.get("components"), dict) else {}
    has_err = any(isinstance(s, dict) and {"code", "message"} <= set(s.get("properties") or {})
                  for s in schemas.values())
    if ops and not has_err and "error" not in blob:
        out.append(fnd(REFLEX, "api: no error schema (code+message) defined"))
    if ops and "429" not in blob and "rate" not in blob:
        out.append(fnd(REFLEX, "api: no 429/rate-limit documented"))
    return out


def cmd_api(args):
    files = positional(args)
    if len(files) != 1 or not Path(files[0]).exists():
        return 2, ["usage: api SPEC.json|SPEC.yaml"], []
    text = Path(files[0]).read_text(errors="ignore")
    try:
        spec = json.loads(text)
    except json.JSONDecodeError:
        spec = parse_yaml(text)
    found = lint_api(spec)
    return (1 if any(x["severity"] == FLOOR for x in found) else 0), [], found


# ---------------------------------------------------------------------- aso
# Limits as documented by Apple/Google at writing; skill requires
# verifying current limits from store docs at run time (printed below).
ASO_LIMITS = {"apple": {"title": 30, "subtitle": 30, "keywords": 100,
                        "promotional_text": 170, "description": 4000},
              "google": {"title": 30, "short_description": 80,
                         "full_description": 4000}}
ASO_TEMPLATE = {store: {"en": {k: "" for k in fields},
                        "ar": {k: "" for k in fields}}
                for store, fields in ASO_LIMITS.items()}


def lint_aso(data):
    if not isinstance(data, dict) or not data:
        return [fnd(FLOOR, "aso: listing must be {store: {locale: {field: text}}}")]
    out, locales_by_store = [], {}
    for store, locales in data.items():
        if store not in ASO_LIMITS:
            out.append(fnd(REFLEX, f"aso: unknown store {store!r} (limits unchecked)"))
            continue
        if not isinstance(locales, dict) or not locales:
            out.append(fnd(FLOOR, f"aso: {store} has no locales"))
            continue
        locales_by_store[store] = set(locales)
        for locale, fields in locales.items():
            out += _aso_locale(store, locale, fields if isinstance(fields, dict) else {})
    all_locales = set().union(*locales_by_store.values()) if locales_by_store else set()
    for store, have in locales_by_store.items():
        for missing in sorted(all_locales - have):
            out.append(fnd(REFLEX, f"aso: locale {missing} present elsewhere, missing on {store}"))
    return out


def _aso_locale(store, locale, fields):
    out, where = [], f"{store}/{locale}"
    for field, limit in ASO_LIMITS[store].items():
        val = fields.get(field)
        if val is None:
            if field in ("title", "subtitle", "short_description"):
                out.append(fnd(FLOOR, f"aso: {where} missing {field}"))
            continue
        if not str(val).strip():
            out.append(fnd(FLOOR, f"aso: {where} {field} is empty"))
        elif len(str(val)) > limit:
            out.append(fnd(FLOOR, f"aso: {where} {field} {len(str(val))} chars > limit {limit}"))
    kw = str(fields.get("keywords") or "")
    if kw:
        parts = [p.strip().lower() for p in kw.split(",") if p.strip()]
        if len(parts) != len(set(parts)):
            out.append(fnd(REFLEX, f"aso: {where} duplicate keywords"))
        if ", " in kw:
            out.append(fnd(REFLEX, f"aso: {where} spaces after keyword commas waste the 100-char budget"))
    head = f"{fields.get('title') or ''} {fields.get('subtitle') or ''}".lower()
    words = [w for w in re.findall(r"[a-z]{3,}", head)]
    for w in sorted(set(words)):
        if words.count(w) > 2:
            out.append(fnd(REFLEX, f"aso: {where} keyword stuffing: {w!r} x{words.count(w)} in title/subtitle"))
    if locale.startswith("ar"):
        text = " ".join(str(v) for v in fields.values())
        if text.strip() and not re.search(r"[\u0600-\u06ff]", text):
            out.append(fnd(REFLEX, f"aso: {where} Arabic locale has no Arabic script (untranslated?)"))
    return out


def cmd_aso(args):
    if "--template" in args:
        return 0, [json.dumps(ASO_TEMPLATE, indent=2, ensure_ascii=False)], []
    files = positional(args)
    if len(files) != 1 or not Path(files[0]).exists():
        return 2, ["usage: aso LISTING.json | aso --template"], []
    try:
        data = load_json(files[0])
    except json.JSONDecodeError as e:
        return 2, [f"aso: invalid JSON: {e}"], []
    found = lint_aso(data)
    note = ["note: verify current limits in store docs at run time; "
            "AR listing needs Arabic reviewer else UNVERIFIED"]
    return (1 if any(x["severity"] == FLOOR for x in found) else 0), note, found


# -------------------------------------------------------------------- admin
ACTIONS = {"view", "create", "edit", "delete", "export", "impersonate", "approve"}
WRITE = {"create", "edit", "delete", "export", "impersonate"}
READONLY_ROLES = ("viewer", "readonly", "read-only", "auditor", "observer")
AUDIT_FIELDS = {"actor", "action", "before", "after", "reason", "timestamp"}


def lint_admin(data):
    if not isinstance(data, dict):
        return [fnd(FLOOR, "admin: matrix must be a JSON object")]
    out = []
    roles = data.get("roles") if isinstance(data.get("roles"), dict) else {}
    if not roles:
        out.append(fnd(FLOOR, "admin: no roles defined"))
    if data.get("default_deny") is not True:
        out.append(fnd(FLOOR, "admin: default_deny is not true (least privilege starts deny-all)"))
    audit = data.get("audit_log") if isinstance(data.get("audit_log"), dict) else {}
    if audit.get("enabled") is not True:
        out.append(fnd(FLOOR, "admin: audit_log.enabled is not true"))
    missing = AUDIT_FIELDS - set(audit.get("fields") or [])
    if missing:
        out.append(fnd(FLOOR, f"admin: audit_log.fields missing {sorted(missing)}"))
    if audit.get("append_only") is not True:
        out.append(fnd(REFLEX, "admin: audit log not declared append_only"))
    exporters, signatures = [], []
    for role, resources in roles.items():
        if not isinstance(resources, dict):
            out.append(fnd(FLOOR, f"admin: role {role} is not a resource map"))
            continue
        signatures.append(json.dumps(resources, sort_keys=True))
        for resource, actions in resources.items():
            acts = set(actions or [])
            if "*" in acts or resource == "*":
                out.append(fnd(FLOOR, f"admin: role {role} has wildcard on {resource}"))
            unknown = acts - ACTIONS - {"*"}
            if unknown:
                out.append(fnd(REFLEX, f"admin: role {role}/{resource} unknown actions {sorted(unknown)}"))
            if role.lower() in READONLY_ROLES and acts & WRITE:
                out.append(fnd(FLOOR, f"admin: read-only role {role} granted {sorted(acts & WRITE)} on {resource}"))
            if "export" in acts:
                exporters.append(role)
            if "impersonate" in acts:
                ctl = data.get("impersonation") if isinstance(data.get("impersonation"), dict) else {}
                if not (ctl.get("banner") and ctl.get("timeboxed") and ctl.get("audited")):
                    out.append(fnd(FLOOR, f"admin: {role} can impersonate {resource} without banner+timebox+audit controls"))
    if len(roles) > 1 and len(set(signatures)) == 1:
        out.append(fnd(REFLEX, "admin: every role has identical permissions (no least-privilege differentiation)"))
    if len(set(exporters)) > 1:
        out.append(fnd(REFLEX, f"admin: export granted to {sorted(set(exporters))}; narrow + approval/watermark"))
    if exporters and not (data.get("export") or {}).get("approval"):
        out.append(fnd(REFLEX, "admin: export granted with no export.approval control"))
    return out


def admin_template(roles, resources):
    return {"default_deny": True,
            "roles": {r: {res: [] for res in resources} for r in roles},
            "audit_log": {"enabled": True, "append_only": True,
                          "fields": sorted(AUDIT_FIELDS)},
            "impersonation": {"banner": True, "timeboxed": True, "audited": True},
            "export": {"approval": True, "watermark": True},
            "_note": "fill actions per role (view/create/edit/delete/export/"
                     "impersonate/approve); empty = denied. Enforce server-side."}


def cmd_admin(args):
    if "--generate" in args:
        roles = [r for r in (opt(args, "roles", "") or "").split(",") if r] or \
                [r for r in (opt(args, "--roles", "admin,support,viewer")).split(",") if r]
        resources = [r for r in (opt(args, "--resources", "users,orders,settings")).split(",") if r]
        tpl = admin_template(roles, resources)
        return 0, [json.dumps(tpl, indent=2)], lint_admin(tpl)
    files = positional(args)
    if len(files) != 1 or not Path(files[0]).exists():
        return 2, ["usage: admin MATRIX.json | admin --generate --roles a,b --resources x,y"], []
    try:
        data = load_json(files[0])
    except json.JSONDecodeError as e:
        return 2, [f"admin: invalid JSON: {e}"], []
    found = lint_admin(data)
    return (1 if any(x["severity"] == FLOOR for x in found) else 0), [], found


# ----------------------------------------------------------------- ai-evals
def _parse_jsonl(text, label):
    rows, out = [], []
    for i, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as e:
            out.append(fnd(FLOOR, f"ai-evals: {label} line {i} invalid JSON: {e.msg}"))
    return rows, out


def _match(kind, expected, actual):
    if kind == "exact":
        return str(actual).strip() == str(expected).strip()
    if kind == "contains":
        return str(expected).lower() in str(actual).lower()
    if kind == "regex":
        return re.search(str(expected), str(actual), re.I | re.S) is not None
    return None


def _score_case(case, outputs):
    """Returns (passed_bool_or_None, failure_or_None, findings)."""
    cid, cls = case["id"], str(case.get("class") or "default")
    kind = str(case.get("match") or "contains")
    actual = outputs[cid] if cid in outputs else case.get("output")
    if actual is None:
        return False, f"{cid} [{cls}] no output supplied", []
    try:
        ok = _match(kind, case.get("expected", ""), actual)
    except re.error as e:
        return False, None, [fnd(FLOOR, f"ai-evals: case {cid} invalid regex: {e}")]
    if ok is None:
        return False, None, [fnd(FLOOR, f"ai-evals: case {cid} unknown match "
                                        f"{kind!r} (exact|contains|regex)")]
    return ok, (None if ok else f"{cid} [{cls}] {kind} failed"), []


def run_evals(cases, outputs, threshold):
    """cases: [{id,class,match,expected,output?}]; outputs {id: text}."""
    out, lines = [], []
    if not cases:
        return [fnd(FLOOR, "ai-evals: no cases (empty eval set proves nothing)")], lines
    seen, per_class, failures = set(), {}, []
    for case in cases:
        cid = case.get("id") if isinstance(case, dict) else None
        if not cid:
            out.append(fnd(FLOOR, "ai-evals: case without id"))
            continue
        if cid in seen:
            out.append(fnd(FLOOR, f"ai-evals: duplicate case id {cid}"))
        seen.add(cid)
        bucket = per_class.setdefault(str(case.get("class") or "default"), [0, 0])
        bucket[1] += 1
        ok, failure, found = _score_case(case, outputs)
        out += found
        if ok:
            bucket[0] += 1
        if failure:
            failures.append(failure)
    extra = sorted(set(outputs) - seen)
    if extra:
        out.append(fnd(REFLEX, f"ai-evals: outputs for unknown ids {extra}"))
    total = sum(v[1] for v in per_class.values())
    passed = sum(v[0] for v in per_class.values())
    for cls in sorted(per_class):
        p, n = per_class[cls]
        lines.append(f"class {cls}: {p}/{n} = {p / n:.2f}")
        if n and p / n < threshold:
            out.append(fnd(FLOOR, f"ai-evals: class {cls} {p}/{n} below threshold {threshold}"))
    lines.append(f"overall: {passed}/{total} = {passed / total:.2f} (threshold {threshold})")
    lines += [f"FAIL {x}" for x in failures]
    lines.append("note: deterministic scoring only; judge/rubric + human "
                 "spot-check per AI-EVALS.md; record model/prompt versions.")
    return out, lines


def cmd_ai_evals(args):
    files = positional(args, ("--outputs", "--threshold"))
    if len(files) != 1 or not Path(files[0]).exists():
        return 2, ["usage: ai-evals CASES.jsonl [--outputs OUT.jsonl] [--threshold 0.9]"], []
    try:
        threshold = float(opt(args, "--threshold", "0.9"))
    except ValueError:
        return 2, ["ai-evals: --threshold must be a number"], []
    cases, found = _parse_jsonl(Path(files[0]).read_text(errors="ignore"), "cases")
    outputs = {}
    out_path = opt(args, "--outputs")
    if out_path:
        if not Path(out_path).exists():
            return 2, [f"ai-evals: outputs file not found: {out_path}"], []
        rows, errs = _parse_jsonl(Path(out_path).read_text(errors="ignore"), "outputs")
        found += errs
        outputs = {r["id"]: r.get("output", "") for r in rows
                   if isinstance(r, dict) and r.get("id")}
    eval_found, lines = run_evals(cases, outputs, threshold)
    found += eval_found
    return (1 if any(x["severity"] == FLOOR for x in found) else 0), lines, found


# ------------------------------------------------------------------ i18n-qa
def flatten(data, prefix=""):
    out = {}
    if isinstance(data, dict):
        for k, v in data.items():
            out.update(flatten(v, f"{prefix}{k}."))
    else:
        out[prefix.rstrip(".")] = data
    return out


def placeholders(text):
    text = str(text)
    names = re.findall(r"\{\{?\s*([A-Za-z_][\w]*)\s*(?:,[^}]*)?\}?\}", text)
    positional_count = len(re.findall(r"%[sdif]", text))
    return sorted(names), positional_count


def _plural_categories(text):
    m = re.search(r"plural\s*,(.*)", str(text), re.S)  # nested {} per category
    if not m:
        return None
    return set(re.findall(r"\b(zero|one|two|few|many|other)\b", m.group(1)))


def lint_i18n(base, other, base_name="en", other_name="ar"):
    out = []
    for key in sorted(set(base) - set(other)):
        out.append(fnd(FLOOR, f"i18n: {key} missing in {other_name}"))
    for key in sorted(set(other) - set(base)):
        out.append(fnd(FLOOR, f"i18n: {key} extra in {other_name} (stale/renamed?)"))
    for key in sorted(set(base) & set(other)):
        a, b = str(base[key]), str(other[key])
        if not b.strip():
            out.append(fnd(FLOOR, f"i18n: {key} empty in {other_name}"))
            continue
        if placeholders(a) != placeholders(b):
            out.append(fnd(FLOOR, f"i18n: {key} placeholder mismatch {placeholders(a)} vs {placeholders(b)}"))
        out += _i18n_value(key, a, b, other_name)
    return out


def _i18n_value(key, a, b, other_name):
    out = []
    is_ar = other_name.startswith("ar")
    identical = a == b
    other_plural = _plural_categories(b)
    b = re.sub(r"\{\{?[^}]*\}?\}", " ", b)  # placeholders are not literal text
    if identical and re.search(r"[A-Za-z]{3,}", a):
        out.append(fnd(REFLEX, f"i18n: {key} identical in both locales (untranslated?)"))
    if is_ar and len(b) > 3 and not re.search(r"[\u0600-\u06ff]", b) \
            and not re.match(r"https?://|[\d\s.,:%+-]+$", b):
        out.append(fnd(REFLEX, f"i18n: {key} {other_name} value has no Arabic script"))
    if is_ar and re.search(r"[\u0600-\u06ff]", b) and re.search(r"[A-Za-z]{2,}|\d{4,}", b) \
            and not re.search(r"[\u2066-\u2069\u200e\u200f]", b):
        out.append(fnd(REFLEX, f"i18n: {key} mixed AR+Latin/number without bidi isolate (U+2066..U+2069)"))
    if len(a) > 10 and len(b) > 2.2 * len(a):
        out.append(fnd(REFLEX, f"i18n: {key} {other_name} {len(b) / len(a):.1f}x source length (tight-UI expansion)"))
    base_plural = _plural_categories(a)  # other_plural captured pre-strip above
    if base_plural is not None and other_plural is None:
        out.append(fnd(FLOOR, f"i18n: {key} source has ICU plural, {other_name} does not"))
    elif is_ar and other_plural is not None:
        if not {"few", "many", "other"} <= other_plural:
            out.append(fnd(FLOOR, f"i18n: {key} Arabic plural missing {sorted({'few', 'many', 'other'} - other_plural)}"))
        elif not {"zero", "two"} <= other_plural:
            out.append(fnd(REFLEX, f"i18n: {key} Arabic plural lacks zero/two categories"))
    return out


def cmd_i18n(args):
    files = positional(args)
    if len(files) != 2 or not all(Path(x).exists() for x in files):
        return 2, ["usage: i18n BASE.json OTHER.json  (e.g. en.json ar.json)"], []
    try:
        base, other = load_json(files[0]), load_json(files[1])
    except json.JSONDecodeError as e:
        return 2, [f"i18n: invalid JSON: {e}"], []
    names = [Path(x).stem.lower() for x in files]
    found = lint_i18n(flatten(base), flatten(other), names[0], names[1])
    note = ["note: parity only; layout/RTL proof + Arabic reviewer still "
            "required, else AR UNVERIFIED"]
    return (1 if any(x["severity"] == FLOOR for x in found) else 0), note, found


# ------------------------------------------------------------------ support
# Keyword triage: deterministic first pass, human confirms severity.
# SLA targets are configurable defaults, NOT measured promises.
TRIAGE = [
    ("P1", "engineering", r"outage|down for (all|everyone)|data loss|lost (my )?data|"
     r"security breach|hacked|تعطل|انقطاع|فقدان البيانات|اختراق"),
    ("P1", "billing", r"charged twice|double charge|payment (failed|taken)|"
     r"خصم مكرر|تم الخصم"),
    ("P2", "engineering", r"error|crash|broken|not working|bug|fails?|"
     r"خطأ|لا يعمل|عطل"),
    ("P2", "billing", r"refund|invoice|billing|استرداد|فاتورة|استعادة المبلغ"),
    ("P4", "product", r"feature request|would be nice|please add|اقتراح|ميزة جديدة"),
    ("P3", "support", r"how (do|can)|question|help|كيف|سؤال|مساعدة"),
]
SLA = {"P1": "first response 1h, update every 2h [PLACEHOLDER: confirm rota]",
       "P2": "first response 4 business hours [PLACEHOLDER: confirm]",
       "P3": "first response 1 business day [PLACEHOLDER: confirm]",
       "P4": "log to feedback loop, weekly theme review [PLACEHOLDER: confirm]"}
PII = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+|\b(?:\d[ -]?){13,19}\b|\+?\d[\d -]{8,}\d")


def classify_support(text):
    low = text.lower()
    for severity, queue, pat in TRIAGE:
        if re.search(pat, low):
            return severity, queue
    return "P3", "support"


def support_lines(text, lang):
    severity, queue = classify_support(text)
    lines = [f"severity: {severity}  queue: {queue}  SLA: {SLA[severity]}",
             "escalation: [PLACEHOLDER: named owner]  (human confirms severity)"]
    if PII.search(text):
        lines.append("PII detected in ticket: redact before logging/sharing; "
                     "retention rule per SUPPORT-ITERATION.md")
    if lang.startswith("ar") or re.search(r"[\u0600-\u06ff]", text):
        lines += ["", "Template (AR, UNVERIFIED until Arabic reviewer):",
                  "مرحباً [الاسم]، شكراً لتواصلك. استلمنا طلبك برقم [الرقم]، "
                  "وسنرد خلال [المهلة]. [الخطوة التالية]. — فريق الدعم"]
    lines += ["", "Template (EN):",
              "Hi [name], thanks for reaching out. Ticket [id] is with "
              f"{queue}; next update by [time]. [Next step]. — Support",
              "Loop: tag theme -> FINDINGS.md row -> fix/ship/close with evidence."]
    return lines


def cmd_support(args):
    text = " ".join(positional(args, ("--lang",)))
    if not text.strip():
        return 2, ['usage: support "ticket text" [--lang ar]'], []
    return 0, support_lines(text, opt(args, "--lang", "en")), []


# ----------------------------------------------------------------- fixtures
def _floors(found):
    return [x for x in found if x["severity"] == FLOOR]


GOOD_API = {"openapi": "3.0.0", "info": {"title": "T", "version": "1.0.0"},
            "servers": [{"url": "https://api.example.com/v1"}],
            "security": [{"bearer": []}],
            "components": {"securitySchemes": {"bearer": {"type": "http", "scheme": "bearer"}},
                           "schemas": {"Error": {"type": "object", "properties":
                                                 {"code": {"type": "string"},
                                                  "message": {"type": "string"}}}}},
            "paths": {"/users": {
                "get": {"operationId": "listUsers", "summary": "List",
                        "parameters": [{"name": "cursor", "in": "query"}],
                        "responses": {"200": {}, "400": {}, "429": {}}},
                "post": {"operationId": "createUser", "summary": "Create",
                         "parameters": [{"name": "Idempotency-Key", "in": "header"}],
                         "responses": {"201": {}, "422": {}}}}}}
GOOD_API_YAML = """openapi: 3.0.0
info:
  title: T
  version: 1.0.0
servers:
  - url: https://api.example.com/v1
security:
  - bearer: []
components:
  securitySchemes:
    bearer:
      type: http
      scheme: bearer
  schemas:
    Error:
      type: object
      properties:
        code: {type: string}
        message: {type: string}
paths:
  /users:
    get:
      operationId: listUsers
      summary: List users
      parameters:
        - name: cursor
          in: query
      responses:
        '200': {description: ok}
        '400': {description: bad}
        '429': {description: slow down}
"""
GOOD_ASO = {"apple": {"en": {"title": "Segments", "subtitle": "Plan work",
                             "keywords": "plan,tasks,team"},
                      "ar": {"title": "سيقمنتس", "subtitle": "خطط لعملك",
                             "keywords": "تخطيط,مهام"}},
            "google": {"en": {"title": "Segments", "short_description": "Plan work"},
                       "ar": {"title": "سيقمنتس", "short_description": "خطط لعملك"}}}
GOOD_ADMIN = {"default_deny": True,
              "roles": {"admin": {"users": ["view", "edit", "export"]},
                         "viewer": {"users": ["view"]}},
              "audit_log": {"enabled": True, "append_only": True,
                            "fields": sorted(AUDIT_FIELDS)},
              "export": {"approval": True}}


def fixtures():
    checks = []

    def chk(name, cond):
        checks.append((name, bool(cond)))

    script = "\n".join(discovery_script("smb", "invoicing pain"))
    chk("discovery script: segment Qs + evidence log + kill criteria",
        "Evidence log" in script and "Kill / pivot" in script and "signs off" in script)
    chk("discovery check: complete artefact passes", not _floors(check_discovery(
        "Problem segment. Assumption map. Evidence ledger n=6. "
        "Kill if <3 of 8. Decision owner: H, 2026-01-01.")))
    chk("discovery check: missing kill/evidence floors",
        len(_floors(check_discovery("Problem segment. Interviews went great."))) >= 2)

    lines, found = naming_lines(["Segmint"], ["com", "sa"], "9,42")
    blob = "\n".join(lines)
    chk("naming: URLs + checklist, no clearance claim",
        "lookup.icann.org" in blob and "branddb.wipo.int" in blob
        and "not legal clearance" in blob and not found)
    chk("naming: unpronounceable candidate floors",
        _floors(naming_lines(["Xqzwkj123-verylongname"], ["com"], "9")[1]))

    chk("api: good JSON spec passes", not _floors(lint_api(GOOD_API)))
    chk("api: good YAML spec parses + passes",
        not _floors(lint_api(parse_yaml(GOOD_API_YAML))))
    bad_api = {"openapi": "3.0.0", "paths": {"/users": {"get": {
        "parameters": [{"name": "token", "in": "query"}],
        "responses": {"200": {}}}}}}
    chk("api: unpaginated/no-auth/secret-param/no-error floors",
        len(_floors(lint_api(bad_api))) >= 4)

    chk("aso: good listing passes", not _floors(lint_aso(GOOD_ASO)))
    bad_aso = {"apple": {"en": {"title": "x" * 31, "subtitle": ""}}}
    chk("aso: over-limit + empty floors", len(_floors(lint_aso(bad_aso))) >= 2)

    chk("admin: good matrix passes", not _floors(lint_admin(GOOD_ADMIN)))
    chk("admin: generated template is deny-all + passes",
        not _floors(lint_admin(admin_template(["admin", "viewer"], ["users"]))))
    bad_admin = {"roles": {"viewer": {"users": ["delete", "impersonate", "*"]}}}
    chk("admin: wildcard/read-only-write/no-audit floors",
        len(_floors(lint_admin(bad_admin))) >= 4)

    cases = [{"id": "a", "class": "facts", "match": "exact", "expected": "42"},
             {"id": "b", "class": "ar", "match": "contains", "expected": "مرحبا"},
             {"id": "c", "class": "facts", "match": "regex", "expected": r"^\d+$"}]
    found, lines = run_evals(cases, {"a": "42", "b": "مرحبا بك", "c": "7"}, 0.9)
    chk("ai-evals: exact/contains/regex all pass", not _floors(found)
        and "overall: 3/3" in "\n".join(lines))
    found, _ = run_evals(cases, {"a": "41"}, 0.9)
    chk("ai-evals: wrong + missing outputs floor", len(_floors(found)) >= 2)

    en = {"hi": "Hello {name}", "items": "{count, plural, one {# item} other {# items}}"}
    ar = {"hi": "مرحباً {name}",
          "items": "{count, plural, zero {لا عناصر} one {عنصر} two {عنصران} "
                   "few {# عناصر} many {# عنصراً} other {# عنصر}}"}
    chk("i18n: parity + placeholders + AR plurals pass",
        not _floors(lint_i18n(en, ar, "en", "ar")))
    bad_ar = {"hi": "مرحباً", "extra": "زائد"}
    chk("i18n: missing/extra/placeholder floors",
        len(_floors(lint_i18n(en, bad_ar, "en", "ar"))) >= 3)

    chk("support: outage -> P1/engineering",
        classify_support("total outage, data loss for everyone") == ("P1", "engineering"))
    chk("support: Arabic billing -> P1/billing",
        classify_support("تم الخصم مرتين من حسابي") == ("P1", "billing"))
    chk("support: question -> P3 + template + PII warning",
        classify_support("how do I export?") == ("P3", "support")
        and "PII detected" in "\n".join(support_lines("mail me a@b.co", "en")))
    return checks


COMMANDS = {"discovery": cmd_discovery, "naming": cmd_naming, "api": cmd_api,
            "aso": cmd_aso, "admin": cmd_admin, "ai-evals": cmd_ai_evals,
            "i18n": cmd_i18n, "support": cmd_support}


def main(argv):
    args = [a for a in argv[1:] if a != "--json"]
    as_json = "--json" in argv
    if args and args[0] in COMMANDS and "--fixtures" in args:
        args = ["--fixtures"]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if args else 2
    if args[0] == "--fixtures":
        checks = fixtures()
        failed = [n for n, ok in checks if not ok]
        for name, ok in checks:
            print(f"{'ok  ' if ok else 'FAIL'} {name}")
        print(f"router_helpers fixtures: {len(checks) - len(failed)}/{len(checks)} passed")
        return 1 if failed else 0
    if args[0] not in COMMANDS:
        print(f"unknown subcommand {args[0]!r}; choose from {sorted(COMMANDS)}",
              file=sys.stderr)
        return 2
    rc, lines, found = COMMANDS[args[0]](args[1:])
    if as_json:
        print(json.dumps({"exit": rc, "lines": lines, "findings": found},
                         ensure_ascii=False))
    else:
        for line in lines:
            print(line)
        for x in found:
            print(f"{x['severity']} {x['message']}")
        if found:
            print(f"{args[0]}: {len(_floors(found))} floor, "
                  f"{len(found) - len(_floors(found))} reflex")
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv))
