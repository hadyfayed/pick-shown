#!/usr/bin/env python3
"""Adaptive depth router: lite / standard / full by job size+risk.

Why: the 2026-12-21 paired A/B (references/paired-ab.md) showed five
stage packs lose on cumulative context for a small one-off brief
(+48% ~tok vs a disciplined 3-skill baseline) while winning launch
readiness and peak context. Depth must follow the job, not habit:
a 1-3 page static landing does not need five packs and eleven
artefacts; a payments/regulated/multi-surface job must not be
starved down to lite to save tokens.

  lite     1 surface, <=3 pages, <=2 languages, no backend, no new
           logo/identity system, no high-risk flag. ONE pack
           (stage_load.py --lite-pack), minimal launch-essential
           artefacts only, detector --edit on edited files +
           launch_check/copy_check. Escalate on any trigger below.
  standard multi-page or new identity/design system, still one
           product surface, no high-risk flag. Cache-prefix once +
           per-stage delta packs (stage_load.py --pack-delta),
           detector --changed per stage, --summary at launch.
  full     any high-risk flag (payments, auth/accounts, regulated
           or health/financial data, checkout), >=3 surfaces,
           >20 pages, or backend+auth. Every stage pack (delta
           form), registers, gate.py per stage, detector --summary.

Routing is deterministic and conservative: unknown/high-risk never
routes lite. Human checkpoints and the selection rule apply at
every depth — lite shrinks context and artefacts, never the user's
pick or truthfulness floors.

Usage:
  depth_router.py route --pages 2 --languages 2 [--surfaces 1]
      [--risk payments,auth] [--new-identity] [--backend]
      [--brief "EN+AR landing, booking form"] [--json]
      [--census PROJECT/SKILL-CENSUS.json]
Census (KIT-081 A10): with --census the plan reads the skill census
— use-existing skills are pointers in packs (stage_load --census),
lite pack is delta-only, tokens saved reported. Depth never
re-carries a skill the agent already has.
  depth_router.py --fixtures
Exit 0 ok, 1 fixture fail, 2 usage.
"""
import json, re, sys
from pathlib import Path

HIGH_RISK = {"payments", "payment", "checkout", "ecommerce",
             "auth", "accounts", "login", "regulated", "health-data",
             "financial-data", "pii", "security", "zatca", "hipaa",
             "gdpr", "children"}
# Brief keywords that imply a high-risk flag even if --risk omitted.
BRIEF_RISK = [(r"\b(payment|checkout|pay online|e-?commerce|storefront)\b", "payments"),
              (r"\b(login|sign[- ]?up|user accounts?|authentication)\b", "auth"),
              (r"\b(patient|medical records?|health data)\b", "health-data"),
              (r"\b(bank|fintech|trading|insurance claims?)\b", "financial-data"),
              (r"\b(zatca|e-?invoic)", "zatca")]
BRIEF_IDENTITY = r"\b(new logo|logo design|rebrand|brand identity|identity system)\b"
BRIEF_BACKEND = r"\b(backend|api|database|dashboard|admin panel|booking system)\b"

