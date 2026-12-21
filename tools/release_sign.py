#!/usr/bin/env python3
"""Release signing: checksum manifest + verify + optional signature.

Authenticity root for kit/project releases (references/release-
signing.md). Three layers, honest about what each proves:

  1. SHA256SUMS.txt manifest — integrity: every file's SHA-256,
     `shasum -a 256 -c` compatible. Alone it proves nothing about
     origin (anyone can regenerate it); the hash/signature of the
     manifest itself must travel out-of-band or be signed.
  2. minisign / cosign signature over the manifest, when the tool
     is present and a key is supplied via env path — public
     authenticity. Requested signer absent = exit 2 UNVERIFIED,
     never a silent downgrade.
  3. HMAC-SHA256 (key from env RELEASE_SIGN_HMAC_KEY only) —
     integrity among key holders; verifier needs the secret, so
     this is NOT public authenticity. Labelled as such in output.

No private key is ever generated into, read from, or written to the
repo by this tool: keys live in CI/host secret stores, referenced
by env var (MINISIGN_KEY_PATH / COSIGN_KEY_PATH / HMAC env value).
Manifest generation refuses secret-looking files (.env*, *.pem,
*.key, id_rsa*, keystores) and symlinks — fail closed, list them.

Usage:
  release_sign.py manifest DIR [--out SHA256SUMS.txt]
                      [--signer auto|none|minisign|cosign|hmac]
  release_sign.py verify DIR [--manifest SHA256SUMS.txt]
                      [--signer auto|none|minisign|cosign|hmac]
                      [--allow-extra]
  release_sign.py check-tools
  release_sign.py --fixtures   # ephemeral key proof in /tmp only
Exit: 0 ok, 1 verification/manifest failure, 2 signer/key UNVERIFIED.
"""
import argparse, hashlib, hmac, json, os, re, shutil, subprocess, sys
import tempfile
from pathlib import Path

MANIFEST_NAME = "SHA256SUMS.txt"
HMAC_SIG_NAME = "SHA256SUMS.txt.hmac.json"
MINISIG_NAME = "SHA256SUMS.txt.minisig"
COSIGN_BUNDLE_NAME = "SHA256SUMS.txt.cosign.bundle"
SIG_FILES = {MANIFEST_NAME, HMAC_SIG_NAME, MINISIG_NAME, COSIGN_BUNDLE_NAME}
SKIP_DIRS = {".git", "__pycache__", "node_modules", ".kit-cache"}
SECRET_FILE = re.compile(
    r"(^\.env($|\.)|\.(pem|key|p12|pfx|keystore|jks)$|^id_(rsa|ed25519|"
    r"ecdsa|dsa)($|\.)|credentials.*\.json$)", re.I)
HMAC_ENV = "RELEASE_SIGN_HMAC_KEY"


def collect(root):
    """(entries, refused): entries = [(relpath, abspath)] sorted."""
    root = Path(root)
    entries, refused = [], []
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if set(rel.parts) & SKIP_DIRS:
            continue
        if p.is_symlink():
            refused.append(f"{rel} (symlink — hash target explicitly or remove)")
            continue
        if not p.is_file():
            continue
        if rel.name in SIG_FILES and len(rel.parts) == 1:
            continue
        if SECRET_FILE.search(p.name):
            refused.append(f"{rel} (secret-looking file — never in a release manifest)")
            continue
        entries.append((str(rel), p))
    return entries, refused


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def manifest_text(root):
    entries, refused = collect(root)
    lines = [f"{sha256_file(p)}  {rel}" for rel, p in entries]
    return "".join(line + "\n" for line in lines), entries, refused


def parse_manifest(text):
    entries, errors = {}, []
    for i, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        m = re.fullmatch(r"([0-9a-f]{64})  (.+)", line)
        if not m:
            errors.append(f"manifest line {i} malformed: {line[:60]!r}")
            continue
        rel = m.group(2)
        if rel.startswith("/") or ".." in Path(rel).parts:
            errors.append(f"manifest line {i} path escapes release dir: {rel!r}")
            continue
        if rel in entries:
            errors.append(f"manifest duplicate entry: {rel}")
        entries[rel] = m.group(1)
    return entries, errors


def verify_manifest(root, manifest_path, allow_extra=False):
    """Returns list of error strings (empty = verified)."""
    root, manifest_path = Path(root), Path(manifest_path)
    if not manifest_path.exists():
        return [f"manifest not found: {manifest_path}"]
    entries, errors = parse_manifest(manifest_path.read_text())
    for rel, digest in sorted(entries.items()):
        p = root / rel
        if p.is_symlink() or not p.is_file():
            errors.append(f"missing: {rel}")
        elif sha256_file(p) != digest:
            errors.append(f"hash mismatch (tampered or stale): {rel}")
    if not allow_extra:
        present, _refused = collect(root)
        for rel, _p in present:
            if rel not in entries:
                errors.append(f"extra file not in manifest: {rel}")
    return errors


