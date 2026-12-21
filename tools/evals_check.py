#!/usr/bin/env python3
"""Deterministic evals scaffold checker (kit-original, stdlib only).

Validates evals/<skill>/evals.json against evals/evals.schema.json
semantics (hand-rolled; no jsonschema dependency):
  - one evals file per canonical own skill in skills/, no orphans
  - skill_name == folder, version >= 1
  - exactly 20 trigger queries: 10 should-trigger, 10 should-not
    (near-miss), >=2 Arabic should + >=1 Arabic should-not, Arabic
    queries actually contain Arabic script, queries unique
  - every should-not names a neighbor_skill that exists in the kit
    (or itself only for out-of-scope queries) with a rationale —
    routing shadowing is caught by naming the neighbour
  - >=1 task eval (Anthropic style): id/prompt/expected_output/
    files/expectations, ids unique
  - capability vs regression split: >=1 of each suite per skill
    (capability = new behaviour, regression = must-not-break)
  - reference_solution.status == must-pass-before-grading (a
    reference that fails its own eval invalidates the eval)
  - trigger_policy: balanced near-miss set, target_rate ~0.9
  - efficiency scored separately, never blended into outcome
  - outcome not path: expectations may not pin tool sequence/steps;
    taste/preference expectations may not be binary-graded
    (qualitative rubric + human pick)

This validates the scaffold ONLY. LLM-graded with/without-skill runs
and trigger-accuracy measurement are NOT executed here and must not
be claimed until a graded run is recorded (evals/README.md).

Usage: python3 tools/evals_check.py [--fixtures] [--summary]
Exit 1 on any failure.
"""
import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARABIC = re.compile(r"[\u0600-\u06FF]")


def check_doc(skill, doc, all_skills):
    errors = []
    if doc.get("skill_name") != skill:
        errors.append(f"{skill}: skill_name {doc.get('skill_name')!r} != folder")
    if not isinstance(doc.get("version"), int) or doc["version"] < 1:
        errors.append(f"{skill}: version must be int >= 1")
    tq = doc.get("trigger_queries", [])
    if len(tq) != 20:
        errors.append(f"{skill}: {len(tq)} trigger queries, need exactly 20")
    should = [q for q in tq if q.get("should_trigger") is True]
    should_not = [q for q in tq if q.get("should_trigger") is False]
    if len(should) != 10 or len(should_not) != 10:
        errors.append(f"{skill}: split {len(should)} should / "
                      f"{len(should_not)} should-not, need 10/10")
    for label, group, need in (("should", should, 2), ("should-not", should_not, 1)):
        ar = [q for q in group if q.get("language") == "ar"]
        if len(ar) < need:
            errors.append(f"{skill}: {label} has {len(ar)} Arabic, need >={need}")
    queries = [q.get("query", "") for q in tq]
    if len(set(queries)) != len(queries):
        errors.append(f"{skill}: duplicate trigger queries")
    for q in tq:
        if len(q.get("query", "")) < 8:
            errors.append(f"{skill}: query too short: {q.get('query')!r}")
        if q.get("language") == "ar" and not ARABIC.search(q.get("query", "")):
            errors.append(f"{skill}: language=ar but no Arabic script: {q['query']!r}")
        if q.get("language") not in ("en", "ar"):
            errors.append(f"{skill}: bad language {q.get('language')!r}")
    for q in should_not:
        n = q.get("neighbor_skill")
        if n not in all_skills:
            errors.append(f"{skill}: should-not neighbor {n!r} not a kit skill")
        if not q.get("rationale"):
            errors.append(f"{skill}: should-not missing rationale: {q['query']!r}")
    tp = doc.get("trigger_policy", {})
    if tp.get("balanced") is not True or tp.get("near_miss") is not True:
        errors.append(f"{skill}: trigger_policy must be balanced near-miss")
    if not (isinstance(tp.get("target_rate"), (int, float))
            and 0.8 <= tp["target_rate"] <= 0.95):
        errors.append(f"{skill}: trigger target_rate ~0.9 required")
    rs = doc.get("reference_solution", {})
    if rs.get("status") != "must-pass-before-grading" or not rs.get("summary"):
        errors.append(f"{skill}: reference_solution must-pass-before-grading required")
    eff = doc.get("efficiency", {})
    if eff.get("scored_separately") is not True or not eff.get("metrics"):
        errors.append(f"{skill}: efficiency must be scored separately")
    evals = doc.get("evals", [])
    suites = {e.get("suite") for e in evals}
    if not {"capability", "regression"} <= suites:
        errors.append(f"{skill}: need capability+regression suites, got {sorted(str(x) for x in suites)}")
    if not evals:
        errors.append(f"{skill}: no task evals")
    ids = [e.get("id") for e in evals]
    if len(set(ids)) != len(ids):
        errors.append(f"{skill}: duplicate eval ids")
    for e in evals:
        for field in ("prompt", "expected_output"):
            if len(str(e.get(field, ""))) < 8:
                errors.append(f"{skill}: eval {e.get('id')} {field} too short")
        if not isinstance(e.get("files"), list):
            errors.append(f"{skill}: eval {e.get('id')} files must be a list")
        if not e.get("expectations"):
            errors.append(f"{skill}: eval {e.get('id')} needs expectations")
        if e.get("suite") not in ("capability", "regression"):
            errors.append(f"{skill}: eval {e.get('id')} suite must be capability|regression")
        if e.get("grading") not in ("binary", "qualitative"):
            errors.append(f"{skill}: eval {e.get('id')} grading must be binary|qualitative")
        joined = " ".join(e.get("expectations", [])).lower()
        if re.search(r"exact tool sequence|same steps as|path must match|must call .* before", joined):
            errors.append(f"{skill}: eval {e.get('id')} pins path, not outcome")
        if e.get("grading") == "binary" and re.search(r"\b(taste|preference|looks best|most beautiful)\b", joined):
            errors.append(f"{skill}: eval {e.get('id')} binary-grades taste (use qualitative rubric)")
    return errors


