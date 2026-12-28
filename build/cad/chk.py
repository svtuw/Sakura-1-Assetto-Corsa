import sys,numpy as np; sys.path.insert(0,sys.argv[1]); import kn5
def chk(p):
    k=kn5.read(p,True); s=[]
    def w(n):
        if n["cls"]==2 and n["ni"]:
            v=np.frombuffer(n["v"],"<f4").reshape(-1,11); i=np.frombuffer(n["i"],"<u2").reshape(-1,3); c=np.cross(v[i[:,1],:3]-v[i[:,0],:3],v[i[:,2],:3]-v[i[:,0],:3]); s.append(((c*v[i[:,0],3:6]).sum(1)>0).mean())
        for c in n["ch"]: w(c)
    w(k["root"]); print(p[-22:],"leftover",k["left"],"winding agrees with normals:",round(float(np.mean(s)),3))
C="C:/games/steam/steamapps/common/assettocorsa/content/cars/"
for p in(sys.argv[1]+"/out/uw_sakura_2026.kn5",sys.argv[1]+"/out/collider.kn5",C+"uk_lexus_lfa/LFA.kn5",C+"abarth500/abarth500.kn5"): chk(p)
