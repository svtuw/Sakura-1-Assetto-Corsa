import music,numpy as np
W,H,FPS=1920,1080,30; RATE="6500k"; CRF=22      # stays under GitHub's 50 MB warning
w,y="#FFFFFF","#FFD8E6"; LOW=(.5,.78); LAB=(.06,.84)
def T1(a): return [(a,.072,w)]
def LB(a): return [(a,.046,y)]
CLIPS=[
 dict(raw="nordL",id="husky1",at=.4,dur=3,gain=2,fadein=.6,text=T1("This is our test driver."),pos=(.5,.89),tin=.8),
 dict(raw="ozarkL",id="o_gloves",at=.9,dur=2.5,gain=2,zoom=(1.6,.5,.06),eq="brightness=0.05:gamma=1.25",text=T1("He has no license."),pos=LOW),
 dict(raw="nordL",id="hook",at=1.2,dur=2,gain=5,aud=("pass_rear",1.35),text=T1("He took a solar car to the Nürburgring."),pos=(.5,.06)),
 dict(raw="nordL",id="pass_rear",at=3.35,dur=1.5,gain=5),
 dict(raw="nordL",id="husky2",at=1.0,dur=1.5,gain=2),
 dict(raw="ozarkL",id="o_front",at=2.5,dur=3,gain=1.5,text=[("SAKURA #86",.16,w),("The University of Washington solar car",.052,y)],pos=(.5,.06)),
 dict(raw="nordL",id="chase",at=1.2,dur=2,gain=1.5,text=LB("Nürburgring Nordschleife"),pos=LAB),
 dict(raw="nordL",id="drone",at=1.5,dur=2,gain=1.5),
 dict(raw="nordL",id="front34",at=2.0,dur=2,gain=1.5),
 dict(raw="brainL",id="front34",at=1.0,dur=2,gain=1.5,text=LB("Brainerd International Raceway"),pos=LAB),
 dict(raw="brainL",id="top",at=1.0,dur=2,gain=1.5),
 dict(raw="brainL",id="livery",at=3.4,dur=2.5,gain=1.5),
 dict(raw="brainL",id="pass3b",at=3.1,dur=3,gain=4,text=T1("Overtakes: 0"),pos=(.5,.07)),
 dict(raw="nordL",id="husky2",at=2.6,dur=1.5,gain=2,text=T1("Overtaken: yes"),pos=(.5,.06)),
 dict(raw="ozarkL",id="o_track",at=1.7,dur=2,gain=1.5,text=LB("Ozarks International Raceway"),pos=LAB),
 dict(raw="ozarkL",id="o_drone",at=1.5,dur=3,gain=1.5),
 dict(raw="nordL",id="monitor",at=2.35,dur=2,gain=2.5,text=T1("No mirrors. Has a camera."),pos=(.5,.05)),
 dict(raw="fix_nordL",id="regen",at=.2,dur=2.5,gain=2,eq="gamma=1.12",text=T1("Regen on the clutch pedal"),pos=LOW),
 dict(raw="nordL",id="cockpit",at=1.0,dur=2.5,gain=2,text=T1("Live speed, power and current"),pos=(.5,.84)),
 dict(raw="ozarkL",id="o_livery",at=2.8,dur=3,gain=1.5),
 dict(raw="ozarkL",id="o_hero2",at=.5,dur=5,gain=1.5,fadeout=1.0,text=[("SAKURA #86",.16,w),("Built to train our drivers. Now in Assetto Corsa.",.052,y)],pos=(.5,.06)),
]
def MUSIC(T):
    SR=48000; out=np.zeros((int(T*SR)+1,2))
    def put(x,t,g,f=.02): x=x.copy()*g; k=int(f*SR); x[-k:]*=np.linspace(1,0,k)[:,None]; i=int(t*SR); n=min(len(x),len(out)-i); out[i:i+n]+=x[:n]
    put(music.track(120,3,lambda b:"mp")[:int(5.5*SR)],0,.8,.3)
    put(music.track(120,10,lambda b:"kchbmp" if b!=0 else "khbmp")[:int(18.5*SR)],10.5,.85)
    put(music.track(120,10,lambda b:"kchbmp" if b<9 else "mp")[:int(20*SR)],30.5,.85,1.2); return out
