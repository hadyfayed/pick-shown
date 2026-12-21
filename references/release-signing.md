# Release signing (authenticity root)

Tool: `tools/release_sign.py`. Existing release flow
(`tools/make_release.py`, in-zip `SHA256SUMS.txt`, out-of-band zip
hash) proves integrity; this adds the signature layer so a manifest
can be authenticated, not just compared against itself.

## Chosen default

1. **Manifest always:** `release_sign.py manifest <dir>` writes
   `SHA256SUMS.txt` (sorted, `shasum -a 256 -c` compatible),
   refusing secret-looking files (`.env*`, `*.pem`, `*.key`,
   keystores, `id_*`) and symlinks. Publish the printed manifest
   SHA-256 out-of-band (release page / sidecar) — a manifest that
   only travels beside the files proves nothing about origin.
2. **Public releases: minisign** (small, auditable, one public key
   to publish) — `MINISIGN_KEY_PATH` env points at the secret key
   in CI/host secret store; verify with `MINISIGN_PUBKEY_PATH`.
   **Cosign** is the alternate when the release already lives in
   OCI/Sigstore infra (`COSIGN_KEY_PATH` / `COSIGN_PUBKEY_PATH`).
3. **HMAC-SHA256 fallback** (`RELEASE_SIGN_HMAC_KEY` env, ≥32
   chars): integrity among key holders only — the verifier needs
   the secret, so it is not public authenticity and is labelled
   as such in the signature file and output. Internal/CI artefacts
   only; never presented as a public signature.
4. **Checksum-only** (`--signer none`) is a labelled state, not a
   pass: output says so, out-of-band hash required.

Requested signer absent or key path missing = exit 2 UNVERIFIED,
never a silent downgrade to a weaker layer. `--signer auto` picks
minisign > cosign > HMAC > none, and only uses a public-key tool
when its key path is actually set.

## Key rules

- No private key is generated into, read from, or committed to the
  repo — by this tool or by hand. Keys live in CI/host secret
  stores; env vars carry paths (minisign/cosign) or the HMAC value
  injected at run time. Public key is published out-of-band
  (site/repo README of the *publishing* account, release page) so
  verification does not trust the artefact to vouch for itself.
- Store signing (Apple/Google/desktop) is a separate account-bound
  layer: references/providers-defaults.md. This tool signs release
  manifests, not app binaries, and never files/signs/charges with
  provider credentials.
- Rotation: new keypair, re-sign current manifest, publish new
  public key + revocation note out-of-band; old signatures stay
  verifiable with the old public key, labelled superseded.
- Verify before upgrade/install: `release_sign.py verify <dir>`
  floors hash mismatch, missing, and extra files (strict default;
  `--allow-extra` is explicit), path-escaping manifest entries,
  and signature mismatch.

## Proof

`python3 tools/release_sign.py --fixtures` — ephemeral HMAC key
generated in-process, artefacts in `/tmp` only, key asserted absent
from manifest/signature files; tampered file, tampered manifest,
extra file, wrong key, secret file, and path escape all floor;
absent minisign/cosign requested explicitly = UNVERIFIED (rc 2).
Host state at adoption (2026-12-21): neither minisign nor cosign
on this VM — public-key signing is ready-to-run, UNVERIFIED until
a host with the tool + a human-held key signs a real release.
