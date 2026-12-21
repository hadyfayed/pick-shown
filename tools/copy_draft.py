#!/usr/bin/env python3
"""Draft COPY.md from INVENTORY.md + TONE.md; approval stays human.

Usage:
  copy_draft.py PROJECT                 # draft, awaiting-approval
  copy_draft.py PROJECT --approve "name YYYY-MM-DD"
  copy_draft.py --fixtures

Draft mode parses tagged fields (key: value lines, bullets, and
## headings) from INVENTORY.md/TONE.md — name/offer/audience/pages/
voice/prices/proof/contact/cta/languages — and writes COPY.md with a
heading per page/section, body copy taken only from those facts, and
labelled [PLACEHOLDER: price ...] where prices are missing. Nothing
is invented: a section with no supplied copy carries a labelled
placeholder, and the draft is marked `Human verdict:
awaiting-approval`. STATUS.md is set to copy-awaiting-human. When
tools/copy_check.py sits beside this tool it is run on COPY.md and
its output/exit code are honoured (Floor findings exit 1, draft
still written for the human to fix).

Refusals (exit 2): no INVENTORY.md; COPY.md already carries a
recorded copy-approved verdict (drafting must not erase approval);
COPY.md holds substantive human copy that is neither a template
skeleton nor a previous copy_draft/brief_apply draft.

--approve records approval ONLY when explicitly passed, with a
non-generic human name and a real ISO date: it rewrites the verdict
line to `copy-approved: <name> <date>` (the stage_check format;
multi-word names are hyphen-joined on that line, full name kept in
the Human verdict line) and sets STATUS.md to copy-approved. It
never drafts or edits copy itself.
"""
import argparse
import re
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

ALIASES = {
    "name": "name", "project": "name", "brand": "name",
    "offer": "offer", "product": "offer", "services": "offer",
    "audience": "audience", "customers": "audience",
    "pages": "pages", "sections": "pages", "screens": "pages",
    "pages/sections": "pages",
    "voice": "voice", "tone": "voice",
    "prices": "prices", "pricing": "prices", "price": "prices",
    "proof": "proof", "evidence": "proof",
    "contact": "contact", "cta": "cta",
    "languages": "languages", "language": "languages",
    "url": "url", "constraints": "constraints",
    "words we use": "words_use", "words we never use": "words_never",
}
GENERIC = {"", "human", "team", "tbd", "todo", "someone", "anyone",
           "unassigned"}
PH = "[PLACEHOLDER: {what} — owner to supply; not invented]"


def parse_fields(text):
    fields = {}
    m = re.search(r"(?m)^#\s+(?:Inventory|Tone|Copy)\s+—\s+(.+?)(?:\s*\(.*)?$",
                  text)
    if m:
        fields.setdefault("name", m.group(1).strip())
    cur, buf = None, []
    def flush():
        if cur is None:
            return
        body = "\n".join(buf).strip()
        key = ALIASES.get(cur.strip().lower())
        if key and body and key not in fields:
            fields[key] = body
    for ln in text.splitlines():
        hm = re.match(r"#{2,6}\s+(.+?)\s*$", ln)
        if hm:
            flush(); cur, buf = hm.group(1), []
        elif cur is not None:
            buf.append(ln)
    flush()
    for ln in text.splitlines():
        m = re.match(r"\s*(?:[-*]\s*)?\**([A-Za-z][\w /-]{0,40}?)\**\s*:\s*(\S.*)$",
                     ln)
        if not m or ln.lstrip().startswith("#"):
            continue
        key = ALIASES.get(re.sub(r"\s+", " ",
                                 m.group(1).strip().lower()))
        if key and key not in fields:
            v = m.group(2).strip()
            # strip brief_apply's provenance suffix
            v = re.sub(r"\s*\(observed, from brief\)$", "", v)
            fields[key] = v
    return fields


