"""Driver for the Sakura: a husky in the team jersey, on the skeleton of the game's own driver, posed for this cockpit.
Usage: make_driver.py <scratch> <images folder> <AC root>   -> <scratch>/out/uw_sakura_driver.kn5, driver_base_pos.knh, steer.ksanim"""
import sys,struct,io,math,pickle,numpy as np
from PIL import Image,ImageDraw,ImageFilter
from scipy.interpolate import CubicSpline
from scipy.ndimage import distance_transform_edt,gaussian_filter
S,IMG,AC=sys.argv[1:4]; LOCK=360; FR=100; rng=np.random.default_rng(86)
unit=lambda v:np.asarray(v,float)/np.linalg.norm(v)
# ---------- game files ----------
def read_kn5(path):
    b=open(path,"rb").read(); p=[6]
    def adv(n): p[0]+=n; return p[0]-n
    I=lambda:struct.unpack_from("<i",b,adv(4))[0]
    def Str(): n=I(); return b[adv(n):p[0]].decode()
    if I()>5: I()
    tex={}
    for _ in range(I()): I(); n=Str(); k=I(); tex[n]=b[adv(k):p[0]]
    mats=[]
    for _ in range(I()):
        n,sh=Str(),Str(); fl=b[adv(6):p[0]]; ps=[(Str(),struct.unpack_from("<f",b,adv(4))[0],b[adv(36):p[0]]) for _ in range(I())]; ts=[(Str(),I(),Str()) for _ in range(I())]; mats.append([n,sh,fl,ps,ts])
    def nd():
        c=I(); e=dict(cls=c,name=Str()); ch=I(); e["act"]=b[adv(1)]
        if c==1: e["m"]=np.frombuffer(b,"<f4",16,adv(64)).reshape(4,4).astype(float)
        else:
            e["fl"]=b[adv(3):p[0]]; e["bones"]=[(Str(),np.frombuffer(b,"<f4",16,adv(64)).reshape(4,4).astype(float)) for _ in range(I())] if c==3 else []
            nv=I(); w=19 if c==3 else 11; e["v"]=np.frombuffer(b,"<f4",nv*w,adv(4*nv*w)).reshape(nv,w).copy(); ni=I(); e["i"]=np.frombuffer(b,"<u2",ni,adv(2*ni)).reshape(-1,3).astype(int); e["mat"]=mats[I()][0]; e["tail"]=b[adv(12):p[0]]
            if c==2: e["sph"]=b[adv(17):p[0]]
        e["ch"]=[nd() for _ in range(ch)]; return e
    r=nd(); assert p[0]==len(b); return tex,mats,r
tex,mats,root=read_kn5(AC+"/content/driver/driver_no_HANS.kn5"); K=AC+"/content/cars/abarth500"
def walk(e,par=None):
    yield e,par
    for c in e["ch"]: yield from walk(c,e)
find=lambda n,c=1:next(e for e,_ in walk(root) if e["name"]==n and e["cls"]==c)
D="DRIVER:"; kb=open(K+"/driver_base_pos.knh","rb").read(); ab=open(K+"/animations/steer.ksanim","rb").read()
def knh_nodes(b):
    o=[0]; out=[]
    def nd(par):
        n=struct.unpack_from("<i",b,o[0])[0]; nm=b[o[0]+4:o[0]+4+n].decode(); at=o[0]+4+n; o[0]=at+68; out.append((nm,at)); [nd(nm) for _ in range(struct.unpack_from("<i",b,at+64)[0])]
    nd(None); return out
def anim(b):
    o=8; d={}
    for _ in range(struct.unpack_from("<i",b,4)[0]): n=struct.unpack_from("<i",b,o)[0]; nm=b[o+4:o+4+n].decode(); f=struct.unpack_from("<i",b,o+4+n)[0]; o+=8+n; d[nm]=np.frombuffer(b,"<f4",16*f,o).reshape(f,4,4).astype(float); o+=64*f
    return d
A0=anim(ab); par={}; loc={}
for e,q in walk(root):
    if e["cls"]==1 and e["name"] not in loc: loc[e["name"]]=e["m"].copy(); par[e["name"]]=q["name"] if q else None
bind={}      # rest position of every bone, from the skinned meshes
for n in("suit","Gloves"):
    for bn,m in find(D+n,3)["bones"]: bind[bn]=np.linalg.inv(m)
# ---------- pose (metres, car axes: +x left, +y up, +z forward) ----------
R3=lambda x,y,z:np.array([x,y,z],float)
def frame(down,front):
    """bone rotation (rows = local axes): -y runs along the bone, z points to its front"""
    y=-unit(down); z=np.asarray(front,float); z=unit(z-y*(z@y)); return np.array([np.cross(y,z),y,z])
def lean(a): a=math.radians(a); return np.array([[1,0,0],[0,math.cos(a),-math.sin(a)],[0,math.sin(a),math.cos(a)]])      # leaning back by a degrees
def mat(R,t): m=np.eye(4); m[:3,:3]=R; m[3,:3]=t; return m
off={n:loc[D+n][3,:3] for n in(k[len(D):] for k in loc if k.startswith(D))}
def two_bone(a,b,l1,l2,hint):
    d=b-a; L=min(np.linalg.norm(d),(l1+l2)*.999); u=unit(d); h=np.asarray(hint,float); h=unit(h-u*(h@u)); x=(l1*l1-l2*l2+L*L)/(2*L); return a+u*x+h*math.sqrt(max(l1*l1-x*x,0)),a+u*L
