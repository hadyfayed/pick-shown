#!/usr/bin/env python3
"""Decide VectorCraft/PhotoCraft vs fallback by job criteria.

"Optional" (hady): the kit provides everything VC/PC need — pinned
fetch, skills, vc_ops/pc_ops, plugin source/build, fallbacks,
doctor/census evidence — and the AGENT decides per job whether to use
them. Optional = not in a default install profile, never "ask the
human at intake". When criteria below are met the agent may fetch
(pinned + SHA-256, tools/fetch-artcraft-apps.sh) and use the app
without asking, and records the decision in the project ROUTING.md.
The human still decides design picks (shown options) and budget/
licence acceptance; tool choice for a defined job is the agent's.

  artcraft_decide.py <job> [--json] [--offline] [--layered] [--exact]
                     [--input FILE] [--count N] [--root DIR]
  artcraft_decide.py list          job types + default route
  artcraft_decide.py --fixtures    self-test (no app, no network)

Jobs: trace, vector-illustration, pathfinder, svg-cleanup,
layered-raster, psd, masks, exact-recolour, composite, batch-raster,
mark, photo-retouch.
Output: use=vectorcraft|photocraft|fallback, why, availability
(env $VECTORCRAFT_CLI/$PHOTOCRAFT_CLI, kit apps/, PATH; --version pin
checked), fetch command when the chosen app is missing, fallback
tool, plugin status, and the provided-kit inventory. Exit 0 always
for a decided job (fallback/degraded is a decision, labelled);
2 = unknown job. This tool never downloads or runs app work itself.
Guide: references/artcraft-ops.md; skill: artcraft-production.
"""
import argparse, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

PIN = {"vectorcraft": "0.26.0", "photocraft": "0.24.6"}
KIT = Path(__file__).resolve().parent.parent

# job -> (default use, why, fallback tool, ops command, criteria note)
# "fallback" defaults are deliberate: exact/code work beats alpha apps.
JOBS = {
 "trace": ("vectorcraft",
   "live trace preset matrix + simplify, IoU-proven (mantis 0.987, cobra 0.996); keep trace live until by-colour expand",
   "vtracer if on PATH, else redraw palette-true tracer (figcraft-plugins/redraw); vc_ops trace fails closed labelled without either",
   "python3 tools/vc_ops.py trace IN... --out-dir DIR --presets 'Flat Logo,Auto Color'"),
 "vector-illustration": ("vectorcraft",
   "vector scene/path editing + SVG export is VC's job; FigCraft is screens/design system, not illustration paths",
   "hand-authored parametric SVG (svg-icon-logo discipline) + FigCraft for layout; vc_ops census/palette/export stdlib parts",
   "python3 tools/vc_ops.py census|palette|export ... (references/vc-commands.md for raw cmds)"),
 "pathfinder": ("vectorcraft",
   "boolean/Pathfinder ops on real paths need a vector engine; hand path math is error-prone",
   "parametric SVG construction that avoids booleans (svg-icon-logo); no guaranteed boolean engine in fallback — label UNVERIFIED if approximated",
   "references/vc-commands.md (Pathfinder ids) via vc_ops.py commands --filter pathfinder"),
 "svg-cleanup": ("vectorcraft",
   "raw trace/node-soup simplify+cleanup is a VC run (select.all + cleanUp + simplify ~50)",
   "tools/vc_ops.py simplify --no-app (stdlib cleanup) + census/palette/recolour — enough for already-clean SVG",
   "python3 tools/vc_ops.py simplify IN --out OUT --level 50"),
 "layered-raster": ("photocraft",
   "layers/adjustment layers must stay editable/shared; PIL flattens truth away",
   "PIL via tools/pc_ops.py composite/fit/export (flattened output only, labelled)",
   "python3 tools/pc_ops.py census|composite|export ... (references/pc-commands.md)"),
 "psd": ("photocraft",
   "PSD layer truth/round-trip only via pinned PC info/convert; composite-only reading hides layers",
   "tools/pc_ops.py census reports composite-only layers=UNVERIFIED; flatten/recolour refuse (fail-closed) without PC",
   "python3 tools/pc_ops.py census FILE.psd"),
 "masks": ("photocraft",
   "editable masks/selections are layered-raster work; code masks are one-shot and uneditable",
   "PIL alpha-mask code via tools/pc_ops.py composite (flat result, labelled)",
   "references/pc-commands.md (mask ids) via pc_ops.py commands --filter mask"),
 "exact-recolour": ("fallback",
   "exact brand hex is code work: PIL/SVG exact-hex recolour is primary; PC hue replaceColor shifts hexes (proven) — app not wanted even when present",
   "tools/pc_ops.py recolour (PIL exact, counts) / tools/vc_ops.py recolour (SVG exact); pc-exact-recolour plugin only inside a PC document",
   "python3 tools/pc_ops.py recolour IN... --map '#A=#B' --out-dir DIR"),
 "composite": ("fallback",
   "flat composite (OG/banner) is deterministic PIL work via pc_ops; PC only when layers must stay editable (--layered)",
   "tools/pc_ops.py composite/fit (PIL, manifest+cache)",
   "python3 tools/pc_ops.py composite --bg IMG --fg IMG --out OUT --size 1200x630"),
 "batch-raster": ("fallback",
   "batch fit/export/OG/favicon is pc_ops PIL work, one cached call; PC only for layered/PSD inputs (--layered or .psd/.pcraft input)",
   "tools/pc_ops.py fit|export|sheet (PIL, manifest+cache)",
   "python3 tools/pc_ops.py export IN... --out-dir DIR --formats png,webp"),
 "mark": ("fallback",
   "marks are parametric own-geometry (svg-icon-logo + logo-design); VC enters only for trace/cleanup sub-jobs (job=trace/svg-cleanup), never generated geometry; human picks from shown options",
   "svg-icon-logo parametric SVG + tools/vc_ops.py census|ladder|diff (stdlib parts) + mark_sheet.py",
   "python3 tools/vc_ops.py ladder IN --out-dir DIR"),
 "photo-retouch": ("photocraft",
   "retouch/adjustment-layer work on photos is PC's job; PIL edits are destructive one-shots",
   "PIL code adjustments via tools/pc_ops.py (flat, labelled, limited)",
   "references/pc-commands.md via pc_ops.py commands --filter <op>"),
}
LAYERED_UPGRADE = {"composite", "batch-raster"}  # --layered/psd -> photocraft

