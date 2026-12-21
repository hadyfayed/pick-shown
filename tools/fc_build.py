#!/usr/bin/env python3
"""Quiet FigCraft build: run a command script, print almost nothing.

  fc_build.py SCRIPT --out file.figcraft [--export DIR] [--sheet PNG]
              [--cli PATH] [--log PATH]

Runs `figcraft-cli run SCRIPT --out file.figcraft` capturing all output;
per-step JSON (array or JSON-lines, whichever the CLI emits) is saved to
checks/fc-run.json when ./checks exists, else /tmp/fc-run-<script>.json
(--log overrides). Stdout is only: exit code, node count if discoverable
(from the script's node.create trees), export/sheet paths, and the first
failure. Export goes through sibling tools/fc_ops.py when it is present
and the built file is a real .figcraft (zip with document.json);
otherwise the CLI's own `export --help` is probed and a file-level
export is attempted only if the help advertises one (--out-dir/--all) —
node-id-only export without fc_ops fails closed. Missing CLI fails
closed (exit 2) with an install hint; nothing is downloaded.
CLI resolution: --cli, $FIGCRAFT_CLI, figcraft-cli on PATH, sandbox
install path. Stdlib only. --fixtures runs self-tests with a fake CLI.
"""
import argparse, json, os, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
INSTALL_HINT = ("figcraft-cli not found — install FigCraft (kit default "
                "0.21.0; run the kit install.sh / get.sh on the host), put "
                "figcraft-cli on PATH, or pass --cli PATH / set "
                "$FIGCRAFT_CLI. Nothing was built (UNVERIFIED).")


def resolve_cli(cli=None):
    p = cli or os.environ.get("FIGCRAFT_CLI") or shutil.which("figcraft-cli")
    if p:
        return p if (shutil.which(p) or Path(p).exists()) else None
    cand = Path.home() / "workspace/figcraft/install/bin/figcraft-cli"
    return str(cand) if cand.exists() else None


def count_nodes(script):
    def walk(n):
        return 1 + sum(walk(c) for c in n.get("children") or [])
    total = 0
    for step in script if isinstance(script, list) else []:
        if isinstance(step, dict) and step.get("command") == "node.create" \
                and isinstance(step.get("params"), dict):
            total += walk(step["params"])
    return total or None


def parse_steps(stdout):
    """Per-step results from CLI stdout: JSON array, JSON object, or
    JSON-lines; unparseable lines kept as {'raw': line}."""
    text = (stdout or "").strip()
    if not text:
        return []
    try:
        data = json.loads(text)
        return data if isinstance(data, list) else [data]
    except ValueError:
        pass
    steps = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            steps.append(json.loads(line))
        except ValueError:
            steps.append({"raw": line})
    return steps


def first_failure(steps, returncode, stderr):
    for i, s in enumerate(steps):
        if isinstance(s, dict) and (s.get("ok") is False
                                    or s.get("error")
                                    or str(s.get("status", "")).lower()
                                    in ("error", "failed", "failure")):
            msg = s.get("error") or s.get("message") or json.dumps(s)[:300]
            return f"step {i}: {msg}"
    if returncode != 0:
        tail = [l for l in (stderr or "").splitlines() if l.strip()]
        if not tail:
            tail = [str(s.get("raw")) for s in steps
                    if isinstance(s, dict) and s.get("raw")]
        return tail[-1][:300] if tail else f"cli exited {returncode}"
    return None


def default_log(script):
    if Path("checks").is_dir():
        return Path("checks/fc-run.json")
    return Path(tempfile.gettempdir()) / f"fc-run-{Path(script).stem}.json"


def is_figcraft(path):
    try:
        with zipfile.ZipFile(path) as z:
            return "document.json" in z.namelist()
    except Exception:
        return False


