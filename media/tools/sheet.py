"""sheet.py <raw name> [seconds into the shot...]: contact sheet from the recording, plus sync info"""
import sys,json,subprocess,imageio_ffmpeg; from PIL import Image,ImageDraw
F=imageio_ffmpeg.get_ffmpeg_exe(); n=sys.argv[1]; ts=[float(x) for x in sys.argv[2:]] or [.3,2.5]; m=json.load(open(f"raw/{n}.json")); im=None; ks=list(sorted(m["marks"],key=m["marks"].get))
pr=[(k,t,subprocess.Popen([F,"-y","-v","error","-ss",str(max(0,m["marks"][k]+t)),"-i",f"raw/{n}.mkv","-frames:v","1","-vf","scale=-2:440" if len(sys.argv)<99 else "",f"raw/_{k}_{t}.png"])) for k in ks for t in ts]; [p.wait() for *_,p in pr]
ims=[]
for k,t,_ in pr:
    try: a=Image.open(f"raw/_{k}_{t}.png").convert("RGB"); ImageDraw.Draw(a).text((6,6),f"{k} {t}",fill=(255,0,0),font_size=20); ims.append(a)
    except OSError: print("no frame",k,t)
w,h=ims[0].size; c=max(1,1980//w); im=Image.new("RGB",(c*w,h*((len(ims)+c-1)//c))); [im.paste(a,(w*(i%c),h*(i//c))) for i,a in enumerate(ims)]; im.save(f"raw/{n}_sheet.png"); print(im.size)
