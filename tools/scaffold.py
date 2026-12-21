#!/usr/bin/env python3
"""Stamp a path scaffold into projects/<name>/site (local-only)."""
import argparse,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("name");ap.add_argument("--path",default="marketing-site");a=ap.parse_args()
 src=ROOT/"scaffolds"/a.path
 if not src.exists(): print(f"UNVERIFIED/GAP: no scaffold for {a.path}; see references/scaffolds.md",file=sys.stderr);return 2
 dest=ROOT/"projects"/a.name/("site" if a.path=="marketing-site" else "app")
 if dest.exists() and any(dest.iterdir()): print("error: dest not empty",file=sys.stderr);return 1
 shutil.copytree(src,dest)
 COMPOSE={"backend-api":["backend","auth","payments","deploy"],"mobile-app":["mobile"]}
 for part in COMPOSE.get(a.path,[]):
  shutil.copytree(ROOT/"scaffolds/adapters"/part,dest/part)
 for f in dest.rglob("*"):
  if f.is_file() and f.suffix in {".html",".md",".json"}: f.write_text(f.read_text().replace("{{PROJECT}}",a.name))
 tok=ROOT/"tokens/generated/tokens.css"
 if tok.exists() and (dest/"assets").exists(): shutil.copy(tok,dest/"assets/tokens.css")
 routing=ROOT/"templates/ROUTING.md"; proj=dest.parent
 if routing.exists() and not (proj/"ROUTING.md").exists():
  (proj/"ROUTING.md").write_text(routing.read_text().replace("{{PROJECT}}",a.name))
  print(f"stamped {proj/'ROUTING.md'} — route every skill before build (detector Floor if blank)")
 print(f"stamped {dest} — verify: python3 tools/adapter_check.py scaffolds/adapters");return 0
if __name__=="__main__":sys.exit(main())