def export(cli, built, export_dir, sheet):
    """(paths, sheet_path, error). fc_ops first, else CLI help probe."""
    target_dir = Path(export_dir) if export_dir else \
        Path(tempfile.mkdtemp(prefix="fc-export-"))
    target_dir.mkdir(parents=True, exist_ok=True)
    before = {p for p in target_dir.rglob("*") if p.is_file()}
    fc_ops = HERE / "fc_ops.py"
    if fc_ops.exists() and is_figcraft(built):
        cmd = [sys.executable, str(fc_ops), "export", str(built),
               "--out-dir", str(target_dir), "--cli", cli]
        if sheet:
            cmd.append("--contact-sheet")
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
        if r.returncode != 0:
            tail = (r.stderr or r.stdout).strip().splitlines()
            return [], None, "fc_ops export failed: " + \
                (tail[-1][:300] if tail else f"exit {r.returncode}")
    else:
        probe = subprocess.run([cli, "export", "--help"],
                               capture_output=True, text=True, timeout=60)
        help_text = probe.stdout + probe.stderr
        if "--out-dir" not in help_text and "--all" not in help_text:
            return [], None, ("export UNVERIFIED: fc_ops unavailable for "
                              "this file and figcraft-cli export is "
                              "node-id-only (see `figcraft-cli export "
                              "--help`); no frames exported")
        cmd = [cli, "export", str(built), "--out-dir", str(target_dir)]
        if "--all" in help_text:
            cmd.append("--all")
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
        if r.returncode != 0:
            tail = (r.stderr or r.stdout).strip().splitlines()
            return [], None, "cli export failed: " + \
                (tail[-1][:300] if tail else f"exit {r.returncode}")
    made = sorted(p for p in target_dir.rglob("*")
                  if p.is_file() and p not in before)
    sheet_path = None
    if sheet:
        src = target_dir / "contact-sheet.png"
        if not src.exists():  # single-frame export: that PNG is the sheet
            pngs = [p for p in made if p.suffix == ".png"]
            src = pngs[0] if len(pngs) == 1 else None
        if src is None:
            return [str(p) for p in made], None, \
                "sheet UNVERIFIED: export produced no contact-sheet.png"
        Path(sheet).parent.mkdir(parents=True, exist_ok=True)
        if Path(sheet).resolve() != src.resolve():
            shutil.copyfile(src, sheet)
        sheet_path = str(sheet)
    paths = [str(p) for p in made] if export_dir else []
    return paths, sheet_path, None


def run(script, out, cli=None, export_dir=None, sheet=None, log=None):
    script, out = Path(script), Path(out)
    if not script.exists():
        print("exit: 2")
        print(f"failure: script not found: {script}")
        return 2
    try:
        script_data = json.loads(script.read_text())
    except ValueError as e:
        print("exit: 2")
        print(f"failure: script is not JSON: {e}")
        return 2
    resolved = resolve_cli(cli)
    if not resolved:
        print("exit: 2")
        print(f"failure: {INSTALL_HINT}")
        return 2
    out.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([resolved, "run", str(script), "--out", str(out)],
                       capture_output=True, text=True, timeout=900)
    steps = parse_steps(r.stdout)
    failure = first_failure(steps, r.returncode, r.stderr)
    log_path = Path(log) if log else default_log(script)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(json.dumps(
        {"cli": resolved, "script": str(script), "out": str(out),
         "exit": r.returncode, "steps": steps,
         "stderr_tail": (r.stderr or "")[-2000:]}, indent=1))
    print(f"exit: {r.returncode}")
    nodes = count_nodes(script_data)
    if nodes is not None:
        print(f"nodes: {nodes}")
    if failure or r.returncode != 0:
        print(f"failure: {failure or 'cli exited ' + str(r.returncode)}"
              f" (log: {log_path})")
        return r.returncode or 1
    if export_dir or sheet:
        paths, sheet_path, err = export(resolved, out, export_dir, sheet)
        for p in paths:
            print(f"export: {p}")
        if sheet_path:
            print(f"sheet: {sheet_path}")
        if err:
            print(f"failure: {err} (log: {log_path})")
            return 2
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("script", nargs="?", help="FigCraft command script JSON")
    ap.add_argument("--out", help="output .figcraft file")
    ap.add_argument("--export", metavar="DIR", help="export frames to DIR")
    ap.add_argument("--sheet", metavar="PNG", help="contact sheet PNG path")
    ap.add_argument("--cli", help="figcraft-cli path")
    ap.add_argument("--log", help="per-step JSON log (default checks/"
                                  "fc-run.json or /tmp/fc-run-<script>.json)")
    ap.add_argument("--fixtures", action="store_true")
    a = ap.parse_args(argv)
    if a.fixtures:
        return fixtures()
    if not a.script or not a.out:
        ap.error("SCRIPT and --out are required")
    return run(a.script, a.out, a.cli, a.export, a.sheet, a.log)


