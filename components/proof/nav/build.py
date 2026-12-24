import sys; sys.path.insert(0,'tools')  # run from repo root
from fcbuild import *
nav=frame("nav",0,0,1200,72,fill="#14100e",children=[
 text("logo",32,24,160,"Pick Shown",size=20,weight=700,color="#f5efe6"),
 text("link-catalog",240,26,90,"Catalog",size=16,color="#f5efe6"),
 text("link-skills",350,26,70,"Skills",size=16,color="#f5efe6"),
 text("link-proof",440,26,70,"Proof",size=16,color="#f5efe6"),
 button("button-search",980,16,188,40,"Search pages","#e63b2e",size=14,radius=8),
])
script=build("Pick Shown components",[("Components",[nav])],variables={"color/coal":"#14100e","color/paper":"#f5efe6","color/red":"#e63b2e"})
write_script(script,"components/proof/nav/build.json")
