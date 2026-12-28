import sys,math
from lupa import LuaRuntime
src=open(sys.argv[1]).read()
def make(V=None):
    L=LuaRuntime(unpack_returned_tuples=True)
    L.execute('''T={};S={};BTN=false; car={isAIControlled=false,isRemote=false,autoClutch=false}; script={}
    PH={inputMethod=1,gear=2,gas=0,clutch=1,speedKmh=0,wheels={[2]={angularSpeed=0},[3]={angularSpeed=0}}}
    ac={InputMethod={Unknown=0,Wheel=1,Gamepad=2,Keyboard=3,AI=4},accessCarPhysics=function() return PH end,ControlButton=function() return {down=function() return BTN end} end,
    addElectricTorque=function(i,t) T[i]=t end,overrideGasInput=function(v) GAS=v end,setEngineRPM=function() end,setBrakingLightsThreshold=function(v) LT=v end,store=function(k,v) S[k]=v end}''')
    L.execute(src.replace("PACK_V        = 129.6",f"PACK_V        = {V}") if V else src); return L
def run(L,rpm,gas=0,clutch=1,btn=False,gear=2,t=1.0,method=1,release=True,auto=False):
    g=L.globals(); w=rpm/9.5493; g.PH.inputMethod=method; g.car.autoClutch=auto; g.PH.clutch=1; g.BTN=False
    if release: g.script.update(.003)      # a real pedal is released before it is first pressed
    g.PH.gear=gear;g.PH.gas=gas;g.PH.clutch=clutch;g.BTN=btn;g.PH.wheels[2].angularSpeed=w;g.PH.wheels[3].angularSpeed=w;g.PH.speedKmh=abs(w)*.278*3.6
    for _ in range(int(t*333)): g.script.update(.003)
    return g.T[2]+g.T[3], g.S['.sakura.power']
ok=True
def chk(n,c,d=""):
    global ok; ok&=bool(c); print("PASS" if c else "FAIL",n,d)
# graph points at 96 V: battery amps, rpm, torque
for A,rpm,Tq in((10,845,10.1),(20,805,21.6),(25,785,27.7),(30,758,34.0)):
    t,p=run(make(96),rpm,gas=A*96/min(45*96,5000)); chk(f"graph {A}A",abs(t-Tq)/Tq<.05 and abs(p/96-A)<.6,f"torque {t:.1f} vs {Tq}, amps {p/96:.1f}")
for rpm in(0,100,300,600,900,1100):
    t,p=run(make(),rpm,gas=1); chk(f"full throttle {rpm}rpm",p<=5001 and p/129.6<=45.01 and t<=110.1,f"T={t:.1f}Nm P={p:.0f}W I={p/129.6:.1f}A")
t,p=run(make(),1250,gas=1); chk("no drive above no-load speed",t<=0,f"{t:.2f}")
for rpm in(50,200,500,900):
    t,p=run(make(),rpm,clutch=0); chk(f"full regen {rpm}rpm",t<0 and -p/129.6<=40.01,f"T={t:.1f}Nm I={p/129.6:.1f}A")
a,_=run(make(),500,btn=True); b,_=run(make(),500,clutch=0); c,_=run(make(),500); chk("button = half pedal",abs((a-c)/(b-c)-.5)<.03,f"{a:.1f} vs {b:.1f}")
t,_=run(make(),10,clutch=0); chk("regen fades near standstill",abs(t)<1,f"{t:.2f}")
t,p=run(make(141),500,clutch=0); chk("no regen above 140 V",abs(p)<1,f"{p:.1f}")
t,_=run(make(),500,gas=1,clutch=0); chk("regen beats throttle",t<0)
t,_=run(make(),500,gas=1,gear=1); chk("neutral gives no drive",t<=0 and t>-2,f"{t:.2f}")
t,_=run(make(),0,gas=1,gear=0); chk("reverse drives backwards",t<0)
t,_=run(make(),-100,clutch=0,gear=0); chk("regen in reverse slows car",t>0)
lv=lambda **k:(lambda L:(run(L,500,**k),L.globals().S['.sakura.level'])[1])(make())
chk("regen off by default, no throttle",lv()==0); chk("regen off by default, throttle",lv(gas=1)==0)
for c in(.75,.5,.25,0): chk(f"pedal {100-c*100:.0f}% pressed",abs(lv(clutch=c)-max(0,(1-c-.05)/.95))<.005,f"regen {lv(clutch=c):.2f}")
chk("pedal at 100% is exactly 100%",abs(lv(clutch=0)-1)<1e-6)
for n,m in(("keyboard",3),("gamepad",2)):
    chk(f"{n}: clutch reads pressed, regen stays off",lv(clutch=0,method=m)==0); t,_=run(make(),200,gas=1,clutch=0,method=m); chk(f"{n}: throttle drives",t>20,f"{t:.0f} Nm"); chk(f"{n}: button gives 50%",abs(lv(clutch=0,method=m,btn=True)-.5)<.01)
chk("wheel with no clutch connected",lv(clutch=0,release=False)==0); chk("wheel with auto clutch",lv(clutch=0,auto=True)==0)
lt=lambda **k:(lambda L:(run(L,500,**k),L.globals().LT)[1])(make())
chk("brake lights: off with no regen",lt()>0 and lt(gas=1)>0); chk("brake lights: on with regen pedal",lt(clutch=0)<0 and lt(clutch=.8)<0); chk("brake lights: on with regen button",lt(btn=True)<0 and lt(btn=True,method=3)<0)
chk("brake lights: keyboard clutch does not light them",lt(clutch=0,method=3)>0); chk("brake lights: off in neutral",lt(clutch=0,gear=1)>0)
L=make(); run(L,500,clutch=0); a=L.globals().LT; run(L,500); chk("brake lights: go off after regen",a<0 and L.globals().LT>0)
L=make(); run(L,500,gas=.5,t=10); g=L.globals(); chk("energy integral",abs(g.S['.sakura.used']-g.S['.sakura.power']*10)/g.S['.sakura.used']<.01)
print("ALL PASS" if ok else "FAILURES"); sys.exit(not ok)