WHEEL=R3(0,.575,1.5912); GRIP=.107
CL=R3(-.039,-.097,.005)      # centre of the closed fist in the left hand's own axes
def hand(side,phi):
    """fist centre and hand rotation for a wheel angle (deg, + = clockwise for the driver); side +1 left, -1 right"""
    f=phi if side==1 else -phi; lift=0                                    # f>0: this hand is moving up over the top
    def ease(u): return u*u*(3-2*u)
    a,b=(80,125) if f>0 else (125,170); g=abs(f); sg=1 if f>0 else -1      # past this angle the hands swap grips one after the other, like on the real yoke
    if g<=a: be=g
    elif g>=b: be=g-180
    else: u=(g-a)/(b-a); be=a+(b-180-a)*ease(u); lift=math.sin(math.pi*u)
    be=math.radians(max(-100,min(125,be))*sg*side); c,s=math.cos(be),math.sin(be); Rz=np.array([[c,s,0],[-s,c,0],[0,0,1]])     # row vectors: v@Rz
    pos=WHEEL+(R3(side*GRIP,0,.002)+R3(side*.03*lift,0,-.075*lift))@Rz; z=R3(0,1,0)@Rz; d=R3(-side*.10,0,1)@Rz
    return pos,frame(d,z)
HIP,CHEST=58,46      # how far the pelvis and chest lean back, degrees
def pose(phi):
    W={}; L={}
    def put(n,R,t=None):
        n=D+n; p=W[par[n]] if par[n] in W else np.eye(4)
        if t is None: t=(np.r_[loc[n][3,:3],1]@p)[:3]
        W[n]=mat(R,t); L[n]=W[n]@np.linalg.inv(p)
    HEAD=R3(0,.668,.985); spine=[("RIG_Hips",HIP),("RIG_Cest",CHEST),("RIG_Nek",20)]                     # reclined like the CAD driver
    t=HEAD-off["RIG_Head"]@lean(20)-off["RIG_Nek"]@lean(CHEST)-off["RIG_Cest"]@lean(HIP)-off["RIG_Hips"]@lean(HIP)
    put("RIG_Center",lean(HIP),t); [put(n,lean(a)) for n,a in spine]; put("RIG_Head",lean(3))
    for s_,c in((1,"L"),(-1,"R")):
        cl=D+"RIG_Clave_"+c; W[cl]=loc[cl]@W[par[cl]]; L[cl]=loc[cl]; q=W[cl]@np.eye(4)
        sh=(np.r_[off["RIG_Arm_"+c],1]@W[cl])[:3]; fist,Rh=hand(s_,phi); wr=fist-(CL*R3(s_,1,1))@Rh
        l1=-off["RIG_ForeArm_"+c][1]; l2=-off["RIG_ForeArm_END_"+c][1]-off["RIG_HAND_"+c][1]; el,wr2=two_bone(sh,wr,l1,l2,R3(s_*.55,-1,-.1))
        bend=np.cross(el-sh,wr2-el); fr=lambda d:np.cross(bend,d) if np.linalg.norm(bend)>1e-6 else R3(0,1,0)
        put("RIG_Arm_"+c,frame(el-sh,fr(el-sh)),sh); put("RIG_ForeArm_"+c,frame(wr2-el,fr(wr2-el)),el)
        fz=unit(fr(wr2-el)); hz=Rh[2]; put("RIG_ForeArm_END_"+c,frame(wr2-el,fz*.5+hz*.5),el+(wr2-el)*(-off["RIG_ForeArm_END_"+c][1]/l2)); put("RIG_HAND_"+c,Rh,wr2)
        n=D+"RIG_Shoulder_"+c
        if n in loc: L[n]=loc[n]
        hip=(np.r_[off["RIG_Leg_"+c],1]@W[D+"RIG_Hips"])[:3]; an=R3(s_*.080,.215,2.085); kn,an=two_bone(hip,an,-off["RIG_Shin_"+c][1],-off["RIG_Hill_"+c][1],R3(s_*.12,1,0))
        put("RIG_Leg_"+c,frame(kn-hip,R3(0,1,0)),hip); put("RIG_Shin_"+c,frame(an-kn,R3(0,1,0)),kn); put("RIG_Hill_"+c,frame(R3(s_*.12,.78,.62),R3(0,.62,-.78)),an)
        n=D+"RIG_Foot_"+c; L[n]=loc[n]; W[n]=loc[n]@W[par[n]]
    for n in loc:       # fingers: closed fist from the game's own steering animation
        if "HAND_" in n and "RIG" not in n: L[n]=A0[n][FR//2] if n in A0 else loc[n]; W[n]=L[n]@W[par[n]] if par[n] in W else L[n]
    return L,W
L0,W0=pose(0)
for n in("RIG_Hips","RIG_Leg_L","RIG_Shin_L","RIG_Hill_L","RIG_Head","RIG_Arm_L","RIG_ForeArm_L","RIG_HAND_L"): print(n,W0[D+n][3,:3].round(3))
# ---------- body: bare forearms and shins, short sleeves and shorts ----------
suit,glov=find(D+"suit",3),find(D+"Gloves",3); bn=[b for b,_ in suit["bones"]]; V=suit["v"]; P=V[:,:3].astype(float)
wt=np.zeros((len(V),len(bn))); [np.add.at(wt,(np.arange(len(V)),np.clip(V[:,15+k].astype(int),0,None)),V[:,11+k]*(V[:,15+k]>=0)) for k in range(4)]; wt/=wt.sum(1)[:,None]
grp=lambda *k:sum(wt[:,i] for i,b in enumerate(bn) if any(b==D+x for x in k)) if any(D+x in bn for x in k) else np.zeros(len(V))
SL,SH=.62,.90       # sleeve ends at 62 % of the upper arm, shorts at 90 % of the thigh
def limb(top,mid,end): # distance along the limb: 0..1 upper bone, 1..2 lower bone; plus centre line point
    a,b,c=[bind[D+x][3,:3] for x in(top,mid,end)]; u,v=b-a,c-b; s1=((P-a)@u)/(u@u); s2=((P-b)@v)/(v@v); lower=s2>0; s=np.where(lower,1+s2,np.minimum(s1,1)); return s,np.where(lower[:,None],b+np.clip(s2,0,1.3)[:,None]*v,a+np.clip(s1,0,1)[:,None]*u)
step=lambda x,a,b:np.clip((x-a)/(b-a),0,1)**2*(3-2*np.clip((x-a)/(b-a),0,1))
aS=np.full(len(V),-1.); lS=np.full(len(V),-1.); side=np.zeros(len(V)); newP=P.copy()
for s_,c in((1,"L"),(-1,"R")):
    k=grp("RIG_Arm_"+c,"RIG_ForeArm_"+c,"RIG_ForeArm_END_"+c,"RIG_HAND_"+c)>.5; s,m=limb("RIG_Arm_"+c,"RIG_ForeArm_"+c,"RIG_HAND_"+c); f=1+.05*step(s,.2,SL-.02)-.20*step(s,SL,SL+.08); newP=np.where(k[:,None],m+(P-m)*f[:,None],newP); aS=np.where(k,s,aS); side=np.where(k,s_,side)
    k=grp("RIG_Leg_"+c,"RIG_Shin_"+c,"RIG_Hill_"+c,"RIG_Foot_"+c)>.5; s,m=limb("RIG_Leg_"+c,"RIG_Shin_"+c,"RIG_Hill_"+c); f=1+.06*step(s,.4,SH-.03)-.24*step(s,SH,SH+.10)+.12*step(s,1.75,1.95); newP=np.where(k[:,None],m+(P-m)*f[:,None],newP); lS=np.where(k,s,lS); side=np.where(k,s_,side)
foot=grp("RIG_Hill_L","RIG_Foot_L","RIG_Hill_R","RIG_Foot_R")
# ---------- textures ----------
def dds(im):
    """uncompressed 32-bit DDS with mip levels"""
    im=im.convert("RGBA"); w,h=im.size; n=int(math.log2(max(w,h)))+1; o=b"DDS "+struct.pack("<7I",124,0x2100F,h,w,w*4,0,n)+b"\0"*44+struct.pack("<8I",32,0x41,0,32,0xFF0000,0xFF00,0xFF,0xFF000000)+struct.pack("<5I",0x401008,0,0,0,0)
    for _ in range(n): a=np.asarray(im); o+=a[:,:,[2,1,0,3]].tobytes(); im=im.resize((max(1,im.width//2),max(1,im.height//2)),Image.BOX)
    return o
def bake(v,f,N,cols):
    """per-texel values of the vertex columns"""
    out=np.zeros((N,N,cols.shape[1]),"f4"); hit=np.zeros((N,N),bool); uv=v[:,6:8].astype(float)
    for t in f:
        q=uv[t]; q=(q-np.floor(q.mean(0)))*N; x0,y0=np.floor(q.min(0)).astype(int)-1; x1,y1=np.ceil(q.max(0)).astype(int)+1; d=(q[1]-q[0])[0]*(q[2]-q[0])[1]-(q[1]-q[0])[1]*(q[2]-q[0])[0]
        if abs(d)<1e-9 or x1-x0>N: continue
        X,Y=np.meshgrid(np.arange(x0,x1)+.5,np.arange(y0,y1)+.5); a=((X-q[0,0])*(q[2]-q[0])[1]-(Y-q[0,1])*(q[2]-q[0])[0])/d; b=((q[1]-q[0])[0]*(Y-q[0,1])-(q[1]-q[0])[1]*(X-q[0,0]))/d; k=(a>=-.02)&(b>=-.02)&(a+b<=1.02)
        yy,xx=(Y[k].astype(int))%N,(X[k].astype(int))%N; out[yy,xx]=(1-a[k]-b[k])[:,None]*cols[t[0]]+a[k][:,None]*cols[t[1]]+b[k][:,None]*cols[t[2]]; hit[yy,xx]=True
    i=distance_transform_edt(~hit,return_distances=False,return_indices=True); return out[i[0],i[1]],hit
N=2048; GREY,CREAM=np.array([84.,86,94]),np.array([226.,224,222]); SKIN=CREAM
torso=1-np.clip(sum(grp(*[x+c for x in("RIG_Leg_","RIG_Shin_","RIG_Hill_","RIG_Foot_","RIG_Arm_","RIG_ForeArm_","RIG_ForeArm_END_","RIG_HAND_")]) for c in"LR"),0,1)
G,hit=bake(V,suit["i"],N,np.c_[P,V[:,3:6],aS,lS,side,foot,torso]); x,y,z=G[...,0],G[...,1],G[...,2]; nz=G[...,5]; As,Ls,Sd,Ft=G[...,6],G[...,7],G[...,8],G[...,9]
J=np.asarray(Image.open(IMG+"/Jersey.jpg").convert("RGB")).astype(float); Kp=2400/2213      # polygon coordinates below are in a 2213 px wide copy
cb=bind[D+"RIG_Cest"][3,:3]; nb=bind[D+"RIG_Nek"][3,:3]; ytop=nb[1]+.005; print("neck rest",nb.round(3),"chest rest",cb.round(3),"hips rest",bind[D+"RIG_Hips"][3,:3].round(3))
tv=P[(torso>.9)&(P[:,1]>cb[1]-.1)&(P[:,1]<nb[1]-.05)]; ha=np.abs(tv[:,0]).max(); zc=(tv[:,2].min()+tv[:,2].max())/2; hb=np.ptp(tv[:,2])/2; th=np.arctan2(x/ha,(z-zc)/hb); front=np.abs(th)<np.pi/2; print("torso half size",ha.round(3),hb.round(3))
u=np.where(front,th/(np.pi/2),np.where(th>0,np.pi-th,-np.pi-th)/(np.pi/2)); u=.2*u+.8*np.sin(u*np.pi/2); px=np.where(front,1590+u*452,655-u*440); py=np.where(front,205,165)+(ytop-y)/.00053
def photo(px,py): i=np.clip((py*Kp).astype(int),0,J.shape[0]-1); j=np.clip((px*Kp).astype(int),0,J.shape[1]-1); return J[i,j]
shirt=photo(px,np.clip(py,140,1480)); NAVY,GOLD,WHITE=np.array([22.,58,138]),np.array([240.,208,150]),np.array([238.,238,244]); lum=shirt.min(2)
hole=front&(np.abs(px-1588)<150*np.clip((300-py)/115,0,1.05))&(py<300)      # neck opening
C=shirt.copy(); C[front&(py>325)&(py<680)&(px<1360-.87*np.maximum(0,py-455))]=WHITE; C[(py<640)&(front&((px<1222)|(px>1975))|~front&((px<310)|(px>1015)))]=WHITE; C[hole|((~front)&(py<130))|(front&(py<150))]=SKIN; C[(~front)&(py>=130)&(py<190)]=NAVY
sl=As>=0; C[sl]=WHITE; W_=np.asarray(Image.fromarray(J.astype("u1")).crop([int(q*Kp) for q in(1690,485,1850,590)])).astype(float)
for s_,c in((1,"L"),(-1,"R")):      # team W on the outside of each sleeve
    a,b=[bind[D+q+c][3,:3] for q in("RIG_Arm_","RIG_ForeArm_")]; ax=unit(b-a); out_=unit(R3(s_,.35,0)-ax*(R3(s_,.35,0)@ax)); w_=np.cross(ax,out_); d=G[...,:3]-a; al=d@ax; ac_=d@w_; r=d@out_; k=sl&(np.sign(Sd)==s_)&(r>0); iu=(ac_*s_/.075+.5); iv=((al-.095)/.05+.5); k&=(iu>0)&(iu<1)&(iv>0)&(iv<1); C[k]=W_[(iv[k]*(W_.shape[0]-1)).astype(int),(iu[k]*(W_.shape[1]-1)).astype(int)]
C[sl&(As>SL-.13)]=GOLD; C[sl&(As>SL-.10)]=NAVY; C[sl&(As>SL)]=SKIN
KH=np.array([158.,130,84]); lower=(Ls>=0)|((G[...,10]>.3)&(y<bind[D+"RIG_Hips"][3,1]-.015)&~sl); C[lower]=KH*(1+.05*gaussian_filter(rng.standard_normal((N,N)),1.2)[lower][:,None]*3)
for s_,c in((1,"L"),(-1,"R")):      # cargo pocket with flap on the outer thigh
    a,b=[bind[D+q+c][3,:3] for q in("RIG_Leg_","RIG_Shin_")]; ax=unit(b-a); o_=unit(R3(s_,0,0)-ax*(R3(s_,0,0)@ax)); w_=np.cross(ax,o_); d=G[...,:3]-a; al=(d@ax)/np.linalg.norm(b-a); ac_=d@w_; k=(Ls>=0)&(np.sign(Sd)==s_)&((d@o_)>.02); box=np.maximum(np.abs(al-.66)/.17,np.abs(ac_)/.062); C[k&(box<1)]*=.96; C[k&(np.abs(box-1)<.05)]*=.66; C[k&(box<1)&(np.abs(al-.565)<.008)]*=.62; C[k&(np.hypot((al-.54)*.386,ac_)<.006)]=(92,74,48)
    C[(Ls>=0)&(np.abs(Ls-(SH-.05))<.006)]*=.8
C[(Ls>SH)&(Ls<SH+.012)]*=.45; leg=Ls>=SH+.012; C[leg]=SKIN*.97; C[Ls>1.72]=(240,240,240); C[(Ls>1.76)&(Ls<1.79)]=(74,28,122)
sh_=(Ls>1.88)|(Ft>.75); C[sh_]=(36,36,40); fl=bind[D+"RIG_Hill_L"]; fe=suit["v"][:,:3]@np.linalg.inv(fl)[:3,:3]; hl=np.c_[P,np.ones(len(P))]@np.linalg.inv(bind[D+"RIG_Hill_L"]); hr=np.c_[P,np.ones(len(P))]@np.linalg.inv(bind[D+"RIG_Hill_R"]); hz=np.where(P[:,0]>0,hl[:,2],hr[:,2]); hy=np.where(P[:,0]>0,hl[:,1],hr[:,1]); H_,_=bake(V,suit["i"],N,np.c_[hz,hy]); fv=foot>.75; lo_=np.quantile(hz[fv],.03); hi_=np.quantile(hz[fv],.97); print("foot local z",lo_.round(3),hi_.round(3),"y",hy[fv].min().round(3),hy[fv].max().round(3))
C[sh_&(H_[...,0]<lo_+.028)]=(242,242,242); C[sh_&(np.abs((H_[...,1]+.02)-(H_[...,0]-lo_)*.7)<.010)]=(92,44,160)      # white sole, purple stripe
skin_=(As>SL)|(leg&(Ls<1.72))
fz_=gaussian_filter(rng.standard_normal((N,N)),(1,3)); fz_/=fz_.std(); up_=step(G[...,4]+.18*fz_,-.25,.30)[...,None]; fur=(CREAM*(1-up_)+GREY*up_)*(1+.13*fz_[...,None])
k=skin_&~sh_; C[k]=fur[k]; k=(hole|((~front)&(py<130))|(front&(py<150)))&~sl&~(Ls>=0); C[k]=(CREAM*(1+.08*fz_[...,None]))[k]
C=np.clip(C,0,255); tex["suit.dds"]=dds(Image.fromarray(C.astype("u1")))
nm=np.asarray(Image.open(io.BytesIO(tex["2016_Suit_NM.dds"])).convert("RGB").resize((N,N))).astype(float); k=np.where(skin_|sh_,.0,.45)[...,None]; tex["suit_nm.dds"]=dds(Image.fromarray(np.clip(np.array([128.,128,255])*(1-k)+nm*k,0,255).astype("u1")).resize((1024,1024)))
# white racing gloves with purple panels, from the game's glove layout with its brand marks painted out
gl=np.asarray(Image.open(io.BytesIO(tex["2016_Gloves_DIFF.dds"])).convert("L")).astype(float); gn=np.asarray(Image.open(io.BytesIO(tex["2016_Gloves_NM.dds"])).convert("RGB").resize((1024,512))).astype(float).copy(); lit=gl>95
for x0,y0,x1,y1,on in((128,395,252,440,0),(132,155,214,222,0),(158,216,240,268,1),(326,455,400,505,0),(326,36,354,124,1),(108,20,134,48,0),(52,398,82,420,1)):
    for a,b in((x0,x1),(1024-x1,1024-x0)): lit[y0:y1,a:b]=bool(on); gl[y0:y1,a:b]=190 if on else 30; gn[y0:y1,a:b]=(128,128,255)
from scipy.ndimage import median_filter
for x0,y0,x1,y1 in((85,384,278,445),(268,446,488,512)):      # cuffs: white with a purple band above
    for a,b in((x0,x1),(1024-x1,1024-x0)): lit[y0:y1,a:b]=True; gl[y0:y1,a:b]=170
lit=gaussian_filter(median_filter(lit.astype(float),9),.8)[...,None]; sh=np.clip(.80+.20*gaussian_filter(gl,3)/190,.8,1.05)[...,None]; tex["gloves.dds"]=dds(Image.fromarray(np.clip((np.array([238.,238,240])*lit*sh+np.array([84.,34,150])*(1-lit)),0,255).astype("u1"))); tex["gloves_nm.dds"]=dds(Image.fromarray(gn.astype("u1")))
tex["maps.dds"]=dds(Image.new("RGB",(8,8),(0,0,0)))
pv=newP; fc=suit["i"]; fnn=np.cross(pv[fc[:,1]]-pv[fc[:,0]],pv[fc[:,2]]-pv[fc[:,0]]); _,ix=np.unique(np.round(P,5),axis=0,return_inverse=True); ix=ix.ravel(); acc=np.zeros((ix.max()+1,3)); [np.add.at(acc,ix[fc[:,q]],fnn) for q in range(3)]; nn=acc[ix]; nn/=np.linalg.norm(nn,axis=1)[:,None]+1e-12; nn*=np.sign((nn*V[:,3:6]).sum(1).mean()); V[:,:3]=pv; V[:,3:6]=nn
# ---------- helmet, sunglasses, microphone, hair (head axes, metres) ----------
def tube(path,r,n=12,cap=4,m=None):
    path=np.array(path,float); r=np.broadcast_to(r,(len(path),)); s0=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]; s=np.linspace(0,s0[-1],m or 6*len(path)); cs=CubicSpline(s0,path); c=cs(s); d=cs(s,1); d/=np.linalg.norm(d,axis=1)[:,None]; R=np.interp(s,s0,r); q=np.linspace(0,np.pi/2,cap,endpoint=False)
    c=np.concatenate([c[0]-d[0]*R[0]*np.cos(q)[:,None],c,c[-1]+d[-1]*R[-1]*np.cos(q[::-1])[:,None]]); R=np.r_[R[0]*np.sin(q),R,R[-1]*np.sin(q[::-1])]; d=np.concatenate([np.repeat(d[:1],cap,0),d,np.repeat(d[-1:],cap,0)]); u=[unit(np.cross(d[0],[.3,.9,.2]))]
    for k in range(1,len(d)): w=u[-1]-d[k]*(u[-1]@d[k]); u.append(unit(w))
    u=np.array(u); w=np.cross(d,u); a=np.linspace(0,2*np.pi,n,endpoint=False); return grid(c[:,None]+R[:,None,None]*(u[:,None]*np.cos(a)[None,:,None]+w[:,None]*np.sin(a)[None,:,None]),c)
def grid(v,c,wrap=True):
    n=v.shape[1]; i,j=[g.ravel() for g in np.meshgrid(np.arange(len(v)-1),np.arange(n if wrap else n-1),indexing="ij")]; k=(j+1)%n; t=np.concatenate([np.stack([v[i,j],v[i,k],v[i+1,k]],1),np.stack([v[i,j],v[i+1,k],v[i+1,j]],1)]); return orient(t,np.r_[(c[i]+c[i+1])/2,(c[i]+c[i+1])/2])
def orient(t,m): n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); ok=np.linalg.norm(n,axis=1)>1e-12; f=((t.mean(1)-m)*n).sum(1)<0; t=t.copy(); t[f]=t[f][:,::-1]; return t[ok]
def ball(c,r,n=20): a=np.linspace(0,np.pi,n); b=np.linspace(0,2*np.pi,2*n,endpoint=False); v=np.stack([np.sin(a)[:,None]*np.cos(b),np.cos(a)[:,None]*np.ones(len(b)),np.sin(a)[:,None]*np.sin(b)],-1)*np.array(r)+np.array(c); return grid(v,np.repeat(np.array(c,float)[None],n,0))
HC,HR=R3(0,.098,.028),R3(.136,.152,.165)
def shell(scale):
    a=np.linspace(0,np.pi,90); b=np.linspace(0,2*np.pi,181)[:-1]; v=np.stack([np.sin(a)[:,None]*np.cos(b),np.cos(a)[:,None]*np.ones(len(b)),np.sin(a)[:,None]*np.sin(b)],-1); v=np.sign(v)*np.abs(v)**.94; return grid(v*HR*scale+HC,np.repeat(HC[None],90,0))
ZE,YB,YL=.072,.172,-.035         # face opening: side edge, brow, lower edge
def outside(p): # >0 where the shell stays
    r=.05; ex=np.minimum(p[:,2]-ZE,YB-p[:,1]); corner=(p[:,2]-ZE<r)&(YB-p[:,1]<r); ex=np.where(corner,r-np.hypot(r-(p[:,2]-ZE),r-(YB-p[:,1])),ex); return np.minimum(-ex,p[:,1]-YL-.35*np.maximum(0,p[:,2]-.0)*0)
def cut(t,fn):
    s=fn(t.reshape(-1,3)).reshape(-1,3); s=np.where(np.abs(s)<1e-9,1e-9,s); n=(s>0).sum(1); out=[t[n==3]]
    for q in(1,2):
        T_=t[n==q]; z_=s[n==q]; i=np.argmax(z_>0,1) if q==1 else np.argmax(z_<0,1); r=np.arange(len(T_)); a,b,c=T_[r,i],T_[r,(i+1)%3],T_[r,(i+2)%3]; sa,sb,sc=z_[r,i],z_[r,(i+1)%3],z_[r,(i+2)%3]; ab=a+(b-a)*(sa/(sa-sb))[:,None]; ca=a+(c-a)*(sa/(sa-sc))[:,None]; out+=[np.stack([a,ab,ca],1)] if q==1 else [np.stack([ab,b,c],1),np.stack([ab,c,ca],1)]
    return np.concatenate(out)
sheet=cut(shell(1),outside); inner=cut(shell(.93),outside)[:,::-1]
def onshell(y,z): return HR[0]*max(0,1-((y-HC[1])/HR[1])**2-((z-HC[2])/HR[2])**2)**.5
edge=[(onshell(y,ZE),y,ZE) for y in np.linspace(YL,YB-.05,9)]
for a in np.linspace(0,np.pi/2,7)[1:]: y,z=YB-.05+.05*math.sin(a),ZE+.05*(1-math.cos(a)); edge.append((onshell(y,z),y,z))
for z in np.linspace(ZE+.05,HC[2]+HR[2]*math.sqrt(1-((YB-HC[1])/HR[1])**2)-.0004,7)[1:]: edge.append((onshell(YB,z),YB,z))
E_=[(-a,b,c) for a,b,c in edge]+[(a,b,c) for a,b,c in edge[::-1]][1:]; trim=tube(E_,.0055,10,m=160)
low=[(HR[0]*math.sqrt(1-((YL-HC[1])/HR[1])**2)*math.sin(a),YL,HC[2]-HR[2]*math.sqrt(1-((YL-HC[1])/HR[1])**2)*math.cos(a)) for a in np.linspace(-1,1,25)*math.acos(max(-1,-(ZE-HC[2])/(HR[2]*math.sqrt(1-((YL-HC[1])/HR[1])**2))))]; trim=np.concatenate([trim,tube(low,.0055,10)])
pads=np.concatenate([ball((s_*.104,.055,.045),(.022,.075,.045)) for s_ in(1,-1)])
snap=np.concatenate([ball((x,y,HC[2]+HR[2]*math.sqrt(max(0,1-(x/HR[0])**2-((y-HC[1])/HR[1])**2))),(.007,.007,.004),8) for x,y in((0,.205),(.072,.192),(-.072,.192))])
EY,EZ=.101,.146           # eye height and the front of the face
def lens_ring(s_,g=1):
    q=[]
    for a in np.linspace(0,2*np.pi,33): c,s=math.cos(a),math.sin(a); X=.0265*math.copysign(abs(c)**.62,c)*g; Y=.0195*math.copysign(abs(s)**.62,s)*g; X+=.003*(Y/.0195); q.append((s_*(.034+X),EY+Y,EZ+.004-(.034+X)**2*4.2))
    return q
def fan(q): q=np.array(q); c=q.mean(0); t=np.stack([np.repeat(c[None],len(q)-1,0),q[:-1],q[1:]],1); return orient(t,np.repeat((c-R3(0,0,.1))[None],len(t),0))
frames=np.concatenate([tube(lens_ring(s_),.0032,8,m=70) for s_ in(1,-1)]+[tube([(-.010,EY+.010,EZ+.004),(0,EY+.012,EZ+.006),(.010,EY+.010,EZ+.004)],.0033,8)]+[tube([(s_*.0600,EY+.012,EZ-.012),(s_*.074,EY+.012,EZ-.026),(s_*.084,EY+.010,EZ-.060),(s_*.086,EY+.004,.045)],.0032,8) for s_ in(1,-1)]); lens=np.concatenate([fan(lens_ring(s_)) for s_ in(1,-1)])
MO=R3(-.052,.014,.200); boom=np.concatenate([tube([(-.137,.030,.055),(-.142,.004,.080),(-.128,-.004,.130),(-.096,.002,.176),MO-R3(.018,.0,-.002)],.0036,10),ball((-.137,.034,.050),(.008,.020,.016)),ball(MO,(.019,.0165,.0155))])
strap=tube([(s_x,sy,sz) for s_x,sy,sz in((.108,-.012,.050),(.082,-.030,.062),(.050,-.050,.078),(0,-.060,.090),(-.050,-.050,.078),(-.082,-.030,.062),(-.108,-.012,.050))],.0065,8); buckle=ball((.056,-.050,.080),(.014,.009,.009),10); tab=tube([(.076,-.036,.068),(.082,-.052,.078),(.078,-.074,.084)],.0055,8)
# husky head: a smooth union of ellipsoids seen from a point inside it
O_=R3(0,.060,.040); EL=[((0,.100,.025),(.090,.088,.105)),((0,.045,.020),(.093,.080,.086)),((0,.048,.125),(.040,.036,.105)),((0,.024,.090),(.033,.045,.100))]
def rad(d):
    o=0
    for c,q in EL: a=((d/q)**2).sum(-1); e=(O_-np.array(c))/q; b=(e*d/np.array(q)).sum(-1); o=o+np.maximum((-b+np.sqrt(np.maximum(b*b-a*((e*e).sum()-1),0)))/a,1e-3)**12
    return o**(1/12)
def on(p,k=1.004): d=unit(np.array(p,float)-O_); return O_+d*rad(d)*k
def sphere_dir(u,v): a,b=v*np.pi,u*np.pi; return np.stack([np.sin(a)*np.sin(b),np.sin(a)*np.cos(b),np.cos(a)],-1)      # v runs from the nose to the back of the head, u from the top round to the chin
FT=512; U_,V_=np.meshgrid((np.arange(FT)+.5)/FT,(np.arange(FT)+.5)/FT); dd=sphere_dir(U_,V_); pp=O_+dd*rad(dd)[...,None]; nf=gaussian_filter(rng.standard_normal((FT,FT)),(7,1.1)); nf/=nf.std(); X_,Y_,Z_=pp[...,0],pp[...,1]+.0035*nf,pp[...,2]
edge_=np.interp(X_,[0,.012,.030,.055,.075,.10],[.078,.092,.118,.112,.080,.060]); edge_=np.where(Z_<.03,edge_-1.6*(.03-Z_),edge_); dark=step(Y_-edge_,-.004,.006); ridge=step(-np.abs(X_),-.020,-.009)*step(Y_,.066,.076)*step(-Z_,-.205,-.15); dark=np.maximum(dark,.75*ridge)
dark*=1-step(-np.hypot((X_-.030)/1.25,Y_-.127),-.0125,-.008)*(Z_>.05)      # pale eyebrow spots
fc_=(np.array([240.,239,238])*(1-dark[...,None])+np.array([70.,72,80])*dark[...,None])*(1+.11*nf[...,None]); tex["husky.dds"]=dds(Image.fromarray(np.clip(fc_,0,255).astype("u1")))
ga,gb=np.linspace(0,1,90)**1.25,np.linspace(-1,1,121); GA,GB=np.meshgrid(ga,gb[:-1],indexing="ij"); dv_=sphere_dir(np.abs(GB),GA)*np.stack([np.where(GB<0,-1,1),np.ones_like(GB),np.ones_like(GB)],-1); rr=rad(dv_); back=step(GA,.42,.6)*step(-GA,-.97,-.9); rr=rr*(1+.022*back*gaussian_filter(rng.standard_normal(rr.shape),.7)/.4*.6); hv=O_+dv_*rr[...,None]; head=grid(hv,np.repeat(O_[None],90,0))
def husky_uv(p): d=p-O_; d=d/np.linalg.norm(d,axis=-1)[...,None]; return np.stack([np.abs(np.arctan2(np.abs(d[...,0]),d[...,1]))/np.pi,np.arccos(np.clip(d[...,2],-1,1))/np.pi],-1)
neck=ball((0,-.050,-.012),(.080,.085,.080))
def ear(s_,k,fw):
    b0,tip=R3(s_*.062,.212,.030),R3(s_*.080,.288,.018); t=np.linspace(0,1,14); a=np.linspace(0,2*np.pi,20,endpoint=False); ux=unit(R3(.96,-s_*.22,-s_*.18)); uf=unit(np.cross(ux,tip-b0)); uf*=np.sign(uf[2]); c=b0+t[:,None]*(tip-b0)*(1 if k==1 else .84)+uf*fw; w=.036*k*(1-t**1.35)+.0015; h=.011*(1-t)+.0015
    return grid(c[:,None]+w[:,None,None]*ux*np.cos(a)[None,:,None]+h[:,None,None]*uf*np.sin(a)[None,:,None],c)
ears=np.concatenate([ear(s_,1,0) for s_ in(1,-1)]); ears_in=np.concatenate([ear(s_,.62,.0048) for s_ in(1,-1)])
nose=np.concatenate([ball(on((0,.064,.225),.985),(.0155,.0115,.0105),14)]+[tube([on(q,1.002) for q in((0,.052,.232),(0,.036,.228),(s_*.012,.026,.215),(s_*.026,.024,.185),(s_*.034,.030,.150))],.0014,6) for s_ in(1,-1)]); tongue=ball(on((0,.012,.215),1.0)+R3(0,-.004,0),(.0115,.0055,.017),12)
eyes=np.concatenate([ball(on((s_*.034,.099,.115),.985),(.010,.009,.007),10) for s_ in(1,-1)])
# ---------- write ----------
st=lambda s:struct.pack("<i",len(s.encode()))+s.encode()
def solid(col): return dds(Image.new("RGB",(4,4),col))
NEW={"D_helmet":((22,22,24),.10,25,.0),"D_trim":((52,54,58),.35,60,0),"D_pad":((30,30,33),.02,5,0),"D_chrome":((190,190,195),.8,90,0),"D_frame":((18,18,20),.25,50,0),"D_lens":((14,17,24),1.2,250,1),"D_mic":((12,12,13),.05,10,0),"D_red":((190,24,30),.15,20,0),"D_grey":((74,76,84),.03,8,0),"D_cream":((222,206,202),.03,8,0),"D_nose":((14,13,14),.5,60,0),"D_pink":((206,96,110),.2,30,0),"D_eye":((110,170,215),.6,80,0),"D_husky":(None,.03,8,0)}
keep=[m for m in mats if m[0] in("RT_Gloves","RT_DriverSuit")]
for m in keep:
    s_=m[0]=="RT_DriverSuit"; m[3]=[(k,dict(useDetail=0.,detailNormalBlend=0.,ksSpecular=0.,fresnelC=0.,fresnelMaxLevel=0.,ksAmbient=.24,ksDiffuse=.26).get(k,v),r) for k,v,r in m[3]]; m[4]=[(k,i,{"txDiffuse":"suit.dds" if s_ else "gloves.dds","txNormal":"suit_nm.dds" if s_ else "gloves_nm.dds","txMaps":"maps.dds"}.get(k,t)) for k,i,t in m[4]]
used={t for m in keep for _,_,t in m[4]}; TX={k:v for k,v in tex.items() if k in used}
for n,(col,sp,ex,rf) in NEW.items():
    TX[n+".dds"]=solid(col) if col else tex["husky.dds"]; lt=n in("D_husky","D_cream","D_grey"); ps=[("ksAmbient",.27 if lt else .42),("ksDiffuse",.28 if lt else .4),("ksSpecular",sp),("ksSpecularEXP",ex),("ksEmissive",0),("ksAlphaRef",0)]+([("fresnelC",.12),("fresnelEXP",4),("fresnelMaxLevel",.6),("isAdditive",0)] if rf else []); keep.append([n,"ksPerPixelReflection" if rf else "ksPerPixel",b"\0"*6,[(a,b,b"\0"*36) for a,b in ps],[("txDiffuse",0,n+".dds")]])
MI={m[0]:i for i,m in enumerate(keep)}
def static(name,mt,t,uv=None):
    q,ix=np.unique(np.round(t.reshape(-1,3),6),axis=0,return_inverse=True); f=ix.reshape(-1,3); f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])]; n=np.cross(q[f[:,1]]-q[f[:,0]],q[f[:,2]]-q[f[:,0]]); nn=np.zeros_like(q); [np.add.at(nn,f[:,k],n) for k in range(3)]; nn/=np.linalg.norm(nn,axis=1)[:,None]+1e-15; tg=np.cross(nn,[0,1,.01]); tg/=np.linalg.norm(tg,axis=1)[:,None]+1e-9; assert len(q)<65000,(name,len(q)); return dict(cls=2,name=name,act=1,ch=[],fl=b"\1\1\0",mat=mt,v=np.c_[q,nn,uv(q) if uv else np.full((len(q),2),.5),tg].astype("<f4"),i=f,tail=struct.pack("<iff",0,0,0),sph=None)