def split_list(v):
    out = []
    for p in re.split(r"[\n;,]", v or ""):
        p = re.sub(r"^\s*(?:[-*]|\d+[.)])\s*", "", p).strip()
        if p and "[PLACEHOLDER" not in p:
            out.append(p)
    return out


def usable(v):
    return v if v and "[PLACEHOLDER" not in v else None


def build_copy(project, f, today):
    name = usable(f.get("name")) or project.name
    offer = usable(f.get("offer"))
    pages = split_list(f.get("pages"))
    sections = pages or ["Overview"]
    parts = [
        f"# Copy — {name} (full text first, approved before layout)",
        "<!-- copy_draft: draft " + today + " -->",
        "",
        "Status: draft awaiting-approval. Drafted only from "
        "INVENTORY.md + TONE.md facts; gaps are labelled placeholders, "
        "never invented.",
        "",
        f"## {name}",
        "",
        offer or PH.format(what="offer"),
        "",
        f"Audience: {usable(f.get('audience')) or PH.format(what='audience')}",
    ]
    if usable(f.get("voice")):
        parts += ["", f"Voice (from TONE.md, guide for edits): {f['voice']}"]
    for i, s in enumerate(sections):
        if s.lower() in (name.lower(), "pricing", "proof", "contact"):
            continue  # fixed sections below; avoid duplicate headings
        body = offer if i == 0 and offer else \
            PH.format(what=f"section copy for {s}")
        parts += ["", f"## {s}", "", body]
    parts += [
        "", "## Pricing", "",
        usable(f.get("prices"))
        or "[PLACEHOLDER: price — owner to supply; not invented]",
        "", "## Proof", "",
        usable(f.get("proof")) or PH.format(what="proof"),
        "", "## Contact", "",
        usable(f.get("contact")) or PH.format(what="contact"),
        f"CTA: {usable(f.get('cta')) or PH.format(what='cta')}",
    ]
    if usable(f.get("languages")):
        parts += ["", f"Languages: {f['languages']}. Arabic copy is "
                      "authored as Arabic; untranslated Arabic is a "
                      "labelled placeholder, UNVERIFIED until reviewed."]
    parts += [
        "",
        "Fact placeholders (price/quote/rating — labelled, tracked): "
        "see PLACEHOLDERS.md.",
        "Human verdict: awaiting-approval",
        "",
    ]
    return "\n".join(parts)


def set_status(project, stage, note):
    p = project / "STATUS.md"
    line = f"Stage: {stage}. {note}"
    if p.exists():
        text = p.read_text(encoding="utf-8", errors="ignore")
        if re.search(r"(?m)^Stage:.*$", text):
            text = re.sub(r"(?m)^Stage:.*$", line, text, count=1)
        else:
            text = text.rstrip() + "\n\n" + line + "\n"
    else:
        text = f"# STATUS — {project.name}\n\n{line}\n"
    p.write_text(text, encoding="utf-8")


def approved_verdict(text):
    for m in re.finditer(r"copy-approved:\s*(\S+)\s+(\d{4}-\d{2}-\d{2})",
                         text, re.I):
        if m.group(1).lower() not in GENERIC \
                and not m.group(1).startswith("["):
            try:
                date.fromisoformat(m.group(2))
                return m.group(0)
            except ValueError:
                pass
    return None


def is_replaceable(text):
    if not text.strip():
        return True
    if "copy_draft: draft" in text or "brief_apply: brief:" in text:
        return True
    # template skeleton: placeholder/instruction lines only, no prose
    body = [ln for ln in text.splitlines()
            if ln.strip() and not ln.lstrip().startswith(("#", "<!--"))
            and "[PLACEHOLDER" not in ln and "{{" not in ln
            and not re.match(r"(?i)^(hero headline|sub|sections|"
                             r"pricing/faq/cta|meta/og|arabic|fact "
                             r"placeholders|human verdict|copy-approved|"
                             r"copy-deferred-human)\b", ln.strip())]
    return not body


