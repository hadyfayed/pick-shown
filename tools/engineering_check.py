#!/usr/bin/env python3
"""Engineering gate: library-first, N+1, complexity, dependency hygiene.
Usage: engineering_check.py [--json] TARGET...  Exit 1 on Floor.
Mechanical signals only (references/engineering-principles.md);
SOLID/DRY/CLEAN/Big-O fitness stays reviewer judgement.
Escape: `engineering-allow: <rule> <reason>` on the flagged line."""
import json, re, sys, tempfile
from pathlib import Path

CODE = {".py", ".js", ".jsx", ".ts", ".tsx", ".go", ".rs", ".php", ".rb", ".java", ".kt", ".swift"}
SKIP = {".git", "node_modules", "vendor", "apps", "__pycache__", ".agents", ".claude", ".grok"}
QUERY = re.compile(r"(\.query\(|\.execute\(|\bfetch\(|findUnique\(|findFirst\(|findMany\(|get_object\(|objects\.(get|filter)\(|await\s+\w+\.(get|post|find)\()", re.I)
LOOP = re.compile(r"^\s*(for|while|foreach)\b|\.(forEach|map)\s*\(")
HANDROLL = re.compile(r"def\s+\w*(hash_password|encrypt|decrypt|sign_token|verify_token|sanitize_html)\w*\s*\(|function\s+\w*(hashPassword|encrypt|decrypt|signToken|verifyToken|sanitizeHtml)\w*\s*\(")
SWALLOW = re.compile(r"except\s*:\s*(pass)?\s*$|catch\s*(\([^)]*\))?\s*\{\s*\}")
TODO = re.compile(r"\b(TODO|FIXME)\b(?!\s*\(?\s*[\w@#-])")


def allowed(line, rule):
    m = re.search(r"engineering-allow:\s*(\S+)\s+(\S.*)", line)
    return bool(m and m.group(1) in (rule, "all") and len(m.group(2)) > 3)


def indent_of(line):
    return len(line) - len(line.lstrip())


def check_code(p):
    lines = p.read_text(errors="ignore").splitlines()
    out, loop_indent = [], None
    for i, line in enumerate(lines, 1):
        if loop_indent is not None and line.strip() and indent_of(line) <= loop_indent \
                and not re.match(r"\s*(else|elif|catch|finally)\b", line):
            loop_indent = None
        if LOOP.search(line) and "engineering-allow" not in line:
            loop_indent = indent_of(line)
        elif loop_indent is not None and QUERY.search(line) and not allowed(line, "n-plus-one"):
            out.append(("REFLEX", f"eng.n-plus-one query/fetch inside loop line {i}: batch/join/eager-load or engineering-allow with reason", str(p)))
            loop_indent = None  # one finding per loop
        if HANDROLL.search(line) and not allowed(line, "handroll"):
            out.append(("FLOOR", f"eng.handroll handrolled crypto/auth/sanitise line {i}: use maintained library/platform, never handroll", str(p)))
        if SWALLOW.search(line) and not allowed(line, "swallowed"):
            out.append(("REFLEX", f"eng.swallowed swallowed error line {i}: handle, log, or propagate", str(p)))
        if TODO.search(line) and ("#" in line or "//" in line) and "re.compile" not in line:
            out.append(("FINISH", f"eng.todo TODO/FIXME without owner/issue line {i}", str(p)))
    out += complexity(p, lines)
    return out


def complexity(p, lines):
    out, starts = [], []
    for i, line in enumerate(lines):
        m = re.match(r"(\s*)(def|function|func|fn)\s+(\w+)", line)
        if m:
            starts.append((i, indent_of(line), m.group(3)))
    for idx, (i, ind, name) in enumerate(starts):
        end = next((j for j in range(i + 1, len(lines))
                    if lines[j].strip() and indent_of(lines[j]) <= ind), len(lines))
        body = lines[i:end]
        branches = sum(len(re.findall(r"\b(if|elif|for|while|case|catch|&&|\|\|)\b", l)) for l in body)
        if len(body) > 200:
            out.append(("FLOOR", f"eng.complexity function {name} {len(body)} lines (>200): split by responsibility", str(p)))
        elif len(body) > 80:
            out.append(("REFLEX", f"eng.complexity function {name} {len(body)} lines (>80): consider splitting", str(p)))
        if branches > 25:
            out.append(("REFLEX", f"eng.complexity function {name} ~{branches} branches: extract/guard-clause", str(p)))
    return out


JS_LOCKS = ("package-lock.json", "pnpm-lock.yaml", "yarn.lock", "bun.lockb", "bun.lock")
WS_MARKERS = ("pnpm-workspace.yaml", "turbo.json", "nx.json", "lerna.json", "rush.json")


def _is_workspace_root(d):
    """Boundary for the lockfile walk: repo/workspace root, inclusive."""
    if (d / ".git").exists() or any((d / m).exists() for m in WS_MARKERS):
        return True
    pkg = d / "package.json"
    if pkg.is_file():
        try:
            if "workspaces" in json.loads(pkg.read_text(errors="ignore")):
                return True
        except Exception:
            pass
    cargo = d / "Cargo.toml"
    return cargo.is_file() and "[workspace]" in cargo.read_text(errors="ignore")


def _lockfile_up(root, locks, manifest):
    """Lockfile beside the manifest, or at an ancestor workspace root
    (monorepo: apps/web/package.json, lockfile at repo root). An
    ancestor lockfile only counts if that ancestor looks like a
    workspace root (manifest/marker/.git beside it), and the walk
    stops at the first workspace/repo root so a lockfile outside the
    repo never masks a missing one."""
    root = Path(root)
    for d in (root, *root.parents):
        if any((d / f).is_file() for f in locks):
            if d == root or (d / manifest).is_file() or _is_workspace_root(d):
                return True
        if _is_workspace_root(d):
            break
    return False


