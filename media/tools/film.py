"""Film the car in Assetto Corsa. usage: film.py <shots.lua> <name> <W> <H> <track> <layout> <sun> <seconds> [opponent,opponent...]
Temporarily replaces race.ini, video.ini and the filming app, and always puts them back. Records only the acs.exe window and only its sound."""
import sys,subprocess,time,os,shutil,threading,re,json,glob
H_=os.path.dirname(os.path.abspath(__file__)); shots,name,W,H,track,lay,sun,secs=sys.argv[1:9]; opp=[o for o in (sys.argv[9].split(",") if len(sys.argv)>9 else []) if o]
AC="C:/games/steam/steamapps/common/assettocorsa"; D=os.path.expanduser("~/Documents/Assetto Corsa"); APP=AC+"/apps/lua/SakuraTestLog"; RAW=os.path.join(os.path.dirname(H_),"raw").replace("\\","/"); BK=os.environ["FILM_BACKUP"]
import imageio_ffmpeg; FF=imageio_ffmpeg.get_ffmpeg_exe()
if "acs.exe" in subprocess.run(["tasklist"],capture_output=True,text=True).stdout: sys.exit("GAME IN USE")
os.makedirs(BK,exist_ok=True); ini,vid,gam=D+"/cfg/race.ini",D+"/cfg/video.ini",D+"/cfg/gameplay.ini"; car=AC+"/content/cars/uw_sakura_2026/data/script.lua"
for f in(ini,vid,gam,car): shutil.copy2(f,BK+"/"+os.path.basename(f))
def skin(m): return sorted(os.listdir(f"{AC}/content/cars/{m}/skins"))[0]
opp=[(o.split(":")+[None])[:2] for o in opp]      # model or model:skin
cars="".join(f"[CAR_{i+1}]\nMODEL={m}\nSKIN={k or skin(m)}\nMODEL_CONFIG=\nBALLAST=0\nRESTRICTOR=0\nDRIVER_NAME=GT {i+1}\nSETUP=\nAI_LEVEL=95\nAI_AGGRESSION=0\n" for i,(m,k) in enumerate(opp))
race=f"""[RACE]
MODEL=uw_sakura_2026
MODEL_CONFIG=
SKIN=2026_release
TRACK={track}
CONFIG_TRACK={lay if lay!='-' else ''}
CARS={1+len(opp)}
AI_LEVEL=95
FIXED_SETUP=0
PENALTIES=0
RACE_LAPS=9
[CAR_0]
MODEL=-
SKIN=2026_release
MODEL_CONFIG=
BALLAST=0
RESTRICTOR=0
DRIVER_NAME=Husky
SETUP=
{cars}[AUTOSPAWN]
ACTIVE=1
[SESSION_0]
NAME=Race
TYPE=3
DURATION_MINUTES=0
LAPS=9
SPAWN_SET=START
[LIGHTING]
SUN_ANGLE={sun}
TIME_MULT=1
CLOUD_SPEED=0.2
[TEMPERATURE]
AMBIENT=26
ROAD=32
[WEATHER]
NAME={os.environ.get('WEATHER','4_mid_clear')}
[DYNAMIC_TRACK]
SESSION_START=100
SESSION_TRANSFER=100
RANDOMNESS=0
LAP_GAIN=1
[GHOST_CAR]
RECORDING=0
PLAYING=0
ENABLED=0
[WIND]
SPEED_KMH_MIN=0
SPEED_KMH_MAX=0
DIRECTION_DEG=0
[REPLAY]
ACTIVE=0
[REMOTE]
ACTIVE=0
[BENCHMARK]
ACTIVE=0
[RESTART]
ACTIVE=0
"""
v=open(vid,encoding="latin1").read()
for k,x in dict(WIDTH=W,HEIGHT=H,VSYNC=0,FPS_CAP_MS="16.6666",FULLSCREEN=0,AASAMPLES=4,SHADOW_MAP_SIZE=1024).items(): v=re.sub(rf"(?m)^{k}=.*$",f"{k}={x}",v)
log=D+"/logs/custom_shaders_patch.log"; out=f"{RAW}/{name}"; mark=out+"_marks"; os.makedirs(mark,exist_ok=True); [os.remove(f) for f in glob.glob(mark+"/*")]
p=ff=None; t0s=[]; state={}
def progress(f):
    for l in f.stdout:
        m=re.match(r"out_time_us=(\d+)",l)
        if m and int(m[1])>0: t0s.append(time.time()-int(m[1])/1e6)
