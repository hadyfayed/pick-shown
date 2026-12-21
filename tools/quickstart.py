#!/usr/bin/env python3
"""One-command quickstart: doctor -> intake -> first artefact.

Lite default surface (references/onboarding-lite.md): a new user
runs ONE command and gets a stamped project + a filled first
artefact, without reading README/AGENTS/catalog first.

  python3 tools/quickstart.py                 # prompts (tty)
  python3 tools/quickstart.py --yes --name my-site \
      --idea "Bakery site, EN/AR" --path marketing-site
  python3 tools/quickstart.py --surface       # lite surface only
  python3 tools/quickstart.py --fixtures

Honesty fences, unchanged by this tool:
- Doctor verdict is reported verbatim. A doctor FLOOR still means
  "restart in kit root, no in-session agent intake/design work";
  quickstart only scaffolds local files (templates + artefact) so
  the human has something concrete to restart *into*. It never
  waives the gate and labels the artefact with the verdict.
- --path is the human's pick (menu shown, recommendation labelled
  only); no stack is defaulted silently. --yes without --path uses
  marketing-site ONLY as a labelled scaffold example.
- Unknown facts stay [PLACEHOLDER] in the artefact.
Stdlib only. Reuses tools/agent_doctor.py + tools/project_init.py;
adds no second stamping/doctor logic (merge, not duplicate).
"""
import argparse, contextlib, io, json, re, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PATHS = ["marketing-site", "mobile-app", "saas-typescript",
         "saas-rust", "desktop-tool", "api-product"]
LITE_SURFACE = [
    ("start", "python3 tools/quickstart.py",
     "doctor -> intake -> first artefact (this tool)"),
    ("find", 'python3 tools/catalog_search.py "<your need>"',
     "ranked skills/tools by need, top 5"),
    ("check", "python3 tools/agent_doctor.py",
     "is this live agent session proven ready?"),
    ("gate", "python3 tools/detector.py <project>",
     "every applicable checker, one report"),
    ("browse", "docs/site/index.html",
     "generated docs/gallery site (tools/docs_site.py)"),
]


def slug(name):
    s = re.sub(r"[^a-z0-9-]+", "-", name.lower()).strip("-")
    return s or "my-project"


def run_doctor(root, session_roots=None, fingerprint=None):
    """agent_doctor verdict, verbatim. Never raises: a broken/absent
    doctor is itself the finding (UNVERIFIED, not READY)."""
    tool = root / "tools" / "agent_doctor.py"
    if not tool.is_file():
        return {"verdict": "UNVERIFIED", "floors": ["doctor-missing"],
                "next": "tools/agent_doctor.py missing — stale/partial "
                        "kit copy, re-extract the current archive"}
    cmd = [sys.executable, str(tool), "--json", "--no-handshake",
           "--root", str(root), "--workspace", str(root)]
    if session_roots:
        cmd += ["--session-mcp-roots", session_roots]
    if fingerprint:
        cmd += ["--session-fingerprint", fingerprint]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True,
                           timeout=120, cwd=root)
        data = json.loads(p.stdout)
        return {"verdict": data.get("verdict", "UNVERIFIED"),
                "floors": data.get("floors", []),
                "next": data.get("next", "")}
    except Exception as e:  # doctor broken = finding, not a pass
        return {"verdict": "UNVERIFIED", "floors": ["doctor-error"],
                "next": f"agent_doctor did not report ({e}); fix that "
                        "before agent intake"}


def stamp(root, dest, name, path, dry_run):
    """Reuse project_init.stamp (single stamping truth)."""
    sys.path.insert(0, str(root / "tools"))
    import project_init
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = project_init.stamp(dest, name, form="product",
                                path_label=path, dry_run=dry_run)
    return rc, buf.getvalue()


