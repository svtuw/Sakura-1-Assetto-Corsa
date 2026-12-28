"""CAD meshes -> uw_sakura_2026.kn5 + collider.kn5 + livery texture + check renders."""
import sys,pickle,struct,io,os,math,numpy as np
from PIL import Image,ImageDraw,ImageFilter
from scipy.spatial import ConvexHull
S,CTX,OUT,SKIN=sys.argv[1:5]
hi=lambda i:pickle.load(open(f"{S}/mesh/{i}.pkl","rb")); lo=lambda i:pickle.load(open(f"{S}/lo/{i}.pkl","rb"))
ZM=1100+3282.4/2
def ac(v): return np.c_[-v[:,0],v[:,1],-(v[:,2]-ZM)]/1000
def soup(v,f): return v[f]                                   # (n,3,3) CAD mm
def pick(m,*names): return np.concatenate([soup(v,f) for p,v,f in m if any(n in p for n in names)])
def clean(t):
    a=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1); return t[a>1e-4]
def cut(t,fn):
    """split triangles along fn(points)=0; returns (positive part, negative part)"""
    s=fn(t.reshape(-1,3)).reshape(-1,3); s=np.where(np.abs(s)<1e-6,1e-6,s); pos=(s>0).sum(1)
    P=[t[pos==3]];N=[t[pos==0]]
    for k,(A,B) in((1,(P,N)),(2,(N,P))):
        q=t[pos==k];z=s[pos==k]
        if not len(q): continue
        i=np.argmax(z>0,1) if k==1 else np.argmax(z<0,1); r=np.arange(len(q))
        a,b,c=q[r,i],q[r,(i+1)%3],q[r,(i+2)%3];sa,sb,sc=z[r,i],z[r,(i+1)%3],z[r,(i+2)%3]
        ab=a+(b-a)*(sa/(sa-sb))[:,None];ac_=a+(c-a)*(sa/(sa-sc))[:,None]
        A.append(np.stack([a,ab,ac_],1));B+= [np.stack([ab,b,c],1),np.stack([ab,c,ac_],1)]
    return clean(np.concatenate(P)),clean(np.concatenate(N))
def finish(t,uv=None,ang=35,ref=None):
    """AC-space soup -> welded verts with smooth normals; uv: fn(points,tri normal per corner); ref: extra surface that only shapes the normals"""
    K0=len(t)
    if ref is not None: t=np.concatenate([t,ref])
    n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); ar=np.linalg.norm(n,axis=1); K0=int((ar[:K0]>1e-10).sum()); t=t[ar>1e-10]; n=n[ar>1e-10]; u=n/np.linalg.norm(n,axis=1)[:,None]
    c=t.reshape(-1,3); fn=np.repeat(n,3,0); fu=np.repeat(u,3,0)
    _,inv=np.unique(np.round(c,5),axis=0,return_inverse=True); inv=inv.ravel(); o=np.argsort(inv,kind="stable"); st=np.r_[0,np.flatnonzero(np.diff(inv[o]))+1,len(o)]
    N=np.empty_like(c); cs=math.cos(math.radians(ang))
    for a,b in zip(st[:-1],st[1:]):
        i=o[a:b]
        if b-a>400: N[i]=fu[i]; continue
        N[i]=(fu[i]@fu[i].T>cs)@fn[i]
    N/=np.linalg.norm(N,axis=1)[:,None]+1e-12
    c,N,fu=c[:3*K0],N[:3*K0],fu[:3*K0]
    U=uv(c,fu) if uv else np.c_[c[:,0]*4,c[:,2]*4]
    d=np.c_[c,N,U].astype("f4"); _,ix,iv=np.unique(np.round(d,4),axis=0,return_index=True,return_inverse=True)
    return d[ix],iv.ravel().reshape(-1,3)
# ---------- livery textures (livery.py) ----------
import livery
def zfwd(c): return ZM-c[:,2]*1000
def uvbody(c,n):
    """left and right side strips of the body atlas, projected from the side"""
    left=np.where(np.abs(n[:,0])>.05,n[:,0]>0,c[:,0]>0); v=np.clip((livery.YTOP-c[:,1]*1000)*livery.MM,2,livery.ROW-3)+np.where(left,0,livery.ROW)
    return np.c_[np.clip(zfwd(c)/livery.LEN,.0003,.9997),v/livery.BH]
def uvcanopy(c,n):
    left=np.where(np.abs(n[:,0])>.05,n[:,0]>0,c[:,0]>0); return np.c_[((zfwd(c)-livery.CZ)*livery.CP+np.where(left,0,2048))/livery.BW,(2*livery.ROW+(livery.CY-c[:,1]*1000)*livery.CP)/livery.BH]
