# Pick Shown Open-Source Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Copy the live kit into `/Users/hadyfayed/Projects/pick-shown`, rename the public identity to Pick Shown, and publish a public GitHub repo `hadyfayed/pick-shown` under MIT.

**Architecture:** The Downloads live kit stays the source copy. The project folder becomes the git repo. Public names, archive defaults, licence records, and generated docs change. Internal plugin IDs, historical notes, frozen hashes, tagged zip release, and product features stay out of this pass.

**Tech Stack:** Existing kit files (Markdown, shell, Python), `git`, GitHub CLI `gh`, kit detector.

## Global Constraints

- Working name: Pick Shown
- GitHub repo: `hadyfayed/pick-shown` (public)
- Kit-original licence: MIT
- Domain purchase: None
- Project folder: `/Users/hadyfayed/Projects/pick-shown`
- Source of truth for the copy: `/Users/hadyfayed/Downloads/esegments-design-kit-v14-live/esegments-design-kit-0.1.0`
- Leave untouched: `/Users/hadyfayed/Downloads/esegments-design-kit-v14-review/` and the original zip
- Kit version stays `0.1.0`
- Do not record frozen lockfile hashes
- Do not run `kit_upgrade.py apply`
- Do not create a tagged GitHub Release or fill `get.sh` archive SHA
- Do not start kit-user intake or Safa Works
- Name/trademark/Arabic review remain UNVERIFIED
- Internal plugin IDs such as `dev.esegments.mark-tools` stay unchanged
- Historical CHANGELOG, FINDINGS, COMMITS, and skill-failure mentions of E-Segments stay unchanged
- Other NOTICE product trademarks stay: cobra-term, fang-kit, git-talon, scorpion-db, raptor-stack, mantis-colony
- Do not push if the detector floors
- First public artifact is the repo itself
- `move_agent_to_root` is unavailable in this session; work with absolute paths under `/Users/hadyfayed/Projects/pick-shown`

## File map

Copy destination: kit tree under `/Users/hadyfayed/Projects/pick-shown`, keeping `docs/superpowers/`.

Public identity files to modify after the copy:

- `README.md`, `AGENTS.md`, `llms.txt`, `LICENSE`, `LICENSES.md`, `NOTICE`, `FINDINGS.md`
- `get.sh`, `install.sh`
- `tools/publish.sh`, `tools/make_release.py`, `tools/kit_upgrade.py`, `kit-upgrade.py`
- `tools/catalog.py`, `tools/docs_site.py`
- `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`
- `evals/evals.schema.json`, `references/rivals.json`
- `skills/exa-search/bin/exa.py`, `tools/skills_lock.py` User-Agent strings
- `tests/package.json`, `tests/package-lock.json`
- `plugins-vcpc/README.md`
- Regenerated: `docs/site/*.html` via `python3 tools/docs_site.py`

Do not copy: `figcraft/`, `vendor/`, `apps/`, `.kit-backup/`, `.kit-session.json`, `.kit-mcp.json`, `SHA256SUMS.txt`, `COMMITS.txt`, `RELEASE.txt`

---

### Task 1: Copy the live kit into the project folder

**Files:**
- Copy from: `/Users/hadyfayed/Downloads/esegments-design-kit-v14-live/esegments-design-kit-0.1.0`
- Keep: `/Users/hadyfayed/Projects/pick-shown/docs/superpowers/`
- Test: destination contains `AGENTS.md` and the spec file

**Interfaces:**
- Consumes: live kit tree
- Produces: working tree at `/Users/hadyfayed/Projects/pick-shown` with kit files plus existing spec/plan

- [ ] **Step 1: Confirm source and destination**

Run:

```bash
test -f /Users/hadyfayed/Downloads/esegments-design-kit-v14-live/esegments-design-kit-0.1.0/AGENTS.md
test -f /Users/hadyfayed/Projects/pick-shown/docs/superpowers/specs/2026-12-21-pick-shown-oss-design.md
test -f /Users/hadyfayed/Downloads/esegments-design-kit-v14-review/esegments-design-kit-0.1.0/README.md
```

