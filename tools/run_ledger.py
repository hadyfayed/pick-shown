#!/usr/bin/env python3
"""Hash-chained run ledger + fail-closed run certificate (kit-original).

Evidence discipline (references/process-articles-adoption.md): the
ledger stores DIGESTS ONLY — never payloads, prompts, secrets, or
customer data. Each entry hashes the previous entry, so editing,
deleting, or reordering history breaks verification. A certificate
is WITHHELD (exit 1, no certificate body) unless the chain verifies
AND every required evidence kind is present AND no checkpoint is
left awaiting a human. Claim-vs-evidence: a claim entry with no
evidence digest is recorded but can never certify.

Entry kinds: claim, evidence, gate, checkpoint, approval, transfer.
Checkpoint entries carry the exact payload digest + alternatives
digest + consequence/blast-radius + gate-policy version; approvals
are scoped (scope + expiry) — an expired or out-of-scope approval
does not certify, and silence/timeout is never approval.

Usage:
  run_ledger.py append LEDGER.jsonl --kind evidence --actor agent \
      --claim "detector PASS" --evidence-file checks/detector.json \
      [--policy-version gate-v3] [--scope launch] \
      [--expires 2026-12-22T00:00:00+03:00] [--at ISO] [--json]
  run_ledger.py verify LEDGER.jsonl [--json]
  run_ledger.py certificate LEDGER.jsonl --require evidence,gate \
      [--now ISO] [--json]
  run_ledger.py --fixtures
Exit: 0 ok/certified, 1 verify failed or certificate withheld, 2 usage.
"""
import argparse
import hashlib
import re
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

KINDS = {"claim", "evidence", "gate", "checkpoint", "approval", "transfer"}
GENESIS = "0" * 64
DIGEST = re.compile(r"^[0-9a-f]{64}$")
ENTRY_KEYS = {"seq", "at", "kind", "actor", "claim_digest",
              "evidence_digests", "policy_version", "scope",
              "expires", "alternatives_digest",
              "consequence_digest", "decision", "prev", "hash"}
DECISIONS = {"approve", "reject", "edit-then-approve", "escalate"}
GENERIC_ACTOR = {"", "agent", "ai", "executor", "assistant", "bot",
                 "system", "sidra", "claude", "grok", "human",
                 "team", "someone", "anyone", "tbd", "todo",
                 "unassigned", "none", "-"}


def _canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode()


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def entry_hash(entry) -> str:
    body = {k: v for k, v in entry.items() if k != "hash"}
    return _digest(_canon(body))


def read_ledger(path):
    entries, errors = [], []
    p = Path(path)
    if not p.is_file():
        return [], [f"ledger not found: {path}"]
    for i, line in enumerate(p.read_text(errors="replace").splitlines(), 1):
        if not line.strip():
            continue
        try:
            entries.append(json.loads(line))
        except json.JSONDecodeError as e:
            errors.append(f"line {i}: invalid JSON ({e.msg})")
    return entries, errors