# ------------------------------------------------------------ fixtures
FAKE_CLI = '''#!/usr/bin/env python3
import json, os, sys
args = sys.argv[1:]
if args[:1] == ["run"]:
    script = json.load(open(args[1]))
    out = args[args.index("--out") + 1]
    if os.environ.get("FAKE_CLI_FAIL"):
        print(json.dumps({"ok": True, "command": "file.rename"}))
        print(json.dumps({"ok": False, "error": "boom at node.create"}))
        sys.exit(1)
    open(out, "wb").write(b"FAKEFIGCRAFT")
    for s in script:
        print(json.dumps({"ok": True, "command": s.get("command")}))
elif args[:1] == ["export"] and "--help" in args:
    print("usage: figcraft-cli export FILE --out-dir DIR --all")
elif args[:1] == ["export"]:
    d = args[args.index("--out-dir") + 1]
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "frame.png"), "wb").write(b"\\x89PNG fake")
    open(os.path.join(d, "contact-sheet.png"), "wb").write(b"\\x89PNG sheet")
else:
    sys.exit(3)
'''


def fixtures():
    import contextlib, io, stat
    cases = []
    script = [{"command": "file.rename", "params": {"name": "T"}},
              {"command": "node.create", "params": {
                  "type": "frame", "name": "F", "children": [
                      {"type": "text", "name": "t"},
                      {"type": "rectangle", "name": "r"}]}}]
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        fake = td / "figcraft-cli"
        fake.write_text(FAKE_CLI)
        fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
        (td / "script.json").write_text(json.dumps(script))

        def call(argv, env=None):
            buf, old = io.StringIO(), dict(os.environ)
            os.environ.update(env or {})
            try:
                with contextlib.redirect_stdout(buf):
                    rc = main(argv)
            finally:
                os.environ.clear(); os.environ.update(old)
            return rc, buf.getvalue()

        rc, out = call([str(td / "script.json"), "--out",
                        str(td / "a.figcraft"), "--cli", str(fake),
                        "--export", str(td / "exports"),
                        "--sheet", str(td / "sheet.png"),
                        "--log", str(td / "checks/fc-run.json")])
        log = json.loads((td / "checks/fc-run.json").read_text())
        cases.append(("fake cli build+export+sheet exit 0",
                      rc == 0 and (td / "a.figcraft").exists()
                      and (td / "exports/frame.png").exists()
                      and (td / "sheet.png").exists()))
        cases.append(("quiet: only exit/nodes/export/sheet lines",
                      '"ok"' not in out and "exit: 0" in out
                      and "nodes: 3" in out
                      and f"export: {td}/exports/frame.png" in out
                      and f"sheet: {td}/sheet.png" in out
                      and len(out.strip().splitlines()) <= 6))
        cases.append(("per-step JSON captured to log",
                      log["exit"] == 0 and len(log["steps"]) == 2
                      and all(s["ok"] for s in log["steps"])))
        rc, out = call([str(td / "script.json"), "--out",
                        str(td / "b.figcraft"), "--cli", str(fake),
                        "--log", str(td / "fail.json")],
                       env={"FAKE_CLI_FAIL": "1"})
        cases.append(("first failure reported, exit propagated",
                      rc == 1 and "failure: step 1: boom at node.create" in out))
        rc, out = call([str(td / "script.json"), "--out",
                        str(td / "c.figcraft"),
                        "--cli", str(td / "no-such-cli")])
        cases.append(("missing cli fails closed exit 2 + install hint",
                      rc == 2 and "figcraft-cli not found" in out
                      and "--cli" in out and not (td / "c.figcraft").exists()))
        rc, out = call([str(td / "missing.json"), "--out",
                        str(td / "d.figcraft"), "--cli", str(fake)])
        cases.append(("missing script exit 2", rc == 2
                      and "script not found" in out))
        cases.append(("node count + step parsing units",
                      count_nodes(script) == 3
                      and parse_steps('[{"ok":true}]') == [{"ok": True}]
                      and first_failure([{"ok": False, "error": "x"}], 0, "")
                      == "step 0: x"))
    ok = True
    for name, passed in cases:
        print(f"{'ok  ' if passed else 'FAIL'} {name}")
        ok = ok and passed
    print(f"fc_build fixtures: {sum(p for _, p in cases)}/{len(cases)} passed")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
