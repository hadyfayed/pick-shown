#!/usr/bin/env python3
"""Provider gate: validate a project PROVIDERS.md (or JSON config).

Defaults + rationale: references/providers-defaults.md. Template:
templates/PROVIDERS.md. Deterministic, stdlib, no network, no account
calls: this checks the *record*, never the provider. Kit tools never
file (ZATCA), sign (stores), or charge (payments) — those happen in
the provider/CI under a human account; until then mode=mock/sandbox
and status=UNVERIFIED, which is a labelled state, not a blocker for
building.

Floors:
  provider.missing-category  required category absent
  provider.duplicate         category recorded twice
  provider.mode              mode not mock|sandbox|live|disabled
  provider.status            status not UNVERIFIED|verified
  provider.secret-in-file    key/token/private-key value in the record
                             (env var NAMES only; values live in .env/CI)
  provider.env-name          env cell holds a value or non-NAME token
  provider.live-unverified   mode=live without verified+owner+evidence
  provider.live-evidence     payments/zatca/store-signing live without
                             sandbox/test/contract evidence recorded
  provider.unknown           provider outside defaults allowlist with
                             no rationale in Notes
  provider.adapter-missing   kit-relative adapter path does not exist
  provider.data-sent         data-sent cell empty (write "none" if none)
  provider.disabled-reason   mode=disabled without a reason in Notes
  provider.launch            --launch: mock/sandbox/UNVERIFIED/placeholder
                             owner or evidence still present
Warnings: mock/sandbox rows (UNVERIFIED until swapped), unknown
provider with rationale, unknown extra category.

Usage:
  provider_check.py [PROVIDERS.md|providers.json] [--launch] [--json]
  provider_check.py --fixtures
Default: templates/PROVIDERS.md. Exit 0 clean, 1 floor, 2 usage.
"""
import argparse, contextlib, io, json, re, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REQUIRED = ["auth", "email", "sms", "payments", "storage", "deploy",
            "analytics", "zatca", "store-signing"]
MODES = {"mock", "sandbox", "live", "disabled"}
STATUSES = {"UNVERIFIED", "verified"}
# Defaults + sanctioned alternates (references/providers-defaults.md).
# Substring match, case-insensitive. Anything else needs Notes rationale.
ALLOWLIST = {
    "auth": ["framework", "keycloak", "authentik", "supabase", "clerk",
             "auth0", "better auth", "django", "laravel", "local adapter",
             "own adapter"],
    "email": ["mailpit", "resend", "amazon ses", "ses", "sendgrid",
              "postmark", "mailgun", "local catcher"],
    "sms": ["unifonic", "twilio", "vonage", "messagebird", "sendmock",
            "mock", "local"],
    "payments": ["moyasar", "hyperpay", "stripe", "paypal", "tap payments",
                 "checkout.com", "adyen", "mock", "local"],
    "storage": ["cloudflare r2", "r2", "s3", "minio", "garage",
                "supabase storage", "local"],
    "deploy": ["cloudflare pages", "docker", "vps", "fly.io", "railway",
               "render", "vercel", "netlify", "caddy", "compose", "local"],
    "analytics": ["plausible", "posthog", "umami", "matomo", "ga4",
                  "google analytics", "none", "disabled", "local", "no-op"],
    "zatca": ["wafeq", "qoyod", "cleartax", "fatoora", "accountant",
              "qualified provider", "gulf_format", "local validation"],
    "store-signing": ["apple", "google play", "eas", "xcode", "tauri",
                      "azure trusted signing", "notarization",
                      "unsigned", "internal"],
    "observability": ["sentry", "grafana", "loki", "opentelemetry",
                      "none", "disabled", "local"],
    "push": ["firebase", "fcm", "apns", "onesignal", "expo", "none",
             "disabled", "mock"],
    "maps": ["openfreemap", "maplibre", "google maps", "mapbox",
             "photon", "nominatim", "local"],
}
SECRET_PATTERNS = [
    re.compile(r"\bsk_(live|test)_[A-Za-z0-9]{8,}"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"\b(?:SECRET|TOKEN|PASSWORD|API[_-]?KEY|PRIVATE[_-]?KEY)"
               r"\s*[:=]\s*(?!\[[^\]]*\]|<[^>]*>|\$\{?[A-Z_])\S{8,}", re.I),
]
PLACEHOLDER = re.compile(r"\[(PLACEHOLDER|مؤقت)[^\]]*\]|^\s*(tbd|todo|none yet)\b", re.I)
ENV_NAME = re.compile(r"^[A-Z][A-Z0-9_]*$")
KIT_PATH = re.compile(r"\b((?:scaffolds|tools|templates|references|skills)/"
                      r"[\w./-]+\.(?:py|md|json|yaml|yml|toml|ts|js|html))")
LIVE_EVIDENCE = re.compile(
    r"sandbox|test|internal|contract|accountant|approved|review|"
    r"qualified|verified", re.I)
FIELDS = ["category", "provider", "mode", "env", "adapter", "data",
          "evidence", "owner", "status", "notes"]