def verify_entries(entries):
    errors = []
    prev = GENESIS
    for i, e in enumerate(entries):
        if not isinstance(e, dict):
            errors.append(f"entry {i}: not an object")
            continue
        unknown = set(e) - ENTRY_KEYS
        if unknown:
            # Digests only: a payload/prompt/secret field smuggled
            # into an entry (hash recomputed) must not verify.
            errors.append(f"entry {i}: unknown field(s) "
                          f"{sorted(unknown)} — ledger stores "
                          "digests only, never payloads")
        missing = ENTRY_KEYS - set(e)
        if missing:
            errors.append(f"entry {i}: missing field(s) "
                          f"{sorted(missing)}")
        if e.get("seq") != i or not isinstance(e.get("seq"), int):
            errors.append(f"entry {i}: seq {e.get('seq')!r} != {i} "
                          "(deleted/reordered history?)")
        if e.get("prev") != prev or not DIGEST.match(
                str(e.get("prev", ""))):
            errors.append(f"entry {i}: prev hash mismatch (chain broken)")
        if not DIGEST.match(str(e.get("hash", ""))):
            errors.append(f"entry {i}: hash is not a sha256 digest")
        if e.get("kind") not in KINDS:
            errors.append(f"entry {i}: unknown kind {e.get('kind')!r}")
        actor = e.get("actor")
        if not isinstance(actor, str) or not actor.strip():
            errors.append(f"entry {i}: actor missing/empty")
        elif e.get("kind") == "approval" and \
                actor.strip().lower() in GENERIC_ACTOR:
            errors.append(f"entry {i}: approval actor {actor!r} is "
                          "not a named human — agents cannot "
                          "approve their own checkpoint")
        if _parse(e.get("at")) is None:
            errors.append(f"entry {i}: at {e.get('at')!r} is not "
                          "an ISO timestamp")
        for field in ("claim_digest", "alternatives_digest",
                      "consequence_digest"):
            v = e.get(field)
            if v is not None and not DIGEST.match(str(v)):
                errors.append(f"entry {i}: {field} is not a "
                              "sha256 digest")
        if not DIGEST.match(str(e.get("claim_digest", ""))):
            errors.append(f"entry {i}: claim_digest missing/invalid")
        ev = e.get("evidence_digests")
        if not isinstance(ev, list) or any(
                not DIGEST.match(str(d)) for d in ev or []):
            errors.append(f"entry {i}: evidence_digests must be a "
                          "list of sha256 digests")
        for field in ("policy_version", "scope"):
            v = e.get(field)
            if v is not None and (not isinstance(v, str)
                                  or not v.strip()):
                errors.append(f"entry {i}: {field} must be a "
                              "non-empty string or null")
        if e.get("expires") is not None and \
                _parse(e.get("expires")) is None:
            errors.append(f"entry {i}: expires "
                          f"{e.get('expires')!r} is not an ISO "
                          "timestamp — unparseable expiry is not "
                          "no expiry")
        decision = e.get("decision")
        if decision is not None and decision not in DECISIONS:
            errors.append(f"entry {i}: unknown decision "
                          f"{decision!r}")
        if e.get("kind") == "approval" and decision is None:
            errors.append(f"entry {i}: approval without a decision")
        if e.get("kind") != "approval" and decision is not None:
            errors.append(f"entry {i}: decision on a non-approval "
                          "entry")
        if entry_hash(e) != e.get("hash"):
            errors.append(f"entry {i}: hash mismatch (entry edited)")
        prev = e.get("hash", prev)
    return errors