def check_deps(root):
    out = []
    pkg = root / "package.json"
    if pkg.exists():
        try:
            data = json.loads(pkg.read_text(errors="ignore"))
        except json.JSONDecodeError:
            return [("FLOOR", "eng.deps package.json unparseable", str(pkg))]
        for sect in ("dependencies", "devDependencies"):
            for name, ver in (data.get(sect) or {}).items():
                if isinstance(ver, str) and re.match(r"^[\^~*]|latest", ver):
                    out.append(("REFLEX", f"eng.deps unpinned dependency {name}@{ver}: pin exact + lockfile", str(pkg)))
        if not _lockfile_up(root, JS_LOCKS, "package.json"):
            out.append(("REFLEX", "eng.deps no JS lockfile beside package.json or at workspace root", str(pkg)))
    req = root / "requirements.txt"
    if req.exists():
        for line in req.read_text(errors="ignore").splitlines():
            s = line.strip()
            if s and not s.startswith(("#", "-")) and "==" not in s and "@" not in s:
                out.append(("REFLEX", f"eng.deps unpinned requirement {s.split()[0]}: pin ==", str(req)))
    cargo = root / "Cargo.toml"
    if cargo.exists() and not _lockfile_up(root, ("Cargo.lock",), "Cargo.toml"):
        out.append(("REFLEX", "eng.deps no Cargo.lock beside Cargo.toml or at workspace root (commit it for binaries)", str(cargo)))
    return out


def collect(targets):
    files, roots = [], []
    for t in targets:
        p = Path(t).expanduser()
        if p.is_dir():
            roots.append(p)
            for q in p.rglob("*"):
                if q.is_file() and q.suffix in CODE and not (set(q.parts) & SKIP) \
                        and not ({"examples", "templates", "fixtures", "projects", "scaffolds"} & set(q.relative_to(p).parts[:-1])):
                    files.append(q)
        elif p.is_file():
            files.append(p)
            roots.append(p.parent)
    return files, roots


def fixtures():
    ok = total = 0
    def t(name, cond):
        nonlocal ok, total
        total += 1; ok += bool(cond)
        print(("ok - " if cond else "FAIL ") + name)
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        # monorepo: lockfile + workspaces root above the package
        ws = d / "ws"; web = ws / "apps" / "web"; web.mkdir(parents=True)
        (ws / "package.json").write_text('{"workspaces":["apps/*"]}')
        (ws / "package-lock.json").write_text("{}")
        (web / "package.json").write_text('{"dependencies":{"a":"1.0.0"}}')
        t("nested package, lockfile at workspace root: clean",
          not check_deps(web))
        # pnpm root without root package.json
        ws2 = d / "ws2"; pkg2 = ws2 / "packages" / "ui"; pkg2.mkdir(parents=True)
        (ws2 / "pnpm-workspace.yaml").write_text("packages: ['packages/*']")
        (ws2 / "pnpm-lock.yaml").write_text("")
        (pkg2 / "package.json").write_text('{"dependencies":{"a":"1.0.0"}}')
        t("pnpm workspace lockfile walk-up: clean", not check_deps(pkg2))
        # no lockfile anywhere up to repo root: still fires (TP)
        repo = d / "repo"; sub = repo / "apps" / "web"; sub.mkdir(parents=True)
        (repo / ".git").mkdir()
        (d / "package-lock.json").write_text("{}")  # outside the repo
        (d / "package.json").write_text("{}")
        (sub / "package.json").write_text('{"dependencies":{"a":"^1.0.0"}}')
        msgs = [m for _, m, _ in check_deps(sub)]
        t("no lockfile inside repo root: fires, outside lock ignored",
          any("no JS lockfile" in m for m in msgs))
        t("unpinned dep still fires beside walk-up",
          any("unpinned" in m for m in msgs))
        # cargo workspace: Cargo.lock at workspace root
        cw = d / "cw"; crate = cw / "crates" / "core"; crate.mkdir(parents=True)
        (cw / "Cargo.toml").write_text('[workspace]\nmembers=["crates/core"]')
        (cw / "Cargo.lock").write_text("")
        (crate / "Cargo.toml").write_text('[package]\nname="core"')
        t("nested crate, Cargo.lock at workspace root: clean",
          not check_deps(crate))
        lone = d / "lone"; lone.mkdir()
        (lone / "Cargo.toml").write_text('[package]\nname="lone"')
        (lone / ".git").mkdir()
        t("lone crate, no Cargo.lock: fires",
          any("no Cargo.lock" in m for _, m, _ in check_deps(lone)))
    print(f"engineering_check fixtures: {ok}/{total} passed")
    return 0 if ok == total else 1


def main():
    if "--help" in sys.argv or "-h" in sys.argv:
        print(__doc__)
        return 0
    if "--fixtures" in sys.argv:
        return fixtures()
    args = [a for a in sys.argv[1:] if a != "--json"]
    if not args:
        print(__doc__)
        return 2
    files, roots = collect(args)
    findings = [f for p in files if p.suffix in CODE for f in check_code(p)]
    findings += [f for r in dict.fromkeys(roots) for f in check_deps(r)]
    if "--json" in sys.argv:
        print(json.dumps([{"severity": s, "message": m, "file": f} for s, m, f in findings]))
    else:
        for s, m, f in findings:
            print(f"{s} {f}: {m}")
        print(f"engineering_check: {sum(1 for s, _, _ in findings if s == 'FLOOR')} floor, "
              f"{sum(1 for s, _, _ in findings if s == 'REFLEX')} reflex, {len(files)} code files")
    return 1 if any(s == "FLOOR" for s, _, _ in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