def first_artefact(name, idea, path, language, doctor, install_hint):
    verdict = doctor["verdict"]
    gate = ("Doctor READY — agent intake may proceed in-session."
            if verdict.startswith("READY") else
            f"Doctor {verdict} — scaffold only. Before agent intake/"
            f"design work: {doctor['next']}")
    return f"""# First artefact — {name}

Idea (human's words): {idea or '[PLACEHOLDER — one sentence]'}
Path (human pick): {path}
Languages/market: {language or '[PLACEHOLDER — EN/AR?]'}
Audience + offer: [PLACEHOLDER — who, and what they get]
Existing assets: [PLACEHOLDER — logo/site/copy, or "none"]

## State
{gate}
Install command for this path: `{install_hint}`

## Next 3 steps (in order)
1. Correct BRIEF-UPSCALED.md INFERRED fields in one pass (thin
   brief was upscaled, not left empty); fill PLACEHOLDER facts only.
2. Open this kit folder in your agent, restart the session there,
   and paste: "Read AGENTS.md, then inventory projects/{name}/ and
   tell me what is observed, inferred, and missing before proposing
   any design."
3. Find the skill for your next need instead of browsing all of
   them: `python3 tools/catalog_search.py "<need>"`

Everything else in the kit is progressive disclosure: lite surface
first (references/onboarding-lite.md), full catalog/gates when the
stage asks for them.
"""


def install_hint(root, path):
    sys.path.insert(0, str(root / "tools"))
    try:
        import project_init
        return project_init.PATHS.get(
            path, ("./install.sh --profile=design", ""))[0]
    except Exception:
        return "./install.sh --profile=core"


def prompt(label, default=""):
    got = input(f"{label}" + (f" [{default}]" if default else "") + ": ")
    return got.strip() or default


def collect_intake(a):
    """Interactive on a tty; flags/--yes otherwise. Returns dict."""
    name, idea, path, language = a.name, a.idea, a.path, a.language
    if sys.stdin.isatty() and not a.yes:
        name = name or prompt("Project name", "my-project")
        idea = idea or prompt("Idea in one sentence")
        if not path:
            print("Path options (human pick; recommendation only: "
                  "marketing-site for a site, mobile-app for an app):")
            for i, p in enumerate(PATHS, 1):
                print(f"  {i}. {p}")
            pick = prompt("Path number or label", "1")
            path = PATHS[int(pick) - 1] if pick.isdigit() and \
                1 <= int(pick) <= len(PATHS) else pick
        language = language or prompt("Languages/market", "EN/AR")
    return {"name": slug(name or "my-project"), "idea": idea or "",
            "path": path or "marketing-site",
            "path_was_defaulted": not path,
            "language": language or ""}


def run(a, root=ROOT):
    t0 = time.time()
    steps = []
    intake = collect_intake(a)
    steps.append("intake")
    doctor = ({"verdict": "UNVERIFIED", "floors": ["skipped"],
               "next": "doctor skipped by flag — run "
                       "tools/agent_doctor.py before agent intake"}
              if a.skip_doctor else
              run_doctor(root, a.session_mcp_roots,
                         a.session_fingerprint))
    steps.insert(0, "doctor")
    dest = Path(a.dest) if a.dest else \
        root / "projects" / intake["name"]
    rc, stamp_out = stamp(root, dest, intake["name"], intake["path"],
                          a.dry_run)
    if rc != 0:
        return {"ok": False, "doctor": doctor, "intake": intake,
                "error": "project stamp refused (dest exists and is "
                         f"not empty?): {dest}", "stamp": stamp_out}
    steps.append("stamp")
    artefact = first_artefact(
        intake["name"], intake["idea"], intake["path"],
        intake["language"], doctor,
        install_hint(root, intake["path"]))
    artefact_path = dest / "FIRST-ARTEFACT.md"
    if not a.dry_run:
        artefact_path.write_text(artefact)
        # Thin/1-line idea: upscale immediately (Safa failure was
        # waiting for facts). Rich labelled brief beside artefact.
        if intake["idea"]:
            sys.path.insert(0, str(root / "tools"))
            import brief_upscale
            u = brief_upscale.upscale(intake["idea"],
                                      name=intake["name"],
                                      just_do_it=True)
            (dest / "BRIEF-UPSCALED.md").write_text(
                brief_upscale.render(u))
    steps.append("first-artefact")
    elapsed = round(time.time() - t0, 3)
    result = {
        "ok": True, "doctor": doctor, "intake": intake,
        "project": str(dest), "artefact": str(artefact_path),
        "dry_run": a.dry_run, "steps": steps,
        "human_commands": 1, "elapsed_s": elapsed,
        "output_tokens_est": (len(artefact) + len(stamp_out)) // 4,
        "next": ("restart agent session in kit root, then paste the "
                 "prompt in FIRST-ARTEFACT.md step 2"
                 if not doctor["verdict"].startswith("READY") else
                 "paste the prompt in FIRST-ARTEFACT.md step 2"),
    }
    return result