def append_entry(path, kind, actor, claim, evidence_digests=(),
                 policy_version=None, scope=None, expires=None,
                 alternatives_digest=None, consequence=None, at=None,
                 decision=None):
    if kind not in KINDS:
        raise ValueError(f"kind must be one of {sorted(KINDS)}")
    if not isinstance(actor, str) or not actor.strip():
        raise ValueError("actor must be a non-empty name")
    if kind == "approval" and actor.strip().lower() in GENERIC_ACTOR:
        raise ValueError("approval actor must be a named human, "
                         "not the agent/generic role")
    if not claim or not str(claim).strip():
        raise ValueError("claim must be non-empty")
    for d in evidence_digests:
        if not DIGEST.match(str(d)):
            raise ValueError(f"evidence digest {d!r} is not a "
                             "sha256 hex digest")
    if alternatives_digest is not None and \
            not DIGEST.match(str(alternatives_digest)):
        raise ValueError("alternatives-digest is not a sha256 "
                         "hex digest")
    if expires is not None and _parse(expires) is None:
        raise ValueError(f"expires {expires!r} is not an ISO "
                         "timestamp")
    if at is not None and _parse(at) is None:
        raise ValueError(f"at {at!r} is not an ISO timestamp")
    if decision is not None and decision not in DECISIONS:
        raise ValueError(f"decision must be one of {sorted(DECISIONS)}")
    if kind == "approval" and decision is None:
        raise ValueError("approval needs a decision")
    if kind != "approval" and decision is not None:
        raise ValueError("decision only on approval entries")
    for label, v in (("policy-version", policy_version),
                     ("scope", scope)):
        if v is not None and not str(v).strip():
            raise ValueError(f"{label} must be non-empty")
    entries, errors = read_ledger(path) if Path(path).exists() else ([], [])
    if errors:
        raise ValueError("; ".join(errors))
    if entries and verify_entries(entries):
        raise ValueError("refusing to append to a broken chain: "
                         + verify_entries(entries)[0])
    entry = {
        "seq": len(entries),
        "at": at or datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "kind": kind,
        "actor": actor,
        # Digests only: claim/consequence text never stored.
        "claim_digest": _digest(claim.encode()),
        "evidence_digests": sorted(evidence_digests),
        "policy_version": policy_version,
        "scope": scope,
        "expires": expires,
        "alternatives_digest": alternatives_digest,
        "consequence_digest": _digest(consequence.encode()) if consequence else None,
        "decision": decision,
        "prev": entries[-1]["hash"] if entries else GENESIS,
    }
    entry["hash"] = entry_hash(entry)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def certificate(entries, require, now=None):
    """(certified, reasons). Withheld fail-closed on any gap."""
    reasons = verify_entries(entries)
    if not entries:
        reasons.append("empty ledger")
    if not require:
        reasons.append("no required evidence kinds named — a "
                       "certificate that requires nothing certifies "
                       "nothing")
    for req in require:
        if req not in KINDS:
            reasons.append(f"unknown required evidence kind: {req}")
    kinds = {e.get("kind") for e in entries}
    for req in require:
        if req in KINDS and req not in kinds:
            reasons.append(f"required evidence kind missing: {req}")
    for e in entries:
        if e.get("kind") in ("claim", "evidence", "gate",
                             "checkpoint", "approval") and \
                not e.get("evidence_digests"):
            reasons.append(f"entry {e.get('seq')}: {e.get('kind')} "
                           "without evidence digest "
                           "(claim-vs-evidence)")
        if e.get("kind") == "checkpoint" and not (
                e.get("evidence_digests") and e.get("alternatives_digest")
                and e.get("consequence_digest") and e.get("policy_version")
                and e.get("scope")):
            reasons.append(f"entry {e.get('seq')}: checkpoint lacks payload/"
                           "alternatives/consequence/policy version/scope")
    # Every checkpoint needs a later scoped, unexpired approval whose
    # decision is approve/edit-then-approve; reject/escalate/timeout
    # never certify.
    if now is not None and _parse(now) is None:
        reasons.append(f"--now {now!r} is not an ISO timestamp — "
                       "expiry cannot be judged, certificate withheld")
    now_dt = _parse(now) if now else datetime.now(timezone.utc)
    for e in entries:
        if e.get("kind") != "checkpoint":
            continue
        ok = False
        for a in entries[e["seq"] + 1:]:
            if a.get("kind") != "approval":
                continue
            if a.get("decision") not in ("approve", "edit-then-approve"):
                continue
            if not e.get("scope") or a.get("scope") != e.get("scope"):
                continue
            # Approvals are scoped AND expiring: no expiry, an
            # unparseable expiry, or expiry at/before now never
            # certifies (silence/timeout is never approval).
            exp = _parse(a.get("expires")) if a.get("expires") else None
            if exp is None or now_dt is None or exp <= now_dt:
                continue
            ok = True
        if not ok:
            reasons.append(f"entry {e.get('seq')}: checkpoint awaiting human "
                           "(no scoped unexpired approval; timeout != yes)")
    return (not reasons), reasons


def _parse(s):
    try:
        dt = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except (ValueError, TypeError):
        return None