def uvdeck(c,n): return np.c_[np.clip(zfwd(c)/livery.LEN,.0003,.9997),np.clip((-c[:,0]*1000+livery.HALF)/(2*livery.HALF),.001,.999)]
def png(im): b=io.BytesIO(); im.save(b,"PNG"); return b.getvalue()
def flat(*c): return png(Image.new("RGBA" if len(c)==4 else "RGB",(8,8),c))
def dds(im):
    """uncompressed DDS with a full mip chain, so fine patterns do not shimmer in the game"""
    im=im.convert("RGBA"); w,h=im.size; lv=[]
    while True:
        lv.append(np.asarray(im)[:,:,[2,1,0,3]].tobytes())
        if im.size==(1,1): break
        im=im.resize((max(1,im.width//2),max(1,im.height//2)),Image.BOX)
    return b"DDS "+struct.pack("<7I",124,0x2100F,h,w,w*4,0,len(lv))+b"\0"*44+struct.pack("<8I",32,0x41,0,32,0xFF0000,0xFF00,0xFF,0xFF000000)+struct.pack("<5I",0x401008,0,0,0,0)+b"".join(lv)
def carbon(n=512,k=16):
    """2x2 twill, black on black; one tile = 16 tows = 40 mm"""
    y,x=np.mgrid[:n,:n]*k/n; i,j=x.astype(int),y.astype(int); warp=((i+j)%4)<2
    a=np.where(warp,x%1,y%1); l=np.where(warp,y,x); g=np.where(warp,13,8)+3*np.sin(np.pi*a)
    return Image.fromarray(np.clip(np.stack([g,g,g*1.06],2),0,255).astype("u1"))
def fibreglass(n=1024):
    """rough unfinished chopped-strand laminate, resin tan; one tile = 0.5 m, wraps at the edges"""
    r=np.random.default_rng(86); f=np.fft.rfft2(r.normal(size=(n,n))); ky,kx=np.meshgrid(np.fft.fftfreq(n)*n,np.fft.rfftfreq(n)*n,indexing="ij")
    blot=np.fft.irfft2(f*np.exp(-(kx**2+ky**2)/(2*7.**2)),(n,n)); blot/=blot.std()
    im=Image.new("L",(n,n),128); d=ImageDraw.Draw(im)
    for _ in range(9000):
        x,y=r.uniform(0,n,2); a=r.uniform(0,np.pi); L=r.uniform(25,60); c=int(r.normal(128,26)); dx,dy=np.cos(a)*L,np.sin(a)*L
        for ox in(0,-n):
            for oy in(0,-n): d.line([(x+ox,y+oy),(x+ox+dx,y+oy+dy)],fill=max(0,min(255,c)),width=int(r.integers(1,4)))
    k=1+(np.asarray(im,float)-128)/128*.30+blot*.035+r.normal(size=(n,n))*.02
    return Image.fromarray(np.clip(np.array([208,156,102])*k[:,:,None],0,255).astype("u1"))
TEX={"glass.png":flat(60,70,84,60),"glass_in.png":flat(10,14,20,44),"inner.png":flat(150,150,152),"carbon.dds":dds(carbon()),"fibreglass.dds":dds(fibreglass()),"black.png":flat(9,9,10),"metal.png":flat(150,152,156),"tyre.png":flat(24,24,25),"suit.png":flat(51,0,111),"plastic.png":flat(16,16,17),"motor.png":flat(150,20,24),
"white.png":flat(245,245,245),"purple.png":flat(74,28,122),"vinyl_back.png":flat(188,186,180),"brake.png":flat(120,8,12),"lcd.png":flat(168,204,232),"monitor.png":flat(20,24,30)}
MAT={ # texture, shader, blend, ambient, diffuse, spec, specexp, fresnelC, fresnelMax[, emissive]
"body":("body.dds","ksPerPixelReflection",0,.45,.40,.25,60,.03,.25),"deck":("deck.dds","ksPerPixelReflection",0,.42,.40,.35,80,.04,.28),
"glass":("glass.png","ksPerPixelReflection",1,.3,.2,.6,150,.06,.5),"glass_in":("glass_in.png","ksPerPixel",1,.10,.10,0,10,0,0),"inner":("inner.png","ksPerPixel",0,.4,.35,.02,10,0,0),"chassis":("carbon.dds","ksPerPixelReflection",0,.35,.32,.10,40,.02,.06),"canopy_inner":("fibreglass.dds","ksPerPixel",0,.42,.36,.02,8,0,0),"rollcage":("black.png","ksPerPixelReflection",0,.4,.35,.8,140,.05,.45),
"metal":("metal.png","ksPerPixel",0,.4,.38,.4,40,0,0),"tyre":("tyre.png","ksPerPixel",0,.4,.35,.05,12,0,0),"suit":("suit.png","ksPerPixel",0,.4,.38,.03,8,0,0),
"plastic":("plastic.png","ksPerPixel",0,.4,.35,.15,25,0,0),"motor":("motor.png","ksPerPixel",0,.4,.38,.3,40,0,0),"white":("white.png","ksPerPixel",0,.45,.40,.05,20,0,0),"purple":("purple.png","ksPerPixel",0,.4,.38,.5,50,0,0),
"vinyl_back":("vinyl_back.png","ksPerPixel",0,.42,.36,.05,15,0,0),"brake":("brake.png","ksPerPixel",0,.4,.35,.4,60,0,0),"lcd":("lcd.png","ksPerPixel",0,.35,.2,.1,60,0,0),"monitor":("monitor.png","ksPerPixel",0,.35,.2,.1,60,0,0)}
MI={n:i for i,n in enumerate(MAT)}
# ---------- geometry ----------
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
def outer(name):
    """the CAD panels are ~1.2 mm solids: keep only the outside skin, using smooth-surface connectivity"""
    v,f=[(v,f) for p,v,f in main if name in p][0]; t=clean(v[f]); n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); ar=np.linalg.norm(n,axis=1); u=n/ar[:,None]
    _,g=np.unique(np.round(t.reshape(-1,3),2),axis=0,return_inverse=True); g=g.ravel().reshape(-1,3); k=len(t)
    e=np.sort(np.concatenate([g[:,[0,1]],g[:,[1,2]],g[:,[2,0]]]),1); tri=np.tile(np.arange(k),3); o=np.lexsort((e[:,1],e[:,0])); e,tri=e[o],tri[o]
    same=(e[1:]==e[:-1]).all(1); a,b=tri[1:][same],tri[:-1][same]; ok=(u[a]*u[b]).sum(1)>.35
    nc,lab=connected_components(coo_matrix((np.ones(ok.sum()),(a[ok],b[ok])),shape=(k,k)),directed=False)
    c=t.mean(1); sp=np.c_[0*c[:,0],np.where(c[:,1]>640,560,340),np.clip(c[:,2],500,5000)]; vote=np.bincount(lab,((c-sp)*n).sum(1),nc); area=np.bincount(lab,ar/2e6,nc)
    big=np.argsort(-area)[:6]; print(name,"components",nc,"largest m2/out:",[(round(float(area[i]),2),bool(vote[i]>0)) for i in big])
    return t[vote[lab]>0]
main=hi(1); up=outer("Upper Mold")-np.array([56.0,0,0])
pt=up.reshape(-1,3); sel=(np.abs(pt[:,0])>380)&(np.abs(pt[:,0])<640); zz=np.arange(0,5801,100.); dk=[]
for z in zz:
    q=pt[sel&(np.abs(pt[:,2]-z)<160)]; dk.append(q[:,1].max() if len(q) else np.nan)
dk=np.array(dk); ok=~np.isnan(dk); deck=lambda z:np.interp(z,zz[ok],dk[ok])
def fine(t,L):
    """split triangles until no edge is longer than L, so curved cuts come out smooth"""
    while True:
        e=np.linalg.norm(t-np.roll(t,-1,1),axis=2); k=e.max(1)>L
        if not k.any(): return t
        q=t[k]; m=e[k].argmax(1); r=np.arange(len(q)); a,b,c=q[r,m],q[r,(m+1)%3],q[r,(m+2)%3]; h=(a+b)/2; t=np.concatenate([t[~k],np.stack([a,h,c],1),np.stack([h,b,c],1)])
WZ,WY=[415,500,530,707,1126,1690],[560,577,581,624,674,713]                       # lower edge of the window, measured from the photos
def window(p):
    """> 0 inside the clear window (mm to its edge). Angle around the canopy: the vinyl has a point in the middle and runs back along the sides"""
    ph=np.degrees(np.arctan2(np.abs(p[:,0]),p[:,1]-700)); zb=np.interp(ph,[0,15,24,32,40,48.5,59],[0,1068,1118,1182,1255,1410,1690]); zb=np.where(ph<15,987+81*(1-(1-np.minimum(ph,15)/15)**2.2),zb)
    return np.minimum(zb-p[:,2],p[:,1]-np.interp(p[:,2],WZ,WY))
c=up.mean(1); can=(np.abs(up[:,:,0]).max(1)<330)&(up[:,:,1].max(1)>np.interp(c[:,2],WZ,WY)-90)&(c[:,2]>380)&(c[:,2]<2200)
CAN,plain=fine(up[can],14.),up[~can]
CAN,hole=cut(CAN,lambda p:np.where(p[:,1]>980,np.hypot(p[:,0],p[:,2]-1178)-17,99))          # vent hole in the roof
glass,shell=cut(CAN,window); band,shell=cut(shell,lambda p:window(p)+45); print("glass tris",len(glass),"vinyl edge tris",len(band))
stk,shell_=cut(np.concatenate([shell,band]),lambda p:p[:,2]-1715); stk,low_=cut(stk,lambda p:np.minimum(p[:,1]-672,968-p[:,1]))      # rear part of the canopy: number, flag, logo
CAMZ,CAMY0,CAMY1=5757,417,443                                            # notch for the backup camera in the tail edge (mm)
def notch(t):
    k=(t[:,:,2].max(1)>5720)&(t[:,:,1].min(1)<470)&(np.abs(t[:,:,0]).min(1)<30); return np.concatenate([t[~k],cut(fine(t[k],10.),lambda p:-np.minimum(np.minimum(p[:,2]-CAMZ,p[:,1]-CAMY0),CAMY1-p[:,1]))[0]])
plain=notch(plain); deckT=np.concatenate([plain,shell_,low_]); upper=np.concatenate([plain,shell]); under=notch(outer("Lower Mold"))
lb=np.arange(0,5801,100.); lp=up.reshape(-1,3); LIP=[]
for z in lb: q=lp[np.abs(lp[:,2]-z)<60]; m=np.abs(q[:,0]); LIP.append(q[m>m.max()-6][:,1].mean() if len(q) else np.nan)
LIP=np.array(LIP); okl=~np.isnan(LIP); import hashlib
key=hashlib.md5(open(livery.__file__,"rb").read()+LIP.tobytes()+str(os.path.getmtime(f"{CTX}/Livery Vector Release.ai")).encode()).hexdigest(); cf=f"{S}/livery_cache.pkl"      # painting takes ~30 s: reuse it when nothing changed
CA=pickle.load(open(cf,"rb")) if os.path.exists(cf) else {}
if CA.get("key")!=key:
    BODYIMG,DECKIMG=livery.paint(CTX,lambda z:np.interp(z,lb[okl],LIP[okl])); CA=dict(key=key,lb=lb[okl],lip=LIP[okl],body=livery.dxt1(BODYIMG),deck=livery.dxt1(DECKIMG)); pickle.dump(CA,open(cf,"wb"))
TEX["body.dds"],TEX["deck.dds"]=CA["body"],CA["deck"]
split=notch(outer("Extra Split")); n=np.cross(split[:,1]-split[:,0],split[:,2]-split[:,0]); n/=np.linalg.norm(n,axis=1)[:,None]+1e-12; isup=(n[:,1]>.3)|((n[:,1]>-.05)&(n[:,0]*split.mean(1)[:,0]<0))   # solid deck between the shells: top is inside the car
pt=split.reshape(-1,3); zb=np.arange(0,5801,50.); hw=np.array([np.abs(pt[np.abs(pt[:,2]-z)<60][:,0]).max(initial=0) for z in zb])
deckin,r1=cut(split[isup],lambda p:np.interp(p[:,2],zb,hw)-np.where(p[:,2]<2300,8,60)-np.abs(p[:,0])); deckin,r2=cut(deckin,lambda p:np.minimum(5450-p[:,2],p[:,2]-80))   # the outer rim, 8 mm beside the cockpit and 60 mm behind it, stays white
deckin=deckin*[.98,1,1]-[0,6,0]   # tucked in and under the shell edge so no tan shows along the outside seam
body=np.concatenate([under,split[~isup]]); deckT=np.concatenate([deckT,r1,r2])
A=lambda t:ac(t.reshape(-1,3)).reshape(-1,3,3)
def outward(t):  # orient a thin shell outward from the car's centreline spine
    c=t.mean(1); n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); spine=np.c_[0*c[:,0],np.where(c[:,1]>.62,.55,.34),np.clip(c[:,2],-2.2,2.2)]
    f=((c-spine)*n).sum(1)<0; t=t.copy(); t[f]=t[f][:,::-1]; return t
parts=[]  # (parent, name, material, soup, uvfn)
def add(par,name,mat,t,uv=None): parts.append((par,name,mat,t,uv))
B=A(body); G=A(glass); UPR=A(up)      # UPR: whole upper shell, used only for smooth normals across the paint borders
add("ROOT","BODY","body",B,uvbody); add("ROOT","DECK","deck",A(deckT),uvdeck); add("ROOT","CANOPY_STICKERS","body",A(stk),uvcanopy); add("ROOT","VINYL_EDGE_INNER","vinyl_back",A(band)[:,::-1].copy())
def box(tile):
    """project the texture along each triangle's dominant axis, at real scale (tile in metres)"""
    def f(c,n):
        k=np.abs(n).argmax(1); return np.where((k==0)[:,None],c[:,[2,1]],np.where((k==1)[:,None],c[:,[0,2]],c[:,[0,1]]))/tile
    return f
add("ROOT","CANOPY_INNER","canopy_inner",np.concatenate([A(upper)[:,::-1],A(deckin)]),box(.5)); add("ROOT","BODY_INNER","canopy_inner",A(under)[:,::-1].copy(),box(.5))
add("ROOT","CHASSIS","chassis",A(pick(main,"Chassis Ouitline")),box(.040)); add("ROOT","ROLLBAR","rollcage",A(pick(main,"Mock Roll Bar")))
# the driver is a separate animated model: make_driver.py
sw=lo(4); cs=np.array([701.4,874.5,1307.])
def steer(t): p=(t.reshape(-1,3)-cs)/1000; return p.reshape(-1,3,3)     # screen faces CAD -z = AC +z after no turn, so turn 180 deg
def turn(t): return t*np.array([-1,1,-1])                                # CAD axes -> AC axes is one 180 turn; a second faces the driver
rim=[(p,soup(v,f)) for p,v,f in sw if "Wheel Ass" in p]
hw=("Screw","Nut","Washer","Standoff","PCB","LED","Hex")
add("STEER_HR","STEER_GRIP","plastic",steer(np.concatenate([t for p,t in rim if not any(h in p for h in hw) and "Glass" not in p and "Button" not in p and "Knob" not in p])))
add("STEER_HR","STEER_BUTTONS","plastic",steer(np.concatenate([t for p,t in rim if "Button" in p or "Knob" in p])))
def tube(path,r,n=20,cap=6):
    """round bar with domed ends along a smooth path (metres); r: radius at each path point"""
    from scipy.interpolate import CubicSpline
    path=np.array(path,float); s0=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]; s=np.linspace(0,s0[-1],28); c=CubicSpline(s0,path)(s); d=CubicSpline(s0,path)(s,1); d/=np.linalg.norm(d,axis=1)[:,None]; R=np.interp(s,s0,r)
    q=np.linspace(0,np.pi/2,cap,endpoint=False); c=np.concatenate([c[0]-d[0]*R[0]*np.cos(q)[:,None],c,c[-1]+d[-1]*R[-1]*np.cos(q[::-1])[:,None]]); R=np.r_[R[0]*np.sin(q),R,R[-1]*np.sin(q[::-1])]; d=np.concatenate([np.repeat(d[:1],cap,0),d,np.repeat(d[-1:],cap,0)])
    u=np.cross(d,[0,0,1.]); u/=np.linalg.norm(u,axis=1)[:,None]; w=np.cross(u,d); a=np.linspace(0,2*np.pi,n,endpoint=False); v=c[:,None]+R[:,None,None]*(u[:,None]*np.cos(a)[None,:,None]+w[:,None]*np.sin(a)[None,:,None])
    i,j=[g.ravel() for g in np.meshgrid(np.arange(len(c)-1),np.arange(n),indexing="ij")]; k=(j+1)%n; t=np.concatenate([np.stack([v[i,j],v[i,k],v[i+1,k]],1),np.stack([v[i,j],v[i+1,k],v[i+1,j]],1)]); m=np.r_[(c[i]+c[i+1])/2,(c[i]+c[i+1])/2]
    f=((t.mean(1)-m)*np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])).sum(1)<0; t[f]=t[f][:,::-1]; return t
