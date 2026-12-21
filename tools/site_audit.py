#!/usr/bin/env python3
"""Site-audit inventory helper (own code, stdlib only).

Fetches a page (or --from-file), extracts observed facts for
INVENTORY.md: title/meta, headings, links, images, inline SVG
(logo candidates verbatim), asset URLs, languages/dir. Writes a
skeleton inventory + assets.json. No JS execution; screenshot only
if a chromium binary is found, else labelled UNVERIFIED.
Usage: python3 tools/site_audit.py https://example.com --out projects/x/checks/audit
       python3 tools/site_audit.py --from-file page.html --out /tmp/audit
"""
import argparse, json, re, shutil, subprocess, sys, urllib.request
from html.parser import HTMLParser
from pathlib import Path
class P(HTMLParser):
 def __init__(self):
  super().__init__(); self.title=""; self.meta={}; self.headings=[]; self.links=[]; self.images=[]; self.svgs=[]; self._tag=None; self._svg=None; self.lang=""; self.dir=""
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=="html": self.lang=a.get("lang",""); self.dir=a.get("dir","")
  if tag in ("title","h1","h2","h3"): self._tag=tag
  if tag=="meta" and (a.get("name") or a.get("property")): self.meta[a.get("name") or a.get("property")]=a.get("content","")
  if tag=="a" and a.get("href"): self.links.append(a["href"])
  if tag=="img": self.images.append({"src":a.get("src",""),"alt":a.get("alt","")})
  if tag=="svg": self._svg=[self.get_starttag_text()]
  elif self._svg is not None: self._svg.append(self.get_starttag_text())
 def handle_endtag(self,tag):
  if tag==self._tag: self._tag=None
  if self._svg is not None:
   self._svg.append(f"</{tag}>")
   if tag=="svg": self.svgs.append("".join(self._svg)); self._svg=None
 def handle_data(self,d):
  d=d.strip()
  if not d: return
  if self._tag=="title": self.title+=d
  elif self._tag in ("h1","h2","h3"): self.headings.append((self._tag,d))
  if self._svg is not None: self._svg.append(d)
def main():
 ap=argparse.ArgumentParser(description=__doc__); ap.add_argument("url",nargs="?"); ap.add_argument("--from-file"); ap.add_argument("--out",default="/tmp/site-audit"); a=ap.parse_args()
 if a.from_file: html=Path(a.from_file).read_text(errors="replace"); src=a.from_file
 elif a.url:
  req=urllib.request.Request(a.url,headers={"User-Agent":"kit-site-audit/0.1"})
  html=urllib.request.urlopen(req,timeout=20).read().decode("utf-8","replace"); src=a.url
 else: ap.error("url or --from-file required")
 p=P(); p.feed(html); out=Path(a.out); out.mkdir(parents=True,exist_ok=True)
 assets={"source":src,"title":p.title,"lang":p.lang,"dir":p.dir,"meta":p.meta,"headings":p.headings,"links":sorted(set(p.links)),"images":p.images,"inline_svg_count":len(p.svgs)}
 (out/"assets.json").write_text(json.dumps(assets,indent=2,ensure_ascii=False))
 for i,svg in enumerate(p.svgs): (out/f"inline-svg-{i}.svg").write_text(svg)
 shot="UNVERIFIED (no chromium binary found)"
 chrome=next((shutil.which(x) for x in ("chromium","chromium-browser","google-chrome","chrome") if shutil.which(x)),None)
 if chrome and a.url:
  r=subprocess.run([chrome,"--headless","--disable-gpu",f"--screenshot={out/'screenshot.png'}","--window-size=1440,900",a.url],capture_output=True,timeout=60)
  shot="screenshot.png" if r.returncode==0 and (out/"screenshot.png").exists() else "UNVERIFIED (chromium failed)"
 md=[f"# Inventory skeleton — {src}","","Observed facts only (site_audit.py); verify before use.",
 f"- Title: {p.title or '[none]'}",f"- lang/dir: {p.lang or '?'} / {p.dir or '?'}",
 f"- Meta: {json.dumps(p.meta,ensure_ascii=False)}",f"- Screenshot: {shot}",
 f"- Inline SVG (logo candidates, verbatim): {len(p.svgs)} in inline-svg-*.svg",
 "## Headings"]+[f"- {t}: {d}" for t,d in p.headings]+["## Images"]+[f"- {i['src']} alt={i['alt']!r}" for i in p.images]+["## Links"]+[f"- {l}" for l in sorted(set(p.links))]+["","## Missing / owner must supply","- [PLACEHOLDER: product status, proof, contact, Arabic reviewer]"]
 (out/"INVENTORY-skeleton.md").write_text("\n".join(md)+"\n")
 print(f"ok: {src} title={p.title!r} headings={len(p.headings)} links={len(set(p.links))} images={len(p.images)} inline_svg={len(p.svgs)} screenshot={shot} -> {out}")
 return 0
if __name__=="__main__": sys.exit(main())
