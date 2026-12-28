"""Assembles the car + app folders and copies them into Assetto Corsa. Usage: install.py <scratch> <AC root>"""
import sys,os,shutil,json,subprocess
from PIL import Image,ImageDraw,ImageFilter
S,AC=sys.argv[1:3]; H=os.path.dirname(os.path.abspath(__file__)); ID="uw_sakura_2026"; C=f"{AC}/content/cars/{ID}"
if os.path.isdir(C) and not os.path.exists(C+"/.built_by_make_scripts"): sys.exit("folder exists and was not made by this script")
os.makedirs(C,exist_ok=True); open(C+"/.built_by_make_scripts","w").close()
for d in("data","ui","sfx","animations","skins/2026_release","texture"): os.makedirs(f"{C}/{d}",exist_ok=True)
subprocess.run([sys.executable,H+"/make_data.py",C+"/data"],check=True); shutil.copy(H+"/script.lua",C+"/data/script.lua")
for f in(ID+".kn5","collider.kn5"): shutil.copy(f"{S}/out/{f}",C)
K=f"{AC}/content/cars/abarth500"
# driver: model, seating pose and steering animation from make_driver.py
shutil.copy(f"{S}/out/uw_sakura_driver.kn5",f"{AC}/content/driver/uw_sakura_driver.kn5"); shutil.copy(f"{S}/out/driver_base_pos.knh",C); shutil.copy(f"{S}/out/steer.ksanim",C+"/animations")
shutil.copy(K+"/sfx/abarth500.bank",f"{C}/sfx/{ID}.bank")   # tyre, wind and body sounds only; engine events are left out
skip=("engine_","backfire","turbo","limiter","gear_","tractioncontrol")
with open(C+"/sfx/GUIDs.txt","w") as o:
    for l in open(f"{AC}/content/sfx/GUIDs.txt",encoding="utf8",errors="ignore"):
        l=l.strip()
        if l.endswith("bank:/common") or l.endswith("bank:/abarth500") or " bus:/" in l: o.write(l.replace("bank:/abarth500","bank:/"+ID)+"\n")
        elif "event:/cars/abarth500/" in l and not l.rsplit("/",1)[1].startswith(skip): o.write(l.replace("/abarth500/",f"/{ID}/")+"\n")
def shadow(p,sz,box,bl,a):
    im=Image.new("RGBA",sz,(0,0,0,0)); m=Image.new("L",sz,0); ImageDraw.Draw(m).rounded_rectangle(box,18,fill=a); im.putalpha(m.filter(ImageFilter.GaussianBlur(bl))); im.save(p)
shadow(C+"/body_shadow.png",(256,512),(30,30,226,482),18,200)
for i in range(4): shadow(f"{C}/tyre_{i}_shadow.png",(64,64),(20,8,44,56),6,200)
sk=C+"/skins/2026_release"
E=C+"/extension"; os.makedirs(E+"/sound",exist_ok=True)               # CSP: wheel display, backup camera, sounds
for f in os.listdir(H+"/ext"): shutil.copy(f"{H}/ext/{f}",E)
subprocess.run([sys.executable,H+"/make_sound.py",E+"/sound"],check=True)
json.dump({"skinname":"2026 Release","drivername":"","country":"USA","team":"UW Solar Vehicle Team","number":"86","priority":1},open(sk+"/ui_skin.json","w"),indent=1)
b=Image.open(H+"/../Context/images/Logo.jpg").convert("RGB"); w=b.width; m=Image.new("L",(w,w),0); ImageDraw.Draw(m).ellipse((14,14,w-14,w-14),fill=255); b=b.resize((w,w)); b.putalpha(m); b=b.resize((256,256),Image.LANCZOS)
b.save(C+"/ui/badge.png"); b.save(C+"/logo.png")
lut=[l.split("|") for l in open(C+"/data/power.lut").read().split()]
json.dump({"name":"UW Solar Sakura #86","brand":"UW Solar","description":"University of Washington solar car, 2026. Three wheels, Mitsuba M2096-D3 rear hub motor. Clutch pedal = regen. Put it in 1st gear to drive.","tags":["solar","electric","rwd","usa"],"class":"race","country":"USA","year":2026,"author":"UW Solar Vehicle Team","version":"0.1",
"specs":{"bhp":"6bhp","torque":"110Nm","weight":"288kg","topspeed":"--","acceleration":"--","pwratio":"--"},"torqueCurve":[[a,b] for a,b in lut],"powerCurve":[[a,str(round(float(a)*float(b)/9549*1.341,1))] for a,b in lut]},open(C+"/ui/ui_car.json","w"),indent=1)
for k in sorted(os.listdir(S+"/out/skins")):                          # extra liveries from make_liveries.py
    if os.path.exists(f"{S}/out/skins/{k}/body.dds"): shutil.copytree(f"{S}/out/skins/{k}",f"{C}/skins/{k}",dirs_exist_ok=True)