GRIP=[(.080,.066,.002),(.093,.050,.002),(.103,.026,.002),(.107,0,.002),(.105,-.028,.002),(.096,-.054,.002),(.081,-.074,.002)]      # follows the edge of the wheel plate, shape from the wheel photo
add("STEER_HR","STEER_HANDLES","plastic",np.concatenate([tube([(s_*x,y,z) for x,y,z in GRIP],[.0135,.0150,.0160,.0160,.0160,.0155,.0145]) for s_ in(1,-1)]))
column=[(p,soup(v,f)) for p,v,f in sw if "Quick Release" in p]; add("STEER_HR","STEER_COLUMN","rollcage",steer(np.concatenate([t for p,t in column])))      # quick release and shaft, turn with the wheel
SO=np.array([0,.575,(ZM-1150)/1000]); add("ROOT","STEER_RACK","rollcage",steer(np.concatenate([soup(v,f) for p,v,f in sw if "Mock Rack" in p]))+SO)
def quad(x0,x1,y0,y1,z): return np.array([[(x1,y1,z),(x0,y0,z),(x0,y1,z)],[(x1,y1,z),(x1,y0,z),(x0,y0,z)]],float)     # faces the driver; +x is the driver's left
def uvquad(x0,x1,y0,y1): return lambda c,n:np.c_[(x1-c[:,0])/(x1-x0),(y1-c[:,1])/(y1-y0)]
def block(c,s,rx=0):
    """box, centre and size in metres, tilted about x"""
    g=np.array([[0,1,3],[0,3,2],[4,6,7],[4,7,5],[0,4,5],[0,5,1],[2,3,7],[2,7,6],[0,2,6],[0,6,4],[1,5,7],[1,7,3]]); v=np.array([[i&1,i>>1&1,i>>2&1] for i in range(8)],float)-.5; t=v[g]
    f=(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])*t.mean(1)).sum(1)<0; t[f]=t[f][:,::-1]; a=math.radians(rx); R=np.array([[1,0,0],[0,math.cos(a),-math.sin(a)],[0,math.sin(a),math.cos(a)]]); return (t*np.array(s))@R.T+np.array(c)