helm=find(D+"HELMET"); helm["ch"]=[static(D+"HELMET_"+n,m,t,husky_uv if n=="HEAD" else None) for n,m,t in(("SHELL","D_helmet",sheet),("INNER","D_pad",inner),("TRIM","D_trim",trim),("PADS","D_pad",pads),("SNAPS","D_chrome",snap),("GLASSES","D_frame",frames),("LENSES","D_lens",lens),("MIC","D_mic",boom),("STRAP","D_mic",strap),("BUCKLE","D_chrome",buckle),("TAB","D_red",tab),("HEAD","D_husky",head),("NECK","D_cream",neck),("NAPE","D_grey",ball((0,-.046,-.022),(.083,.084,.080))),("EARS","D_grey",ears),("EARS_IN","D_cream",ears_in),("NOSE","D_nose",nose),("TONGUE","D_pink",tongue),("EYES","D_eye",eyes))]; find(D+"GEO_Driver_FACE")["ch"]=[]
# arms as their own object, so the cockpit view can show them while head, torso and legs are hidden
ta=(aS[suit["i"]]>=0).all(1); arms={**suit,"name":D+"arms","i":suit["i"][ta]}; body={**suit,"i":suit["i"][~ta]}; print("arm triangles",ta.sum(),"rest",(~ta).sum())
top=find(D+"DRIVER"); sn=find(D+"suit"); sn["ch"]=[body]; top["ch"].append({**sn,"name":D+"arms","ch":[arms]})
def out(e):
    o=struct.pack("<i",e["cls"])+st(e["name"])+struct.pack("<iB",len(e["ch"]),e["act"])
    if e["cls"]==1: o+=e["m"].astype("<f4").tobytes()
    else:
        o+=e["fl"]
        if e["cls"]==3: o+=struct.pack("<i",len(e["bones"]))+b"".join(st(b)+m.astype("<f4").tobytes() for b,m in e["bones"])
        v=e["v"].astype("<f4"); o+=struct.pack("<I",len(v))+v.tobytes()+struct.pack("<I",e["i"].size)+e["i"].astype("<u2").tobytes()+struct.pack("<i",MI[e["mat"]])+e["tail"]
        if e["cls"]==2: c=(v[:,:3].min(0)+v[:,:3].max(0))/2; o+=struct.pack("<4f",*c,np.linalg.norm(v[:,:3]-c,axis=1).max())+b"\1"
    return o+b"".join(out(c) for c in e["ch"])
