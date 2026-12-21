#!/usr/bin/env python3
"""Side-by-side sheet + pixel-diff metrics for two screenshots.
Usage: visual_diff.py REF.png OURS.png [--out sheet.png] [--width 720]
Fidelity work: match look/layout system; never copy assets/text verbatim.
Exit 0 ok, 2 usage/missing Pillow (UNVERIFIED)."""
import sys
def main():
 if "--help" in sys.argv or "-h" in sys.argv:
     print(__doc__); return 0
 a=[x for x in sys.argv[1:] if not x.startswith("--")]
 out="side-by-side.png"; w=720
 for x in sys.argv[1:]:
  if x.startswith("--out="): out=x[6:]
  if x.startswith("--width="): w=int(x[8:])
 if len(a)!=2: print(__doc__); return 2
 try:
  from PIL import Image,ImageDraw
 except ImportError:
  print("UNVERIFIED: Pillow not installed"); return 2
 ia,ib=Image.open(a[0]).convert("RGB"),Image.open(a[1]).convert("RGB")
 mae=None
 if ia.size==ib.size:
  import statistics
  pa,pb=list(ia.getdata()),list(ib.getdata())
  diffs=[max(abs(x[0]-y[0]),abs(x[1]-y[1]),abs(x[2]-y[2])) for x,y in zip(pa[::7],pb[::7])]
  mae=(round(statistics.mean(diffs),2),round(100*sum(d>30 for d in diffs)/len(diffs),2))
 def rs(im): return im.resize((w,int(im.height*w/im.width)))
 ra,rb=rs(ia),rs(ib); H=max(ra.height,rb.height)+40
 c=Image.new("RGB",(w*2+10,H),"white"); d=ImageDraw.Draw(c)
 d.text((10,10),"REFERENCE",fill="black"); d.text((w+20,10),"OURS",fill="black")
 c.paste(ra,(0,40)); c.paste(rb,(w+10,40)); c.save(out)
 print(f"sheet {out} {c.size} ref{ia.size} ours{ib.size}"+
       (f" maxchan-MAE {mae[0]} diff>30 {mae[1]}%" if mae else " sizes differ: no pixel diff"))
 return 0
if __name__=="__main__": sys.exit(main())
