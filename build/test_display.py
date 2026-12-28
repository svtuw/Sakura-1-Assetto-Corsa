"""Runs ext/display.lua and ext/monitor.lua with mocks. Usage: test_display.py [AC root] (with it, API names are checked too)"""
import sys,os,re
from lupa import LuaRuntime
H=os.path.dirname(os.path.abspath(__file__))+"/ext/"; src={f:open(H+f,encoding="utf8").read() for f in("display.lua","monitor.lua")}; bad=0
def ok(name,c,info=""):
    global bad; bad+=not c; print("ok  " if c else "FAIL",name,info)
def make(f):
    L=LuaRuntime(); L.execute('''S={}; D={}; I={}; depth=0; car={speedKmh=0,gear=1}; SIM={lightSuggestion=0}; script={}
    vec2=function(x,y) return {x=x,y=y} end; rgbm=function(r,g,b,m) return {r=r,g=g,b=b,m=m} end
    ac={load=function(k) return S[k] end,getSim=function() return SIM end}
    math.applyLag=function(v,t,lag,dt) return v+(t-v)*(1-lag^(dt*60)) end
    ui={Alignment={Start=-1,Center=0,End=1},pushDWriteFont=function() depth=depth+1 end,popDWriteFont=function() depth=depth-1 end,drawLine=function() end,
    drawRectFilled=function(a,b,c) BACK=c end,dwriteDrawTextClipped=function(s,z,a,b) D[#D+1]={s=s,z=z,w=b.x-a.x,h=b.y-a.y,x2=b.x,y2=b.y} end,
    drawImage=function(...) I={...} end}'''); L.execute(src[f]); return L
def show(speed,gear,store,night=0,t=2.0):
    L=make("display.lua"); g=L.globals(); g.car.speedKmh=speed; g.car.gear=gear; g.SIM.lightSuggestion=night
    for k,v in store.items(): g.S[".sakura."+k]=v
    for _ in range(int(t*30)): L.execute("D={}"); g.script.update(1/30)
    d=list(g.D.values()); ok("  font stack balanced",g.depth==0)
    over=[(x.s,round(len(x.s)*x.z*.55),x.w) for x in d if len(x.s)*x.z*.55>x.w+1 or x.x2>768 or x.y2>520]; ok("  text fits",not over,over or ""); return [x.s for x in d],g.BACK.b
for name,a,want in(("drive",(59.55,1,{"power":982.,"amps":7.58,"level":0.}),("37.0","980 W","7.6 A","REGEN 0%","D")),
  ("stored as strings",(59.55,1,{"power":"982.0","amps":"7.58","level":"0"}),("980 W","7.6 A")),
  ("regen",(64.4,1,{"power":-5184.,"amps":-40.,"level":1.}),("40.0","-5180 W","-40.0 A","REGEN 100%","D")),
  ("reverse",(-5.,-1,{"power":120.,"amps":.9,"level":0.}),("3.1","R")),("neutral, tiny negative",(0.,0,{"power":-1.,"amps":-.01,"level":0.}),("0.0","0 W","0.0 A","N")),
  ("missing",(10.,1,{}),("6.2","-- W","-- A","REGEN --%")),("top speed",(170.,1,{"power":5000.,"amps":45.,"level":0.}),("105.6","5000 W"))):
    s,b=show(*a); ok(name,all(w in s for w in want),s)
ok("dimmer at night",show(0,1,{},1,8)[1]<.4*show(0,1,{},0,8)[1])
L=make("display.lua"); g=L.globals(); seen=[]
for i in range(60): g.car.speedKmh=i; L.execute("D={}"); g.script.update(1/60); seen.append([x.s for x in g.D.values()][3])
ok("5-10 number updates a second",5<=len(set(seen))<=10,len(set(seen)))
L=make("monitor.lua"); g=L.globals(); g.script.update(1/60); i=list(g.I.values()); ini=open(H+"ext_config.ini").read()
ok("monitor mirrored",(i[4].x,i[4].y,i[5].x,i[5].y)==(1,0,0,1)); ok("camera texture is defined",i[0].split("::")[1] in re.findall(r"DYNAMIC_TEXTURE_ID = (\S+)",ini),i[0])
if len(sys.argv)>1:
    lib=open(sys.argv[1]+"/extension/internal/lua-sdk/ac_car_scriptable_display/lib.lua",encoding="utf8").read()
    for f,s in src.items():
        for n in sorted(set(re.findall(r"\b((?:ac|ui)\.[a-z]\w*|math\.applyLag)\(",s))): ok(f"{f} {n}",f"function {n}(" in lib)
    def cls(n): return re.search(r"---@class "+re.escape(n)+r"\b.*?\n(.*?)(?=---@class |\Z)",lib,re.S)
    for n,c in(("speedKmh","ac.StateCar"),("gear","ac.StateCar"),("lightSuggestion","ac.StateSim")): m=cls(c); ok(f"{c}.{n}",bool(m) and f"---@field {n} " in m[1])
print("ALL PASS" if not bad else f"{bad} FAILED")
