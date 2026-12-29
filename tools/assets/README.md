# Vendored runtime assets

## alpine-csp-3.17.6.min.js — Alpine.js CSP build 3.17.6 (MIT)

- What: `@alpinejs/csp` 3.17.6, `dist/cdn.min.js` verbatim.
  CSP build only — the standard Alpine build evaluates
  expressions and would need CSP `unsafe-eval`; Kit UI keeps
  `script-src 'self'`.
- Why vendored: Kit UI runs offline on loopback; no CDN, and
  the pick path must not depend on an install-time fetch.
  Served same-origin at `/alpine.js` behind the per-run token.
- Pages site: `tools/build_site.py` copies this file + licence
  verbatim into `docs/assets/` at build time (interactive pages
  only) and `--check` floors on hash drift — this stays the single
  source, never a second hand copy.
- Source: https://registry.npmjs.org/@alpinejs/csp/-/csp-3.17.6.tgz
  Tarball integrity verified against the registry record
  (sha512-QK16UCE0RKyjeq2adGJkXsnDJ86hMensjw93+BybnEgcUz4dMy+e0lhucWjCZpNoKqfiyUBqYHckwVMOCanNuQ==,
  shasum e32b06211fd23eeeabdc21807ab9756e6eb13026).
- File sha256: 4f1fac7f289fcd8ef4d00f8d0d99a002afe0bcc98c8807bc585b0992bf7fc892
  (pinned by `tools/kit_ui.py --fixtures`; a silent swap floors).
- Licence: MIT, Caleb Porzio and contributors —
  `LICENSE-alpine.md` beside this file (upstream repo
  alpinejs/alpine at the release commit).
- Bump process: human diff review (references/pin-bump-review.md),
  update version in filename, this record, LICENSES.md, the
  fixture sha256, and re-run fixtures + browser proof.
