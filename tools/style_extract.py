#!/usr/bin/env python3
"""Measured style extraction for fidelity/recreate work.
Usage: style_extract.py URL_OR_FILE [--width 1440] [--out extract.json] [--shot shot.png]
Extracts computed type scale/families, colours, radii, shadows, section
proportions via Playwright chromium. Match the look/layout SYSTEM;
never copy assets or text verbatim (licence boundary).
Note: sandboxed egress proxies may block chromium tunnels; mirror the
page with curl and extract from the local copy, labelled as such.
Exit 0 ok, 2 UNVERIFIED (no playwright/chromium)."""
import json,sys
JS=r"""()=>{const cs=e=>{if(!e)return null;const s=getComputedStyle(e),r=e.getBoundingClientRect();
return{font:s.fontFamily,size:s.fontSize,weight:s.fontWeight,lh:s.lineHeight,color:s.color,
bg:s.backgroundColor,radius:s.borderRadius,shadow:s.boxShadow.slice(0,140),pad:s.padding,
maxW:s.maxWidth,w:Math.round(r.width),h:Math.round(r.height),y:Math.round(r.y+scrollY)}};
const pick=(q,n=3)=>[...document.querySelectorAll(q)].slice(0,n).map(cs);
const cols={};document.querySelectorAll('*').forEach(e=>{const s=getComputedStyle(e);
[s.color,s.backgroundColor].forEach(c=>{if(c&&c!=='rgba(0, 0, 0, 0)')cols[c]=(cols[c]||0)+1})});
return{body:cs(document.body),h1:pick('h1'),h2:pick('h2',6),p:pick('p',4),
buttons:pick('a[class*=btn],button',6),container:pick('[class*=container]',2),
sections:[...document.querySelectorAll('section,header,footer')].map(e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);
return{cls:(e.className||'').toString().slice(0,60),y:Math.round(r.y+scrollY),h:Math.round(r.height),bg:s.backgroundColor,pad:s.padding}}),
colors:Object.entries(cols).sort((a,b)=>b[1]-a[1]).slice(0,25),
docH:document.documentElement.scrollHeight,docW:document.documentElement.scrollWidth}}"""
def main():
 if "--help" in sys.argv or "-h" in sys.argv:
     print(__doc__); return 0
 args=[a for a in sys.argv[1:] if not a.startswith("--")]
 if len(args)!=1: print(__doc__); return 2
 width=1440; out=None; shot=None
 for a in sys.argv[1:]:
  if a.startswith("--width="): width=int(a[8:])
  if a.startswith("--out="): out=a[6:]
  if a.startswith("--shot="): shot=a[7:]
 try:
  from playwright.sync_api import sync_playwright
 except ImportError:
  print("UNVERIFIED: playwright not installed"); return 2
 url=args[0]
 if "://" not in url: url="file://"+__import__("os").path.abspath(url)
 with sync_playwright() as pw:
  b=pw.chromium.launch(args=["--no-proxy-server"])
  pg=b.new_page(viewport={"width":width,"height":900})
  pg.goto(url,wait_until="networkidle",timeout=60000); pg.wait_for_timeout(1500)
  pg.evaluate("async()=>{for(let y=0;y<document.body.scrollHeight;y+=600){scrollTo(0,y);await new Promise(r=>setTimeout(r,100))}scrollTo(0,0)}")
  pg.wait_for_timeout(500); data=pg.evaluate(JS)
  if shot: pg.screenshot(path=shot)
  b.close()
 if out: json.dump(data,open(out,"w"),indent=1)
 print(json.dumps({k:data[k] for k in ("docW","docH","h1","colors")},indent=1)[:2000])
 return 0
if __name__=="__main__": sys.exit(main())