o=b"sc6969"+struct.pack("<iii",6,0,len(TX))+b"".join(struct.pack("<i",1)+st(n)+struct.pack("<i",len(b))+b for n,b in TX.items())+struct.pack("<i",len(keep))
for n,sh,fl,ps,ts in keep: o+=st(n)+st(sh)+fl+struct.pack("<i",len(ps))+b"".join(st(k)+struct.pack("<f",v)+r for k,v,r in ps)+struct.pack("<i",len(ts))+b"".join(st(k)+struct.pack("<i",i)+st(t) for k,i,t in ts)
open(S+"/out/uw_sakura_driver.kn5","wb").write(o+out(root)); read_kn5(S+"/out/uw_sakura_driver.kn5")
b=bytearray(kb); seen=set()
for nm,at in knh_nodes(kb):
    if nm in L0 and nm not in seen: b[at:at+64]=L0[nm].astype("<f4").tobytes(); seen.add(nm)
print("bones missing from the rest pose:",[n for n in L0 if n not in seen]); open(S+"/out/driver_base_pos.knh","wb").write(b)
PH=np.linspace(LOCK,-LOCK,FR); LL=[pose(p)[0] for p in PH]; o=struct.pack("<ii",1,len(A0))
for n,a in A0.items(): fr=np.stack([l[n] if n in l else (L0.get(n,loc.get(n,np.eye(4)))) for l in LL]); o+=st(n)+struct.pack("<i",FR)+fr.astype("<f4").tobytes()
open(S+"/out/steer.ksanim","wb").write(o)
# preview data for render_check
def skin(e,W):
    B=np.stack([m@W.get(b,np.eye(4)) for b,m in e["bones"]]); v=e["v"].astype(float); p=np.c_[v[:,:3],np.ones(len(v))]; w=v[:,11:15]*(v[:,15:19]>=0); w/=w.sum(1)[:,None]; i=np.clip(v[:,15:19].astype(int),0,None); return sum(w[:,k:k+1]*np.einsum("ni,nij->nj",p,B[i[:,k]]) for k in range(4))[:,:3]
def meshes(phi):
    _,W=pose(phi); r=[(m,skin(e,W),e["v"][:,6:8],e["i"]) for e,m in((suit,"RT_DriverSuit"),(glov,"RT_Gloves"))]; Wh=W[D+"RIG_Head"]
    for e in helm["ch"]: r.append((e["mat"],(np.c_[e["v"][:,:3],np.ones(len(e["v"]))]@Wh)[:,:3],e["v"][:,6:8],e["i"]))
    return r
def png(b): q=io.BytesIO(); Image.open(io.BytesIO(b)).convert("RGB").save(q,"png"); return q.getvalue()
dm={m[0]:next(t for k,_,t in m[4] if k=="txDiffuse") for m in keep}; pickle.dump(({p:meshes(p) for p in(0,60,-60,150)},{t:png(TX[t]) for t in dm.values()},dm),open(S+"/driver_view.pkl","wb")); Image.fromarray(C.astype("u1")).resize((1024,1024)).save(S+"/driver_suit.png"); print("driver written",len(o))
