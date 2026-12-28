import sys,time,pickle,numpy as np
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ShapeTool as ST
from OCP.TDF import TDF_Label
from OCP.collections import Sequence_TDF_Label as Seq
from OCP.TDataStd import TDataStd_Name
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
from OCP.TopoDS import TopoDS
from OCP.BRep import BRep_Tool
from OCP.TopLoc import TopLoc_Location
f,out,defl=sys.argv[1],sys.argv[2],float(sys.argv[3]); t=time.time()
doc=TDocStd_Document(TCollection_ExtendedString("x")); r=STEPCAFControl_Reader(); r.SetNameMode(True); r.ReadFile(f); r.Transfer(doc)
st=XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
def name(l):
    a=TDataStd_Name(); return a.Get().ToExtString() if l.FindAttribute(TDataStd_Name.GetID_s(),a) else "?"
face=getattr(TopoDS,"Face_s",None) or TopoDS.Face
res=[]
def leaf(sh,path):
    BRepMesh_IncrementalMesh(sh,defl,False,float(sys.argv[4]),True)
    V=[];F=[];n=0; ex=TopExp_Explorer(sh,TopAbs_FACE)
    while ex.More():
        fc=face(ex.Current()); L=TopLoc_Location(); T=BRep_Tool.Triangulation_s(fc,L)
        if T is not None:
            tr=L.Transformation()
            v=np.array([(lambda p:(p.X(),p.Y(),p.Z()))(T.Node(i).Transformed(tr)) for i in range(1,T.NbNodes()+1)])
            q=np.array([T.Triangle(i).Get() for i in range(1,T.NbTriangles()+1)])-1
            if fc.Orientation()==TopAbs_REVERSED: q=q[:,::-1]
            V.append(v);F.append(q+n);n+=len(v)
        ex.Next()
    if V: res.append((path,np.vstack(V),np.vstack(F)))
def walk(l,loc,path):
    tgt=l
    if ST.IsReference_s(l):
        tgt=TDF_Label(); ST.GetReferredShape_s(l,tgt); loc=loc.Multiplied(ST.GetLocation_s(l))
    p=path+"/"+name(tgt)
    if ST.IsAssembly_s(tgt):
        s=Seq(); ST.GetComponents_s(tgt,s)
        for i in range(1,s.Length()+1): walk(s.Value(i),loc,p)
    else: leaf(ST.GetShape_s(tgt).Moved(loc),p)
s=Seq(); st.GetFreeShapes(s)
for i in range(1,s.Length()+1): walk(s.Value(i),TopLoc_Location(),"")
pickle.dump(res,open(out,"wb"))
print("DONE",round(time.time()-t),"s parts",len(res),"tris",sum(len(x[2]) for x in res))
for p,v,q in sorted(res,key=lambda x:-np.ptp(x[1],axis=0).max())[:45]:
    print(p.split("/",2)[-1][:58],"|",*np.round(v.min(0),1),"|",*np.round(v.max(0),1),"|",len(q))