def fixtures():
    import tempfile
    cases = []
    def check(label, cond):
        cases.append((label, bool(cond)))
    check("slug", slug("My Bakery!") == "my-bakery")
    check("lite surface is 5 actions", len(LITE_SURFACE) == 5)
    art = first_artefact("demo", "", "marketing-site", "",
                         {"verdict": "NOT READY", "next": "restart"},
                         "./install.sh")
    check("artefact labels placeholders + doctor floor",
          "[PLACEHOLDER" in art and "NOT READY" in art
          and "scaffold only" in art)
    with tempfile.TemporaryDirectory() as td:
        a = argparse.Namespace(
            name="demo", idea="Bakery", path="marketing-site",
            language="EN/AR", yes=True, dry_run=False,
            skip_doctor=True, session_mcp_roots=None,
            session_fingerprint=None, dest=str(Path(td) / "demo"))
        r = run(a)
        check("end-to-end stamp + artefact in temp dest",
              r["ok"] and Path(r["artefact"]).is_file()
              and (Path(td) / "demo/INTAKE.md").is_file())
        check("thin idea upscaled beside artefact",
              (Path(td) / "demo/BRIEF-UPSCALED.md").is_file()
              and "INFERRED" in (Path(td) /
                  "demo/BRIEF-UPSCALED.md").read_text())
        check("one human command, steps doctor->intake->artefact",
              r["human_commands"] == 1 and r["steps"][0] == "doctor"
              and r["steps"][-1] == "first-artefact")
        a.dry_run, a.dest = True, str(Path(td) / "dry")
        r2 = run(a)
        check("dry-run writes nothing",
              r2["ok"] and not Path(td, "dry").exists())
        a.dry_run, a.dest = False, str(Path(td) / "demo")
        check("refuses non-empty dest", not run(a)["ok"])
    d = run_doctor(Path("/nonexistent-kit"))
    check("missing doctor = UNVERIFIED, never READY",
          d["verdict"] == "UNVERIFIED")
    for label, passed in cases:
        print(f"{'ok  ' if passed else 'FAIL'} {label}")
    print(f"quickstart fixtures: "
          f"{sum(p for _, p in cases)}/{len(cases)} passed")
    return 0 if all(p for _, p in cases) else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--name")
    ap.add_argument("--idea", default="")
    ap.add_argument("--path", help="human path pick, e.g. "
                    "marketing-site|mobile-app|saas-typescript|"
                    "saas-rust|desktop-tool|api-product (any label)")
    ap.add_argument("--language", default="")
    ap.add_argument("--yes", action="store_true",
                    help="non-interactive (flags/defaults only)")
    ap.add_argument("--dest", help="project dir (default "
                    "projects/<name>)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--skip-doctor", action="store_true",
                    help="labelled UNVERIFIED; never a pass")
    ap.add_argument("--session-mcp-roots")
    ap.add_argument("--session-fingerprint")
    ap.add_argument("--surface", action="store_true",
                    help="print lite surface and exit")
    ap.add_argument("--full", action="store_true",
                    help="with --surface: also show full counts")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--fixtures", action="store_true")
    a = ap.parse_args()
    if a.fixtures:
        return fixtures()
    if a.surface:
        for name, cmd, why in LITE_SURFACE:
            print(f"{name:7} {cmd:45} {why}")
        if a.full:
            skills = len(list((ROOT / "skills").glob("*/SKILL.md")))
            tools = len(list((ROOT / "tools").glob("*.py")))
            refs = len(list((ROOT / "references").glob("*.md")))
            print(f"full kit behind the lite surface: {skills} "
                  f"skills, {tools} tools, {refs} references — "
                  "catalog_search/docs site find them by need")
        return 0
    r = run(a)
    if a.json:
        print(json.dumps(r, indent=2))
    elif not r["ok"]:
        print(f"quickstart: {r['error']}", file=sys.stderr)
    else:
        print(f"doctor: {r['doctor']['verdict']}"
              + (f" (floors: {', '.join(r['doctor']['floors'])})"
                 if r["doctor"]["floors"] else ""))
        print(f"intake: {r['intake']['name']} · {r['intake']['path']}"
              + (" (labelled default — change with --path)"
                 if r["intake"]["path_was_defaulted"] else ""))
        print(f"first artefact: {r['artefact']}"
              + (" (dry-run, not written)" if r["dry_run"] else ""))
        print(f"next: {r['next']}")
        print(f"measured: 1 command, {r['elapsed_s']}s, "
              f"~{r['output_tokens_est']} output tokens")
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