Expected: all three `test` commands exit 0.

- [ ] **Step 2: Copy kit files without clobbering the spec**

Run:

```bash
rsync -a \
  --exclude '.git/' \
  --exclude 'figcraft/' \
  --exclude 'vendor/' \
  --exclude 'apps/' \
  --exclude '.kit-backup/' \
  --exclude '.kit-cache/' \
  --exclude '.kit-session.json' \
  --exclude '.kit-mcp.json' \
  --exclude '.kit-upgrade.json' \
  --exclude 'SHA256SUMS.txt' \
  --exclude 'COMMITS.txt' \
  --exclude 'RELEASE.txt' \
  --exclude 'projects/' \
  --exclude 'examples/' \
  --exclude 'docs/superpowers/' \
  /Users/hadyfayed/Downloads/esegments-design-kit-v14-live/esegments-design-kit-0.1.0/ \
  /Users/hadyfayed/Projects/pick-shown/
mkdir -p /Users/hadyfayed/Projects/pick-shown/projects /Users/hadyfayed/Projects/pick-shown/examples
test -f /Users/hadyfayed/Downloads/esegments-design-kit-v14-live/esegments-design-kit-0.1.0/projects/README.md && cp /Users/hadyfayed/Downloads/esegments-design-kit-v14-live/esegments-design-kit-0.1.0/projects/README.md /Users/hadyfayed/Projects/pick-shown/projects/README.md
test -f /Users/hadyfayed/Downloads/esegments-design-kit-v14-live/esegments-design-kit-0.1.0/examples/README.md && cp /Users/hadyfayed/Downloads/esegments-design-kit-v14-live/esegments-design-kit-0.1.0/examples/README.md /Users/hadyfayed/Projects/pick-shown/examples/README.md
```

Expected: `AGENTS.md`, `LICENSE`, and `docs/superpowers/specs/2026-12-21-pick-shown-oss-design.md` all exist under `/Users/hadyfayed/Projects/pick-shown`.

- [ ] **Step 3: Confirm review extract is unchanged**

Run:

```bash
shasum -a 256 /Users/hadyfayed/Downloads/esegments-design-kit-v14-review/esegments-design-kit-0.1.0/README.md
grep -n 'E-Segments design kit' /Users/hadyfayed/Downloads/esegments-design-kit-v14-review/esegments-design-kit-0.1.0/README.md | head
```

Expected: review README still starts with `# E-Segments design kit`.

---

### Task 2: Add a public-identity check that fails before the rename

**Files:**
- Create: `/Users/hadyfayed/Projects/pick-shown/tools/public_identity_check.py`
- Test: run that script

**Interfaces:**
- Consumes: public identity files listed in the file map
- Produces: exit 0 only when those files use Pick Shown / `pick-shown` and do not use `E-Segments design kit`, `E-Segments Kit`, or `esegments-design-kit`

- [ ] **Step 1: Write the failing check**

Create `tools/public_identity_check.py` with this exact content:

```python
#!/usr/bin/env python3
"""Fail if public identity files still use the old kit name."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
FILES = [
    "README.md", "AGENTS.md", "llms.txt", "LICENSE", "LICENSES.md", "NOTICE",
    "get.sh", "install.sh", "tools/publish.sh", "tools/make_release.py",
    "tools/catalog.py", "tools/docs_site.py",
    ".claude-plugin/plugin.json", ".claude-plugin/marketplace.json",
    "evals/evals.schema.json", "references/rivals.json",
    "tests/package.json", "plugins-vcpc/README.md",
]
FORBIDDEN = ("E-Segments design kit", "E-Segments Kit", "esegments-design-kit")
REQUIRED = {
    "README.md": "Pick Shown",
    "LICENSE": "Copyright (c) 2026 Pick Shown",
    "NOTICE": "Pick Shown",
    "tools/publish.sh": "pick-shown",
    "get.sh": "pick-shown",
}

def main():
    floors = []
    for rel in FILES:
        text = (ROOT / rel).read_text()
        for bad in FORBIDDEN:
            if bad in text:
                floors.append(f"{rel}: still contains {bad!r}")
    for rel, needle in REQUIRED.items():
        if needle not in (ROOT / rel).read_text():
            floors.append(f"{rel}: missing {needle!r}")
    if floors:
        print("PUBLIC IDENTITY FLOOR")
        print("\n".join(floors))
        return 1
    print("PUBLIC IDENTITY PASS")
    return 0

if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 2: Run the check and confirm it fails**

Run:

```bash
python3 /Users/hadyfayed/Projects/pick-shown/tools/public_identity_check.py
```

Expected: exit 1 and `PUBLIC IDENTITY FLOOR`.

---

### Task 3: Rename legal and front-door identity files

**Files:**
- Modify: `README.md`, `AGENTS.md`, `llms.txt`, `LICENSE`, `LICENSES.md`, `NOTICE`, `FINDINGS.md`, `plugins-vcpc/README.md`
- Test: `python3 tools/public_identity_check.py` still fails on remaining files, but README/LICENSE/NOTICE required strings pass those three files

**Interfaces:**
- Consumes: copied kit files
- Produces: Pick Shown display name, MIT human pick recorded, KIT-004 closed, KIT-005 still open

- [ ] **Step 1: Update LICENSE copyright**

Replace the first copyright line with:

```
Copyright (c) 2026 Pick Shown
```

- [ ] **Step 2: Update NOTICE**

Replace the NOTICE body with:

```
Pick Shown — idea to product, design included, human decides.

Kit-original material: MIT (see LICENSE). Human pick 2026-12-21: MIT.

Trademarks: "Pick Shown", the Pick Shown name/logo, and product names
(cobra-term, fang-kit, git-talon, scorpion-db, raptor-stack,
mantis-colony) are NOT licensed under MIT. Forks must rename.