PLANS = {
 "lite": {
  "packs": ["stage_load.py --lite-pack checks/lite-pack.md (ONE pack, read once)"],
  "artefacts": ["BRIEF-UPSCALED.md (thin brief)", "index.html", "ar/index.html (if AR)",
                "404.html + ar/404.html",
                "assets/tokens.css", "favicon.svg", "sitemap.xml",
                "robots.txt"],
  "checks": ["detector.py --edit <edited files>",
             "launch_check.py <site>", "copy_check.py <site>"],
  "registers": "none beyond the artefacts; unknowns labelled in-page",
 },
 "standard": {
  "packs": ["stage_load.py --pack-delta checks/packs --stages "
            "0-intake,3-copy,4-identity,5-design,6-code,7-assets,8-launch",
            "read 00-cache-prefix.md once, then only the current "
            "stage's delta"],
  "artefacts": ["per-stage artefacts from each delta pack",
                "OPTIONS.md at identity/design picks",
                "launch-essential site files (as lite, per page)"],
  "checks": ["detector.py --changed (per stage)",
             "gate.py <project> --stage <stage> at checkpoints",
             "detector.py <project> --summary + launch_check.py at launch"],
  "registers": "ROUTING.md + STAGES.md + FINDINGS.md (summary rows)",
 },
 "full": {
  "packs": ["stage_load.py --pack-delta checks/packs (all stages)",
            "read 00-cache-prefix.md once, then only the current "
            "stage's delta; drill to full skills/refs on need"],
  "artefacts": ["every stage artefact + registers",
                "specs/<cap>/spec.md for behaviour",
                "OPTIONS.md / FINDINGS.md / CHECKPOINT.md"],
  "checks": ["gate.py <project> --stage <stage> every stage",
             "detector.py <project> --summary (launch: --full on fail)",
             "launch_check.py + domain checkers for the risk flags"],
  "registers": "full: ROUTING/STAGES/FINDINGS/OPTIONS/CHECKPOINT",
 },
}
ESCALATE = ["scope grows past the routed size (pages/surfaces)",
            "a high-risk flag appears (payments/auth/regulated data)",
            "new logo/identity system or design options requested",
            "form needs a real backend, not a labelled endpoint hook",
            "same gate fails twice at lite/standard depth",
            "human asks for options/treatments (selection rule)"]


def census_summary(census):
    """{use_existing, pull_delta, tokens_saved} from a census dict
    or SKILL-CENSUS.json path; None when absent/unreadable."""
    if not census:
        return None
    if isinstance(census, (str, Path)):
        try:
            census = json.loads(Path(census).read_text())
        except (OSError, ValueError):
            return None
    decisions = census.get("decisions", []) if isinstance(census, dict) \
        else []
    return {
        "use_existing": [d["skill"] for d in decisions
                         if d.get("decision") == "use-existing"],
        "pull_delta": [d["skill"] for d in decisions
                       if d.get("decision") in ("pull-missing",
                                                "use-kit")],
        "tokens_saved": (census.get("tokens") or {})
        .get("saved_by_use_existing", 0)}


def route(pages=1, languages=2, surfaces=1, risks=(), new_identity=False,
          backend=False, brief="", census=None):
    risks = {r.strip().lower() for r in risks if r.strip()}
    low = brief.lower()
    for pat, flag in BRIEF_RISK:
        if re.search(pat, low):
            risks.add(flag)
    if re.search(BRIEF_IDENTITY, low):
        new_identity = True
    if re.search(BRIEF_BACKEND, low):
        backend = True
    reasons = []
    high = sorted(risks & HIGH_RISK)
    if high:
        depth = "full"; reasons.append(f"high-risk flag(s): {', '.join(high)}")
    elif surfaces >= 3 or pages > 20:
        depth = "full"
        reasons.append(f"scale: {surfaces} surfaces / {pages} pages")
    elif backend and surfaces >= 2:
        depth = "full"; reasons.append("backend + multiple surfaces")
    elif (pages <= 3 and surfaces <= 1 and languages <= 2
          and not backend and not new_identity):
        depth = "lite"
        reasons.append(f"small static job: {pages} page(s), "
                       f"{languages} language(s), 1 surface, "
                       "no backend/identity-system/high-risk")
    else:
        depth = "standard"
        why = []
        if pages > 3: why.append(f"{pages} pages")
        if surfaces > 1: why.append(f"{surfaces} surfaces")
        if languages > 2: why.append(f"{languages} languages")
        if backend: why.append("backend")
        if new_identity: why.append("new identity/logo")
        reasons.append("mid-size job: " + (", ".join(why) or "default"))
    plan = {k: (list(v) if isinstance(v, list) else v)
            for k, v in PLANS[depth].items()}
    summary = census_summary(census)
    if summary is not None:
        plan["packs"] = [p + " --census <project>/SKILL-CENSUS.json"
                         " (use-existing = pointer, delta only)"
                         if "stage_load.py" in p else p
                         for p in plan["packs"]]
        reasons.append(
            f"census: {len(summary['use_existing'])} use-existing "
            f"(pointer, ~{summary['tokens_saved']} tok saved), "
            f"pull delta {summary['pull_delta'] or '[]'}")
    else:
        plan["packs"] = plan["packs"] + [
            "census first: tools/skill_census.py <project> "
            "--stage <stage> --write, then packs with --census "
            "(use-existing bodies are never re-carried)"]
    return {"depth": depth, "reasons": reasons, "census": summary,
            "inputs": {"pages": pages, "languages": languages,
                       "surfaces": surfaces, "risks": sorted(risks),
                       "new_identity": new_identity, "backend": backend},
            "plan": plan, "escalate_if": ESCALATE}