RZ=SO[2]+.164; add("ROOT","STEER_RACK_MOUNT","rollcage",np.concatenate([g for s_ in(1,-1) for g in(block((s_*.132,.546,RZ),(.030,.056,.050)),block((s_*.168,.5555,RZ),(.090,.009,.060)),block((s_*.132,.5555,RZ+.045),(.030,.009,.090)))]))      # clamps that bolt the rack to the deck (deck top is 551 mm)
q=((662-701.4)/1000,(743-701.4)/1000,(895-874.5)/1000,(950-874.5)/1000); add("STEER_HR","STEER_SCREEN","lcd",quad(*q,-.0165),uvquad(*q))
MX,MY,MZ=.115,.700,1.800; q=(MX-.049,MX+.049,MY-.03675,MY+.03675)                       # backup camera monitor, left of the wheel like in the cockpit photo
add("ROOT","MONITOR","plastic",np.concatenate([block((MX,MY,MZ+.012),(.110,.084,.022)),block((MX-.03,.607,MZ+.014),(.013,.114,.010)),block((MX+.03,.607,MZ+.014),(.013,.114,.010)),block((MX,.5545,MZ+.014),(.100,.008,.040))])); add("ROOT","MONITOR_SCREEN","monitor",quad(*q,MZ),uvquad(*q))
ZT=(ZM-5800)/1000
# backup camera: sits inside a small notch in the tail edge, its face 5 mm below the opening
add("ROOT","BACKUP_CAMERA","plastic",np.concatenate([block((0,(CAMY0+CAMY1)/2000,(ZM-CAMZ+17)/1000),(.0236,(CAMY1-CAMY0)/1000,.024)),block((0,(CAMY0+CAMY1)/2000,(ZM-CAMZ+4)/1000),(.012,.012,.004))]+
  [A(np.array([[(-12.4,y,CAMZ-6),(12.4,y,CAMZ-6),(0,y,5799)]],float)[:,::o]) for y in(CAMY0,CAMY1) for o in(1,-1)]))
