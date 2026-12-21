#!/usr/bin/env python3
"""Adapter gate: backend/auth/payments/deploy/mobile + frontend
(astro/panda-ark/uno/agent-tooling) contracts present
and safe. Floor: missing layer, secret in code, handrolled crypto
primitive, webhook without signature verify, root container, no
healthcheck. Usage: adapter_check.py <adapters-dir> [--json]"""
import json, re, sys
from pathlib import Path
LAYERS = {"backend/app.py": ["/healthz", "X-Request-Id", "/api/items", "/api/auth/register", "/api/checkout", "process_webhook", "CATALOGUE", "rate_limit", "issue_reset", "enqueue", "audit", "role"],
          "test_adapters.py": ["adapter smoke PASS"],
          "auth/auth.py": ["pbkdf2_hmac", "compare_digest", "SESSION_SECRET"],
          "payments/webhook.py": ["verify_signature", "compare_digest", "duplicate"],
          "deploy/Dockerfile": ["USER nobody", "HEALTHCHECK"],
          "deploy/ci.yml": ["detector.py"],
          "mobile/manifest.webmanifest": ["standalone"],
          "mobile/sw.js": ["fetch"],
          "../mobile-app/app.json": ["bundleIdentifier", "scheme"],
          "../mobile-app/eas.json": ["production", "autoIncrement"],
          "../mobile-app/src/offline-queue.js": ["createQueue", "flush"],
          "../desktop-tool/tauri.conf.json": ["identifier", "createUpdaterArtifacts"],
          "../backend-api/openapi.json": ["openapi", "/healthz"],
          "astro/astro.config.mjs": ["i18n", "'ar'", "prefixDefaultLocale"],
          "astro/src/layouts/Base.astro": ["lang={lang}", "dir={dir}", "tokens.css"],
          "astro/src/pages/ar/index.astro": ['lang="ar"'],
          "astro/package.json": ['"astro": "7.5.2"'],
          "panda-ark/panda.config.ts": ["semanticTokens", "pandaTokens", "_rtl", "defineConfig"],
          "panda-ark/src/Dialog.tsx": ["Dialog.Root", "dir={dir}", "styled-system"],
          "panda-ark/package.json": ['"@pandacss/dev": "2.7.0"', '"@ark-ui/react": "5.40.3"'],
          "uno/uno.config.ts": ["presetWind4", "unoTheme", "btn-solid"],
          "uno/index.html": ['dir="rtl"', "btn-solid"],
          "uno/package.json": ['"unocss": "66.14.0"'],
          "agent-tooling/README.md": ["--stacks=", "never reimplement"],
          "agent-tooling/mcp.astro.json": ["mcp.docs.astro.build"],
          "agent-tooling/mcp.angular.json": ["@angular/cli"]}
def check(root):
    root = Path(root); out = []
    for rel, needles in LAYERS.items():
        f = root / rel
        if not f.exists():
            out.append(("FLOOR", f"adapter layer missing: {rel}", str(f))); continue
        text = f.read_text(errors="ignore")
        for n in needles:
            if n not in text:
                out.append(("FLOOR", f"{rel} missing contract element {n!r}", str(f)))
    for f in root.rglob("*"):
        if f.is_file() and f.suffix in {".py", ".js", ".ts", ".yaml", ".yml"}:
            text = f.read_text(errors="ignore")
            if re.search(r"(secret|password|api[_-]?key)\s*=\s*[\"'][^\"']{8,}[\"']", text, re.I) \
               and "environ" not in text.splitlines()[0]:
                for line in text.splitlines():
                    if re.search(r"(secret|password|api[_-]?key)\s*=\s*[\"'][^\"']{8,}[\"']", line, re.I) \
                       and "environ" not in line and "getenv" not in line:
                        out.append(("FLOOR", f"hardcoded secret in adapter: {line.strip()[:60]}", str(f)))
    for rel in ("astro/src", "panda-ark/src", "uno/index.html", "uno/uno.config.ts"):
        base = root / rel
        files = [base] if base.is_file() else list(base.rglob("*")) if base.exists() else []
        for f in files:
            if f.is_file():
                text = f.read_text(errors="ignore")
                if re.search(r"\b(ml|mr|pl|pr)-\d|\btext-(left|right)\b|"
                             r"\b(margin|padding)-(left|right)\s*:", text) \
                        and "rtl-allow:" not in text:
                    out.append(("FLOOR", f"physical direction utility in frontend adapter: {f}", str(f)))
                if re.search(r"<[A-Z][^>]*client:(load|idle|visible)", text):
                    out.append(("FLOOR", f"hydration directive in static adapter: {f}", str(f)))
    return out
def main():
    if "--help" in sys.argv or "-h" in sys.argv:
        print(__doc__); return 0
    args = [a for a in sys.argv[1:] if a != "--json"]
    if not args: print(__doc__); return 2
    findings = check(args[0])
    if "--json" in sys.argv:
        print(json.dumps([{"severity": s, "message": m, "file": f} for s, m, f in findings]))
    else:
        for s, m, f in findings: print(f"{s} {f}: {m}")
        print(f"adapter_check: {sum(1 for s,_,_ in findings if s=='FLOOR')} floor")
    return 1 if findings else 0
if __name__ == "__main__": sys.exit(main())