def parse_md(text):
    rows, header = [], None
    for line in text.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if header is None:
            low = [c.lower() for c in cells]
            if any("categor" in c for c in low):
                header = low
            continue
        if all(set(c) <= {"-", " ", ":"} for c in cells):
            continue
        if len(cells) < len(header):
            cells += [""] * (len(header) - len(cells))
        row = {}
        for name, cell in zip(header, cells):
            for field in FIELDS:
                if field in name or (field == "data" and "data" in name) \
                        or (field == "env" and "env" in name):
                    row[field] = cell
        if row.get("category"):
            rows.append(row)
    return rows


def parse_json(text):
    data = json.loads(text)
    items = data.get("providers", []) if isinstance(data, dict) else data
    rows = []
    for item in items:
        row = {k: (", ".join(item[k]) if isinstance(item.get(k), list)
                   else str(item.get(k, ""))) for k in FIELDS}
        # accept descriptive aliases
        row["env"] = row["env"] or ", ".join(item.get("env_vars", [])) \
            if isinstance(item.get("env_vars"), list) else row["env"]
        row["data"] = row["data"] or str(item.get("data_sent", ""))
        rows.append(row)
    return rows


def check(rows, raw_text, launch=False, kit_root=ROOT):
    items = []  # (severity, rule, category, message)

    def floor(rule, cat, msg):
        items.append(("FLOOR", rule, cat, msg))

    def warn(rule, cat, msg):
        items.append(("WARN", rule, cat, msg))

    for pat in SECRET_PATTERNS:
        m = pat.search(raw_text)
        if m:
            floor("provider.secret-in-file", "-",
                  f"secret-looking value in record: {m.group(0)[:24]}… — "
                  "env var names only; values in .env/CI secrets, rotate "
                  "anything committed")
    seen = {}
    for row in rows:
        cat = row.get("category", "").strip().lower()
        if cat in seen:
            floor("provider.duplicate", cat, "category recorded twice")
        seen[cat] = row
        if cat not in ALLOWLIST:
            warn("provider.unknown-category", cat,
                 "extra category not in defaults (record rationale)")
        provider = row.get("provider", "")
        mode = row.get("mode", "").strip().lower()
        status = row.get("status", "").strip()
        notes = row.get("notes", "")
        owner = row.get("owner", "")
        evidence = row.get("evidence", "")
        if mode not in MODES:
            floor("provider.mode", cat,
                  f"mode {mode!r} not mock|sandbox|live|disabled")
        if status not in STATUSES:
            floor("provider.status", cat,
                  f"status {status!r} not UNVERIFIED|verified")
        if mode in ("mock", "sandbox"):
            warn("provider.unverified", cat,
                 f"{provider} mode={mode} status={status} — swap to live "
                 "is a launch item, never fake success meanwhile")
        if mode == "disabled" and (not notes or PLACEHOLDER.search(notes)):
            floor("provider.disabled-reason", cat,
                  "mode=disabled needs a reason in Notes")
        # Env cell: names only.
        env = row.get("env", "").strip()
        if env and env.lower() != "none":
            for tok in re.split(r"[,\s]+", env.strip("` ")):
                tok = tok.strip("`")
                if tok and not ENV_NAME.match(tok):
                    floor("provider.env-name", cat,
                          f"env cell token {tok[:30]!r} is not an env var "
                          "NAME (values never in this file)")
        if not row.get("data", "").strip():
            floor("provider.data-sent", cat,
                  "data-sent empty — record what leaves the system, "
                  "or 'none'")
        # Provider allowlist / rationale.
        known = any(a in provider.lower() for a in ALLOWLIST.get(cat, []))
        if cat in ALLOWLIST and not known:
            if notes and not PLACEHOLDER.search(notes):
                warn("provider.unknown", cat,
                     f"{provider!r} outside defaults allowlist; rationale "
                     "recorded — verify terms/licence at contract")
            else:
                floor("provider.unknown", cat,
                      f"{provider!r} outside defaults allowlist with no "
                      "rationale in Notes (providers-defaults.md)")
        # Adapter path existence (kit-relative references only).
        for m in KIT_PATH.finditer(row.get("adapter", "")):
            if not (kit_root / m.group(1)).exists() \
                    and not Path(m.group(1)).exists():
                floor("provider.adapter-missing", cat,
                      f"adapter path {m.group(1)} does not exist")
        if mode == "live":
            if status != "verified" or not owner \
                    or PLACEHOLDER.search(owner) \
                    or not evidence or PLACEHOLDER.search(evidence):
                floor("provider.live-unverified", cat,
                      "mode=live requires status=verified, named owner, "
                      "and evidence (account/contract/test record)")
            if cat in ("payments", "zatca", "store-signing") \
                    and not LIVE_EVIDENCE.search(evidence):
                floor("provider.live-evidence", cat,
                      "live payments/zatca/store-signing evidence must "
                      "record sandbox/test/contract/accountant proof — "
                      "kit never charges, files, or signs")
            if not env or env.lower() == "none":
                if cat not in ("analytics",):
                    floor("provider.live-unverified", cat,
                          "mode=live with no env var names recorded")
        if launch:
            if mode in ("mock", "sandbox"):
                floor("provider.launch", cat,
                      f"launch with mode={mode} — swap to live or "
                      "disabled+reason before launch")
            if status != "verified" and mode != "disabled":
                floor("provider.launch", cat,
                      "launch with status UNVERIFIED")
            if PLACEHOLDER.search(owner) or PLACEHOLDER.search(evidence):
                floor("provider.launch", cat,
                      "launch with placeholder owner/evidence")
    for cat in REQUIRED:
        if cat not in seen:
            floor("provider.missing-category", cat,
                  "required category absent (providers-defaults.md)")
    return items