def run_fixtures():
    cases = []
    with tempfile.TemporaryDirectory() as td:
        led = str(Path(td) / "run.jsonl")
        ev = _digest(b"detector output")
        append_entry(led, "evidence", "agent", "detector PASS",
                     [ev], policy_version="gate-v1", at="2026-12-21T00:00:00+00:00")
        append_entry(led, "gate", "agent", "launch gate READY", [ev],
                     policy_version="gate-v1", at="2026-12-21T00:01:00+00:00")
        append_entry(led, "checkpoint", "agent", "ship v1?", [ev],
                     policy_version="gate-v1", scope="launch",
                     alternatives_digest=_digest(b"hold,ship,rollback"),
                     consequence="public site changes; rollback = redeploy prev",
                     at="2026-12-21T00:02:00+00:00")
        entries, _ = read_ledger(led)
        ok, why = certificate(entries, ["evidence", "gate"],
                              now="2026-12-21T01:00:00+00:00")
        cases.append(("certificate withheld while checkpoint awaits human",
                      not ok and any("awaiting" in w for w in why)))
        append_entry(led, "approval", "hady", "approved as edited", [ev],
                     scope="launch", decision="edit-then-approve",
                     expires="2026-12-22T00:00:00+00:00",
                     at="2026-12-21T00:03:00+00:00")
        entries, _ = read_ledger(led)
        ok, why = certificate(entries, ["evidence", "gate"],
                              now="2026-12-21T01:00:00+00:00")
        cases.append(("scoped edit-then-approve certifies", ok))
        ok, why = certificate(entries, ["evidence", "gate"],
                              now="2026-12-23T01:00:00+00:00")
        cases.append(("expired approval withheld", not ok))
        ok, why = certificate(entries, ["evidence", "transfer"],
                              now="2026-12-21T01:00:00+00:00")
        cases.append(("missing required kind withheld", not ok))
        # Tamper: rewrite a claim; chain must break and certify nothing.
        lines = Path(led).read_text().splitlines()
        bad = json.loads(lines[0]); bad["claim_digest"] = "0"*64
        lines[0] = json.dumps(bad)
        Path(led).write_text("\n".join(lines) + "\n")
        entries, _ = read_ledger(led)
        ok, why = certificate(entries, ["evidence"],
                              now="2026-12-21T01:00:00+00:00")
        cases.append(("tampered entry breaks chain, withheld",
                      not ok and bool(verify_entries(entries))))
        # Claim without evidence never certifies.
        led2 = str(Path(td) / "claim.jsonl")
        append_entry(led2, "claim", "agent", "it is fast", [],
                     at="2026-12-21T00:00:00+00:00")
        entries, _ = read_ledger(led2)
        ok, _ = certificate(entries, [], now="2026-12-21T01:00:00+00:00")
        cases.append(("evidence-free claim withheld", not ok))
        # Digests only: payload bytes never land in the ledger file.
        cases.append(("digests only, no payload stored",
                      b"detector output" not in Path(led).read_bytes()
                      and b"detector PASS" not in Path(led).read_bytes()
                      and b"public site changes" not in Path(led).read_bytes()))
        # Validation holes: bad digest/actor/expiry/now, empty
        # require, smuggled payload field, evidence-free gate.
        led3 = str(Path(td) / "valid.jsonl")
        append_entry(led3, "evidence", "agent", "detector PASS",
                     [ev], at="2026-12-21T00:00:00+00:00")
        append_entry(led3, "gate", "agent", "gate READY", [ev],
                     at="2026-12-21T00:01:00+00:00")
        entries, _ = read_ledger(led3)
        ok, why = certificate(entries, [],
                              now="2026-12-21T01:00:00+00:00")
        cases.append(("empty require certifies nothing", not ok))
        ok, why = certificate(entries, ["evidence"],
                              now="not-a-time")
        cases.append(("unparseable --now withheld", not ok))
        ok, why = certificate(entries, ["banana"],
                              now="2026-12-21T01:00:00+00:00")
        cases.append(("unknown require kind withheld", not ok))
        def refused(fn):
            try:
                fn()
                return False
            except ValueError:
                return True
        cases.append(("bad evidence digest refused", refused(
            lambda: append_entry(led3, "evidence", "agent", "x",
                                 ["banana"]))))
        cases.append(("bad alternatives digest refused", refused(
            lambda: append_entry(led3, "checkpoint", "agent", "x",
                                 [ev], alternatives_digest="nope"))))
        cases.append(("agent approval refused", refused(
            lambda: append_entry(led3, "approval", "agent", "x",
                                 [ev], decision="approve",
                                 scope="launch",
                                 expires="2026-12-22T00:00:00+00:00"))))
        cases.append(("empty actor refused", refused(
            lambda: append_entry(led3, "evidence", "  ", "x", [ev]))))
        cases.append(("unparseable expiry refused", refused(
            lambda: append_entry(led3, "approval", "hady", "x",
                                 [ev], decision="approve",
                                 scope="launch", expires="tomorrow"))))
        cases.append(("unparseable at refused", refused(
            lambda: append_entry(led3, "evidence", "agent", "x",
                                 [ev], at="yesterday"))))
        # Smuggled payload field with recomputed hash: chain math
        # passes, schema must not.
        lines = Path(led3).read_text().splitlines()
        bad = json.loads(lines[0])
        bad["payload"] = "secret prompt text"
        bad["hash"] = entry_hash(bad)
        Path(led3).write_text(json.dumps(bad) + "\n"
                              + "\n".join(lines[1:]) + "\n")
        entries, _ = read_ledger(led3)
        cases.append(("unknown payload field rejected",
                      any("unknown field" in e
                          for e in verify_entries(entries))))
        # Approval without expiry never certifies a checkpoint.
        led4 = str(Path(td) / "noexp.jsonl")
        append_entry(led4, "evidence", "agent", "ev", [ev],
                     at="2026-12-21T00:00:00+00:00")
        append_entry(led4, "checkpoint", "agent", "ship?", [ev],
                     policy_version="gate-v1", scope="launch",
                     alternatives_digest=_digest(b"hold"),
                     consequence="public change",
                     at="2026-12-21T00:01:00+00:00")
        append_entry(led4, "approval", "hady", "ok", [ev],
                     scope="launch", decision="approve",
                     at="2026-12-21T00:02:00+00:00")
        entries, _ = read_ledger(led4)
        ok, why = certificate(entries, ["evidence"],
                              now="2026-12-21T01:00:00+00:00")
        cases.append(("approval without expiry withheld", not ok))
        # Evidence-free gate entry never certifies.
        led5 = str(Path(td) / "nogate.jsonl")
        append_entry(led5, "gate", "agent", "READY trust me", [],
                     at="2026-12-21T00:00:00+00:00")
        entries, _ = read_ledger(led5)
        ok, why = certificate(entries, ["gate"],
                              now="2026-12-21T01:00:00+00:00")
        cases.append(("evidence-free gate withheld", not ok))
    for name, ok in cases:
        print(f"fixture {name}: {'PASS' if ok else 'FAIL'}")
    return 0 if all(ok for _, ok in cases) else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--fixtures", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    a = sub.add_parser("append"); a.add_argument("ledger")
    a.add_argument("--kind", required=True, choices=sorted(KINDS))
    a.add_argument("--actor", required=True); a.add_argument("--claim", required=True)
    a.add_argument("--evidence-file", action="append", default=[])
    a.add_argument("--evidence-digest", action="append", default=[])
    a.add_argument("--policy-version"); a.add_argument("--scope")
    a.add_argument("--expires"); a.add_argument("--alternatives-digest")
    a.add_argument("--consequence"); a.add_argument("--decision",
                   choices=["approve", "reject", "edit-then-approve", "escalate"])
    a.add_argument("--at"); a.add_argument("--json", action="store_true")
    for name in ("verify", "certificate"):
        p = sub.add_parser(name); p.add_argument("ledger")
        p.add_argument("--json", action="store_true")
        if name == "certificate":
            p.add_argument("--require", default="evidence,gate")
            p.add_argument("--now")
    args = ap.parse_args()
    if args.fixtures:
        return run_fixtures()
    if not args.cmd:
        ap.print_help(); return 2
    if args.cmd == "append":
        digests = list(args.evidence_digest)
        for f in args.evidence_file:
            if not Path(f).is_file():
                print(f"error: evidence file not found: {f}", file=sys.stderr)
                return 2
            digests.append(_digest(Path(f).read_bytes()))
        try:
            e = append_entry(args.ledger, args.kind, args.actor, args.claim,
                             digests, args.policy_version, args.scope,
                             args.expires, args.alternatives_digest,
                             args.consequence, args.at, args.decision)
        except (ValueError, OSError) as exc:
            print(f"error: {exc}", file=sys.stderr); return 1
        print(json.dumps(e) if args.json else
              f"appended seq={e['seq']} kind={e['kind']} hash={e['hash'][:12]}…")
        return 0
    entries, errors = read_ledger(args.ledger)
    if args.cmd == "verify":
        errors += verify_entries(entries)
        if args.json:
            print(json.dumps({"ok": not errors, "entries": len(entries),
                              "errors": errors}))
        else:
            print(f"{'ok' if not errors else 'FAIL'}: {len(entries)} entries"
                  + ("" if not errors else "\n" + "\n".join(errors)))
        return 1 if errors else 0
    require = [r.strip() for r in args.require.split(",") if r.strip()]
    if not require or any(r not in KINDS for r in require):
        print("error: --require must name evidence kinds from "
              f"{sorted(KINDS)} (empty certifies nothing)",
              file=sys.stderr)
        return 2
    if args.now is not None and _parse(args.now) is None:
        print(f"error: --now {args.now!r} is not an ISO timestamp",
              file=sys.stderr)
        return 2
    ok, reasons = certificate(entries, require, now=args.now) \
        if not errors else (False, errors)
    if args.json:
        print(json.dumps({"certified": ok, "withheld": not ok,
                          "entries": len(entries), "reasons": reasons,
                          "head": entries[-1]["hash"] if entries and ok else None}))
    elif ok:
        print(f"CERTIFIED: {len(entries)} entries, head "
              f"{entries[-1]['hash'][:12]}…, required {','.join(require)} present")
    else:
        print("CERTIFICATE WITHHELD (fail-closed):")
        for r in reasons:
            print(f"  - {r}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