def find_cli(app, root, environ=None, which=shutil.which):
    """(path, source). Order mirrors vc_ops: env, kit apps/, PATH."""
    env = (environ if environ is not None else os.environ).get(app.upper() + "_CLI")
    if env:
        return (env, "env") if os.path.exists(env) else (None, "env-missing")
    hits = sorted(root.glob(f"apps/{app}/**/{app}-cli")) + \
           sorted(root.glob(f"apps/{app}/**/{app}-cli.exe"))
    if hits:
        return str(hits[0]), "apps/"
    p = which(app + "-cli")
    return (p, "PATH") if p else (None, None)

def availability(app, root, environ=None, which=shutil.which, runner=None):
    cli, source = find_cli(app, root, environ, which)
    out = {"app": app, "pin": PIN[app], "cli": cli, "source": source,
           "present": bool(cli), "pinned": False, "version": None}
    if not cli:
        return out
    try:
        r = (runner or (lambda c: subprocess.run(c, capture_output=True,
             text=True, timeout=30)))([cli, "--version"])
        ver = (r.stdout + r.stderr).strip()
    except Exception as e:  # noqa: BLE001 - report, don't crash decision
        out["version"] = f"unusable: {e}"
        return out
    out["version"] = ver[:80]
    out["pinned"] = PIN[app] in ver
    return out

def plugin_status(root):
    """Registry truth: VC/PC plugins are build-required, never 'shipped'."""
    try:
        reg = json.loads((root / "plugins.json").read_text())["plugins"]
    except Exception:
        reg = []
    rows = []
    for p in reg:
        if p.get("host") in ("VectorCraft", "PhotoCraft"):
            rows.append({"id": p["id"], "host": p["host"],
                         "status": p["status"],
                         "binary": p["binary"],
                         "binary_present": (root / p["binary"]).exists(),
                         "install": p["install"]})
    return {"plugins": rows,
            "source": "plugins-vcpc/src (MIT, own geometry)",
            "source_present": (root / "plugins-vcpc/src").exists(),
            "build": "plugins-vcpc/build.sh (Rust + wasm32-unknown-unknown)",
            "build_present": (root / "plugins-vcpc/build.sh").exists(),
            "note": "build-required: build then host plugin install; GUI UNVERIFIED; headless test plugins-vcpc/test_headless.py"}

