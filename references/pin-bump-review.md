# Pin-bump security gate (N5)

Third-party skills are this kit's main attack surface: instruction
files an agent will obey, fetched from other people's repos. The
control is **pin + hash + human diff review**. Scanners are signal
only (noisy, bypassable). Nothing here ever auto-updates.

## Standing rules

- Every third-party source is pinned to a 40-hex commit in
  `skills-lock.json` + the fetch scripts + `LICENSES.md` (checker
  fails if lockfile and fetch scripts drift).
- Fetched trees are rules-only (`*.md`/`*.yaml`), gitignored, and
  upstream code is never executed by install/fetch.
- `--frozen` installs verify installed trees against the lockfile
  `computedHash`. A null hash means "not yet recorded after a reviewed
  fetch" and frozen mode fails closed until recorded.

## Checking for updates (read-only)

```sh
python3 tools/skills_lock.py check-updates
```

Reports upstream HEAD vs pin, a GitHub compare (diff) link, and the
last-commit date. It fetches no skill content and changes nothing.

**Owner-activity check** before considering any bump: is the upstream
still maintained by the expected owner? Recent commits by the known
author/org, no ownership transfer, no long dormancy followed by a
sudden burst (abandoned-repo hijack pattern), licence file unchanged
in kind. If any answer is unclear, do not bump; record UNVERIFIED.

## Bumping a pin (human process)

1. `check-updates`; open the compare diff link. Read the **whole**
   diff of skill/rule files, not the commit messages.
2. Re-check the upstream `LICENSE` file at the new revision (licence
   file wins over README claims — see the excluded BSL example in
   LICENSES.md).
3. Hunt specifically for: new/changed triggers that shadow kit skills,
   instructions to run commands or install packages, credential or
   `.env` access, secrecy demands ("don't tell the user"), hooks/MCP
   additions, telemetry, greeting/identity scripts. Kit wrappers
   override known cases; new ones need wrapper overrides or rejection.
4. Update pin in fetch script + `skills-lock.json` + `LICENSES.md`
   together; fetch into a scratch copy first if the diff is large.
5. Run the report-only scan over the fetched trees and read findings
   in context (false positives expected; unexplained true positives
   block the bump):

   ```sh
   python3 tools/pin_bump_scan.py
   ```

6. Record the new hash and review the lockfile diff before committing:

   ```sh
   python3 tools/skills_lock.py record
   python3 tools/skills_lock.py verify --frozen
   ```

7. Commit pin + hash + LICENSES together, message naming the upstream
   and old→new pins. The reviewer is not the person who fetched.

## First hash recording

`computedHash` starts null for every entry (Phase A): hashes can only
be recorded from a real fetched tree on a machine that ran install.
First recording follows steps 5–6 above per entry and is reviewed like
a pin bump — it establishes the baseline every frozen install trusts.