def run_copy_check(copy_path):
    tool = Path(__file__).resolve().parent / "copy_check.py"
    if not tool.exists():
        print("copy_draft: copy_check.py not present beside tool; "
              "copy gate UNVERIFIED")
        return 0
    r = subprocess.run([sys.executable, str(tool), str(copy_path)],
                       capture_output=True, text=True)
    print(r.stdout, end="")
    if r.stderr:
        print(r.stderr, end="", file=sys.stderr)
    return r.returncode


def draft(project, today=None):
    today = today or date.today().isoformat()
    project = Path(project)
    inv = project / "INVENTORY.md"
    if not inv.is_file():
        print(f"copy_draft: INVENTORY.md not found in {project} — "
              "inventory first (brief_apply.py or templates/)",
              file=sys.stderr)
        return 2
    copy_path = project / "COPY.md"
    if copy_path.exists():
        old = copy_path.read_text(encoding="utf-8", errors="ignore")
        verdict = approved_verdict(old)
        if verdict:
            print(f"copy_draft: COPY.md already carries {verdict!r}; "
                  "refusing to erase a recorded approval — reset the "
                  "project or edit COPY.md by hand", file=sys.stderr)
            return 2
        if not is_replaceable(old):
            print("copy_draft: COPY.md holds substantive human copy "
                  "(not a template/draft); refusing to overwrite",
                  file=sys.stderr)
            return 2
    f = parse_fields(inv.read_text(encoding="utf-8", errors="ignore"))
    tone = project / "TONE.md"
    if tone.is_file():
        for k, v in parse_fields(
                tone.read_text(encoding="utf-8", errors="ignore")).items():
            f.setdefault(k, v)
    copy_path.write_text(build_copy(project, f, today), encoding="utf-8")
    print(f"write {copy_path} (draft awaiting-approval)")
    set_status(project, "copy-awaiting-human",
               f"COPY.md draft {today}, Human verdict: "
               "awaiting-approval — design does not start before "
               "approval.")
    print(f"write {project / 'STATUS.md'} (copy-awaiting-human)")
    rc = run_copy_check(copy_path)
    if rc != 0:
        print("copy_draft: copy_check Floor findings above; draft "
              "written for human fix, not approved", file=sys.stderr)
        return 1
    return 0


def approve(project, spec, today=None):
    project = Path(project)
    parts = spec.strip().rsplit(None, 1)
    if len(parts) != 2:
        print('copy_draft: --approve needs "name YYYY-MM-DD"',
              file=sys.stderr)
        return 2
    name, when = parts
    if name.strip().lower() in GENERIC or name.startswith("["):
        print(f"copy_draft: approver {name!r} is generic; record the "
              "actual human", file=sys.stderr)
        return 2
    try:
        date.fromisoformat(when)
    except ValueError:
        print(f"copy_draft: approval date {when!r} is not YYYY-MM-DD",
              file=sys.stderr)
        return 2
    copy_path = project / "COPY.md"
    if not copy_path.is_file():
        print("copy_draft: no COPY.md to approve — draft first",
              file=sys.stderr)
        return 2
    text = copy_path.read_text(encoding="utf-8", errors="ignore")
    machine = re.sub(r"\s+", "-", name.strip())
    verdict = (f"Human verdict: approved by {name.strip()} {when}\n"
               f"copy-approved: {machine} {when}")
    if re.search(r"(?m)^Human verdict:.*$", text):
        text = re.sub(r"(?m)^Human verdict:.*(?:\ncopy-approved:.*)?$",
                      verdict, text, count=1)
    else:
        text = text.rstrip() + "\n\n" + verdict + "\n"
    text = text.replace("Status: draft awaiting-approval",
                        "Status: approved")
    copy_path.write_text(text, encoding="utf-8")
    set_status(project, "copy-approved",
               f"COPY.md approved by {name.strip()} {when} "
               "(recorded via explicit --approve).")
    print(f"copy_draft: recorded copy-approved: {machine} {when} "
          f"in {copy_path}; STATUS copy-approved")
    return 0