def provided(root):
    """Everything-needed inventory: agent never has to ask for setup."""
    def has(rel): return (root / rel).exists()
    vendor = "skills/artcraft-production/vendor/gokalpgecekusu"
    return {
      "pinned_fetch": {"path": "tools/fetch-artcraft-apps.sh",
        "present": has("tools/fetch-artcraft-apps.sh"),
        "note": "pinned versions + SHA-256 per platform into apps/ (gitignored); also ./install.sh --artcraft=<app>"},
      "skill": {"path": "skills/artcraft-production/SKILL.md",
        "present": has("skills/artcraft-production/SKILL.md"),
        "fetched_rules": vendor, "fetched_rules_present": has(vendor),
        "fetched_note": "gokalpgecekusu rules fetched at install (pinned, rules-only); absent here = not installed yet, wrapper overrides still apply"},
      "ops": {"vc_ops": has("tools/vc_ops.py"), "pc_ops": has("tools/pc_ops.py"),
        "note": "one quiet call per job, manifest+cache, labelled fallbacks, fixtures pass with no app"},
      "cheatsheets": {"vc": has("references/vc-commands.md"),
                      "pc": has("references/pc-commands.md")},
      "plugins": plugin_status(root),
      "evidence": {"doctor": "python3 tools/agent_doctor.py --harness <name>",
        "census": "python3 tools/skill_census.py <proj> --stage S --write",
        "decide": "python3 tools/artcraft_decide.py <job> --json",
        "note": "record decision+evidence in project ROUTING.md (artcraft-production row)"},
    }

def decide(job, root=KIT, offline=False, layered=False, exact=False,
           input_path=None, count=None, environ=None, which=shutil.which,
           runner=None):
    if job not in JOBS:
        raise ValueError(f"unknown job {job!r}; jobs: {', '.join(JOBS)}")
    use, why, fallback, ops = JOBS[job]
    ext = Path(input_path).suffix.lower() if input_path else ""
    if job in LAYERED_UPGRADE and (layered or ext in (".psd", ".psb", ".pcraft")):
        use = "photocraft"
        why = ("layers/PSD input must stay editable — PC is the layered "
               "truth; PIL fallback would flatten it")
    if exact and job in ("composite", "batch-raster", "photo-retouch"):
        use, why = "fallback", ("--exact: exact-hex/pixel work is PIL/code "
                                "primary; app hue ops shift hexes")
    avail = {a: availability(a, root, environ, which, runner) for a in PIN}
    fetch = None; fetch_app = None
    action, degraded = "use-fallback", False
    if use in PIN:
        a = avail[use]
        if a["present"] and a["pinned"]:
            action = "use-app"
        elif a["present"]:
            # Present but unpinned/unusable: fail-closed, do not fetch over it.
            action, degraded = "use-fallback", True
            why += (f"; {use}-cli present ({a['source']}) but version "
                    f"{a['version']!r} != pin {PIN[use]} — fail-closed to "
                    "fallback (--allow-unpinned only labelled, in vc/pc_ops)")
            use = "fallback"
        elif offline:
            action, degraded = "use-fallback", True
            why += f"; {use} absent and --offline: labelled fallback, fetch deferred"
            fetch_app = use
            fetch = f"./tools/fetch-artcraft-apps.sh --apps={use}"
            use = "fallback"
        else:
            action = "fetch-then-use"; fetch_app = use
            fetch = f"./tools/fetch-artcraft-apps.sh --apps={use}"
            why += ("; app absent — agent fetches pinned build without "
                    "asking (optional = not default-installed, not "
                    "human-gated), then re-runs this decision")
    return {
      "job": job, "use": use, "action": action, "degraded": degraded,
      "why": why, "ops_command": ops, "fallback_tool": fallback,
      "availability": avail, "fetch_command": fetch,
      "install_equivalent": (f"./install.sh --artcraft={fetch_app}"
                             if fetch_app else None),
      "count": count, "input": input_path,
      "human_decides": "design picks from shown options + budget/licence acceptance only; this tool choice is the agent's",
      "record_in": "ROUTING.md artcraft-production row: job, use, why, availability, fetch/fallback, evidence (ops manifest)",
      "provided": provided(root),
    }

