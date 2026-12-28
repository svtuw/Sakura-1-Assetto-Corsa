"""Extra liveries as Assetto Corsa skins: the 2026 artwork recoloured. Run after make_model.py.
usage: make_liveries.py <scratch> <Context folder> <output skins folder> [id ...]"""
import sys,os,io,json,pickle,numpy as np,livery
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
S,CTX,OUT=sys.argv[1:4]; C=pickle.load(open(S+"/livery_cache.pkl","rb")); lip=lambda z:np.interp(z,C["lb"],C["lip"])
# base/ink per zone, blossom = petals, water = the blue strokes, nose, streak; tail = where a second colour starts (mm from the nose), stripes = (from,to,colour)
SCHEMES={
"purple_gold":dict(name="Husky Purple",base=((84,50,148),(48,26,92)),ink=(240,200,104),branch=(44,22,84),blossom=(255,212,226),water=(168,128,236),nose=(26,13,48),streak=(214,170,78),stripes=[(3430,3490,(134,92,220)),(3530,3550,(134,92,220))]),
"gold":dict(name="Gold Rush",base=((198,136,38),(158,102,20)),ink=(40,20,82),blossom=(255,247,230),water=(120,84,190),nose=(34,16,70),streak=(150,108,214),stripes=[(3430,3490,(255,242,212)),(3530,3550,(255,242,212))]),
"white_red":dict(name="Crimson Bloom",base=((248,248,248),(248,248,248)),ink=(20,18,22),blossom=(222,34,48),water=(200,28,44),nose=(178,16,30),streak=(255,226,226),tail=(3560,(190,18,34),(255,255,255)),stripes=[(3430,3500,(190,18,34))]),
"black":dict(name="Midnight Sakura",base=((17,17,20),(8,8,10)),ink=(242,242,244),branch=(52,30,96),blossom=(255,84,150),water=(140,74,255),nose=(9,9,11),streak=(236,64,136),stripes=[(3430,3490,(255,112,164)),(3530,3550,(255,112,164))])}
def fields(s,z):
    """base and lettering colour at every point, z in mm from the nose"""
    t=np.clip(z/5800,0,1)[...,None].astype("f4"); base=np.array(s["base"][0],"f4")*(1-t)+np.array(s["base"][1],"f4")*t; ink=np.broadcast_to(np.array(s["ink"],"f4"),base.shape).copy()
    if "branch" in s: k=np.clip((z-700)/150,0,1)[...,None]; ink=np.array(s["branch"],"f4")*(1-k)+ink*k      # the trunk at the nose; the lettering starts at 850 mm
    aa=lambda a:np.clip(z-a+.5,0,1)[...,None]
    if "tail" in s: k=aa(s["tail"][0]); base=base*(1-k)+np.array(s["tail"][1],"f4")*k; ink=ink*(1-k)+np.array(s["tail"][2],"f4")*k
    for a,b,c in s["stripes"]: k=aa(a)*(1-aa(b)); base=base*(1-k)+np.array(c,"f4")*k
    return base,ink
def body(im,s):
    a=np.asarray(im).astype("f4"); h,w=a.shape[:2]; out=np.empty_like(a); z0=(np.arange(w)+.5)/livery.MM
    for r0 in range(0,h,320):
        q=a[r0:r0+320]; r=np.arange(r0,min(h,r0+320))
        if r0<2*livery.ROW: y=livery.YTOP-((r%livery.ROW)+.5)/livery.MM; Z=z0[None]+.9*(lip(z0)[None]-y[:,None])      # stripes lean back down the side and meet the deck at the edge
        else: Z=np.broadcast_to(livery.CZ+(np.arange(w)%2048)[None]/livery.CP,(len(r),w))
        base,ink=fields(s,Z); hi,lo=q.max(2),q.min(2); v=np.clip((hi/255-.13)/.82,0,1)[...,None]; k=1-lo/np.maximum(hi,1)
        red=(np.clip(k/.2,0,1)*(q[...,0]>=q[...,2]))[...,None]; blue=(np.clip(k/.5,0,1)*(q[...,2]>q[...,0]))[...,None]
        col=base*(1-red-blue)+np.array(s["blossom"],"f4")*red+np.array(s["water"],"f4")*blue; out[r0:r0+320]=ink*(1-v)+col*v
    for o in(0,2048): X=round((1785-livery.CZ)*livery.CP)+o; Y=2*livery.ROW+round((livery.CY-884)*livery.CP); out[Y-149:Y,X:X+272]=a[Y-149:Y,X:X+272]       # the flag keeps its own colours
    return Image.fromarray(np.clip(out,0,255).astype("u1"))
def main():
    ids=sys.argv[4:] or list(SCHEMES); lz=lambda z:lip(z); art=None
    for i in ids:
        s=SCHEMES[i]; A,W=livery.paint(CTX,lz,nosec=s["nose"],streak=s["streak"]); _,K=livery.paint(CTX,lz,bg=(0,0,0),nosec=s["nose"],streak=s["streak"])
        w,k=np.asarray(W).astype("f4"),np.asarray(K).astype("f4"); al=np.clip((w-k)/248,0,1); base,_=fields(s,(np.arange(livery.DW)+.5)/livery.DW*livery.LEN); D=Image.fromarray(np.clip(k+al*base[None],0,255).astype("u1")); B=body(A,s)
        o=f"{OUT}/{i}"; os.makedirs(o,exist_ok=True); open(o+"/body.dds","wb").write(livery.dxt1(B)); open(o+"/deck.dds","wb").write(livery.dxt1(D))
        json.dump({"skinname":s["name"],"drivername":"","country":"USA","team":"UW Solar Vehicle Team","number":"86","priority":0},open(o+"/ui_skin.json","w"),indent=1)
        t=Image.new("RGB",(2000,1230)); t.paste(B.resize((2000,703)),(0,0)); t.paste(D.resize((2000,500)),(0,725)); t.save(f"{S}/livery_{i}.png"); print(i,"done",flush=True)
main()
