import music,numpy as np
W,H,FPS=1080,1920,30; RATE="12M"; CRF=20
w,y="#FFFFFF","#FFD8E6"
CLIPS=[
 dict(raw="nordV",id="hook",at=1.2,dur=2.0,gain=5,aud=("pass_rear",1.35),text=[("POV: solar car",.095,w),("at the Nürburgring",.095,w)],tin=-1),
 dict(raw="nordV",id="pass_rear",at=3.35,dur=1.0,gain=5),
 dict(raw="nordV",id="husky1",at=.4,dur=2.0,gain=2,text=[("our test driver",.105,w)],pos=(.5,.13),tin=.5),
 dict(raw="ozarkV",id="o_gloves",at=.9,dur=2.0,gain=2,zoom=(1.45,.5,.12),eq="brightness=0.05:gamma=1.25",text=[("he has no license",.105,w)],pos=(.47,.62)),
 dict(raw="nordV",id="monitor",at=2.35,dur=2.0,gain=2.5,text=[("no mirrors.",.105,w),("has a camera.",.105,w)],pos=(.47,.12)),
 dict(raw="nordV",id="regen",at=.2,dur=2.0,gain=2,zoom=(1.25,.5,.0),eq="gamma=1.15",text=[("regen: gives",.105,w),("energy back",.105,w)],pos=(.47,.60)),
 dict(raw="brainV",id="pass3b",at=3.1,dur=2.5,gain=4,text=[("overtakes: 0",.12,w)]),
 dict(raw="nordV",id="husky2",at=1.0,dur=1.5,gain=2,text=[("overtaken: yes",.12,w)],pos=(.5,.12)),
 dict(raw="nordV",id="front34",at=1.0,dur=1.0,gain=1.5,text=[("Nordschleife",.085,y)],pos=(.47,.17)),
 dict(raw="brainV",id="top",at=1.0,dur=1.0,gain=1.5,text=[("Brainerd",.085,y)],pos=(.47,.07)),
 dict(raw="ozarkV",id="o_track",at=2.4,dur=1.0,gain=1.5,text=[("Ozarks",.085,y)],pos=(.47,.17)),
 dict(raw="nordV",id="drone",at=2.0,dur=1.0,gain=1.5),
 dict(raw="ozarkV",id="o_hero2",at=1.0,dur=3.0,gain=1.5,text=[("SAKURA #86",.15,w),("our real solar car,",.072,y),("now in Assetto Corsa",.072,y)],pos=(.47,.13)),
 dict(raw="nordV",id="hook",at=.2,dur=1.0,gain=5,aud=("pass_rear",.35)),                 # ends on the first frame of the video, so it loops
]
def MUSIC(T):
    SR=48000; out=np.zeros((int(T*SR)+1,2)); full=music.track(120,4,lambda b:"kchbmp")
    a=music.track(120,5,lambda b:"kchbmp" if b else "khbm"); n=int(8.5*SR); a=a[:n]*.85; a[-900:]*=np.linspace(1,0,900)[:,None]; out[5*SR:5*SR+n]+=a      # stops dead for "overtaken: yes"
    b=music.track(120,4,lambda b:"kchbmp" if b<3 else "mp")[:int(7.6*SR)]*.9; b[-int(.9*SR):]*=np.linspace(1,0,int(.9*SR))[:,None]; out[15*SR:15*SR+len(b)]+=b
    return out
