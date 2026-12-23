# Public repo checklist (Phase C, prepare-only)

Nothing here is published. Hady approves each publish step; no push
without his account + explicit go-ahead.

- [x] Confirm repo name/owner: hadyfayed/pick-shown (public)
- [ ] Licence/attribution audit: LICENSES.md current; third-party
      skills fetch-on-install only, zero vendor trees in git/archives
- [x] Decontamination: examples/ + projects/ gitignored and excluded
      from lite/full archives; neutral token starter (E2E fix 2026-12-20)
- [ ] Secret scan: no .env, keys, personal memory, sandbox paths
- [ ] First reviewed fetch: record lockfile hashes
      (`tools/skills_lock.py record`), frozen install verified
- [ ] CI green on GitHub: validate + install-matrix (macOS+Ubuntu)
      + visual (Playwright baselines committed from pinned env)
- [ ] README proof images render on GitHub; one-line install tested
      from a clean clone on macOS. `get.sh` carries the real pinned
      URL; archive SHA pin is filled into the tagged copy by
      `tools/publish.sh --publish` (archive contains get.sh, so the
      repo copy cannot self-pin). After the release exists, test
      the real curl one-liner + inspect-first; before that it is
      simulated locally over loopback (KIT_ALLOW_LOOPBACK_HTTP=1)
- [ ] Marketplace manifest validated (`.claude-plugin/marketplace.json`),
      owner/version/repo URL filled
- [ ] Tagged release: `sh tools/publish.sh --prepare` builds
      reproducible zip/tar.gz/lite + SHA256SUMS + pinned asset
      get.sh; `sh tools/publish.sh --publish` (hady's go) pins,
      tags v0.1.0, pushes, creates the release with
      docs/releases/v0.1.0.md. CHANGELOG entry done 2026-12-23
- [ ] Topics: agent-skills, design, figcraft, svg, rtl, arabic
- [ ] CONTRIBUTING.md + issue templates decision
- [ ] Support surface decision: issues on/off, response expectations