def fixtures():
    ok = total = 0

    def t(name, cond):
        nonlocal ok, total
        total += 1
        ok += bool(cond)
        if not cond:
            print(f"FAIL {name}")

    template = (ROOT / "templates" / "PROVIDERS.md").read_text()
    rows = parse_md(template)
    items = check(rows, template)
    floors = [i for i in items if i[0] == "FLOOR"]
    t("template-parses-9", len(rows) >= 9)
    t("template-no-floor", not floors)
    if floors:
        print(floors)
    t("template-launch-floors",
      any(i[1] == "provider.launch"
          for i in check(rows, template, launch=True)))

    live = {"providers": [
        {"category": c, "provider": p, "mode": "live",
         "env": ["PROVIDER_API_KEY"], "adapter": "sdk",
         "data": "account email", "evidence": "sandbox test passed, contract signed",
         "owner": "project owner", "status": "verified", "notes": ""}
        for c, p in [("auth", "Keycloak"), ("email", "Resend"),
                     ("sms", "Unifonic"), ("payments", "Moyasar"),
                     ("storage", "Cloudflare R2"), ("deploy", "Docker VPS"),
                     ("analytics", "Plausible"), ("zatca", "Wafeq"),
                     ("store-signing", "Apple + Google Play (EAS)")]]}
    raw = json.dumps(live)
    t("live-json-launch-clean",
      not [i for i in check(parse_json(raw), raw, launch=True)
           if i[0] == "FLOOR"])

    def bad(mutate):
        import copy
        data = copy.deepcopy(live)
        mutate(data)
        raw2 = json.dumps(data)
        return {i[1] for i in check(parse_json(raw2), raw2)
                if i[0] == "FLOOR"}

    t("bad-missing", "provider.missing-category" in bad(
        lambda d: d["providers"].pop()))
    t("bad-secret", "provider.secret-in-file" in bad(
        lambda d: d["providers"][0].update(
            notes="key sk_live_1234567890abcdef")))
    t("bad-env-value", "provider.env-name" in bad(
        lambda d: d["providers"][0].update(env=["API_KEY=abc123"])))
    t("bad-live-unverified", "provider.live-unverified" in bad(
        lambda d: d["providers"][3].update(status="UNVERIFIED")))
    t("bad-unknown", "provider.unknown" in bad(
        lambda d: d["providers"][1].update(provider="MysteryMail")))
    t("bad-adapter", "provider.adapter-missing" in bad(
        lambda d: d["providers"][0].update(
            adapter="scaffolds/adapters/nope/auth.py")))
    t("bad-mode", "provider.mode" in bad(
        lambda d: d["providers"][0].update(mode="prod-ish")))
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "PROVIDERS.md"
        p.write_text(template)
        with contextlib.redirect_stdout(io.StringIO()):
            t("cli-template", main([str(p)]) == 0)
            t("cli-launch-floors", main([str(p), "--launch"]) == 1)
    print(f"provider_check fixtures: {ok}/{total} passed")
    return 0 if ok == total else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("path", nargs="?", default=str(ROOT / "templates" / "PROVIDERS.md"))
    ap.add_argument("--launch", action="store_true",
                    help="launch gate: mock/sandbox/UNVERIFIED floor")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--fixtures", action="store_true")
    a = ap.parse_args(argv)
    if a.fixtures:
        return fixtures()
    p = Path(a.path)
    if not p.exists():
        print(f"provider_check: {p} not found", file=sys.stderr)
        return 2
    raw = p.read_text(errors="ignore")
    try:
        rows = parse_json(raw) if p.suffix == ".json" else parse_md(raw)
    except ValueError as e:
        print(f"FLOOR provider.parse {p}: {e}")
        return 1
    items = check(rows, raw, launch=a.launch)
    floors = [i for i in items if i[0] == "FLOOR"]
    warns = [i for i in items if i[0] == "WARN"]
    if a.json:
        print(json.dumps({
            "rows": len(rows), "launch": a.launch,
            "floors": [{"rule": r, "category": c, "message": m}
                       for _s, r, c, m in floors],
            "warnings": [{"rule": r, "category": c, "message": m}
                         for _s, r, c, m in warns]}, indent=1))
    else:
        for sev, rule, cat, msg in items:
            print(f"{sev} {rule} [{cat}] {msg}")
        print(f"provider_check: {len(rows)} rows, {len(floors)} floor, "
              f"{len(warns)} warn{' (launch gate)' if a.launch else ''} — "
              "record check only; no provider called, nothing filed/"
              "signed/charged")
    return 1 if floors else 0


if __name__ == "__main__":
    sys.exit(main())