# --- Signers -------------------------------------------------------

def signer_available(name):
    if name == "hmac":
        return bool(os.environ.get(HMAC_ENV))
    if name in ("minisign", "cosign"):
        return shutil.which(name) is not None
    return True  # none


def pick_signer(requested):
    """(signer, error). auto: minisign > cosign > hmac > none."""
    if requested != "auto":
        if requested != "none" and not signer_available(requested):
            hint = (f"set {HMAC_ENV} in env (never in repo)"
                    if requested == "hmac"
                    else f"{requested} not on PATH — install it or pick "
                         "another signer explicitly")
            return None, f"UNVERIFIED: signer {requested} unavailable: {hint}"
        return requested, None
    for name in ("minisign", "cosign", "hmac"):
        if signer_available(name):
            # Public-key tools still need a key path; without one,
            # auto falls through rather than failing the manifest.
            if name == "minisign" and not os.environ.get("MINISIGN_KEY_PATH"):
                continue
            if name == "cosign" and not os.environ.get("COSIGN_KEY_PATH"):
                continue
            return name, None
    return "none", None


def hmac_sign(manifest_bytes):
    key = os.environ[HMAC_ENV].encode()
    if len(key) < 32:
        raise ValueError(f"{HMAC_ENV} too short (<32 chars) — refusing weak key")
    return {
        "alg": "hmac-sha256",
        "manifest": MANIFEST_NAME,
        "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "key_id": hashlib.sha256(key).hexdigest()[:12],
        "sig": hmac.new(key, manifest_bytes, hashlib.sha256).hexdigest(),
        "note": "symmetric: integrity among key holders, NOT public "
                "authenticity — prefer minisign/cosign for releases",
    }


def sign_manifest(root, signer):
    """Returns (ok, message). Manifest must already exist in root."""
    root = Path(root)
    manifest = root / MANIFEST_NAME
    data = manifest.read_bytes()
    if signer == "none":
        return True, ("checksum-only: integrity manifest, NO signature — "
                      "publish manifest hash out-of-band or sign it")
    if signer == "hmac":
        try:
            sig = hmac_sign(data)
        except (KeyError, ValueError) as e:
            return False, f"UNVERIFIED: {e}"
        (root / HMAC_SIG_NAME).write_text(json.dumps(sig, indent=1) + "\n")
        return True, (f"HMAC-SHA256 signature written ({HMAC_SIG_NAME}, "
                      f"key_id {sig['key_id']}; symmetric, not public "
                      "authenticity)")
    if signer == "minisign":
        key = os.environ.get("MINISIGN_KEY_PATH")
        if not key or not Path(key).exists():
            return False, ("UNVERIFIED: MINISIGN_KEY_PATH env must point to "
                           "the secret key file (outside repo, CI/host only)")
        r = subprocess.run(
            ["minisign", "-S", "-s", key, "-m", str(manifest),
             "-x", str(root / MINISIG_NAME)],
            capture_output=True, text=True, timeout=120)
        return r.returncode == 0, (f"minisign signature written ({MINISIG_NAME})"
                                   if r.returncode == 0 else
                                   f"minisign failed: {(r.stdout + r.stderr)[:200]}")
    if signer == "cosign":
        key = os.environ.get("COSIGN_KEY_PATH")
        if not key or not Path(key).exists():
            return False, ("UNVERIFIED: COSIGN_KEY_PATH env must point to "
                           "the signing key file (outside repo, CI/host only)")
        env = dict(os.environ)
        r = subprocess.run(
            ["cosign", "sign-blob", "--yes", "--key", key,
             "--bundle", str(root / COSIGN_BUNDLE_NAME), str(manifest)],
            capture_output=True, text=True, timeout=300, env=env)
        return r.returncode == 0, (f"cosign bundle written ({COSIGN_BUNDLE_NAME})"
                                   if r.returncode == 0 else
                                   f"cosign failed: {(r.stdout + r.stderr)[:200]}")
    return False, f"unknown signer {signer}"


