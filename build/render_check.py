import sys,pickle,io,numpy as np
from PIL import Image
S,which,out=sys.argv[1:4]; R3,TEX,M=pickle.load(open(S+"/r3.pkl","rb"))
T={k:np.asarray(Image.open(io.BytesIO(TEX[v])).convert("RGB")) for k,v in M.items()}
V={"left":((1,.0,0),(0,0,0)),"right":((-1,0,0),(0,0,0)),"q":((.75,.45,.8),0),"rq":((-.8,.5,-.8),0),"top":((0.001,1,0),0),"cock":None,"up":None,"in":None,"tail":None,"nose":((.0,.55,.9),0)}.get(which)
W,H=1500,620
def draw(proj,cull=True):
    img=np.full((H,W,3),(205,215,225),np.uint8); zb=np.full((H,W),1e9)
    for pas in(0,1):
        for mat,p,uv,f in R3:
            if (mat=="glass")!=(pas==1): continue
            x,y,z=proj(p); t=np.c_[x,y][f]; zt=z[f]; ut=uv[f]
            ar=(t[:,1,0]-t[:,0,0])*(t[:,2,1]-t[:,0,1])-(t[:,2,0]-t[:,0,0])*(t[:,1,1]-t[:,0,1])
            k=(ar<0)&(zt.min(1)>.12); t,zt,ut,fa=t[k],zt[k],ut[k],f[k]
            nn=np.cross(p[fa[:,1]]-p[fa[:,0]],p[fa[:,2]]-p[fa[:,0]]); nn/=np.linalg.norm(nn,axis=1)[:,None]+1e-12
            sh=np.clip(.55+.45*(nn@np.array([.35,.85,.4])),.25,1)
            on=(t[:,:,0].max(1)>0)&(t[:,:,0].min(1)<W)&(t[:,:,1].max(1)>0)&(t[:,:,1].min(1)<H); L=np.ptp(t,axis=1).max(1); lv=np.clip(np.ceil(np.log2(np.maximum(L,1)*1.5)),0,11).astype(int)
            for q in np.unique(lv[on]):
                g=np.linspace(0,1,2**q+1); a,b=np.meshgrid(g,g); m=a+b<=1.00001; a,b=a[m],b[m]; I=np.flatnonzero(on&(lv==q)); st=max(1,2500000//len(a))
                for c in range(0,len(I),st):
                    i=I[c:c+st]; w0=(1-a-b)[None,:]; mix=lambda v:v[i,0][:,None]*w0+v[i,1][:,None]*a+v[i,2][:,None]*b
                    X=mix(t[:,:,0]).ravel();Y=mix(t[:,:,1]).ravel();Z=mix(zt).ravel();U=mix(ut[:,:,0]).ravel();Vv=mix(ut[:,:,1]).ravel(); s=np.repeat(sh[i],len(a))
                    ok=(X>=0)&(X<W)&(Y>=0)&(Y<H); X,Y,Z,U,Vv,s=[r[ok] for r in(X.astype(int),Y.astype(int),Z,U,Vv,s)] if ok.any() else [np.zeros(0,int)]*6
                    if not len(X): continue
                    o=np.argsort(-Z); X,Y,Z,U,Vv,s=[r[o] for r in(X,Y,Z,U,Vv,s)]; ok=Z<=zb[Y,X]; X,Y,Z,U,Vv,s=[r[ok] for r in(X,Y,Z,U,Vv,s)]
                    tx=T[mat]; h,wd=tx.shape[:2]; col=tx[(Vv%1*h).astype(int)%h,(U%1*wd).astype(int)%wd]*s[:,None]
                    if pas:
                        lin=np.zeros((H,W,3)); mk=np.zeros((H,W),bool); lin[Y,X]=col; mk[Y,X]=1; img[mk]=(img[mk]*.7+lin[mk]*.3).astype(np.uint8)
                    else: img[Y,X]=col.astype(np.uint8); zb[Y,X]=Z
    Image.fromarray(img).save(out)
def look(eye,to,fov=None,scale=None):
    e=np.array(eye,float);d=np.array(to,float)-e;d/=np.linalg.norm(d); r=np.cross(d,(0,1,0) if abs(d[1])<.99 else (0,0,1.));r/=np.linalg.norm(r);u=np.cross(r,d)
    def P(p):
        q=p-e; X,Y,Z=q@r,q@u,q@d
        if scale: return W/2+X*scale,H/2-Y*scale,Z
        s=(H/2)/np.tan(np.radians(fov/2)); z=np.maximum(Z,.02); return W/2+X/z*s,H/2-Y/z*s,Z
    return P
if which=="cock": draw(look((0,.775,1.01),(0,.70,3),fov=65))
elif which=="up": draw(look((0,.80,1.0),(0,.62,1.9),fov=80))
elif which=="tail": draw(look((-1.2,1.3,-5.6),(0,.5,-1.8),fov=42))
elif which.startswith("cam:"):      # same viewpoint as a reference photo: cam:<file with R,t,f,c,size,box,k>
    R,t,f,c,box,k=pickle.load(open(which[4:],"rb")); W,H=int((box[2]-box[0])*k),int((box[3]-box[1])*k); ZM=1100+3282.4/2
    def P(p): q=np.c_[-p[:,0]*1000,p[:,1]*1000,ZM-p[:,2]*1000]@R.T+t; z=np.maximum(q[:,2],20); return ((q[:,0]/z*f+c[0])-box[0])*k,((q[:,1]/z*f+c[1])-box[1])*k,q[:,2]/1000
    draw(P)
elif which=="in": draw(look((0,.80,.35),(0,.45,2.2),fov=75))
elif which in("left","right","top"): draw(look(np.array(V[0])*9+np.array([0,.5,-.15]),(0,.5,-.15),scale=250))
else: v=np.array(V[0]);draw(look(v/np.linalg.norm(v)*7.5+np.array([0,.4,0]),(0,.35,0),fov=30))
