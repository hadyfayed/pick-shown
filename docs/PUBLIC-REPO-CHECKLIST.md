# Public repo checklist (Phase C, prepare-only)

Nothing here is published. Hady approves each publish step; no push
without his account + explicit go-ahead.

- [ ] Confirm repo name/owner (name is permanent once public)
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
      from a clean clone on macOS. `get.sh` exists (local archive +
      checksum verified 2026-12-20); at publish fill in pinned
      `<OWNER>/<REPO>` URL + archive SHA-256 in `get.sh`, README,
      llms.txt, then test the real curl one-liner + inspect-first
- [ ] Marketplace manifest validated (`.claude-plugin/marketplace.json`),
      owner/version/repo URL filled
- [ ] Tagged release via `tools/make_release.py`: zip + tar.gz +
      lite archive + SHA256SUMS + CHANGELOG entry
- [ ] Topics: agent-skills, design, figcraft, svg, rtl, arabic
- [ ] CONTRIBUTING.md + issue templates decision
- [ ] Support surface decision: issues on/off, response expectations
