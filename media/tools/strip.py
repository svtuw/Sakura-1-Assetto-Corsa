"""strip.py out.png raw:id:start:step ...  ten frames per row"""
import sys,json,subprocess,imageio_ffmpeg; from PIL import Image,ImageDraw
F=imageio_ffmpeg.get_ffmpeg_exe(); R=[]
for k,a in enumerate(sys.argv[2:]):
    r,i,s,d=a.split(":"); s,d=float(s),float(d); t=json.load(open(f"raw/{r}.json"))["marks"][i]+s; subprocess.run([F,"-y","-v","error","-threads","2","-ss",str(t),"-t",str(10*d+.05),"-i",f"raw/{r}.mkv","-vf",f"fps={1/d},scale=190:-1,tile=10x1","-frames:v","1",f"raw/_st{k}.png"]); im=Image.open(f"raw/_st{k}.png").convert("RGB"); w=ImageDraw.Draw(im); [w.text((190*j+4,4),f"{i} {s+j*d:.1f}",fill=(255,0,0),font_size=15) for j in range(10)]; R.append(im)
im=Image.new("RGB",(1900,sum(r.height for r in R))); y=0
for r in R: im.paste(r,(0,y)); y+=r.height
im.save(sys.argv[1])