def render(d):
    lines = [f"job={d['job']} use={d['use']} action={d['action']}"
             + (" DEGRADED" if d["degraded"] else ""),
             f"why: {d['why']}",
             f"ops: {d['ops_command']}",
             f"fallback: {d['fallback_tool']}"]
    for app, a in d["availability"].items():
        lines.append(f"{app}: pin={a['pin']} present={a['present']} "
                     f"source={a['source']} cli={a['cli']} "
                     f"pinned={a['pinned']} version={a['version']}")
    if d["fetch_command"]:
        lines.append(f"fetch (agent runs, no human pick needed): "
                     f"{d['fetch_command']}  # or {d['install_equivalent']}")
    pl = d["provided"]["plugins"]
    lines.append("plugins: " + "; ".join(
        f"{p['id']} {p['status']} binary_present={p['binary_present']}"
        for p in pl["plugins"]) + f"; build: {pl['build']}")
    lines.append(f"record: {d['record_in']}")
    lines.append(f"human decides: {d['human_decides']}")
    return "\n".join(lines)

def fixtures():
    cases = []
    def check(label, cond): cases.append((label, bool(cond)))
    with tempfile.TemporaryDirectory() as t:
        root = Path(t)
        # Minimal kit skeleton: provided-inventory + plugin registry.
        (root / "tools").mkdir(); (root / "references").mkdir()
        (root / "skills/artcraft-production").mkdir(parents=True)
        (root / "plugins-vcpc/src").mkdir(parents=True)
        for rel in ("tools/fetch-artcraft-apps.sh", "tools/vc_ops.py",
                    "tools/pc_ops.py", "references/vc-commands.md",
                    "references/pc-commands.md",
                    "skills/artcraft-production/SKILL.md",
                    "plugins-vcpc/build.sh"):
            (root / rel).write_text("x")
        (root / "plugins.json").write_text(json.dumps({"plugins": [
            {"id": "dev.esegments.mark-tools", "host": "VectorCraft",
             "status": "build-required",
             "binary": "plugins-vcpc/dist/vc-mark-tools.wasm",
             "install": "build.sh"}]}))
        noenv, nowhich = {}, lambda _n: None
        # Missing app, online: agent fetches, does not ask human.
        d = decide("trace", root, environ=noenv, which=nowhich)
        check("trace missing -> fetch-then-use vectorcraft",
              d["use"] == "vectorcraft" and d["action"] == "fetch-then-use"
              and d["fetch_command"].endswith("--apps=vectorcraft"))
        check("availability reports apps/env/PATH absence",
              d["availability"]["vectorcraft"]["present"] is False)
        # Missing app, offline: labelled degraded fallback.
        d = decide("psd", root, offline=True, environ=noenv, which=nowhich)
        check("psd offline -> degraded fallback, fetch deferred",
              d["use"] == "fallback" and d["degraded"]
              and "UNVERIFIED" in d["fallback_tool"] and d["fetch_command"])
        # Exact work: fallback even though job family is raster.
        d = decide("exact-recolour", root, environ=noenv, which=nowhich)
        check("exact-recolour -> fallback primary, no fetch",
              d["use"] == "fallback" and d["fetch_command"] is None)
        d = decide("mark", root, environ=noenv, which=nowhich)
        check("mark -> parametric fallback, human picks design",
              d["use"] == "fallback" and "human picks" in d["why"])
        # Layered upgrade + psd input upgrade.
        check("composite flat -> fallback",
              decide("composite", root, environ=noenv,
                     which=nowhich)["use"] == "fallback")
        check("composite --layered -> photocraft fetch",
              decide("composite", root, layered=True, environ=noenv,
                     which=nowhich)["use"] == "photocraft")
        check("batch-raster .psd input -> photocraft",
              decide("batch-raster", root, input_path="x.psd",
                     environ=noenv, which=nowhich)["use"] == "photocraft")
        check("--exact overrides photo-retouch to fallback",
              decide("photo-retouch", root, exact=True, environ=noenv,
                     which=nowhich)["use"] == "fallback")
        # Present pinned CLI via env: use-app, no fetch.
        fake = root / "vectorcraft-cli"; fake.write_text("#!/bin/sh\n")
        class R: stdout, stderr = "vectorcraft 0.26.0", ""
        d = decide("pathfinder", root,
                   environ={"VECTORCRAFT_CLI": str(fake)},
                   which=nowhich, runner=lambda c: R())
        check("pinned env CLI -> use-app",
              d["use"] == "vectorcraft" and d["action"] == "use-app"
              and d["availability"]["vectorcraft"]["source"] == "env"
              and d["fetch_command"] is None)
        # Present unpinned: fail-closed to fallback.
        class R2: stdout, stderr = "vectorcraft 9.9.9", ""
        d = decide("pathfinder", root,
                   environ={"VECTORCRAFT_CLI": str(fake)},
                   which=nowhich, runner=lambda c: R2())
        check("unpinned CLI -> fail-closed fallback",
              d["use"] == "fallback" and d["degraded"])
        # apps/ discovery + PATH discovery.
        appdir = root / "apps/photocraft/x"; appdir.mkdir(parents=True)
        (appdir / "photocraft-cli").write_text("x")
        check("apps/ discovery",
              find_cli("photocraft", root, {}, nowhich)[1] == "apps/")
        check("PATH discovery",
              find_cli("vectorcraft", root, {},
                       lambda n: "/usr/bin/" + n)[1] == "PATH")
        # Provided inventory + plugin status honest.
        d = decide("trace", root, environ=noenv, which=nowhich)
        check("provided inventory present flags",
              d["provided"]["pinned_fetch"]["present"]
              and d["provided"]["ops"]["vc_ops"]
              and d["provided"]["skill"]["fetched_rules_present"] is False)
        check("plugin build-required, binary absent labelled",
              d["provided"]["plugins"]["plugins"][0]["status"]
              == "build-required"
              and d["provided"]["plugins"]["plugins"][0]["binary_present"]
              is False)
        check("every job decides to a known use",
              all(decide(j, root, environ=noenv, which=nowhich)["use"]
                  in ("vectorcraft", "photocraft", "fallback")
                  for j in JOBS))
        try:
            decide("nope", root); check("unknown job raises", False)
        except ValueError:
            check("unknown job raises", True)
    failed = [l for l, ok in cases if not ok]
    for l, ok in cases:
        print(("PASS " if ok else "FAIL ") + l)
    print(f"fixtures {'PASS' if not failed else 'FAIL'} "
          f"{len(cases) - len(failed)}/{len(cases)} (no app required)")
    return 1 if failed else 0

