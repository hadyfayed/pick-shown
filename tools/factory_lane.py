#!/usr/bin/env python3
"""Lights-on factory lane checker (kit-original, stdlib only).

A factory lane is a bounded, human-supervised loop for mechanical,
checker-verifiable work: a human approves entry against a spec, an
implementer iterates inside hard caps, deterministic gates run before
any judge, a validator who is not the implementer records the holdout
result, and a named human reviewer approves exit. There is no dark
factory and no agent runtime here: this tool only reads/writes one
JSON manifest (`factory-lane.json` in the project) and refuses states
that break the pattern. It never merges anything; merge is human-only.

Why JSON, not Markdown: caps arithmetic, attempt accounting, gate
ordering, and scenario hashes must be machine-checked, not eyeballed.
`templates/FACTORY-LANE.md` is the human card that mirrors the
manifest; the JSON is the source of truth and the only file checked.
Rationale and limits: `references/factory-lane.md`.

Manifest (`factory-lane.json`, schema `factory-lane/v1`):
  lane_id, title, category, implementer, validator (optional),
  exit_reviewer
  entry_approval {by, date, spec}     human, before any iteration
  exit_approval  {by, date} | null    human, by the exit_reviewer
  public_scenarios  [{id, text|path, sha256}]   visible to implementer
  holdout_scenarios [{id, sha256}]    hashes ONLY — never text/path
  implementer_context: path of the file handed to the implementer;
    holdout ids/text found in it floor (leak)
  caps {maxIterations, maxCostUsd, maxMinutes}  all required, > 0
  stop_conditions: must include cap-exceeded, stall-3x, human-stop
  gates [{id, kind: deterministic|judge, command, result}]
    deterministic gates first, each with a reproducible command;
    a judge result recorded before deterministic gates pass floors
  satisfaction {score, overrides_floor} optional, advisory only;
    overrides_floor: true floors — satisfaction never overrides a floor
  attempts [{n, at, cost_usd, minutes, failure_signature, note}]
  holdout_result {status: pass|fail|pending, recorded_by, at} | null
  auto_merge: must be false/absent; true floors. Never auto-merge.

Categories — allowlist (mechanical, checker-verifiable):
  checker-fix, batch-variants, migration, asset-batch, codegen,
  rtl-mechanics, upgrade-verify
Taste categories are rejected outright (human-pick territory, see the
options/consultation gates): mark, brand, copy, arabic-voice, deploy,
security — including variants containing those tokens. Anything else
not on the allowlist also floors: the lane is opt-in per category.

Commands:
  init    [path] [--category .. --entry-by .. --spec .. --caps ..]
          write a manifest skeleton (placeholders floor until filled);
          refuses to overwrite without --force
  check   [manifest]   floors/warnings; exit 0 pass, 1 floor
  attempt [manifest] --cost-usd N [--minutes N]
          [--failure-signature S] [--note ..]
          register an iteration BEFORE spending it (declared cost is
          charged against the caps). Refuses (exit 2, nothing
          appended) if it would exceed any cap or would be the 3rd
          consecutive attempt against the same failure signature.
  verdict [manifest]   CONVERGED (exit 0) only if deterministic gates
          pass AND holdout pass was recorded by a validator who is
          not the implementer AND the exit_reviewer approved exit.
          WAITING-HUMAN (exit 3) when only exit approval is missing;
          NOT CONVERGED (exit 1) otherwise. Never auto-merges.
  --fixtures           run the embedded fixture suite, print count
  --json               machine-readable output on any command
"""

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from datetime import date, datetime, timezone
from pathlib import Path

SCHEMA = "factory-lane/v1"
ALLOWLIST = {
    "checker-fix", "batch-variants", "migration", "asset-batch",
    "codegen", "rtl-mechanics", "upgrade-verify",
}
TASTE_TOKENS = {"mark", "brand", "branding", "copy", "copywriting",
                "arabic", "voice", "deploy", "deployment", "security"}
REQUIRED_STOPS = {"cap-exceeded", "stall-3x", "human-stop"}
PLACEHOLDER_RE = re.compile(
    r"^\s*$|<[^>]*>|\{\{[^}]*\}\}|\[PLACEHOLDER|^\s*(TODO|TBD|XXX+|"
    r"human-name|agent-name|your-name|name)\s*$", re.I)
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")


def is_placeholder(value):
    return not isinstance(value, str) or bool(PLACEHOLDER_RE.search(value))