def verify_signature(root, signer):
    """(ok, message). ok=None means no signature present to check."""
    root = Path(root)
    manifest = root / MANIFEST_NAME
    if signer == "none":
        return True, "signature check skipped (--signer none): checksum-only"
    if signer == "hmac" or (signer == "auto" and (root / HMAC_SIG_NAME).exists()):
        sig_path = root / HMAC_SIG_NAME
        if not sig_path.exists():
            return False, f"UNVERIFIED: {HMAC_SIG_NAME} missing"
        if not os.environ.get(HMAC_ENV):
            return False, (f"UNVERIFIED: {HMAC_ENV} not in env — HMAC "
                           "verification needs the shared secret")
        try:
            recorded = json.loads(sig_path.read_text())
            expect = hmac_sign(manifest.read_bytes())
        except (ValueError, KeyError) as e:
            return False, f"UNVERIFIED: HMAC signature unreadable: {e}"
        ok = hmac.compare_digest(recorded.get("sig", ""), expect["sig"]) \
            and recorded.get("manifest_sha256") == expect["manifest_sha256"]
        return ok, ("HMAC signature verified (symmetric integrity)"
                    if ok else "HMAC signature MISMATCH — manifest tampered "
                               "or wrong key")
    if signer == "minisign" or (signer == "auto" and (root / MINISIG_NAME).exists()):
        pub = os.environ.get("MINISIGN_PUBKEY_PATH")
        if not shutil.which("minisign"):
            return False, "UNVERIFIED: minisign not on PATH"
        if not pub or not Path(pub).exists():
            return False, ("UNVERIFIED: MINISIGN_PUBKEY_PATH env must point "
                           "to the public key (publish it out-of-band)")
        r = subprocess.run(
            ["minisign", "-V", "-p", pub, "-m", str(manifest),
             "-x", str(root / MINISIG_NAME)],
            capture_output=True, text=True, timeout=120)
        return r.returncode == 0, ("minisign signature verified"
                                   if r.returncode == 0 else
                                   "minisign verification FAILED")
    if signer == "cosign" or (signer == "auto"
                              and (root / COSIGN_BUNDLE_NAME).exists()):
        pub = os.environ.get("COSIGN_PUBKEY_PATH")
        if not shutil.which("cosign"):
            return False, "UNVERIFIED: cosign not on PATH"
        if not pub or not Path(pub).exists():
            return False, ("UNVERIFIED: COSIGN_PUBKEY_PATH env must point "
                           "to the public key (publish it out-of-band)")
        r = subprocess.run(
            ["cosign", "verify-blob", "--key", pub, "--bundle",
             str(root / COSIGN_BUNDLE_NAME), str(manifest)],
            capture_output=True, text=True, timeout=300)
        return r.returncode == 0, ("cosign signature verified"
                                   if r.returncode == 0 else
                                   "cosign verification FAILED")
    return None, "no signature file present — checksum-only release"


