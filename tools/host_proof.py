#!/usr/bin/env python3
"""One-command cold-path host proof -> HOST-PROOF.md.

Gap this fills (2026-12-21 cold simulation): proof_dist.py host-proof
runs sums/doctor/detector/install-dry-run/UI+upgrade fixtures, but not
the actual cold sequence a new host lives: unzip-alone, in-zip
SHA256SUMS, upgrade a copied live folder with the candidate's own
kit-upgrade.py, real install, MCP stdio initialize+agent_folders+
inspect_ui, Kit UI HTTP pick roundtrip, harness-config parsing, or a
free-disk preflight (FigCraft tarball ~138MB + extracted ~301MB:
a 512MB tmpfs fills mid-install and tar fails obscurely).

Usage:
  host_proof.py [--root DIR] [--out HOST-PROOF.md] [--quick]
                [--session-mcp-roots DIR] [--session-fingerprint HEX]
  host_proof.py --cold ZIP --work DIR [--install] [--out FILE]
      unzip ZIP alone into DIR/candidate, verify SHA256SUMS, build a
      regressed copy as DIR/live (managed file edited+deleted,
      projects/ + local file added), upgrade it with the candidate's
      kit-upgrade.py, assert preservation/restore, then proof DIR/live.
      --install also runs ./install.sh --profile=core in DIR/live
      (network, ~150s, needs >=600MB free on that filesystem).
  host_proof.py --fixtures

Verdict: PASS only if every step passes AND in-session MCP roots +
fingerprint were supplied from a real restarted session. Stdio
handshake alone is labelled CLI-ONLY and verdict stays HOST-PENDING
(exit 3). Any step failure: FAIL (exit 1). Never auto-closes human
picks (licence/publish/Arabic review/design options).
"""
import argparse, hashlib, json, os, platform, re, shutil, subprocess
import sys, time, urllib.error, urllib.request
from pathlib import Path
from urllib.parse import urlencode

MIN_FREE_MB = 600  # tarball 138 + extracted 301 + kit/vendor headroom


def run(cmd, cwd, timeout=180):
    t = time.time()
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                           timeout=timeout)
        out = (p.stdout + p.stderr).strip()
        return p.returncode, round(time.time() - t, 2), out
    except Exception as e:  # timeout / missing binary: evidence, not crash
        return None, round(time.time() - t, 2), repr(e)


class Proof:
    def __init__(self):
        self.steps = []  # (name, ok|None, secs, evidence)

    def add(self, name, ok, secs, evidence):
        ev = " ".join(str(evidence).split())[:300]
        self.steps.append((name, ok, secs, ev))
        mark = "PASS" if ok else ("PENDING" if ok is None else "FAIL")
        print(f"[{mark}] {name} ({secs}s) {ev[:160]}")

    def cmd(self, name, cmd, cwd, timeout=180, ok_rc=(0,)):
        rc, secs, out = run(cmd, cwd, timeout)
        self.add(name, rc in ok_rc, secs, f"rc={rc} {out[-240:]}")
        return rc, out


def disk_step(pr, path, required=True):
    free = shutil.disk_usage(path).free // (1024 * 1024)
    ok = free >= MIN_FREE_MB
    pr.add("disk-preflight", ok if required else (True if ok else None), 0,
           f"{free}MB free on {path} (need >={MIN_FREE_MB}MB for "
           "FigCraft download+extract; small tmpfs fills mid-install)")


def harness_step(pr, root):
    checks = [(".mcp.json", "json"), (".cursor/mcp.json", "json"),
              (".gemini/settings.json", "json"), ("opencode.json", "json"),
              ("harness.json", "json"), (".claude/settings.json", "json"),
              (".grok/config.toml", "toml"), (".codex/config.toml", "toml")]
    bad = []
    for rel, kind in checks:
        p = root / rel
        if not p.exists():
            bad.append(f"{rel} missing"); continue
        try:
            if kind == "json":
                json.loads(p.read_text())
            else:
                import tomllib
                tomllib.loads(p.read_text())
        except Exception as e:
            bad.append(f"{rel}: {e}")
    pr.add("harness-configs-parse", not bad, 0,
           "Grok/Claude/Cursor/Codex/Gemini/OpenCode configs parse"
           if not bad else "; ".join(bad))


