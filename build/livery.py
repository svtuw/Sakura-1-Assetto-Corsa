"""Body, canopy and deck textures, painted in car coordinates (CAD mm: z back from the nose, y up, x to the car's right).
Artwork comes from the livery vector file, positions from the photos in Context/images, the cells from Array Config.png."""
import re,numpy as np,struct,pymupdf
from PIL import Image,ImageDraw,ImageFilter
from scipy.ndimage import map_coordinates
SHIFT=400            # mm the side artwork sits further forward on the real car than in the vector file
LEN=5800; BW,BH=8192,2880; MM=BW/LEN            # body atlas: left side, right side, canopy stickers
YTOP=646; ROW=800; CZ,CY,CP=1700,980,4.0        # side strips; canopy sticker sheet: z0, top y, px per mm
DW,DH,HALF=8192,2048,752.                       # deck texture, seen as z across and x down
U=1900/1400; SC=1307/5800; Q=5                  # vector file units; render px per unit
def dxt1(im):
    """BC1 DDS with mips"""
    lv=[]; im=im.convert("RGB"); w,h=im.size
    while True:
        a=np.asarray(im).astype(np.int32); a=np.pad(a,((0,-a.shape[0]%4),(0,-a.shape[1]%4),(0,0)),mode="edge"); H,W=a.shape[:2]; out=[]
        for r in range(0,H,512):
            b=a[r:r+512]; n=b.shape[0]//4; b=b.reshape(n,4,W//4,4,3).transpose(0,2,1,3,4).reshape(-1,16,3); l=b@np.array([2,4,1]); k=np.arange(len(b))
            q=lambda c:((c[:,0]*31+127)//255<<11)|((c[:,1]*63+127)//255<<5)|((c[:,2]*31+127)//255)
            c0,c1=q(b[k,l.argmax(1)]),q(b[k,l.argmin(1)]); hi,lo=np.maximum(c0,c1),np.minimum(c0,c1)
            e=lambda c:np.stack([(c>>11)*255//31,(c>>5&63)*255//63,(c&31)*255//31],1); A,B=e(hi),e(lo); pal=np.stack([A,B,(2*A+B)//3,(A+2*B)//3],1)
            i=((b[:,:,None]-pal[:,None])**2).sum(3).argmin(2); i[hi==lo]=0
            o=np.zeros(len(b),dtype=[("a","<u2"),("b","<u2"),("i","<u4")]); o["a"],o["b"]=hi,lo; o["i"]=(i.astype(np.uint32)<<(2*np.arange(16,dtype=np.uint32))).sum(1,dtype=np.uint32); out.append(o.tobytes())
        lv.append(b"".join(out))
        if im.size==(1,1): break
        im=im.resize((max(1,im.width//2),max(1,im.height//2)),Image.BOX)
    return b"DDS "+struct.pack("<7I",124,0xA1007,h,w,len(lv[0]),0,len(lv))+b"\0"*44+struct.pack("<2I4s5I",32,4,b"DXT1",0,0,0,0,0)+struct.pack("<5I",0x401008,0,0,0,0)+b"".join(lv)
def paint(ctx,lip,bg=(248,248,248),nosec=(13,13,16),streak=(72,88,160)):
    """lip: fn(z) -> height of the deck edge. Returns (body atlas, deck image)"""
    pg=pymupdf.open(f"{ctx}/Livery Vector Release.ai",filetype="pdf")[0]; K=pg.rect.width/1900; D=pg.get_drawings()
    def grab(p,x0,y0,x1,y1): q=p.get_pixmap(matrix=pymupdf.Matrix(Q/K,Q/K),clip=pymupdf.Rect(x0*K,y0*K,x1*K,y1*K)); return np.frombuffer(q.samples,"u1").reshape(q.height,q.width,3).copy()
    def only(sel,fill=None):
        p=pymupdf.open().new_page(width=pg.rect.width,height=pg.rect.height); s=p.new_shape()
        for x in D:
            if not sel(x): continue
            for it in x["items"]:
                if it[0]=="l": s.draw_line(it[1],it[2])
                elif it[0]=="c": s.draw_bezier(*it[1:5])
                elif it[0]=="re": s.draw_rect(it[1])
                else: s.draw_quad(it[1])
            s.finish(fill=fill or x["fill"],color=None,width=0,even_odd=bool(x["even_odd"]),closePath=True)
        s.commit(); return p
    # the CAD guide lines are one big black compound path per view: drop them from the page itself
    doc=pg.parent; ops=re.compile(rb"(?<![^\s])(f\*|f|F|S|s|B\*|B|b\*|b|n)(?=\s)"); gone=0
    for x in {o[0] for o in pg.get_xobjects()}:
        t=doc.xref_stream(x)
        if t is None or len(t)<4000: continue
        out=[]; last=0
        for m in ops.finditer(t):
            seg=t[last:m.end()]; k=len(re.findall(rb"\s(?:c|l|v|y|re|h)(?=\s)",seg))
            if k>=150 and len(re.findall(rb"\sm(?=\s)",seg))>=5:
                xy=[float(v) for q in re.findall(rb"([-\d.]+) ([-\d.]+) (?:m|l)(?=\s)",seg) for v in q[:1]]
                if xy and max(xy)-min(xy)>1500*K*.99: seg=seg[:-len(m.group(1))]+b"n"; gone+=1
            out.append(seg); last=m.end()
        if b"".join(out)!=t[:last]: doc.update_stream(x,b"".join(out)+t[last:])
    print("guide line paths removed",gone); assert gone>=3
    clean=lambda *r:grab(pg,*r)
    def sample(a,x0,y0,px,py):
        c=[(py-y0)*Q-.5,(px-x0)*Q-.5]; out=np.stack([map_coordinates(a[:,:,k].astype("f4"),c,order=1,mode="constant",cval=250) for k in range(3)],2); return np.clip(out,0,255)
    atlas=np.full((BH,BW,3),248,"f4"); z=(np.arange(BW)+.5)/MM; y=YTOP-(np.arange(ROW)+.5)/MM; Z,Y=np.meshgrid(z,y); za=Z+SHIFT
    top=np.interp(za,[0,330,700,1100,1500,2000,5800],[330,408,458,490,508,513,486])-6      # upper limit of the artwork in the file
    fill=np.where(Z<1100,np.maximum(lip(Z),top),np.interp(Z,[1100,1500,3000],[600,575,520])); fill=np.maximum(fill,top)
    ya=np.where((Y>380)&(top>384),380+(Y-380)*(top-380)/np.maximum(fill-380,1),Y); ya=np.where(ya>top,np.where(Z<1100,2*top-ya,900),ya)   # the lettering is not stretched, only the blossom above it
    for r,(side,x0,y0,base) in enumerate((("L",20,262,298.),("R",20,732,644.5))):
        a=clean(x0,y0,1850,y0+160); px=(28+za*SC)*U if side=="L" else (1345-za*SC)*U; py=(base-(ya-110)*SC)*U; s=sample(a,x0,y0,px,py); s[(ya>=900)|(za>5790)]=248; atlas[r*ROW:(r+1)*ROW]=s
    big=lambda x:.12<x["fill"][0]<.15 and 60<x["rect"].width/K<150 and 60<x["rect"].height/K<110
    num=only(big)
    for r,(o,box86,flag,logo) in enumerate(((0,(464,175,686,263),(486,143,528,166),(534,145,599,166)),(2048,(1170,645,1392,732),(1336,612,1379,635),(1266,615,1331,636)))):
        def stick(p,box,z0,z1,yb):
            im=Image.fromarray(grab(p,*box)); w=round((z1-z0)*CP); h=round(w*im.height/im.width); im=im.resize((w,h),Image.LANCZOS)
            if r: im=im.transpose(Image.FLIP_LEFT_RIGHT)            # stored by z, so the right side is stored mirrored
            X=round((z0-CZ)*CP)+o; yy=2*ROW+round((CY-yb)*CP)-h; reg=atlas[yy:yy+h,X:X+w]; reg[:]=np.minimum(reg,np.asarray(im,"f4"))
        stick(num,box86,1758,2082,703); stick(pg,flag,1785,1853,884); stick(pg,logo,1866,1970,885)
    # ----- deck -----
    s2=2; z=(np.arange(DW*s2)+.5)/(DW*s2)*LEN; x=(np.arange(DH*s2)+.5)/(DH*s2)*2*HALF-HALF
    im=Image.new("RGB",(DW*s2,DH*s2),bg); d=ImageDraw.Draw(im); PX=lambda zz,xx:(zz/LEN*DW*s2,(xx+HALF)/(2*HALF)*DH*s2)
    NB=293; n=int(NB/LEN*DW*s2); a=clean(1600,1040,1775,1480); Z,X=np.meshgrid(z[:n],x)
    def topart(z_,x_): return sample(a,1600,1040,(1303-z_*1215/5800)*U,(928+x_*1215/5800)*U)
    sm=Image.new("L",(n,DH*s2),0); sd=ImageDraw.Draw(sm)                         # blue streaks, traced from the shop photo
    for q in([(293,430),(293,368),(250,305),(236,240),(236,150),(150,150),(172,235),(196,300),(238,362),(262,430)],[(293,348),(293,326),(258,268),(247,236),(262,292)]):
        for sg in(-1,1): sd.polygon([PX(a_,sg*b_) for a_,b_ in q],fill=255)
    f=np.asarray(sm.filter(ImageFilter.GaussianBlur(1.5)),"f4")[:,:,None]/255*np.clip((np.abs(X)-150)/230,0,1)[:,:,None]; nose=np.array(nosec,float)*(1-f)+np.array(streak,float)*f
    for z0,z1,a0,a1,hw in((106,206,167,294,78),(36,94,49,121,114)):              # W, then the UNIVERSITY of WASHINGTON lettering
        m=(Z>z0)&(Z<z1)&(np.abs(X)<hw); t=topart(a0+(Z-z0)*(a1-a0)/(z1-z0),X/.82); nose[m]=np.maximum(nose,t)[m]
    im.paste(Image.fromarray(nose.astype("u1")),(0,0))
    mz=lambda p:(p-357)*3.204; mx=lambda p:(p-569)*3.204                         # Array Config.png pixels -> mm
    fair=[(452.5,522),(575,488),(655,473),(825,473),(885,479),(930,489),(970,505),(1051,550)]; poly=[PX(mz(b),mx(c)) for b,c in fair]
    d.line(poly+[PX(mz(b),mx(1138-c)) for b,c in fair[::-1]]+poly[:1],fill=(176,176,178),width=5)          # edge of the canopy fairing
    def cell(z0,x0,ch=8.5,c=(12,13,19)):
        g=1.4; a0,b0,a1,b1=z0+g,x0+g,z0+126.6-g,x0+126.6-g; d.polygon([PX(*p) for p in((a0+ch,b0),(a1-ch,b0),(a1,b0+ch),(a1,b1-ch),(a1-ch,b1),(a0+ch,b1),(a0,b1-ch),(a0,b0+ch))],fill=c)
    P=126.6; count=0
    def block(row,rows,col,cols):                                                # top-left corner in drawing px
        nonlocal count
        z0,x0=mz(row),mx(col); d.rectangle([PX(z0-1,x0-1),PX(z0+rows*P+1,x0+cols*P+1)],fill=(196,198,202))
        for i in range(rows):
            for j in range(cols): cell(z0+i*P,x0+j*P); count+=1
    for sgn in(-1,1):                                                            # single cells on both sides of the nose
        for z0,xin in((mz(405),mx(602)),(mz(451),mx(638))):
            x0=xin if sgn>0 else -xin-P; a0,a1,b0,b1=z0-5,z0+P+5,x0-5,x0+P+5; e=14; d.polygon([PX(*p) for p in((a0+e,b0),(a1-e,b0),(a1,b0+e),(a1,b1-e),(a1-e,b1),(a0+e,b1),(a0,b1-e),(a0,b0+e))],fill=(226,226,228)); cell(z0,x0,13); count+=1
    for r in((497,2,424.5,1),(575,3,385,2),(696,7,345.5,3),(972.5,2,345.5,4),(1053,7,345.5,6),(1332,7,345.5,5),(1611,7,345.5,6),(1890,7,345.5,5),
             (497,2,674.5,1),(575,3,674.5,2),(696,7,674.5,3),(972.5,2,635,4),(1053,7,595,5),(1332,7,555.5,6),(1611,7,595,5),(1890,7,555.5,6)): block(*r)
    print("solar cells",count)
    for s in(-1,1):                                                              # headlight windows
        q=[(430,382),(430,494),(322,428),(322,382)]; big_=[(442,370),(442,512),(310,440),(310,370)]
        d.polygon([PX(a,s*b) for a,b in big_],fill=(236,236,236)); d.polygon([PX(a,s*b) for a,b in q],fill=(168,172,178))
        for k in range(9): zz=330+k*11; w=382+(zz-322)/108*66+46; d.line([PX(zz,s*386),PX(zz,s*(w-6))],fill=(205,209,214) if k%2 else (130,134,140),width=9)
        d.line([PX(425,s*386),PX(425,s*484)],fill=(245,247,250),width=14); d.line([PX(a,s*b) for a,b in q+q[:1]],fill=(120,122,126),width=4)
    a,b=PX(140,-352),PX(268,-296); d.rounded_rectangle([a,b],55,fill=(20,20,21),outline=(48,48,50),width=5); a,b=PX(150,-341),PX(240,-307); d.rounded_rectangle([a,b],42,fill=(8,8,9),outline=(40,40,42),width=3)
    q=PX(256,-324); d.ellipse([q[0]-14,q[1]-14,q[0]+14,q[1]+14],fill=(120,120,122))
    return Image.fromarray(np.clip(atlas,0,255).astype("u1")),im.resize((DW,DH),Image.BOX)
if __name__=="__main__":
    import sys; A,D=paint(sys.argv[1],lambda z:np.interp(z,[0,400,800,1100,5800],[270,455,566,612,612])); A.save(sys.argv[2]+"/body.png"); D.save(sys.argv[2]+"/deck.png")
    B=dxt1(D.resize((1024,256))); open(sys.argv[2]+"/t.dds","wb").write(B); print("dxt error",np.abs(np.asarray(Image.open(sys.argv[2]+"/t.dds").convert("RGB")).astype(int)-np.asarray(D.resize((1024,256)))).mean())
    s=Image.new("RGB",(2000,1300)); s.paste(A.resize((2000,703)),(0,0)); s.paste(D.resize((2000,519)),(0,740)); s.save(sys.argv[2]+"/tex.png")