SW={"2026_release":((248,248,248),(20,20,22),(250,196,204)),"purple_gold":((92,48,170),(240,200,104),(44,22,84)),"gold":((214,158,44),(50,26,104),(255,247,230)),"white_red":((248,248,248),(200,20,38),(20,18,22)),"black":((18,18,21),(255,84,150),(242,242,244))}
for k,c in SW.items():                                                # menu photo (taken in the game) and the small colour icon
    if not os.path.isdir(f"{C}/skins/{k}"): continue
    shutil.copy(f"{H}/previews/{k}.jpg",f"{C}/skins/{k}/preview.jpg"); q=Image.new("RGB",(256,256),c[0]); d=ImageDraw.Draw(q); d.polygon([(256,70),(256,256),(70,256)],fill=c[1]); d.polygon([(256,10),(256,50),(50,256),(10,256)],fill=c[2]); q.resize((64,64),Image.LANCZOS).save(f"{C}/skins/{k}/livery.png")
# ----- the car for computer drivers -----
# Assetto Corsa's AI judges cornering speed from the axle width. The single rear wheel is two half-wheels 60 mm apart, so the AI crept round
# every bend at 26 km/h. This copy has the half-wheels 400 mm apart in the physics only; the car people drive keeps its suspension.
AID=ID+"_ai"; O=f"{AC}/content/cars/{AID}"; AXLE=.40
if os.path.isdir(O):
    if not os.path.exists(O+"/.built_by_make_scripts"): sys.exit("folder exists and was not made by this script: "+O)
    shutil.rmtree(O)
shutil.copytree(C,O); os.rename(f"{O}/{ID}.kn5",f"{O}/{AID}.kn5"); os.rename(f"{O}/sfx/{ID}.bank",f"{O}/sfx/{AID}.bank"); os.remove(O+"/data/script.lua")      # the script only serves a human driver
def edit(f,*reps):
    t=open(f"{O}/{f}",encoding="utf8").read()
    for a,b in reps: assert a in t,(f,a); t=t.replace(a,b)
    open(f"{O}/{f}","w",encoding="utf8").write(t)
k=round(AXLE/2-.03,3); edit("data/suspensions.ini",("TRACK=0.06",f"TRACK={AXLE}"),("WHEEL_LR=0",f"WHEEL_LR={-k}"),("WHEEL_RR=0",f"WHEEL_RR={k}"))
edit("data/lods.ini",(ID+".kn5",AID+".kn5")); edit("sfx/GUIDs.txt",(ID,AID)); edit("ui/ui_car.json",('"UW Solar Sakura #86"','"UW Solar Sakura #86 (AI opponent)"'),("Clutch pedal = regen. Put it in 1st gear to drive.","Version for computer drivers: use it to fill the grid, and drive the normal Sakura yourself."))
for f in("display.lua","monitor.lua"): os.remove(f"{O}/extension/{f}")
t=open(O+"/extension/ext_config.ini",encoding="utf8").read(); i=t.index("; ---- backup camera"); open(O+"/extension/ext_config.ini","w",encoding="utf8").write(t[:i])      # no cockpit screens: nobody sits in it
A=f"{AC}/apps/lua/SakuraEnergy"; os.makedirs(A,exist_ok=True)
for f in os.listdir(H+"/app/SakuraEnergy"): shutil.copy(f"{H}/app/SakuraEnergy/{f}",A)
b.resize((64,64)).save(A+"/icon.png"); print("installed",C,"and",O)