def run(root, summary=False):
    skills = sorted(p.name for p in (root / "skills").iterdir() if p.is_dir())
    errors = []
    if not (root / "evals/evals.schema.json").is_file():
        errors.append("evals/evals.schema.json missing")
    else:
        json.loads((root / "evals/evals.schema.json").read_text())
    eval_dirs = sorted(p.name for p in (root / "evals").iterdir() if p.is_dir()) \
        if (root / "evals").is_dir() else []
    for orphan in set(eval_dirs) - set(skills):
        errors.append(f"evals/{orphan}: no such canonical skill")
    for skill in skills:
        path = root / "evals" / skill / "evals.json"
        if not path.is_file():
            errors.append(f"{skill}: evals/{skill}/evals.json missing")
            continue
        doc = json.loads(path.read_text())
        errors += check_doc(skill, doc, set(skills))
        if not summary:
            print(f"{skill}: 20 triggers (10/10, AR incl.), "
                  f"{len(doc.get('evals', []))} task evals")
    return errors


def run_fixtures():
    """Checker test: a doc with wrong split/no Arabic must be rejected."""
    doc = {"skill_name": "alpha", "version": 1,
           "trigger_queries": [{"query": "do the alpha thing please",
                                "should_trigger": True, "language": "en"}] * 20,
           "evals": []}
    errors = check_doc("alpha", doc, {"alpha", "beta"})
    ok = len(errors) >= 3
    print(f"fixture bad-evals: {'PASS (rejected: ' + errors[0] + ')' if ok else 'FAIL'}")
    # Mutant fixtures: each single defect must be caught on its own.
    base_tq = ([{"query": f"do alpha thing {i} please", "should_trigger": True,
                 "language": "ar" if i < 2 else "en"} for i in range(10)]
               + [{"query": f"do beta thing {i} please", "should_trigger": False,
                   "language": "ar" if i == 0 else "en",
                   "neighbor_skill": "beta", "rationale": "beta owns it"}
                  for i in range(10)])
    for q in base_tq:
        if q["language"] == "ar":
            q["query"] = "نفذ مهمة ألفا من فضلك " + q["query"]
    def good():
        return {"skill_name": "alpha", "version": 2, "trigger_queries": base_tq,
                "trigger_policy": {"target_rate": 0.9, "balanced": True, "near_miss": True},
                "reference_solution": {"status": "must-pass-before-grading", "summary": "reference passes"},
                "efficiency": {"scored_separately": True, "metrics": ["tokens"]},
                "evals": [
                    {"id": 1, "suite": "capability", "grading": "binary",
                     "prompt": "do the new alpha thing", "expected_output": "alpha done",
                     "files": [], "expectations": ["output exists"]},
                    {"id": 2, "suite": "regression", "grading": "binary",
                     "prompt": "do the old alpha thing", "expected_output": "alpha still done",
                     "files": [], "expectations": ["output unchanged"]}]}
    mutants = []
    m = good(); m["evals"] = m["evals"][:1]; mutants.append(("capability-only suite", m))
    m = good(); m["reference_solution"]["status"] = "optional"; mutants.append(("reference not must-pass", m))
    m = good(); m["evals"][0]["expectations"] = ["exact tool sequence as reference"]; mutants.append(("path-pinned expectation", m))
    m = good(); m["evals"][0]["expectations"] = ["taste: looks best"]; mutants.append(("binary taste grading", m))
    m = good(); m["trigger_policy"]["balanced"] = False; mutants.append(("unbalanced triggers", m))
    m = good(); m["efficiency"]["scored_separately"] = False; mutants.append(("efficiency blended", m))
    clean = not check_doc("alpha", good(), {"alpha", "beta"})
    print(f"fixture good-evals: {'PASS (accepted)' if clean else 'FAIL ' + str(check_doc('alpha', good(), {'alpha','beta'}))}")
    ok = ok and clean
    for name, doc in mutants:
        caught = bool(check_doc("alpha", doc, {"alpha", "beta"}))
        print(f"fixture mutant {name}: {'PASS (rejected)' if caught else 'FAIL (accepted)'}")
        ok = ok and caught
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--fixtures", action="store_true", help="run checker fixture test")
    ap.add_argument("--summary", action="store_true",
                    help="one-line verdict only (token-cheap; errors still print)")
    args = ap.parse_args()
    if args.fixtures:
        return run_fixtures()
    errors = run(ROOT, summary=args.summary)
    for e in errors:
        print(f"error: {e}", file=sys.stderr)
    if errors:
        return 1
    print("ok: evals scaffold valid for all own skills "
          "(LLM-graded runs NOT executed)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