def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Decide VectorCraft/PhotoCraft vs fallback by job "
                    "criteria (agent decides; optional = not default-"
                    "installed, everything needed is provided).")
    ap.add_argument("job", nargs="?",
                    help="job type, or 'list' (" + ", ".join(JOBS) + ")")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--fixtures", action="store_true")
    ap.add_argument("--offline", action="store_true",
                    help="cannot fetch: missing app -> labelled fallback")
    ap.add_argument("--layered", action="store_true",
                    help="layers must stay editable (composite/batch)")
    ap.add_argument("--exact", action="store_true",
                    help="exact hex/pixel work: code/PIL primary")
    ap.add_argument("--input", help="input file (extension informs route)")
    ap.add_argument("--count", type=int, help="batch size, recorded only")
    ap.add_argument("--root", default=str(KIT), help="kit root")
    a = ap.parse_args(argv)
    if a.fixtures:
        return fixtures()
    if not a.job or a.job == "list":
        for j, (use, why, _f, _o) in JOBS.items():
            print(f"{j:20s} default={use:12s} {why}")
        return 0
    try:
        d = decide(a.job, Path(a.root), offline=a.offline,
                   layered=a.layered, exact=a.exact,
                   input_path=a.input, count=a.count)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(json.dumps(d, indent=1) if a.json else render(d))
    return 0

if __name__ == "__main__":
    sys.exit(main())
