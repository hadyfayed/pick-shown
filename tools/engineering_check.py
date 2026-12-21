#!/usr/bin/env python3
"""Engineering gate: library-first, N+1, complexity, dependency hygiene.
Usage: engineering_check.py [--json] TARGET...  Exit 1 on Floor.
Mechanical signals only (references/engineering-principles.md);
SOLID/DRY/CLEAN/Big-O fitness stays reviewer judgement.
Escape: `engineering-allow: <rule> <reason>` on the flagged line."""
import json, re, sys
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
        if not any((root / f).exists() for f in ("package-lock.json", "pnpm-lock.yaml", "yarn.lock", "bun.lockb")):
            out.append(("REFLEX", "eng.deps no JS lockfile beside package.json", str(pkg)))
    req = root / "requirements.txt"
    if req.exists():
        for line in req.read_text(errors="ignore").splitlines():
            s = line.strip()
            if s and not s.startswith(("#", "-")) and "==" not in s and "@" not in s:
                out.append(("REFLEX", f"eng.deps unpinned requirement {s.split()[0]}: pin ==", str(req)))
    cargo = root / "Cargo.toml"
    if cargo.exists() and not (root / "Cargo.lock").exists():
        out.append(("REFLEX", "eng.deps no Cargo.lock beside Cargo.toml (commit it for binaries)", str(cargo)))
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


def main():
    if "--help" in sys.argv or "-h" in sys.argv:
        print(__doc__)
        return 0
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