def fixtures():
    ok = total = 0

    def t(name, cond):
        nonlocal ok, total
        total += 1
        ok += bool(cond)
        if not cond:
            print(f"FAIL {name}")

    with tempfile.TemporaryDirectory(prefix="release-sign-proof-") as td:
        d = Path(td)  # /tmp only: ephemeral key never touches the repo
        (d / "app.txt").write_text("release payload\n")
        (d / "sub").mkdir()
        (d / "sub" / "data.json").write_text('{"v": 1}\n')
        # Ephemeral HMAC key: generated here, env-only, dies with process.
        old = os.environ.get(HMAC_ENV)
        os.environ[HMAC_ENV] = hashlib.sha256(os.urandom(32)).hexdigest()
        try:
            t("manifest-rc", main(["manifest", str(d), "--signer", "hmac"]) == 0)
            t("manifest-exists", (d / MANIFEST_NAME).exists())
            t("sig-exists", (d / HMAC_SIG_NAME).exists())
            t("key-not-in-files",
              os.environ[HMAC_ENV] not in (d / MANIFEST_NAME).read_text()
              and os.environ[HMAC_ENV] not in (d / HMAC_SIG_NAME).read_text())
            t("verify-clean", main(["verify", str(d), "--signer", "hmac"]) == 0)
            # Tamper payload -> hash mismatch floors.
            (d / "app.txt").write_text("tampered\n")
            t("tamper-file-fails",
              main(["verify", str(d), "--signer", "hmac"]) == 1)
            (d / "app.txt").write_text("release payload\n")
            # Tamper manifest -> HMAC mismatch floors.
            m = (d / MANIFEST_NAME).read_text()
            (d / MANIFEST_NAME).write_text(m.replace("app.txt", "app.txt "))
            t("tamper-manifest-fails",
              main(["verify", str(d), "--signer", "hmac"]) == 1)
            (d / MANIFEST_NAME).write_text(m)
            # Extra file floors (strict default).
            (d / "sneaky.txt").write_text("x")
            t("extra-file-fails",
              main(["verify", str(d), "--signer", "hmac"]) == 1)
            t("extra-allowed-explicitly",
              main(["verify", str(d), "--signer", "hmac",
                    "--allow-extra"]) == 0)
            (d / "sneaky.txt").unlink()
            # Wrong key fails.
            os.environ[HMAC_ENV] = hashlib.sha256(os.urandom(32)).hexdigest()
            t("wrong-key-fails",
              main(["verify", str(d), "--signer", "hmac"]) == 1)
            # Secret-looking file refused at manifest time.
            (d / ".env").write_text("SECRET=whatever\n")
            text, _e, refused = manifest_text(d)
            t("secret-file-refused", bool(refused) and ".env" not in text)
            t("secret-manifest-rc",
              main(["manifest", str(d), "--signer", "none"]) == 1)
            (d / ".env").unlink()
            # Path escape in manifest rejected.
            (d / MANIFEST_NAME).write_text("0" * 64 + "  ../outside.txt\n")
            t("path-escape-fails", bool(verify_manifest(d, d / MANIFEST_NAME)))
            # Requested-but-absent signer fails closed (rc 2), no downgrade.
            for name in ("minisign", "cosign"):
                if not shutil.which(name):
                    t(f"{name}-absent-unverified",
                      main(["manifest", str(d), "--signer", name]) == 2)
                else:
                    # Present but no key path: still UNVERIFIED, never signs.
                    env_old = os.environ.pop(
                        "MINISIGN_KEY_PATH" if name == "minisign"
                        else "COSIGN_KEY_PATH", None)
                    t(f"{name}-no-key-unverified",
                      main(["manifest", str(d), "--signer", name]) == 2)
                    if env_old:
                        os.environ["MINISIGN_KEY_PATH" if name == "minisign"
                                   else "COSIGN_KEY_PATH"] = env_old
        finally:
            if old is None:
                os.environ.pop(HMAC_ENV, None)
            else:
                os.environ[HMAC_ENV] = old
    print(f"release_sign fixtures: {ok}/{total} passed "
          "(ephemeral key in /tmp, never committed)")
    return 0 if ok == total else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd")
    for name in ("manifest", "verify"):
        p = sub.add_parser(name)
        p.add_argument("dir")
        p.add_argument("--signer", default="auto",
                       choices=("auto", "none", "minisign", "cosign", "hmac"))
        if name == "verify":
            p.add_argument("--allow-extra", action="store_true")
    sub.add_parser("check-tools")
    ap.add_argument("--fixtures", action="store_true")
    a = ap.parse_args(argv)
    if a.fixtures:
        return fixtures()
    if a.cmd == "check-tools":
        for name in ("minisign", "cosign"):
            print(f"{name}: {shutil.which(name) or 'absent (UNVERIFIED if requested)'}")
        print(f"hmac: {'key in env' if os.environ.get(HMAC_ENV) else 'no key in env'}"
              f" ({HMAC_ENV}, symmetric only)")
        return 0
    if a.cmd not in ("manifest", "verify"):
        ap.print_help()
        return 2
    root = Path(a.dir)
    if not root.is_dir():
        print(f"release_sign: {root} is not a directory", file=sys.stderr)
        return 2
    signer, err = pick_signer(a.signer) if a.cmd == "manifest" else (a.signer, None)
    if err:
        print(err, file=sys.stderr)
        return 2
    if a.cmd == "manifest":
        text, entries, refused = manifest_text(root)
        if refused:
            for r in refused:
                print(f"FLOOR release.secret-file {r}")
            print("release_sign: manifest refused — remove secret/symlink "
                  "files from the release dir")
            return 1
        (root / MANIFEST_NAME).write_text(text)
        digest = hashlib.sha256(text.encode()).hexdigest()
        print(f"wrote {root / MANIFEST_NAME}: {len(entries)} files, "
              f"manifest sha256={digest}")
        print("publish that manifest hash out-of-band, or sign it — "
              "a manifest beside the files proves integrity only "
              "against itself")
        ok, msg = sign_manifest(root, signer)
        print(msg if ok else msg, file=sys.stdout if ok else sys.stderr)
        return 0 if ok else 2
    # verify
    errors = verify_manifest(root, root / MANIFEST_NAME,
                             allow_extra=a.allow_extra)
    for e in errors:
        print(f"FLOOR release.verify {e}")
    ok, msg = verify_signature(root, signer)
    print(msg)
    if errors:
        print(f"release_sign verify: {len(errors)} floor")
        return 1
    if ok is False:
        return 2 if "UNVERIFIED" in msg else 1
    print("release_sign verify: 0 floor (checksums match"
          + (", signature verified)" if ok else ", checksum-only)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