def fixtures():
    checks = []
    def ok(cond, label):
        checks.append(bool(cond))
        print(("PASS " if cond else "FAIL ") + label)
    with tempfile.TemporaryDirectory() as td:
        proj = Path(td) / "acme"; proj.mkdir()
        ok(draft(proj) == 2, "refuses without INVENTORY.md")
        (proj / "INVENTORY.md").write_text(
            "# Inventory — Acme Widgets\n\n"
            "- Name: Acme Widgets\n"
            "- Offer: Widgets repaired in one visit\n"
            "- Audience: Small workshops\n"
            "- Pages/sections: Home, Pricing, Contact\n")
        (proj / "TONE.md").write_text(
            "# Tone — Acme Widgets\n\nVoice: plain, direct\n")
        ok(draft(proj, today="2026-12-20") == 0,
           "draft from INVENTORY+TONE (copy_check clean)")
        copy = (proj / "COPY.md").read_text()
        ok("## Home" in copy and "## Pricing" in copy,
           "headings/sections from pages")
        ok("[PLACEHOLDER: price" in copy,
           "missing price is labelled placeholder, not invented")
        ok("Human verdict: awaiting-approval" in copy
           and "copy-approved:" not in copy,
           "draft awaiting-approval, no approval recorded")
        ok("copy-awaiting-human" in (proj / "STATUS.md").read_text(),
           "STATUS set copy-awaiting-human")
        ok(approve(proj, "human 2026-12-20") == 2,
           "generic approver refused")
        ok(approve(proj, "hady not-a-date") == 2,
           "bad approval date refused")
        ok("copy-approved:" not in (proj / "COPY.md").read_text(),
           "refused approvals recorded nothing")
        ok(approve(proj, "hady 2026-12-20") == 0,
           "explicit --approve records approval")
        copy = (proj / "COPY.md").read_text()
        ok("copy-approved: hady 2026-12-20" in copy
           and "awaiting-approval" not in copy.split("Human verdict")[1],
           "verdict line is stage_check copy-approved format")
        ok("copy-approved" in (proj / "STATUS.md").read_text(),
           "STATUS set copy-approved")
        ok(draft(proj) == 2, "re-draft refuses to erase approval")
        # substantive human copy is protected; template skeleton is not
        proj2 = Path(td) / "beta"; proj2.mkdir()
        (proj2 / "INVENTORY.md").write_text("- Offer: Beta offer\n")
        (proj2 / "COPY.md").write_text("# Copy\n\nMy own words.\n")
        ok(draft(proj2) == 2 and "My own words" in
           (proj2 / "COPY.md").read_text(),
           "substantive human COPY protected")
        (proj2 / "COPY.md").write_text(
            "# Copy — beta\n\nHero headline (real writing, never "
            "placeholder):\nSub:\nHuman verdict:\n"
            "copy-approved: [PLACEHOLDER human] YYYY-MM-DD\n")
        ok(draft(proj2, today="2026-12-20") == 0,
           "template skeleton COPY replaceable")
    print(f"copy_draft fixtures: {sum(checks)}/{len(checks)} pass")
    return 0 if all(checks) else 1


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("project", nargs="?", help="project directory")
    ap.add_argument("--approve", metavar='"name YYYY-MM-DD"',
                    help="record explicit human approval (only path "
                         "that approves; never implied)")
    ap.add_argument("--fixtures", action="store_true",
                    help="run self-contained fixtures and exit")
    a = ap.parse_args(argv[1:])
    if a.fixtures:
        return fixtures()
    if not a.project:
        ap.error("PROJECT is required (or --fixtures)")
    if a.approve:
        return approve(Path(a.project), a.approve)
    return draft(Path(a.project))


if __name__ == "__main__":
    sys.exit(main(sys.argv))
