"""edit.py <plan.py> <out.mp4>: cuts the recordings together, adds captions, game sound and music.
plan.py defines W,H,FPS, CLIPS=[dict(raw,id,at,dur,text=[(line,size,colour)],pos,gain,fade,speed)], MUSIC(total)->stereo array, optional SFX"""
import sys,os,json,subprocess,wave,concurrent.futures as cf,numpy as np,imageio_ffmpeg
from PIL import Image,ImageDraw,ImageFont,ImageFilter
H_=os.path.dirname(os.path.abspath(__file__)); RAW=os.path.dirname(H_)+"/raw"; sys.path.insert(0,H_); FF=imageio_ffmpeg.get_ffmpeg_exe(); SR=48000
g={}; exec(open(sys.argv[1],encoding="utf8").read(),g); W,H,FPS,CL=g["W"],g["H"],g["FPS"],g["CLIPS"]; out=sys.argv[2]; tmp=RAW+"/_edit_"+os.path.splitext(os.path.basename(out))[0]; os.makedirs(tmp,exist_ok=True)
def font(sz,heavy=True): f=ImageFont.truetype("C:/Windows/Fonts/bahnschrift.ttf",int(sz)); f.set_variation_by_name("Bold" if heavy else "SemiBold"); return f
def caption(lines,pos,p):
    S=W if H>W else H; im=Image.new("RGBA",(W,H),(0,0,0,0)); sh=Image.new("RGBA",(W,H),(0,0,0,0)); d,ds=ImageDraw.Draw(im),ImageDraw.Draw(sh); y=pos[1]*H
    for tx,sz,col in lines:
        f=font(sz*S); w=d.textlength(tx,font=f); lim=(.80 if H>W else .9)*W
        if w>lim: f=font(sz*S*lim/w); w=d.textlength(tx,font=f)
        x=pos[0]*W-w/2 if pos[0]>=.3 else pos[0]*W; ds.text((x,y),tx,font=f,fill=(0,0,0,230),stroke_width=int(S*.008),stroke_fill=(0,0,0,230)); d.text((x,y),tx,font=f,fill=col,stroke_width=int(S*.0025),stroke_fill=(10,8,20,255)); y+=f.size*1.18
    sh=sh.filter(ImageFilter.GaussianBlur(S*.010)); sh.alpha_composite(im); sh.save(p)
J={r:json.load(open(f"{RAW}/{r}.json")) for r in {c["raw"] for c in CL}}
fr=0; 
for i,c in enumerate(CL): c["f0"]=fr; fr+=round(c["dur"]*FPS); c["n"]=fr-c["f0"]
TOTAL=fr/FPS
def zoom(c):      # zoom=(factor,centre x,centre y)
    if 'zoom' not in c: return ''
    z,x,y=c['zoom']; return f",crop=iw/{z}:ih/{z}:(iw-iw/{z})*{x}:(ih-ih/{z})*{y}"
def clip(ic):
    i,c=ic; o=f"{tmp}/{i:02d}.mp4"; t=J[c["raw"]]["marks"][c["id"]]+c["at"]; sp=c.get("speed",1); vf=f"[0:v]setpts=(PTS-STARTPTS)/{sp},fps={FPS}{zoom(c)},scale={W}:{H}:flags=lanczos,eq={c.get('eq','brightness=0')}:contrast=1.04:saturation=1.08"
    if c.get("fadein"): vf+=f",fade=in:st=0:d={c['fadein']}"
    if c.get("fadeout"): vf+=f",fade=out:st={c['dur']-c['fadeout']}:d={c['fadeout']}"
    inp=["-ss",f"{t:.3f}","-t",f"{c['dur']*sp+.4:.3f}","-i",f"{RAW}/{c['raw']}.mkv"]
    if c.get("text"):
        p=f"{tmp}/{i:02d}.png"; caption(c["text"],c.get("pos",(.47,.17) if H>W else (.5,.76)),p); inp+=["-loop","1","-t",str(c["dur"]+1),"-i",p]; a=c.get("tin",0); vf+=f"[v];[1:v]format=rgba,{'null' if a<0 else f'fade=in:st={a}:d=0.12:alpha=1'}[t];[v][t]overlay=0:0:format=auto:enable='gte(t,{a})'"
    vf+=",format=yuv420p,setsar=1[o]"
    r=subprocess.run([FF,"-y","-v","error",*inp,"-filter_complex",vf,"-map","[o]","-frames:v",str(c["n"]),"-r",str(FPS),"-c:v","libx264","-preset","veryfast","-crf","14","-threads","4",o],capture_output=True,text=True); assert r.returncode==0,(c,r.stderr[-600:]); return o
with cf.ThreadPoolExecutor(3) as ex: files=list(ex.map(clip,enumerate(CL)))
def wav(p): w=wave.open(p); return np.frombuffer(w.readframes(w.getnframes()),"<i2").reshape(-1,2)/32767.
A={r:wav(f"{RAW}/{r}.wav") for r in J}; mix=np.zeros((int(TOTAL*SR)+1,2))
for c in CL:
    j=J[c["raw"]]; a0=json.load(open(f"{RAW}/{c['raw']}.wav.json"))["audio_t0"]; q,qt=c.get("aud",(c["id"],c["at"])); s=int((j["marks"][q]+qt+j["video_t0"]-a0)*SR); assert s>=0,("no sound yet",c); n=int(c["n"]/FPS*SR); x=A[c["raw"]][s:s+n]*c.get("gain",1); k=int(.03*SR); e=np.ones(len(x)); e[:k]=np.linspace(0,1,k); e[-k:]=np.linspace(1,0,k); z=int(c["f0"]/FPS*SR); mix[z:z+len(x)]+=x*e[:,None]
m=g["MUSIC"](TOTAL); n=min(len(m),len(mix)); mix[:n]+=m[:n]; pk=np.abs(mix).max(); mix=np.tanh(mix/max(pk,.9)*1.15)*.9; wo=wave.open(tmp+"/a.wav","wb"); wo.setnchannels(2); wo.setsampwidth(2); wo.setframerate(SR); wo.writeframes((mix*32767).astype("<i2").tobytes()); wo.close()
open(tmp+"/l.txt","w").write("".join(f"file '{f.replace(chr(92),'/')}'\n" for f in files))
subprocess.run([FF,"-y","-v","error","-f","concat","-safe","0","-i",tmp+"/l.txt","-i",tmp+"/a.wav","-c:v","libx264","-preset","medium","-crf",str(g.get("CRF",18)),"-maxrate",g.get("RATE","16M"),"-bufsize","24M","-pix_fmt","yuv420p","-af","loudnorm=I=-14:TP=-1.5:LRA=11","-ar","48000","-c:a","aac","-b:a","256k","-movflags","+faststart","-t",str(TOTAL),out],check=True); print(out,round(TOTAL,2),"s",os.path.getsize(out)//1024,"kB")