def mcp_step(pr, root):
    """Stdio initialize + tools/list + agent_folders + inspect_ui."""
    t = time.time()
    cli = root / "figcraft/bin/figcraft-cli"
    if not cli.exists():
        pr.add("figcraft-mcp-stdio", False, 0,
               "figcraft/bin/figcraft-cli missing — run install first")
        return None
    try:
        p = subprocess.Popen(["bash", "tools/figcraft-mcp.sh"], cwd=root,
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, text=True)
        def send(o):
            p.stdin.write(json.dumps(o) + "\n"); p.stdin.flush()
        def recv():
            return json.loads(p.stdout.readline())
        send({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
            "protocolVersion": "2024-11-05", "capabilities": {},
            "clientInfo": {"name": "host-proof", "version": "0"}}})
        server = recv()["result"]["serverInfo"]
        send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        send({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
        tools = [x["name"] for x in recv()["result"]["tools"]]
        roots = None
        for i, name in ((3, "agent_folders"), (4, "inspect_ui")):
            send({"jsonrpc": "2.0", "id": i, "method": "tools/call",
                  "params": {"name": name, "arguments": {}}})
            r = recv()
            assert not r["result"].get("isError"), (name, r)
            if name == "agent_folders":
                roots = json.loads(r["result"]["content"][0]["text"])
        p.kill()
        ok = (str(root) in roots["roots"]["read"]
              and "inspect_ui" in tools)
        pr.add("figcraft-mcp-stdio", ok, round(time.time() - t, 2),
               f"{server.get('name')} {server.get('version')}, "
               f"{len(tools)} tools, agent_folders read={roots['roots']['read']}, "
               "inspect_ui ok (CLI-ONLY: not in-session proof)")
        return roots
    except Exception as e:
        pr.add("figcraft-mcp-stdio", False, round(time.time() - t, 2), repr(e))
        return None


def kit_ui_step(pr, root):
    """Real HTTP GET + pick POST against an in-process server.

    In-process because some runtimes redact the printed token URL;
    the HTTP roundtrip, journal and ui-picks.json are still real.
    Uses a throwaway .host-proof-probe/ (outside projects/, so it cannot trip the options gate; removed after).
    """
    t = time.time()
    proj = root / ".host-proof-probe"
    try:
        (proj / "design").mkdir(parents=True, exist_ok=True)
        (proj / "design/c1.png").write_bytes(b"\x89PNG")
        (proj / "OPTIONS.md").write_text(
            "status: awaiting-pick\nshown: yes\n"
            "recommendation: Option 1 (recommendation only)\n\n"
            "## Color options\n| # | name | hex | image |\n|---|---|---|---|\n"
            "| 1 | Olive | #556B2F | design/c1.png |\n"
            "| 2 | Teal | #008080 | design/c1.png |\n\n"
            "## Design options\n| # | name | image |\n|---|---|---|\n"
            "| 1 | Split | design/c1.png |\n")
        sys.path.insert(0, str(root / "tools"))
        cwd = os.getcwd(); os.chdir(root)
        try:
            import kit_ui, threading
            srv = kit_ui.serve(proj, idle=60)
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            base = f"http://127.0.0.1:{srv.server_address[1]}"
            tok = srv.token
            class NoRedir(urllib.request.HTTPRedirectHandler):
                def redirect_request(self, *a, **k): return None
            op = urllib.request.build_opener(NoRedir)
            def req(u, data=None):
                try:
                    r = op.open(u, data=urlencode(data).encode() if data else None,
                                timeout=5)
                    return r.status, dict(r.headers), r.read().decode()
                except urllib.error.HTTPError as e:
                    return e.code, dict(e.headers), e.read().decode()
            code, _, page = req(f"{base}/?token={tok}")
            assert code == 200 and "Olive" in page, code
            code, _, st = req(f"{base}/state?token={tok}")
            sj = json.loads(st)
            sid = re.search(r'name="submit_id" value="([0-9a-f]+)"', page).group(1)
            code, hdrs, _ = req(f"{base}/pick?token={tok}", dict(
                colors="2", design="1", notes="host proof",
                options_sha=sj["options_sha"], lang="en", submit_id=sid))
            assert code == 303, code
            picks = json.loads((proj / "ui-picks.json").read_text())
            assert picks["complete"] and picks["picks"] == {"colors": "2", "design": "1"}
            srv.shutdown()
        finally:
            os.chdir(cwd)
        shutil.rmtree(proj, ignore_errors=True)
        pr.add("kit-ui-pick-roundtrip", True, round(time.time() - t, 2),
               "GET 200 + /state + POST pick 303 + ui-picks.json complete "
               "(probe .host-proof-probe/, removed after)")
    except Exception as e:
        pr.add("kit-ui-pick-roundtrip", False, round(time.time() - t, 2), repr(e))


def proof_root(pr, root, quick, session_roots, session_fp):
    disk_step(pr, root, required=not (root / 'figcraft/bin/figcraft-cli').exists())
    if (root / "SHA256SUMS.txt").exists():
        pr.cmd("content-sums", ["sha256sum", "-c", "SHA256SUMS.txt"], root)
    else:
        pr.add("content-sums", None, 0, "no SHA256SUMS.txt (git checkout?)")
    harness_step(pr, root)
    doctor = ["python3", "tools/agent_doctor.py", "--json"]
    if session_roots:
        doctor += ["--session-mcp-roots", session_roots]
    if session_fp:
        doctor += ["--session-fingerprint", session_fp]
    rc, out = pr.cmd("agent-doctor", doctor, root, timeout=120)
    try:
        d = json.loads(out[out.index("{"):])
        pr.steps[-1] = ("agent-doctor", rc == 0, pr.steps[-1][2],
                        f"verdict={d.get('verdict')} floors={d.get('floors')}")
    except Exception:
        pass
    if not quick:
        pr.cmd("detector-summary",
               ["python3", "tools/detector.py", "--summary", "."], root,
               timeout=300)
    mcp_step(pr, root)
    kit_ui_step(pr, root)
    pr.cmd("install-dry-run", ["./install.sh", "--profile=core", "--dry-run"],
           root, timeout=120)


def cold(pr, zip_path, work, do_install):
    work.mkdir(parents=True, exist_ok=True)
    disk_step(pr, work, required=do_install)
    digest = hashlib.sha256(Path(zip_path).read_bytes()).hexdigest()
    pr.add("zip-sha256", True, 0,
           f"{digest} (computed locally: simulation only — origin proof "
           "needs the out-of-band hash from the download page)")
    cand_dir = work / "candidate"
    pr.cmd("unzip-alone", ["unzip", "-q", "-o", str(zip_path), "-d",
                           str(cand_dir)], work)
    roots = [p for p in cand_dir.iterdir() if p.is_dir()]
    cand = roots[0] if len(roots) == 1 else cand_dir
    pr.cmd("in-zip-sha256sums", ["sha256sum", "-c", "SHA256SUMS.txt"], cand)
    live = work / "live"
    if live.exists():
        shutil.rmtree(live)
    shutil.copytree(cand, live)
    (live / "AGENTS.md").write_text(
        (live / "AGENTS.md").read_text() + "\nOLD-REGRESSION-MARKER\n")
    (live / "projects/keepme").mkdir(parents=True, exist_ok=True)
    (live / "projects/keepme/keep.txt").write_text("preserve-me\n")
    (live / "LOCAL-NOTE.txt").write_text("local\n")
    victim = live / "references/arabic.md"
    if victim.exists():
        victim.unlink()
    for name, extra in (("upgrade-check", ["check"]),
                        ("upgrade-apply-dry", ["apply", "--dry-run"]),
                        ("upgrade-apply", ["apply"])):
        pr.cmd(name, ["python3", "kit-upgrade.py"] + extra[:1] +
               ["--archive", str(zip_path), "--sha256", digest,
                "--target", str(live)] + extra[1:], cand)
    ok = ((live / "projects/keepme/keep.txt").read_text() == "preserve-me\n"
          and (live / "LOCAL-NOTE.txt").exists()
          and "OLD-REGRESSION-MARKER" not in (live / "AGENTS.md").read_text()
          and victim.exists()
          and (live / ".kit-backup").is_dir())
    pr.add("upgrade-preserves-and-restores", ok, 0,
           "projects/ + local file preserved, managed edit reverted, "
           "deleted managed file restored, .kit-backup/ written")
    if do_install:
        pr.cmd("install-core-real", ["./install.sh", "--profile=core"],
               live, timeout=600)
        pr.cmd("figcraft-version", ["./figcraft/bin/figcraft-cli", "--version"],
               live, timeout=60)
    return live


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=".")
    ap.add_argument("--out", default="HOST-PROOF.md")
    ap.add_argument("--quick", action="store_true", help="skip detector")
    ap.add_argument("--cold", metavar="ZIP")
    ap.add_argument("--work", default="/tmp/kit-host-proof")
    ap.add_argument("--install", action="store_true",
                    help="with --cold: real install --profile=core")
    ap.add_argument("--session-mcp-roots")
    ap.add_argument("--session-fingerprint")
    ap.add_argument("--fixtures", action="store_true")
    a = ap.parse_args()
    if a.fixtures:
        pr = Proof(); harness_step(pr, Path(__file__).resolve().parent.parent)
        assert pr.steps and pr.steps[0][1], pr.steps
        print("host_proof fixtures: 1/1 passed (harness parse on kit root; "
              "full sequence is the proof itself)")
        return 0
    pr = Proof()
    if a.cold:
        root = cold(pr, Path(a.cold).resolve(), Path(a.work).resolve(),
                    a.install)
    else:
        root = Path(a.root).resolve()
    proof_root(pr, root, a.quick, a.session_mcp_roots, a.session_fingerprint)
    failed = [s for s in pr.steps if s[1] is False]
    pending = [s for s in pr.steps if s[1] is None]
    in_session = bool(a.session_mcp_roots and a.session_fingerprint)
    if failed:
        verdict, rc = "FAIL", 1
    elif pending or not in_session:
        verdict, rc = "HOST-PENDING", 3
    else:
        verdict, rc = "PASS", 0
    lines = [f"# HOST-PROOF {time.strftime('%Y-%m-%d')}", "",
             f"verdict: {verdict}",
             f"platform: {platform.platform()} python {platform.python_version()}",
             f"root: {root}", "", "## Steps"]
    for name, ok, secs, ev in pr.steps:
        mark = "PASS" if ok else ("PENDING" if ok is None else "FAIL")
        lines.append(f"- {mark} {name} ({secs}s): {ev}")
    lines += ["", "## Unverified / human",
              "- in-session FigCraft MCP after restart in this root"
              + (" (supplied)" if in_session else " — NOT supplied; stdio "
                 "handshake does not prove the live session"),
              "- macOS GUI / DMG install (environment-dependent)",
              "- licence, publish go-ahead, Arabic native review, "
              "design picks: human, never auto-closed", ""]
    Path(a.out).write_text("\n".join(lines))
    print(f"wrote {a.out} verdict={verdict} "
          f"({sum(1 for s in pr.steps if s[1])}/{len(pr.steps)} pass)")
    return rc


if __name__ == "__main__":
    sys.exit(main())
