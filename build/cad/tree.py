import sys,time
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ShapeTool
from OCP.TDF import TDF_Label
from OCP.collections import Sequence_TDF_Label as TDF_LabelSequence
from OCP.TDataStd import TDataStd_Name
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.TopLoc import TopLoc_Location
t=time.time(); f,out=sys.argv[1:3]
doc=TDocStd_Document(TCollection_ExtendedString("x"))
r=STEPCAFControl_Reader(); r.SetNameMode(True); r.SetColorMode(True)
print("read",r.ReadFile(f)); r.Transfer(doc)
st=XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
def name(l):
    a=TDataStd_Name()
    return a.Get().ToExtString() if l.FindAttribute(TDataStd_Name.GetID_s(),a) else "?"
o=open(out,"w",encoding="utf8")
def walk(l,loc,d):
    ref=TDF_Label(); tgt=l
    if XCAFDoc_ShapeTool.IsReference_s(l):
        XCAFDoc_ShapeTool.GetReferredShape_s(l,ref); tgt=ref
        loc=loc.Multiplied(XCAFDoc_ShapeTool.GetLocation_s(l))
    sh=XCAFDoc_ShapeTool.GetShape_s(tgt).Moved(loc)
    b=Bnd_Box(); BRepBndLib.AddOptimal_s(sh,b,False,False) if False else BRepBndLib.Add_s(sh,b)
    if b.IsVoid(): v=[0]*6
    else:
        p,q=b.CornerMin(),b.CornerMax(); v=[p.X(),p.Y(),p.Z(),q.X(),q.Y(),q.Z()]
    o.write("  "*d+name(tgt)+" | "+" ".join(f"{x:.0f}" for x in v)+"\n")
    if XCAFDoc_ShapeTool.IsAssembly_s(tgt):
        s=TDF_LabelSequence(); XCAFDoc_ShapeTool.GetComponents_s(tgt,s)
        for i in range(1,s.Length()+1): walk(s.Value(i),loc,d+1)
s=TDF_LabelSequence(); st.GetFreeShapes(s)
for i in range(1,s.Length()+1): walk(s.Value(i),TopLoc_Location(),0)
o.close(); print(out,round(time.time()-t),"s")