def fixtures():
    cases = [
        ("small EN+AR landing = lite",
         route(pages=2, languages=2)["depth"] == "lite"),
        ("1 page EN = lite", route(pages=1, languages=1)["depth"] == "lite"),
        ("payments never lite",
         route(pages=1, risks=["payments"])["depth"] == "full"),
        ("brief checkout keyword = full",
         route(pages=1, brief="landing with online checkout")["depth"] == "full"),
        ("brief patient data = full",
         route(pages=2, brief="clinic site, patient records portal")["depth"] == "full"),
        ("new logo = standard",
         route(pages=2, new_identity=True)["depth"] == "standard"),
        ("8-page site = standard",
         route(pages=8)["depth"] == "standard"),
        ("backend 1 surface = standard",
         route(pages=3, backend=True)["depth"] == "standard"),
        ("3 surfaces = full", route(pages=5, surfaces=3)["depth"] == "full"),
        ("25 pages = full", route(pages=25)["depth"] == "full"),
        ("lite plan: one pack + detector --edit",
         "ONE pack" in route()["plan"]["packs"][0]
         and any("--edit" in c for c in route()["plan"]["checks"])),
        ("standard plan: cache-prefix + delta",
         any("pack-delta" in p for p in route(pages=8)["plan"]["packs"])),
        ("every depth keeps escalation triggers",
         all(route(pages=p)["escalate_if"] for p in (1, 8, 25))),
        ("census read: lite pack delta-only + tokens saved (A10)",
         route(pages=2, census={"decisions": [
             {"skill": "copywriting-voice",
              "decision": "use-existing"},
             {"skill": "figcraft-design",
              "decision": "pull-missing"}],
             "tokens": {"saved_by_use_existing": 900}})
         ["census"]["tokens_saved"] == 900
         and "--census" in route(pages=2, census={"decisions": []})
         ["plan"]["packs"][0]),
        ("no census: plan still orders census first",
         any("census first" in p
             for p in route(pages=2)["plan"]["packs"])),
    ]
    ok = True
    for name, passed in cases:
        print(f"{'ok  ' if passed else 'FAIL'} {name}"); ok = ok and passed
    print(f"depth_router fixtures: {sum(p for _, p in cases)}/{len(cases)} passed")
    return 0 if ok else 1


def main(a):
    if "--fixtures" in a:
        return fixtures()
    if not a or a[0] != "route":
        print(__doc__); return 0 if a and a[0] in ("-h", "--help") else 2
    def v(k, d):
        return a[a.index(k) + 1] if k in a else d
    r = route(pages=int(v("--pages", 1)), languages=int(v("--languages", 2)),
              surfaces=int(v("--surfaces", 1)),
              risks=v("--risk", "").split(","),
              new_identity="--new-identity" in a,
              backend="--backend" in a, brief=v("--brief", ""),
              census=v("--census", None))
    if "--json" in a:
        print(json.dumps(r, indent=1))
    else:
        print(f"depth: {r['depth']} ({'; '.join(r['reasons'])})")
        for k in ("packs", "artefacts", "checks"):
            print(f"{k}:")
            for item in r["plan"][k]:
                print(f"  - {item}")
        print(f"registers: {r['plan']['registers']}")
        print("escalate if: " + "; ".join(r["escalate_if"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