Third-party material is fetched at install at pinned commits, never
vendored, and keeps its upstream licence — see LICENSES.md and
skills-lock.json. Qwen-Image 2.1 outputs are non-commercial/research
only and never ship (see LICENSES.md).
```

- [ ] **Step 3: Update LICENSES.md kit-original sentence**

Replace:

```
Kit-original material (the studio's own skills text, tools, plugins, docs)
is MIT-licensed (LICENSE, decided 2026-12-21); trademarks reserved in NOTICE.
```

with:

```
Kit-original material (the studio's own skills text, tools, plugins, docs)
is MIT-licensed (LICENSE, human pick 2026-12-21); trademarks reserved in NOTICE.
```

- [ ] **Step 4: Update README, AGENTS.md, llms.txt, plugins-vcpc README**

In `/Users/hadyfayed/Projects/pick-shown`:

- `README.md` first heading: `# Pick Shown`
- `README.md` archive/install examples: replace `esegments-design-kit` with `pick-shown` and `esegments-design-kit-0.1.0` with `pick-shown-0.1.0`
- `README.md` licence summary: `Pick Shown name/logo/product names are trademarks`
- `AGENTS.md` first heading: `# AGENTS.md — Pick Shown kit`
- `llms.txt` first heading: `# Pick Shown`
- `llms.txt` trademark sentence: `Pick Shown trademarks reserved (NOTICE)`
- `llms.txt` install dir example: `--dir ./pick-shown`
- `plugins-vcpc/README.md` first heading: `# Pick Shown VectorCraft / PhotoCraft plug-ins`

Do not change `dev.esegments.` plugin IDs in `plugins-vcpc/README.md`.

- [ ] **Step 5: Close KIT-004 and leave KIT-005 open**

In `FINDINGS.md`, replace the KIT-004 row status/action/evidence so it records the human MIT pick. Keep KIT-005 `open`. Exact KIT-004 replacement row:

```
| KIT-004 | Kit-original licence undecided; no LICENSE file ships | LICENSES.md; README licence note | gap | floor | hady | fixed | human pick 2026-12-21: MIT | LICENSE copyright Pick Shown; LICENSES.md records human MIT pick | 2026-12-21 |
```

- [ ] **Step 6: Spot-check the legal files**

Run:

```bash
grep -n 'Pick Shown' /Users/hadyfayed/Projects/pick-shown/README.md | head
grep -n 'Copyright (c) 2026 Pick Shown' /Users/hadyfayed/Projects/pick-shown/LICENSE
grep -n 'Pick Shown' /Users/hadyfayed/Projects/pick-shown/NOTICE | head
grep -n 'KIT-004' /Users/hadyfayed/Projects/pick-shown/FINDINGS.md
grep -n 'KIT-005' /Users/hadyfayed/Projects/pick-shown/FINDINGS.md
```

Expected: Pick Shown strings present; KIT-004 `fixed`; KIT-005 still `open`.

---

### Task 4: Rename archive, install, and publish defaults

**Files:**
- Modify: `get.sh`, `install.sh`, `tools/publish.sh`, `tools/make_release.py`, `tools/kit_upgrade.py`, `kit-upgrade.py`
- Test: those files contain `pick-shown` and not `esegments-design-kit`

**Interfaces:**
- Consumes: renamed display identity from Task 3
- Produces: archive/repo defaults `pick-shown`; `get.sh` URL remains a placeholder; `DEFAULT_ARCHIVE_SHA256` stays empty

- [ ] **Step 1: Update get.sh public defaults**

Apply these replacements in `get.sh`:

- `E-Segments design kit` → `Pick Shown`
- `esegments-design-kit-0.1.0` → `pick-shown-0.1.0`
- `esegments-design-kit-${KIT_VERSION}` → `pick-shown-${KIT_VERSION}`
- `./esegments-design-kit` → `./pick-shown`

Leave `DEFAULT_ARCHIVE_URL` host as `https://github.com/<OWNER>/<REPO>/...` and leave `DEFAULT_ARCHIVE_SHA256=""`.

- [ ] **Step 2: Update install.sh banners**

Replace `E-Segments design kit` with `Pick Shown` in `install.sh`.

- [ ] **Step 3: Update publish.sh defaults without running it**

In `tools/publish.sh`:

- comment name `esegments-design-kit` → `pick-shown`
- `REPO_NAME="${KIT_REPO_NAME:-esegments-design-kit}"` → `REPO_NAME="${KIT_REPO_NAME:-pick-shown}"`
- zip/tar names `esegments-design-kit` → `pick-shown`
- release title `E-Segments Kit v$VERSION` → `Pick Shown v$VERSION`

Do not run `sh tools/publish.sh`.

- [ ] **Step 4: Update make_release.py archive names**

In `tools/make_release.py`:

- `esegments-design-kit commit list` → `pick-shown commit list`
- `esegments-design-kit.zip` → `pick-shown.zip`
- `name = f"esegments-design-kit-{version}"` → `name = f"pick-shown-{version}"`
- `OUT / "esegments-design-kit.zip"` → `OUT / "pick-shown.zip"`
- `OUT / "esegments-design-kit.tar.gz"` → `OUT / "pick-shown.tar.gz"`

- [ ] **Step 5: Update kit_upgrade fixture archive names in both copies**

In both `tools/kit_upgrade.py` and root `kit-upgrade.py`, replace:

- `esegments-design-kit-0.2.0` → `pick-shown-0.2.0`
- `esegments-design-kit.zip` → `pick-shown.zip`

Do not run `kit_upgrade.py apply`.

- [ ] **Step 6: Verify archive defaults**

Run:

```bash
grep -n 'esegments-design-kit\|E-Segments design kit\|E-Segments Kit' \
  /Users/hadyfayed/Projects/pick-shown/get.sh \
  /Users/hadyfayed/Projects/pick-shown/install.sh \
  /Users/hadyfayed/Projects/pick-shown/tools/publish.sh \
  /Users/hadyfayed/Projects/pick-shown/tools/make_release.py \
  /Users/hadyfayed/Projects/pick-shown/tools/kit_upgrade.py \
  /Users/hadyfayed/Projects/pick-shown/kit-upgrade.py
grep -n 'DEFAULT_ARCHIVE_SHA256=""' /Users/hadyfayed/Projects/pick-shown/get.sh
grep -n '<OWNER>/<REPO>' /Users/hadyfayed/Projects/pick-shown/get.sh
```

Expected: first grep prints nothing; SHA placeholder and `<OWNER>/<REPO>` remain.

---

### Task 5: Rename plugin manifests, generated docs sources, and leftover public IDs

**Files:**
- Modify: `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `tools/catalog.py`, `tools/docs_site.py`, `evals/evals.schema.json`, `references/rivals.json`, `skills/exa-search/bin/exa.py`, `tools/skills_lock.py`, `tests/package.json`, `tests/package-lock.json`
- Regenerate: `docs/site/*.html`
- Test: `python3 tools/public_identity_check.py`

**Interfaces:**
- Consumes: Tasks 3–4 public strings
- Produces: public identity check exit 0

- [ ] **Step 1: Update Claude plugin manifests**

`.claude-plugin/plugin.json`:

- `"name": "pick-shown"`
- description starts with `Pick Shown —`
- author name `Pick Shown`

`.claude-plugin/marketplace.json`:

- top-level `"name": "pick-shown"`
- owner name `Pick Shown`
- metadata description starts with `Pick Shown —`
- plugin entry `"name": "pick-shown"`

- [ ] **Step 2: Update docs generators and leftover public IDs**

- `tools/catalog.py`: `Skill catalog — Pick Shown`
- `tools/docs_site.py`: `Pick Shown` in the page title suffix and first-5-minutes heading
- `evals/evals.schema.json`: `"$id": "pick-shown/evals.schema.json"`
- `references/rivals.json`: `"name": "pick-shown (this kit)"` and evidence text `unpublished` may stay; change `licence undecided` to `MIT human pick 2026-12-21`
- `skills/exa-search/bin/exa.py`: User-Agent `pick-shown/1.0 (Exa REST helper)`
- `tools/skills_lock.py`: User-Agent `pick-shown-check`
- `tests/package.json` and `tests/package-lock.json`: `pick-shown-tests`

- [ ] **Step 3: Regenerate the docs site and catalog**

Run:

```bash
python3 /Users/hadyfayed/Projects/pick-shown/tools/docs_site.py
python3 /Users/hadyfayed/Projects/pick-shown/tools/catalog.py
python3 /Users/hadyfayed/Projects/pick-shown/tools/docs_site.py --check
python3 /Users/hadyfayed/Projects/pick-shown/tools/catalog.py --check
```

Expected: both generators exit 0; `--check` exits 0; `docs/site/index.html` contains `Pick Shown`; `catalog/catalog.html` contains `Pick Shown`.

- [ ] **Step 4: Run the public identity check**

Run:

```bash
python3 /Users/hadyfayed/Projects/pick-shown/tools/public_identity_check.py
```

Expected: exit 0 and `PUBLIC IDENTITY PASS`.

If it floors on a listed file, fix that file and re-run. Do not add historical CHANGELOG/FINDINGS/skill-failure files to the check.

---

### Task 6: Run the kit detector and stop on floor

**Files:**
- Test: `tools/detector.py`

**Interfaces:**
- Consumes: renamed project tree
- Produces: detector summary with 0 floor, or a stop

- [ ] **Step 1: Run detector summary**

Run:

```bash
python3 /Users/hadyfayed/Projects/pick-shown/tools/detector.py /Users/hadyfayed/Projects/pick-shown --summary
```

Expected: exit 0 and 0 floor. Notes are allowed.

- [ ] **Step 2: Confirm frozen hashes were not rewritten**

Run:

```bash
python3 - <<'PY'
import json
from pathlib import Path
p=Path("/Users/hadyfayed/Projects/pick-shown/skills-lock.json")
src=Path("/Users/hadyfayed/Downloads/esegments-design-kit-v14-live/esegments-design-kit-0.1.0/skills-lock.json")
print("lock_unchanged", p.read_bytes()==src.read_bytes())
PY
```

Expected: `lock_unchanged True`.

- [ ] **Step 3: Stop if detector floors**

If Step 1 exits non-zero, do not init a public remote. Fix only rename-caused floors, re-run detector, then continue.

---

### Task 7: Create the public GitHub repo and push main

**Files:**
- Create: git repo in `/Users/hadyfayed/Projects/pick-shown`
- Modify: `FINDINGS.md` KIT-005 after the public URL exists

**Interfaces:**
- Consumes: detector-clean renamed tree
- Produces: public `https://github.com/hadyfayed/pick-shown`

- [ ] **Step 1: Init git if needed**

Run:

```bash
cd /Users/hadyfayed/Projects/pick-shown
git rev-parse --is-inside-work-tree 2>/dev/null || git init -b main
git status --porcelain | head
```

Expected: working tree listed; no remote required yet.

- [ ] **Step 2: Create the first commit required to publish**

The human approved this spec and the public publish path. Publishing needs a first commit.

Run:

```bash
cd /Users/hadyfayed/Projects/pick-shown
git add -A
git status
git commit -m "$(cat <<'EOF'
Publish Pick Shown 0.1.0 as a public MIT kit.

EOF
)"
git status
```

Expected: commit succeeds; no `.env` or secrets in the commit. If a hook fails, fix and create a new commit.

- [ ] **Step 3: Create and push the public repo**

Run:

```bash
cd /Users/hadyfayed/Projects/pick-shown
gh repo view hadyfayed/pick-shown >/dev/null 2>&1 && { echo 'repo already exists, stop'; exit 2; }
gh repo create hadyfayed/pick-shown --public --source=. --remote=origin --push
```

Expected: `gh` prints the new repo URL. Do not create a release. Do not run `tools/publish.sh`.

- [ ] **Step 4: Verify the public repo contents**

Run:

```bash
gh repo view hadyfayed/pick-shown --json name,visibility,url
gh api repos/hadyfayed/pick-shown/contents/README.md --jq .content | base64 -d | head -5
gh api repos/hadyfayed/pick-shown/contents/LICENSE --jq .content | base64 -d | head -3
gh api repos/hadyfayed/pick-shown/contents/NOTICE --jq .content | base64 -d | head -5
```

Expected: `"visibility":"PUBLIC"`; README starts with `# Pick Shown`; LICENSE has `Copyright (c) 2026 Pick Shown`; NOTICE names Pick Shown.

- [ ] **Step 5: Record KIT-005 evidence without claiming the one-liner works**

Update KIT-005 to stay honest: public repo exists, tagged release and remote `get.sh` one-liner are still unproven. Replacement intent:

```
| KIT-005 | Public repo exists; tagged release and remote get.sh one-liner still unproven | https://github.com/hadyfayed/pick-shown | gap | high | executor | open | action: public repo pushed 2026-12-21; tagged zip release and get.sh SHA fill still pending | gh repo view public; get.sh DEFAULT_ARCHIVE_SHA256 still empty | 2026-12-21 |
```

If this FINDINGS edit happens after the first push, make a second commit and `git push origin HEAD`.

- [ ] **Step 6: Final verification**

Run:

```bash
python3 /Users/hadyfayed/Projects/pick-shown/tools/public_identity_check.py
python3 /Users/hadyfayed/Projects/pick-shown/tools/detector.py /Users/hadyfayed/Projects/pick-shown --summary
grep -n 'E-Segments design kit' /Users/hadyfayed/Downloads/esegments-design-kit-v14-review/esegments-design-kit-0.1.0/README.md | head
```

Expected: identity PASS; detector 0 floor; review extract still titled E-Segments.

## Self-review against the spec

- Name, MIT, public repo, no domain purchase: Tasks 3 and 7
- Copy from live kit, leave review extract: Task 1
- Public identity rename, keep plugin IDs and history: Tasks 3–5
- No frozen hashes, no kit_upgrade apply: Tasks 4 and 6
- Detector before push: Task 6
- First artifact is the repo, no tagged release: Task 7
- KIT-004 closed, KIT-005 stays open until release/one-liner: Tasks 3 and 7
- Product work out of scope: no task adds stage/PM/spec/factory features