def norm_category(value):
    if not isinstance(value, str):
        return ""
    return re.sub(r"[\s_]+", "-", value.strip().lower())


def is_taste(category):
    tokens = set(norm_category(category).split("-"))
    return bool(tokens & TASTE_TOKENS)


def valid_date(value):
    """ISO date, not in the future. Returns error string or None."""
    if is_placeholder(value):
        return "missing/placeholder"
    try:
        parsed = date.fromisoformat(str(value)[:10])
    except ValueError:
        return f"not an ISO date: {value!r}"
    if parsed > date.today():
        return f"date is in the future: {value}"
    return None


def load_manifest(path):
    path = Path(path)
    if path.is_dir():
        path = path / "factory-lane.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise SystemExit(f"factory-lane: no manifest at {path}")
    except json.JSONDecodeError as exc:
        raise SystemExit(f"factory-lane: {path} is not valid JSON: {exc}")
    if not isinstance(data, dict):
        raise SystemExit(f"factory-lane: {path} must contain a JSON object")
    return path, data


def write_manifest(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def caps_of(m):
    caps = m.get("caps")
    return caps if isinstance(caps, dict) else {}


def attempts_of(m):
    attempts = m.get("attempts")
    return attempts if isinstance(attempts, list) else []


def totals(m):
    cost = minutes = 0.0
    for a in attempts_of(m):
        if isinstance(a, dict):
            cost += float(a.get("cost_usd") or 0)
            minutes += float(a.get("minutes") or 0)
    return len(attempts_of(m)), cost, minutes


def check(m, base_dir):
    """Return (floors, warnings). A floor blocks the lane."""
    floors, warnings = [], []
    base_dir = Path(base_dir)

    if m.get("schema") != SCHEMA:
        floors.append(f"schema must be {SCHEMA!r}, got {m.get('schema')!r}")
    if m.get("auto_merge") is True:
        floors.append("auto_merge: true — a factory lane never auto-merges; "
                      "merge is a human act after exit approval")

    # --- human entry approval -------------------------------------------
    entry = m.get("entry_approval")
    if not isinstance(entry, dict):
        floors.append("missing human entry approval {by, date, spec} — "
                      "no iteration before a named human approves entry")
    else:
        if is_placeholder(entry.get("by")):
            floors.append("entry_approval.by missing/placeholder — "
                          "a named human must approve entry")
        err = valid_date(entry.get("date"))
        if err:
            floors.append(f"entry_approval.date {err}")
        if is_placeholder(entry.get("spec")):
            floors.append("entry_approval.spec missing/placeholder — "
                          "approval must name the spec being approved")

    if is_placeholder(m.get("exit_reviewer")):
        floors.append("exit_reviewer missing/placeholder — name the human "
                      "who will review exit before the lane starts")
    if is_placeholder(m.get("implementer")):
        floors.append("implementer missing/placeholder — needed to enforce "
                      "validator != implementer")

    # --- category allowlist / taste rejection ---------------------------
    category = norm_category(m.get("category"))
    if is_taste(category):
        floors.append(f"category {category!r} is taste work — mark/brand/"
                      "copy/arabic-voice/deploy/security are human picks, "
                      "never factory-lane work")
    elif category not in ALLOWLIST:
        floors.append(f"category {category!r} not on the allowlist "
                      f"{sorted(ALLOWLIST)} — the lane is opt-in per "
                      "mechanical category")
    for tag in m.get("scope_tags") or []:
        if is_taste(tag):
            floors.append(f"scope_tags contains taste work {tag!r} — "
                          "split it out to a human gate")

    # --- scenarios: public visible, holdout hashes only -----------------
    public = m.get("public_scenarios")
    holdout = m.get("holdout_scenarios")
    if not isinstance(public, list) or not public:
        floors.append("public_scenarios empty — the implementer needs at "
                      "least one visible scenario to iterate against")
        public = public if isinstance(public, list) else []
    if not isinstance(holdout, list) or not holdout:
        floors.append("holdout_scenarios empty — without a holdout the "
                      "lane only proves it can pass what it can see")
        holdout = holdout if isinstance(holdout, list) else []

    seen_ids = {}
    for kind, scenarios in (("public", public), ("holdout", holdout)):
        for s in scenarios:
            if not isinstance(s, dict) or is_placeholder(s.get("id")):
                floors.append(f"{kind} scenario missing id: {s!r}")
                continue
            sid = s["id"]
            if sid in seen_ids:
                floors.append(f"scenario id {sid!r} appears in both "
                              f"{seen_ids[sid]} and {kind} — ids are unique")
            seen_ids[sid] = kind
            if not HEX64_RE.match(str(s.get("sha256") or "")):
                floors.append(f"{kind} scenario {sid!r} sha256 missing or "
                              "not 64-hex — pin the scenario by hash")
            if kind == "holdout" and set(s) - {"id", "sha256"}:
                floors.append(
                    f"holdout scenario {sid!r} carries fields "
                    f"{sorted(set(s) - {'id', 'sha256'})} — holdout is "
                    "hashes only in the manifest; text/path never enters "
                    "implementer-visible files")
            if kind == "public":
                if "text" in s and HEX64_RE.match(str(s.get("sha256") or "")):
                    digest = hashlib.sha256(
                        str(s["text"]).encode("utf-8")).hexdigest()
                    if digest != s["sha256"]:
                        floors.append(f"public scenario {sid!r} sha256 does "
                                      "not match its text — re-pin or fix")
                elif "text" not in s and "path" not in s:
                    floors.append(f"public scenario {sid!r} has neither "
                                  "text nor path — nothing to iterate on")

    # --- holdout leak into implementer context --------------------------
    context_rel = m.get("implementer_context")
    if is_placeholder(context_rel):
        floors.append("implementer_context missing — name the file handed "
                      "to the implementer so leak can be checked")
    else:
        context_path = base_dir / str(context_rel)
        if not context_path.is_file():
            floors.append(f"implementer_context {context_rel!r} not found — "
                          "cannot verify holdout has not leaked into it")
        else:
            text = context_path.read_text(encoding="utf-8",
                                          errors="replace")
            lowered = text.lower()
            for s in holdout:
                if not isinstance(s, dict):
                    continue
                sid = str(s.get("id") or "")
                if sid and sid.lower() in lowered:
                    floors.append(f"holdout leak: holdout id {sid!r} "
                                  f"appears in implementer context "
                                  f"{context_rel!r}")
                leaked = str(s.get("text") or "")
                if leaked and leaked.lower() in lowered:
                    floors.append(f"holdout leak: holdout text for "
                                  f"{sid!r} appears in implementer "
                                  f"context {context_rel!r}")

    _check_bounds(m, floors, warnings)
    return floors, warnings


def _check_bounds(m, floors, warnings):
    # --- caps + stop conditions -----------------------------------------
    caps = caps_of(m)
    for key in ("maxIterations", "maxCostUsd", "maxMinutes"):
        value = caps.get(key)
        if not isinstance(value, (int, float)) or isinstance(value, bool) \
                or value <= 0:
            floors.append(f"caps.{key} missing or not > 0 — no caps, no "
                          "lane; a human sets the budget at entry")
    stops = m.get("stop_conditions")
    stops = set(stops) if isinstance(stops, list) else set()
    missing_stops = REQUIRED_STOPS - stops
    if missing_stops:
        floors.append(f"stop_conditions missing {sorted(missing_stops)} — "
                      "the lane must know how it stops before it starts")

    # --- gates: deterministic before judge ------------------------------
    gates = m.get("gates")
    if not isinstance(gates, list) or not gates:
        floors.append("gates empty — list deterministic gates (with "
                      "commands) before any judge")
        gates = gates if isinstance(gates, list) else []
    deterministic = [g for g in gates
                     if isinstance(g, dict) and g.get("kind") == "deterministic"]
    judges = [g for g in gates
              if isinstance(g, dict) and g.get("kind") == "judge"]
    if gates and not deterministic:
        floors.append("no deterministic gate — a judge alone never "
                      "converges a lane")
    gate_ids = [g.get("id") for g in gates if isinstance(g, dict)]
    if len(gate_ids) != len(set(gate_ids)):
        floors.append("duplicate gate ids")
    for g in gates:
        if not isinstance(g, dict) or g.get("kind") not in (
                "deterministic", "judge"):
            floors.append(f"gate kind must be deterministic|judge: {g!r}")
            continue
        if g.get("result", "pending") not in ("pass", "fail", "pending"):
            floors.append(f"gate {g.get('id')!r} result must be "
                          "pass|fail|pending")
        if g["kind"] == "deterministic" and is_placeholder(g.get("command")):
            floors.append(f"deterministic gate {g.get('id')!r} has no "
                          "command — deterministic means reproducible")
    if judges and deterministic:
        last_det = max(gates.index(g) for g in deterministic)
        if any(gates.index(g) < last_det for g in judges):
            floors.append("judge gate listed before deterministic gates — "
                          "deterministic gates run first, judge last")
    det_pass = bool(deterministic) and all(
        g.get("result") == "pass" for g in deterministic)
    for g in judges:
        if g.get("result", "pending") != "pending" and not det_pass:
            floors.append(f"judge gate {g.get('id')!r} has a recorded "
                          "result before deterministic gates pass — "
                          "judge never substitutes for a checker")

    # --- satisfaction is advisory, never an override --------------------
    satisfaction = m.get("satisfaction")
    if isinstance(satisfaction, dict) and \
            satisfaction.get("overrides_floor") is True:
        floors.append("satisfaction.overrides_floor: true — a satisfaction "
                      "score never overrides a floor")
    if m.get("satisfaction_overrides_floor") is True:
        floors.append("satisfaction_overrides_floor: true — a satisfaction "
                      "score never overrides a floor")

    # --- attempts log accounting ----------------------------------------
    attempts = attempts_of(m)
    for i, a in enumerate(attempts, start=1):
        if not isinstance(a, dict):
            floors.append(f"attempt #{i} is not an object")
            continue
        if a.get("n") != i:
            floors.append(f"attempt numbering broken at #{i} "
                          f"(n={a.get('n')!r}) — log is append-only, "
                          "sequential")
        for key in ("cost_usd", "minutes"):
            value = a.get(key, 0)
            if not isinstance(value, (int, float)) or value < 0:
                floors.append(f"attempt #{i} {key} must be a number >= 0")
    n, cost, minutes = totals(m)
    if isinstance(caps.get("maxIterations"), (int, float)) \
            and n > caps["maxIterations"]:
        floors.append(f"attempts {n} exceed caps.maxIterations "
                      f"{caps['maxIterations']} — lane should have stopped")
    if isinstance(caps.get("maxCostUsd"), (int, float)) \
            and cost > caps["maxCostUsd"]:
        floors.append(f"attempt cost ${cost:.2f} exceeds caps.maxCostUsd "
                      f"${caps['maxCostUsd']} — lane should have stopped")
    if isinstance(caps.get("maxMinutes"), (int, float)) \
            and minutes > caps["maxMinutes"]:
        floors.append(f"attempt minutes {minutes:g} exceed "
                      f"caps.maxMinutes {caps['maxMinutes']} — lane "
                      "should have stopped")
    signatures = [a.get("failure_signature") for a in attempts
                  if isinstance(a, dict)]
    for i in range(len(signatures) - 2):
        sig = signatures[i]
        if sig and signatures[i + 1] == sig and signatures[i + 2] == sig:
            floors.append(f"stall: failure signature {sig!r} 3x "
                          "consecutively — stop and escalate to a human, "
                          "do not iterate a fourth time")
            break

    # --- exit approval shape (verdict decides sufficiency) --------------
    exit_approval = m.get("exit_approval")
    if exit_approval is not None:
        if not isinstance(exit_approval, dict) \
                or is_placeholder(exit_approval.get("by")):
            floors.append("exit_approval present but by missing/placeholder")
        else:
            err = valid_date(exit_approval.get("date"))
            if err:
                floors.append(f"exit_approval.date {err}")
            reviewer = str(m.get("exit_reviewer") or "").strip().lower()
            if reviewer and exit_approval["by"].strip().lower() != reviewer:
                warnings.append(
                    f"exit approval by {exit_approval['by']!r}, not the "
                    f"named exit_reviewer {m.get('exit_reviewer')!r} — "
                    "verdict stays WAITING-HUMAN")

    holdout_result = m.get("holdout_result")
    if isinstance(holdout_result, dict) \
            and holdout_result.get("status") == "pass" \
            and str(holdout_result.get("recorded_by") or "").strip().lower() \
            == str(m.get("implementer") or "").strip().lower() \
            and m.get("implementer"):
        warnings.append("holdout pass recorded by the implementer — "
                        "self-validation; verdict will reject it")



def verdict(m, base_dir):
    """Return (verdict, reasons). Never returns a merge instruction."""
    floors, _warnings = check(m, base_dir)
    if floors:
        return "NOT CONVERGED", [f"floor: {f}" for f in floors]

    gates = m.get("gates") or []
    deterministic = [g for g in gates if g.get("kind") == "deterministic"]
    failed = [g["id"] for g in deterministic if g.get("result") == "fail"]
    pending = [g["id"] for g in deterministic
               if g.get("result", "pending") != "pass"]
    if failed:
        return "NOT CONVERGED", [f"deterministic gate(s) failed: {failed}"]
    if pending:
        return "NOT CONVERGED", [f"deterministic gate(s) not passed yet: "
                                 f"{pending}"]

    holdout_result = m.get("holdout_result")
    if not isinstance(holdout_result, dict) \
            or holdout_result.get("status") != "pass":
        status = (holdout_result or {}).get("status", "not recorded") \
            if isinstance(holdout_result, dict) else "not recorded"
        return "NOT CONVERGED", [f"holdout not passed (status: {status}) — "
                                 "validator records it, implementer never "
                                 "sees it"]
    recorded_by = str(holdout_result.get("recorded_by") or "").strip()
    if is_placeholder(recorded_by):
        return "NOT CONVERGED", ["holdout pass has no recorded_by validator"]
    if recorded_by.lower() == str(m.get("implementer")).strip().lower():
        return "NOT CONVERGED", [
            f"holdout pass recorded by implementer {recorded_by!r} — "
            "self-validation rejected; validator must != implementer"]
    validator = m.get("validator")
    if validator and recorded_by.lower() != str(validator).strip().lower():
        return "NOT CONVERGED", [
            f"holdout recorded by {recorded_by!r}, not the named "
            f"validator {validator!r}"]

    exit_approval = m.get("exit_approval")
    if not isinstance(exit_approval, dict) \
            or is_placeholder(exit_approval.get("by")):
        return "WAITING-HUMAN", [
            f"gates + holdout pass; exit approval by "
            f"{m.get('exit_reviewer')!r} still missing — lane does not "
            "close itself"]
    if exit_approval["by"].strip().lower() != \
            str(m.get("exit_reviewer")).strip().lower():
        return "WAITING-HUMAN", [
            f"exit approval by {exit_approval['by']!r} is not the named "
            f"exit_reviewer {m.get('exit_reviewer')!r}"]
    return "CONVERGED", [
        "deterministic gates pass, holdout pass recorded by "
        f"{recorded_by!r} (!= implementer), exit approved by "
        f"{exit_approval['by']!r}. Merge remains a human act — "
        "this tool never auto-merges."]


def attempt(m, cost_usd, minutes, failure_signature, note):
    """Register an attempt. Return (ok, message); mutates m only if ok."""
    caps = caps_of(m)
    for key in ("maxIterations", "maxCostUsd", "maxMinutes"):
        if not isinstance(caps.get(key), (int, float)) or caps[key] <= 0:
            return False, (f"refused: caps.{key} unset — no caps, no lane; "
                           "run check and fix the manifest first")
    if cost_usd < 0 or minutes < 0:
        return False, "refused: cost/minutes must be >= 0"
    n, cost, spent_minutes = totals(m)
    if n + 1 > caps["maxIterations"]:
        return False, (f"refused: iteration {n + 1} would exceed "
                       f"caps.maxIterations {caps['maxIterations']} — "
                       "stop condition cap-exceeded; escalate to a human")
    if cost + cost_usd > caps["maxCostUsd"]:
        return False, (f"refused: ${cost:.2f} spent + ${cost_usd:.2f} "
                       f"would exceed caps.maxCostUsd "
                       f"${caps['maxCostUsd']} — stop condition "
                       "cap-exceeded; escalate to a human")
    if spent_minutes + minutes > caps["maxMinutes"]:
        return False, (f"refused: {spent_minutes:g}m spent + {minutes:g}m "
                       f"would exceed caps.maxMinutes "
                       f"{caps['maxMinutes']} — stop condition "
                       "cap-exceeded; escalate to a human")
    if failure_signature:
        recent = [a.get("failure_signature")
                  for a in attempts_of(m)[-2:] if isinstance(a, dict)]
        if len(recent) == 2 and all(s == failure_signature for s in recent):
            return False, (f"refused: stall — failure signature "
                           f"{failure_signature!r} already attempted 2x "
                           "consecutively; a 3rd identical attempt is "
                           "refused. Change approach or escalate to a "
                           "human (stop condition stall-3x)")
    record = {
        "n": n + 1,
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "cost_usd": cost_usd,
        "minutes": minutes,
        "failure_signature": failure_signature or None,
        "note": note or "",
    }
    m.setdefault("attempts", []).append(record)
    return True, (f"attempt #{record['n']} recorded: ${cost_usd:.2f}, "
                  f"{minutes:g}m (totals ${cost + cost_usd:.2f}/"
                  f"${caps['maxCostUsd']}, {n + 1}/"
                  f"{caps['maxIterations']} iterations)")


def skeleton(args):
    def num(value):
        return value if value is not None else None
    return {
        "schema": SCHEMA,
        "lane_id": args.lane_id or "<lane-id>",
        "title": args.title or "<what mechanical work, one line>",
        "category": args.category or "<allowlisted-category>",
        "scope_tags": [],
        "implementer": args.implementer or "<agent-or-person-id>",
        "validator": args.validator,
        "exit_reviewer": args.exit_reviewer or "<named-human>",
        "entry_approval": {
            "by": args.entry_by or "<named-human>",
            "date": args.entry_date or "<YYYY-MM-DD>",
            "spec": args.spec or "<spec path or reference approved>",
        },
        "exit_approval": None,
        "public_scenarios": [
            {"id": "public-1", "text": "<visible scenario text>",
             "sha256": "<64-hex sha256 of text>"}],
        "holdout_scenarios": [
            {"id": "holdout-1", "sha256": "<64-hex, hashes only>"}],
        "implementer_context": args.implementer_context,
        "caps": {"maxIterations": num(args.max_iterations),
                 "maxCostUsd": num(args.max_cost_usd),
                 "maxMinutes": num(args.max_minutes)},
        "stop_conditions": ["cap-exceeded", "stall-3x",
                            "deterministic-floor", "holdout-fail",
                            "human-stop", "taste-drift"],
        "gates": [
            {"id": "checker", "kind": "deterministic",
             "command": "<reproducible checker command>",
             "result": "pending"},
            {"id": "judge", "kind": "judge", "result": "pending"}],
        "satisfaction": None,
        "attempts": [],
        "holdout_result": None,
        "auto_merge": False,
    }


def emit(payload, as_json, lines):
    if as_json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        for line in lines:
            print(line)


# ---------------------------------------------------------------- fixtures

def _fixture_manifest(tmp, **overrides):
    context = Path(tmp) / "IMPLEMENTER-CONTEXT.md"
    context.write_text("Fix the checker failures in public-1.\n",
                       encoding="utf-8")
    public_text = "checker reports zero floors on the sample project"
    m = {
        "schema": SCHEMA, "lane_id": "fx-1", "title": "checker fix batch",
        "category": "checker-fix", "scope_tags": [],
        "implementer": "agent-impl", "validator": "agent-val",
        "exit_reviewer": "hady",
        "entry_approval": {"by": "hady", "date": "2026-12-21",
                           "spec": "SPEC.md#checker-fix"},
        "exit_approval": {"by": "hady", "date": "2026-12-21"},
        "public_scenarios": [{
            "id": "public-1", "text": public_text,
            "sha256": hashlib.sha256(public_text.encode()).hexdigest()}],
        "holdout_scenarios": [{"id": "holdout-1", "sha256": "a" * 64}],
        "implementer_context": "IMPLEMENTER-CONTEXT.md",
        "caps": {"maxIterations": 5, "maxCostUsd": 20, "maxMinutes": 120},
        "stop_conditions": ["cap-exceeded", "stall-3x", "human-stop"],
        "gates": [
            {"id": "checker", "kind": "deterministic",
             "command": "python3 tools/detector.py", "result": "pass"},
            {"id": "judge", "kind": "judge", "result": "pass"}],
        "satisfaction": {"score": 0.9, "overrides_floor": False},
        "attempts": [{"n": 1, "cost_usd": 2.0, "minutes": 10,
                      "failure_signature": "floor:options",
                      "note": "first pass"}],
        "holdout_result": {"status": "pass", "recorded_by": "agent-val",
                           "at": "2026-12-21"},
        "auto_merge": False,
    }
    m.update(overrides)
    return m


def run_fixtures():
    results = []

    def record(name, ok, detail=""):
        results.append((name, ok, detail))

    with tempfile.TemporaryDirectory() as tmp:
        # 1. good converged
        m = _fixture_manifest(tmp)
        floors, _ = check(m, tmp)
        v, _ = verdict(m, tmp)
        record("good-converged", not floors and v == "CONVERGED",
               f"floors={floors} verdict={v}")

        # 2. taste reject
        m = _fixture_manifest(tmp, category="arabic-voice")
        floors, _ = check(m, tmp)
        record("taste-reject",
               any("taste" in f for f in floors), str(floors))

        # 3. holdout leak (id in implementer context)
        m = _fixture_manifest(tmp)
        Path(tmp, "IMPLEMENTER-CONTEXT.md").write_text(
            "also make holdout-1 pass\n", encoding="utf-8")
        floors, _ = check(m, tmp)
        record("holdout-leak",
               any("holdout leak" in f for f in floors), str(floors))
        Path(tmp, "IMPLEMENTER-CONTEXT.md").write_text(
            "Fix the checker failures in public-1.\n", encoding="utf-8")

        # 4. budget stop (attempt over cost cap refused, not appended)
        m = _fixture_manifest(tmp)
        ok, msg = attempt(m, cost_usd=25.0, minutes=5,
                          failure_signature="floor:x", note="")
        record("budget-stop", not ok and len(m["attempts"]) == 1, msg)

        # 5. stall (3rd consecutive same signature refused)
        m = _fixture_manifest(tmp, attempts=[
            {"n": 1, "cost_usd": 1, "minutes": 5,
             "failure_signature": "floor:same"},
            {"n": 2, "cost_usd": 1, "minutes": 5,
             "failure_signature": "floor:same"}])
        ok, msg = attempt(m, cost_usd=1, minutes=5,
                          failure_signature="floor:same", note="")
        record("stall", not ok and "stall" in msg
               and len(m["attempts"]) == 2, msg)

        # 6. self-validation reject
        m = _fixture_manifest(tmp, holdout_result={
            "status": "pass", "recorded_by": "agent-impl"})
        v, reasons = verdict(m, tmp)
        record("self-validation-reject",
               v == "NOT CONVERGED"
               and any("self-validation" in r for r in reasons), str(reasons))

        # 7. waiting-human (all pass, no exit approval)
        m = _fixture_manifest(tmp, exit_approval=None)
        v, _ = verdict(m, tmp)
        record("waiting-human", v == "WAITING-HUMAN", v)

        # 8. missing human entry approval floors
        m = _fixture_manifest(tmp, entry_approval=None)
        floors, _ = check(m, tmp)
        record("missing-entry-approval",
               any("entry approval" in f for f in floors), str(floors))

        # 9. judge before deterministic gates floors
        m = _fixture_manifest(tmp, gates=[
            {"id": "judge", "kind": "judge", "result": "pass"},
            {"id": "checker", "kind": "deterministic",
             "command": "true", "result": "pending"}])
        floors, _ = check(m, tmp)
        record("judge-before-gates",
               any("judge" in f for f in floors), str(floors))

        # 10. satisfaction overriding a floor floors
        m = _fixture_manifest(tmp, satisfaction={
            "score": 1.0, "overrides_floor": True})
        floors, _ = check(m, tmp)
        v, _ = verdict(m, tmp)
        record("satisfaction-override-floor",
               any("satisfaction" in f for f in floors)
               and v == "NOT CONVERGED", str(floors))

        # 11. no caps floors + attempt refuses
        m = _fixture_manifest(tmp, caps={})
        floors, _ = check(m, tmp)
        ok, _msg = attempt(m, cost_usd=1, minutes=1,
                           failure_signature=None, note="")
        record("no-caps", any("caps." in f for f in floors) and not ok,
               str(floors))

    passed = sum(1 for _n, ok, _d in results if ok)
    for name, ok, detail in results:
        print(f"{'PASS' if ok else 'FAIL'} {name}"
              + ("" if ok else f" — {detail}"))
    print(f"fixtures: {passed}/{len(results)} passed")
    return 0 if passed == len(results) else 1


# --------------------------------------------------------------------- CLI

def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="factory_lane.py",
        description="Lights-on factory lane: human entry/exit, allowlisted "
                    "mechanical categories, holdout hashes only, caps, "
                    "deterministic gates before judge. Never auto-merges.")
    parser.add_argument("--fixtures", action="store_true",
                        help="run embedded fixtures and print count")
    parser.add_argument("--json", action="store_true",
                        help="machine-readable output")
    sub = parser.add_subparsers(dest="command")

    p_init = sub.add_parser("init", help="write a factory-lane.json skeleton")
    p_init.add_argument("path", nargs="?", default="factory-lane.json")
    p_init.add_argument("--force", action="store_true")
    p_init.add_argument("--lane-id")
    p_init.add_argument("--title")
    p_init.add_argument("--category",
                        help=f"one of {sorted(ALLOWLIST)}")
    p_init.add_argument("--implementer")
    p_init.add_argument("--validator")
    p_init.add_argument("--exit-reviewer")
    p_init.add_argument("--entry-by", help="named human approving entry")
    p_init.add_argument("--entry-date", help="YYYY-MM-DD")
    p_init.add_argument("--spec", help="spec reference being approved")
    p_init.add_argument("--implementer-context",
                        default="IMPLEMENTER-CONTEXT.md")
    p_init.add_argument("--max-iterations", type=int)
    p_init.add_argument("--max-cost-usd", type=float)
    p_init.add_argument("--max-minutes", type=float)
    p_init.add_argument("--json", action="store_true")

    for name, help_text in (
            ("check", "floor/warning check of a manifest"),
            ("verdict", "CONVERGED / WAITING-HUMAN / NOT CONVERGED")):
        p = sub.add_parser(name, help=help_text)
        p.add_argument("manifest", nargs="?", default="factory-lane.json")
        p.add_argument("--json", action="store_true")

    p_attempt = sub.add_parser(
        "attempt", help="register an iteration; refuses over cap/stall")
    p_attempt.add_argument("manifest", nargs="?", default="factory-lane.json")
    p_attempt.add_argument("--cost-usd", type=float, required=True,
                           help="declared cost charged against caps")
    p_attempt.add_argument("--minutes", type=float, default=0)
    p_attempt.add_argument("--failure-signature",
                           help="signature of the failure being addressed")
    p_attempt.add_argument("--note", default="")
    p_attempt.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)
    as_json = getattr(args, "json", False)

    if args.fixtures:
        return run_fixtures()
    if not args.command:
        parser.print_help()
        return 2

    if args.command == "init":
        path = Path(args.path)
        if path.is_dir():
            path = path / "factory-lane.json"
        if path.exists() and not args.force:
            emit({"ok": False, "error": f"{path} exists; --force to "
                  "overwrite"}, as_json,
                 [f"factory-lane: {path} exists; --force to overwrite"])
            return 2
        write_manifest(path, skeleton(args))
        emit({"ok": True, "manifest": str(path)}, as_json,
             [f"factory-lane: wrote {path} — placeholders floor until a "
              "human fills entry approval, caps, scenarios, and gates; "
              "then run: factory_lane.py check " + str(path)])
        return 0

    path, m = load_manifest(args.manifest)
    base_dir = path.resolve().parent

    if args.command == "check":
        floors, warnings = check(m, base_dir)
        status = "PASS" if not floors else "FAIL"
        lines = [f"factory-lane check: {status} ({path})"]
        lines += [f"  FLOOR: {f}" for f in floors]
        lines += [f"  warn: {w}" for w in warnings]
        n, cost, minutes = totals(m)
        caps = caps_of(m)
        lines.append(f"  attempts: {n}/{caps.get('maxIterations')} "
                     f"iterations, ${cost:.2f}/${caps.get('maxCostUsd')}, "
                     f"{minutes:g}m/{caps.get('maxMinutes')}m")
        emit({"status": status, "floors": floors, "warnings": warnings,
              "attempts": n, "cost_usd": cost, "minutes": minutes},
             as_json, lines)
        return 0 if not floors else 1

    if args.command == "attempt":
        floors, _ = check(m, base_dir)
        blocking = [f for f in floors if "stall:" not in f]
        if blocking:
            emit({"ok": False, "refused": "manifest floors",
                  "floors": blocking}, as_json,
                 ["factory-lane attempt refused: manifest floors — fix "
                  "first:"] + [f"  FLOOR: {f}" for f in blocking])
            return 2
        ok, message = attempt(m, args.cost_usd, args.minutes,
                              args.failure_signature, args.note)
        if ok:
            write_manifest(path, m)
        emit({"ok": ok, "message": message,
              "attempts": len(attempts_of(m))}, as_json,
             [f"factory-lane: {message}"])
        return 0 if ok else 2

    if args.command == "verdict":
        result, reasons = verdict(m, base_dir)
        emit({"verdict": result, "reasons": reasons,
              "auto_merge": False, "merge": "human-only"}, as_json,
             [f"factory-lane verdict: {result}"]
             + [f"  - {r}" for r in reasons]
             + ["  merge: human-only (never auto-merge)"])
        return {"CONVERGED": 0, "WAITING-HUMAN": 3}.get(result, 1)

    return 2


if __name__ == "__main__":
    sys.exit(main())