def strip(y0,y1,w,t=6,n=24,m=9):
    """plumb light bar on the back of the canopy: flat vertical face, rounded ends, sides run back into the shell. y0,y1: heights of its ends, w: width, t: how far it stands off (mm)"""
    q=up[(np.abs(up[:,:,0]).min(1)<w+20)&(up[:,:,1].max(1)>y0-60)&(up[:,:,2].min(1)>1300)&(up[:,:,2].max(1)<2400)]
    def zs(x,y):
        a,b,c=q[:,0,:2],q[:,1,:2],q[:,2,:2]; cr=lambda p,r:p[:,0]*r[:,1]-p[:,1]*r[:,0]; d=cr(b-a,c-a); d=np.where(np.abs(d)<1e-9,1e-9,d); p=np.array([x,y]); u=cr(p-a,c-a)/d; v=cr(b-a,p-a)/d; k=(u>=-1e-6)&(v>=-1e-6)&(u+v<=1+1e-6)
        return (q[:,0,2]+u*(q[:,1,2]-q[:,0,2])+v*(q[:,2,2]-q[:,0,2]))[k].max()
    a=np.linspace(.12,1,8)*np.pi/2; e=(1-np.cos(a))*w/2; y=np.r_[y0+e,np.linspace(y0+w/2,y1-w/2,n)[1:-1],(y1-e)[::-1]]; W=np.r_[np.sin(a),np.ones(n-2),np.sin(a)[::-1]]*w/2
    X=W[:,None]*np.linspace(-1,1,m)[None]; Y=y[:,None]+0*X; Z=np.vectorize(zs)(X+.1,Y); face=Z.max()+t; print("centre light: face at z",round(float(face),1),"stands off",round(float(face-Z[:,m//2].max()),1),"to",round(float(face-Z[:,m//2].min()),1),"mm")
    O=np.stack([X,Y,face-3*np.abs(np.linspace(-1,1,m))[None]**4+0*X],-1); I=np.stack([X,Y,Z-4],-1)
    def g(v): a,b,c,d=v[:-1,:-1],v[1:,:-1],v[1:,1:],v[:-1,1:]; return np.concatenate([np.stack([a,b,c],2).reshape(-1,3,3),np.stack([a,c,d],2).reshape(-1,3,3)])
    r=np.concatenate([g(O),g(np.stack([O[:,0],I[:,0]],1)),g(np.stack([O[:,-1],I[:,-1]],1)),g(np.stack([O[0],I[0]],1)),g(np.stack([O[-1],I[-1]],1))]); mid=r.mean(1)
    core=np.c_[0*mid[:,0],np.clip(mid[:,1],y0+w/2,y1-w/2),np.minimum(mid[:,2],face-6)]; k=((mid-core)*np.cross(r[:,1]-r[:,0],r[:,2]-r[:,0])).sum(1)<0; r[k]=r[k][:,::-1]; return r
LIGHT_Y0,LIGHT_Y1=812,895                                                # mm above the ground, on the upright part of the canopy's back
bl=A(strip(LIGHT_Y0,LIGHT_Y1,34)); add("ROOT","BRAKE_LIGHTS","brake",np.concatenate([block((s_*.662,.489,ZT-.004),(.160,.017,.014)) for s_ in(1,-1)]+[bl]))
f2=lo(2); c0=np.array([-474.5,270.8,1110.3]); loc=lambda t:(t-c0)*np.array([-1,1,-1])/1000
F=[(p,soup(v,f)) for p,v,f in f2 if "Front Suspension Assembly" in p or "Wishbone" in p]
gt=lambda *k:np.concatenate([loc(t) for p,t in F if any(x in p for x in k)])
for s,m in(("LF",1),("RF",-1)):
    fx=(lambda t:t) if m==1 else (lambda t:(t*np.array([-1,1,1]))[:,::-1])
    add("WHEEL_"+s,"TYRE_"+s,"tyre",fx(gt("Michelin"))); add("WHEEL_"+s,"RIM_"+s,"metal",fx(gt("rimmachined"))); add("WHEEL_"+s,"DISC_"+s,"metal",fx(gt("BrakeDisc")))
    add("SUSP_"+s,"ARMS_"+s,"purple",fx(gt("Wishbone"))); add("SUSP_"+s,"KNUCKLE_"+s,"metal",fx(gt("Knuckle")))
r5=lo(5); c1=np.array([0,77.,381.]); RX=.03
rl=lambda t:(t-c1)*np.array([-1,1,-1])/1000-np.array([RX,0,0])
W=np.concatenate([soup(v,f) for p,v,f in r5 if "WHEEL ASSEMBLY" in p]); W=rl(W); ce=W.mean(1); rad=np.hypot(ce[:,1],ce[:,2])
add("WHEEL_LR","TYRE_LR","tyre",W[rad>.215]); add("WHEEL_LR","RIM_LR","metal",W[(rad<=.215)&(rad>.13)]); add("WHEEL_LR","MOTOR_LR","motor",W[rad<=.13]); add("WHEEL_LR","DISC_LR","metal",rl(np.concatenate([soup(v,f) for p,v,f in r5 if "Brake Disk" in p])))
add("SUSP_LR","SWINGARM_LR","metal",rl(np.concatenate([soup(v,f) for p,v,f in r5 if ("A01P" in p or "Shock" in p) and not any(h in p for h in hw)])))
NODE={"WHEEL_LF":(.4105,.278,1.6412),"WHEEL_RF":(-.4105,.278,1.6412),"WHEEL_LR":(RX,.278,-1.6412),"WHEEL_RR":(-RX,.278,-1.6412)}
for k in("LF","RF","LR","RR"): NODE["SUSP_"+k]=NODE["WHEEL_"+k]
NODE["STEER_HR"]=(0,.575,(ZM-1150)/1000)
# ---------- kn5 writer ----------
st=lambda s:struct.pack("<i",len(s.encode()))+s.encode()
def mesh_bytes(name,mat,d,f):
    e1=d[f[:,1]]-d[f[:,0]];e2=d[f[:,2]]-d[f[:,0]]; r=e1[:,6]*e2[:,7]-e2[:,6]*e1[:,7]; r=np.where(np.abs(r)<1e-12,1,r); tg=(e1[:,:3]*e2[:,7:8]-e2[:,:3]*e1[:,7:8])/r[:,None]
    T=np.zeros((len(d),3)); [np.add.at(T,f[:,k],tg) for k in range(3)]; nn=d[:,3:6]; T-=nn*(T*nn).sum(1)[:,None]; l=np.linalg.norm(T,axis=1); T[l<1e-9]=(1,0,0); T/=np.maximum(np.linalg.norm(T,axis=1),1e-9)[:,None]
    v=np.c_[d,T].astype("<f4"); c=(d[:,:3].min(0)+d[:,:3].max(0))/2; R=float(np.linalg.norm(d[:,:3]-c,axis=1).max()); tr=mat in("glass","glass_in")
    return struct.pack("<i",2)+st(name)+struct.pack("<iB",0,1)+struct.pack("<BBB",0 if tr else 1,1,1 if tr else 0)+struct.pack("<I",len(v))+v.tobytes()+struct.pack("<I",f.size)+f.astype("<u2").tobytes()+struct.pack("<iiff",MI[mat],1 if tr else 0,0,0)+struct.pack("<4f",*c,R)+b"\x01"
def node(name,ch,pos=(0,0,0)):
    m=np.eye(4,dtype="<f4"); m[3,:3]=pos; return struct.pack("<i",1)+st(name)+struct.pack("<iB",len(ch),1)+m.tobytes()+b"".join(ch)
def chunks(d,f):
    while len(f):
        u=len(np.unique(f)); k=len(f)
        while len(np.unique(f[:k]))>65000: k=int(k*.8)
        g,f=f[:k],f[k:]; ids,iv=np.unique(g,return_inverse=True); yield d[ids],iv.reshape(-1,3)
SIGN=int(os.environ.get("WIND","1")); groups={}; tot=0; R3=[]
for par,name,mat,t,uv in parts:
    if "COCK" in par: pass
    d,f=finish(t,uv,ref=UPR if name in('DECK','CANOPY_STICKERS') else None); tot+=len(f); off=np.array(NODE.get(par,(0,0,0))); R3.append((mat,d[:,:3]+off,d[:,6:8],f))
    for i,(dd,ff) in enumerate(chunks(d,f)): groups.setdefault(par,[]).append(mesh_bytes(name+(f"_{i}" if i else ""),mat,dd,ff if SIGN>0 else ff[:,::-1]))
d,f=finish(G,ref=UPR); tot+=len(f); R3.append(("glass",d[:,:3],d[:,6:8],f)); glassb=[mesh_bytes("CANOPY_GLASS","glass",d,f if SIGN>0 else f[:,::-1])]
di=d.copy(); di[:,:3]-=.002*d[:,3:6]; di[:,3:6]*=-1; glassb.insert(0,mesh_bytes("CANOPY_GLASS_INNER","glass_in",di,f[:,::-1] if SIGN>0 else f))      # seen from the driver's seat: a light tint and no reflection
kids=[node("COCKPIT_HR",[node("STEER_HR",groups["STEER_HR"],NODE["STEER_HR"])])]+groups["ROOT"]+[node(k,groups.get(k,[]),p) for k,p in NODE.items() if k!="STEER_HR"]+glassb
def write(path,tex,mats,root):
    o=b"sc6969"+struct.pack("<ii",6,0)+struct.pack("<i",len(tex))
    for n,b in tex.items(): o+=struct.pack("<i",1)+st(n)+struct.pack("<i",len(b))+b
    o+=struct.pack("<i",len(mats))
    for n,sh,bl,ps,ts in mats:
        o+=st(n)+st(sh)+struct.pack("<BBi",bl,0,0)+struct.pack("<i",len(ps))
        for k,v in ps: o+=st(k)+struct.pack("<f",v)+b"\0"*36
        o+=struct.pack("<i",len(ts))
        for i,(k,t) in enumerate(ts): o+=st(k)+struct.pack("<i",i)+st(t)
    open(path,"wb").write(o+root)
mats=[]
for n,(tx,sh,bl,am,di,sp,ex,fc,fm) in MAT.items():
    ps=[("ksAmbient",am),("ksDiffuse",di),("ksSpecular",sp),("ksSpecularEXP",ex),("ksEmissive",0),("ksAlphaRef",0)]
    if "Reflection" in sh: ps+=[("fresnelC",fc),("fresnelEXP",4),("fresnelMaxLevel",fm),("isAdditive",0)]
    mats.append((n,sh,bl,ps,[("txDiffuse",tx)]))
write(f"{OUT}/uw_sakura_2026.kn5",TEX,mats,node("uw_sakura_2026.fbx",kids))
h=np.concatenate([B,UPR]).reshape(-1,3); h=h[::7]; h=np.c_[h[:,0],np.maximum(h[:,1],.16),h[:,2]]; h=np.unique(np.round(h/[.12,.06,.4])*[.12,.06,.4],axis=0); H=ConvexHull(h); t=h[H.simplices]; fl=((t.mean(1)-h.mean(0))*np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])).sum(1)<0; t[fl]=t[fl][:,::-1]
d,f=finish(t,lambda c,n:np.zeros((len(c),2)),181); MI["GL"]=0; write(f"{OUT}/collider.kn5",{},[("GL","GL",0,[],[])],node("collider.fbx",[node("collider",[mesh_bytes("collider","GL",d,f if SIGN>0 else f[:,::-1])])]))
print("triangles",tot,"collider tris",len(f)); 
pickle.dump((R3,TEX,{k:v[0] for k,v in MAT.items()}),open(f"{S}/r3.pkl","wb"))