try:
    if os.path.exists(log): os.replace(log,BK+"/csp_prev.log")
    os.makedirs(APP,exist_ok=True); shutil.copy(H_+"/manifest.ini",APP+"/manifest.ini")
    open(APP+"/SakuraTestLog.lua","w").write(f"local MARK='{mark}/'\nlocal STILLS={'true' if os.environ.get('STILLS') else 'false'}\n"+open(H_+"/engine.lua").read().replace("--SHOTS--",open(shots).read()))
    s=open(BK+"/script.lua").read(); a="local want = max(min(pedal, 1), button:down() and BUTTON_LEVEL or 0)"; assert s.count(a)==1
    open(car,"w").write(s.replace(a,"local want = max(min(pedal, 1), button:down() and BUTTON_LEVEL or 0, ac.load('.film.regen') or 0)"))   # filming only: lets a shot hold the regen button
    g=open(gam,encoding="latin1").read(); open(gam,"w",encoding="latin1").write(re.sub(r"(\[VIRTUAL_MIRROR\]\s*ACTIVE=)1",r"\g<1>0",g)); open(ini,"w").write(race); open(vid,"w",encoding="latin1").write(v)
    p=subprocess.Popen([AC+"/acs.exe"],cwd=AC); pop=subprocess.Popen([sys.executable,os.environ["POPNO"]]); t=time.time(); err=open(out+"_ff.log","w"); L=""
    while time.time()-t<float(secs):
        time.sleep(.3)
        try: L=open(log,errors="ignore").read()
        except OSError: L=""
        if p.poll() is not None: print("game closed by itself, code",p.returncode); break
        if ff is None and "FILM ready" in L:
            ff=subprocess.Popen([FF,"-y","-hide_banner","-filter_complex","gfxcapture=window_exe=acs.exe:capture_cursor=0:max_framerate=60,hwdownload,format=bgra","-c:v","h264_nvenc","-preset","p5","-rc","vbr","-cq","16","-b:v","0","-maxrate","90M","-bufsize","90M","-pix_fmt","yuv420p","-stats_period","0.1","-progress","pipe:1",out+".mkv"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=err,text=True); threading.Thread(target=progress,args=(ff,),daemon=True).start()
            if os.path.exists(H_+"/rec_audio.py"): state["au"]=subprocess.Popen([sys.executable,H_+"/rec_audio.py",str(p.pid),out+".wav"],stdin=subprocess.PIPE,text=True)
        if "FILM end" in L: break
    print("finished:","FILM end" in L,"after",round(time.time()-t),"s")
finally:
    for q in(state.get("au"),ff):
        if q and q.poll() is None:
            try: q.stdin.write("q\n"); q.stdin.flush(); q.wait(15)
            except Exception: q.kill()
    if p and p.poll() is None: p.terminate(); p.wait(15)
    for f in(ini,vid,gam,car): shutil.copy2(BK+"/"+os.path.basename(f),f)
    shutil.rmtree(APP,ignore_errors=True); print("settings restored")
t0=min(t0s) if t0s else None
m={os.path.basename(f)[:-4]:round(os.path.getmtime(f)-t0,3) for f in glob.glob(mark+"/*.txt")} if t0 else {}
json.dump(dict(video_t0=t0,marks=m),open(out+".json","w"),indent=1)
[print(l.split("FILM",1)[1].strip()[:260]) for l in L.splitlines() if "FILM" in l]; print("errors:",[l.strip()[:260] for l in L.splitlines() if "SakuraTestLog" in l and ("rror" in l or "🚨" in l or "⚠" in l)][:6]); print(m)
