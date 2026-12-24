import sys; sys.path.insert(0,'tools')
from fcbuild import *
side=frame("sidebar",0,0,230,900,fill="#111418",children=[
 text("brand",26,26,160,"Kit UI",size=22,weight=700,color="#f6f1e7"),
 text("project",26,90,180,"PROJECT pick-shown",size=12,color="#a7a49b"),
 text("settled",26,150,180,"SETTLED 0/1",size=12,color="#a7a49b")])
main=frame("main",230,0,850,900,fill="#f6f1e7",children=[
 text("h1",264,34,700,"Dealt by agents. Chosen by a human.",size=42,color="#111418"),
 text("lede",264,120,700,"Select an option — preview shows exactly what you are picking.",size=16,color="#333333"),
 rect("card-1",264,180,780,90,"#fffdf7"),text("card-1-t",320,205,500,"1  Deal Table",size=20,weight=700,color="#111418"),
 rect("card-2",264,290,780,90,"#fffdf7"),text("card-2-t",320,315,500,"2  Instrument",size=20,weight=700,color="#111418"),
 rect("card-3",264,400,780,90,"#fffdf7"),text("card-3-t",320,425,500,"3  Atelier",size=20,weight=700,color="#111418")])
prev=frame("preview",1080,0,520,900,fill="#111418",children=[
 text("pv-kicker",1106,26,400,"ACTUAL PREVIEW — 2",size=11,weight=700,color="#e8a33d"),
 text("pv-title",1106,56,460,"Instrument, as it will ship",size=28,color="#f6f1e7"),
 rect("pv-img",1106,120,468,300,"#f6f1e7"),
 button("confirm",1106,560,220,52,"Confirm pick 2","#e63b2e",size=16,radius=0)])
root=frame("kit-ui-mix-a",0,0,1600,900,fill="#f6f1e7",children=[side,main,prev])
script=build("Kit UI Mix A",[("Components",[root])],variables={"color/coal":"#111418","color/paper":"#f6f1e7","color/red":"#e63b2e","color/amber":"#e8a33d"})
write_script(script,"components/proof/kitui-mix-a/build.json")
