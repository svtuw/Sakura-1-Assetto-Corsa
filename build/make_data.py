"""Writes the AC data folder for the UW solar car. Every ESTIMATE is marked; change it here and re-run."""
import sys,os,math
out=sys.argv[1]; os.makedirs(out,exist_ok=True)
g=9.81; L=3.282; TRACK=0.821; R=0.278; RT=0.06      # CAD; RT = spacing of the two half-wheels that stand in for the single rear
# design review component table: name,mass,x aft of front axle,z height, own size (l,w,h)
T=[("driver",80,.267,.381,(1.2,.4,.6)),("battery",40,.662,.190,(.42,.61,.09)),("array",40,2.179,.630,(4.3,1.4,.02)),
("FL",7,0,.275,(.5,.1,.5)),("FR",7,0,.275,(.5,.1,.5)),("rear wheel",17,3.282,.275,(.5,.1,.5)),("chassis",23,.378,.288,(3.8,1.1,.5)),
("cage",6,.681,.732,(.6,.5,.5)),("aerobody",18,1.927,.445,(5.8,1.4,.5)),
("extra",50,.750,.190,(1.5,.8,.15))]               # ESTIMATE of position: user says mostly low in chassis
Y={"FL":TRACK/2,"FR":-TRACK/2}
M=sum(t[1] for t in T); a=sum(t[1]*t[2] for t in T)/M; h=sum(t[1]*t[3] for t in T)/M; fw=1-a/L
Ip=Iy=Ir=0
for n,m,x,z,(l,w,hh) in T:
    dx,dz,dy=x-a,z-h,Y.get(n,0)
    Ip+=m*(dx*dx+dz*dz+(l*l+hh*hh)/12); Iy+=m*(dx*dx+dy*dy+(l*l+w*w)/12); Ir+=m*(dy*dy+dz*dz+(w*w+hh*hh)/12)
# AC treats hubs as separate bodies, so mass, balance, CG height and inertia of the body are worked out without them.
HF=float(os.environ.get("HF",9)); HR=float(os.environ.get("HR",8.5))      # kg per hub; rear is half of one 17 kg wheel
MB=M-2*HF-2*HR; ab=(M*a-2*HR*L)/MB; hb=(M*h-2*(HF+HR)*R)/MB; fb=1-ab/L     # body only
for m,x,y in((HF,0,TRACK/2),(HF,0,-TRACK/2),(HR,L,RT/2),(HR,L,-RT/2),(MB,ab,0)):
    z=(hb if m is MB else R)-h; Ip-=m*((x-a)**2+z*z); Iy-=m*((x-a)**2+y*y); Ir-=m*(y*y+z*z)
print(f"body {MB:.0f} kg, CG {ab:.3f} m behind front axle, {hb:.3f} m high; body inertia pitch {Ip:.0f} yaw {Iy:.0f} roll {Ir:.0f}")
k=6/MB; bw,bh,bl=[math.sqrt(max(v,.04)) for v in(k*(Iy+Ir-Ip),k*(Ip+Ir-Iy),k*(Ip+Iy-Ir))]
KF,KR=35000,8000                                    # N/m wheel rates, ESTIMATE (~3 Hz front, ~2.5 Hz rear)
sf=M*fw/2-HF; sr=M*(1-fw)/2-HR                   # sprung kg per wheel
cf=2*math.sqrt(KF*sf); cr=2*math.sqrt(KR*sr)
tip=(TRACK/2)*(L-a)/math.hypot(L,TRACK/2)/h
print(f"mass {M} kg  CG {a:.3f} m behind front axle, {h:.3f} m high  front {fw*100:.1f}%  rigid tip limit {tip:.2f} g")
print(f"inertia pitch {Ip:.0f} yaw {Iy:.0f} roll {Ir:.0f} kgm2 -> box {bw:.2f},{bh:.2f},{bl:.2f}")
print(f"static load front wheel {M*fw/2*g:.0f} N, rear wheel {M*(1-fw)*g:.0f} N")
def W(n,s): open(os.path.join(out,n),"w",newline="\r\n").write(s.strip()+"\n")
W("car.ini",f"""
[HEADER]
VERSION=extended-2
[INFO]
SCREEN_NAME=UW Solar Sakura #86
SHORT_NAME=Sakura
[BASIC]
GRAPHICS_OFFSET=0,{-hb:.4f},{-(L/2-ab):.4f}	; model origin = ground, mid wheelbase
GRAPHICS_PITCH_ROTATION=0
TOTALMASS={M}	; loaded with driver (user)
INERTIA={bw:.3f},{bh:.3f},{bl:.3f}	; from component table
[GRAPHICS]
DRIVEREYES=0,0.775,1.01	; middle of the driver's head (CAD)
ONBOARD_EXPOSURE=22
OUTBOARD_EXPOSURE=30
ON_BOARD_PITCH_ANGLE=-4
MIRROR_POSITION=0,0.95,1.2
BUMPER_CAMERA_POS=0,0.35,2.8
BONNET_CAMERA_POS=0,0.75,1.9
USE_ANIMATED_SUSPENSIONS=0
VIRTUAL_MIRROR_ENABLED=1
SHAKE_MUL=1
FUEL_LIGHT_MIN_LITERS=0
BONNET_CAMERA_PITCH=0
BUMPER_CAMERA_PITCH=0
[CONTROLS]
FFMULT=6.0	; light car, ESTIMATE, tune to taste
STEER_ASSIST=1
STEER_LOCK=270	; 1.5 turns lock to lock (VDR)
STEER_RATIO=10.8	; 270 deg wheel / 25 deg road wheel (CAD)
LINEAR_STEER_ROD_RATIO=0.0018	; 45 mm rack travel = 25 deg with the CAD steering arm
[FUEL]
CONSUMPTION=0
FUEL=1
MAX_FUEL=1
[FUELTANK]
POSITION=0,0,0
[RIDE]
PICKUP_FRONT_HEIGHT={0.11-hb:.3f}
PICKUP_REAR_HEIGHT={0.11-hb:.3f}
[PIT_STOP]
TYRE_CHANGE_TIME_SEC=10
FUEL_LITER_TIME_SEC=0.6
BODY_REPAIR_TIME_SEC=20
ENGINE_REPAIR_TIME_SEC=2
SUSP_REPAIR_TIME_SEC=30
""")
W("suspensions.ini",f"""
[HEADER]
VERSION=4
[BASIC]
WHEELBASE={L}	; CAD
CG_LOCATION={fb:.4f}	; body only, the hubs bring the whole car to {fw:.3f}
[ARB]
FRONT=0
REAR=0
[FRONT]
TYPE=DWB	; ball joints and steering arm from Front Suspension Assembly V2.STEP: 9.9 deg KPI, 11.7 deg caster, 57 mm trail
BASEY={R-hb:.4f}
TRACK={TRACK}
ROD_LENGTH={sf*g/KF:.4f}
HUB_MASS={HF}
WBCAR_TOP_FRONT=0.1805,0.2360,0.0630
WBCAR_TOP_REAR=0.1805,0.2360,-0.0640
WBTYRE_TOP=0.0905,0.2360,-0.0490
WBCAR_BOTTOM_FRONT=0.2048,-0.1466,0.1330
WBCAR_BOTTOM_REAR=0.2048,-0.1466,-0.1150
WBTYRE_BOTTOM=0.0238,-0.1466,0.0300
WBCAR_STEER=0.1600,0.2150,0.0620	; inner end chosen for least bump steer, rack height not in CAD
WBTYRE_STEER=0.0666,0.2140,0.0620
TOE_OUT=0
STATIC_CAMBER=0
SPRING_RATE={KF}	; ESTIMATE, coilover not in CAD
PROGRESSIVE_SPRING_RATE=0
BUMP_STOP_RATE=60000
BUMPSTOP_UP=0.05
BUMPSTOP_DN=0.05
PACKER_RANGE=0.12
DAMP_BUMP={.30*cf:.0f}	; ESTIMATE
DAMP_FAST_BUMP={.2*cf:.0f}
DAMP_FAST_BUMPTHRESHOLD=0.1
DAMP_REBOUND={.5*cf:.0f}
DAMP_FAST_REBOUND={.33*cf:.0f}
DAMP_FAST_REBOUNDTHRESHOLD=0.1
[REAR]
TYPE=DWB	; two half-wheels {RT*1000:.0f} mm apart = one real wheel; long level arms copy a trailing arm (no camber or toe change)
BASEY={R-hb:.4f}
TRACK={RT}
ROD_LENGTH={sr*g/KR:.4f}
HUB_MASS={HR}
WBCAR_TOP_FRONT=0.40,0.10,0.15
WBCAR_TOP_REAR=0.40,0.10,-0.15
WBTYRE_TOP=0,0.10,0
WBCAR_BOTTOM_FRONT=0.40,-0.10,0.15
WBCAR_BOTTOM_REAR=0.40,-0.10,-0.15
WBTYRE_BOTTOM=0,-0.10,0
WBCAR_STEER=0.40,0,-0.12
WBTYRE_STEER=0,0,-0.12
TOE_OUT=0
STATIC_CAMBER=0
SPRING_RATE={KR}	; ESTIMATE, half of the total
PROGRESSIVE_SPRING_RATE=0
BUMP_STOP_RATE=30000
BUMPSTOP_UP=0.05
BUMPSTOP_DN=0.05
PACKER_RANGE=0.12
DAMP_BUMP={.30*cr:.0f}
DAMP_FAST_BUMP={.2*cr:.0f}
DAMP_FAST_BUMPTHRESHOLD=0.1
DAMP_REBOUND={.5*cr:.0f}
DAMP_FAST_REBOUND={.33*cr:.0f}
DAMP_FAST_REBOUNDTHRESHOLD=0.1
[GRAPHICS_OFFSETS]
WHEEL_LF=0
SUSP_LF=0
WHEEL_RF=0
SUSP_RF=0
WHEEL_LR=0
SUSP_LR=0
WHEEL_RR=0
SUSP_RR=0
[DAMAGE]
MIN_VELOCITY=40
GAIN=0.0002
MAX_DAMAGE=0.05
DEBUG_LOG=0
""")
def tyre(sec,fz,inertia,rate):
    return f"""
[{sec}]
NAME=Bridgestone Enliten
SHORT_NAME=EN
WIDTH=0.063
RADIUS={R}
RIM_RADIUS=0.190
ANGULAR_INERTIA={inertia}
DAMP=400
RATE={rate}	; ESTIMATE
DY0=0.80
DY1=0
DX0=0.80
DX1=0
WEAR_CURVE=wear.lut
SPEED_SENSITIVITY=0.002
RELAXATION_LENGTH=0.12
ROLLING_RESISTANCE_0=4.7	; 0.0045-0.005 (VDR)
ROLLING_RESISTANCE_1=0.0001
ROLLING_RESISTANCE_SLIP=4000
FLEX=0.0008
CAMBER_GAIN=0.10
DCAMBER_0=0.8
DCAMBER_1=-10
FRICTION_LIMIT_ANGLE=8	; ESTIMATE
XMU=0.25
PRESSURE_STATIC=26	; real 113 psi (VDR) is unstable in AC; stiffness is set by RATE instead
PRESSURE_SPRING_GAIN=0
PRESSURE_FLEX_GAIN=0.1
PRESSURE_RR_GAIN=0.1
PRESSURE_D_GAIN=0.0005
PRESSURE_IDEAL=26
FZ0={fz}
LS_EXPY=0.92
LS_EXPX=0.94
DX_REF=0.80	; design review grip value, NOT measured
DY_REF=0.80
FLEX_GAIN=0.03
FALLOFF_LEVEL=0.85
FALLOFF_SPEED=3
CX_MULT=1.0
RADIUS_ANGULAR_K=0
BRAKE_DX_MOD=0.02
"""
th="\n".join(f"""[THERMAL_{s}]
SURFACE_TRANSFER=0.015
PATCH_TRANSFER=0.00027
CORE_TRANSFER=0.0003
INTERNAL_CORE_TRANSFER=0.003
FRICTION_K=0.03
ROLLING_K=0.12
PERFORMANCE_CURVE=temp.lut
GRAIN_GAMMA=1
GRAIN_GAIN=0
BLISTER_GAMMA=1
BLISTER_GAIN=0
COOL_FACTOR=1.8
SURFACE_ROLLING_K=0.8""" for s in("FRONT","REAR"))
W("tyres.ini","[HEADER]\nVERSION=10\n[VIRTUALKM]\nUSE_LOAD=1\n[COMPOUND_DEFAULT]\nINDEX=0\n"+tyre("FRONT",1000,0.22,150000)+tyre("REAR",410,0.35,75000)+th)
W("wear.lut","0|100\n1000|99"); W("temp.lut","-20|1\n0|1\n60|1\n120|0.95")
W("brakes.ini","""
[HEADER]
VERSION=1
[DATA]
MAX_TORQUE=315	; per wheel. Sized so the front locks just before the rear (VDR), pedal ratio unknown
FRONT_SHARE=0.84	; rear value is split over the two half-wheels
HANDBRAKE_TORQUE=40
COCKPIT_ADJUSTABLE=0
ADJUST_STEP=0.5
""")
W("drivetrain.ini","""
[HEADER]
VERSION=3
[TRACTION]
TYPE=RWD
[GEARS]
COUNT=1
GEAR_R=-1
GEAR_1=1
FINAL=1
[DIFFERENTIAL]
POWER=0	; the script gives both half-wheels the same torque, no lock needed
COAST=0
PRELOAD=0
[GEARBOX]
CHANGE_UP_TIME=50
CHANGE_DN_TIME=50
AUTO_CUTOFF_TIME=0
SUPPORTS_SHIFTER=1
VALID_SHIFT_RPM_WINDOW=50000
CONTROLS_WINDOW_GAIN=0
INERTIA=0.01
[CLUTCH]
MAX_TORQUE=300
[AUTOCLUTCH]
UPSHIFT_PROFILE=NONE
DOWNSHIFT_PROFILE=NONE
USE_ON_CHANGES=0
MIN_RPM=1
MAX_RPM=2
FORCED_ON=0
[AUTOBLIP]
ELECTRONIC=0
POINT_0=1
POINT_1=2
POINT_2=3
LEVEL=0
[DAMAGE]
RPM_WINDOW_K=0
[AUTO_SHIFTER]
UP=50000
DOWN=-1
SLIP_THRESHOLD=1
GAS_CUTOFF_TIME=0
""")
W("engine.ini","""
[HEADER]
VERSION=1
POWER_CURVE=power.lut	; display only, script.lua drives the wheels
COAST_CURVE=FROM_COAST_REF
[ENGINE_DATA]
ALTITUDE_SENSITIVITY=0
INERTIA=0.01
LIMITER=0
LIMITER_HZ=30
MINIMUM=0
[COAST_REF]
RPM=1200
TORQUE=0
NON_LINEARITY=0
[COAST_DATA]
COAST0=0
COAST1=0
COAST=0
[DAMAGE]
RPM_THRESHOLD=50000
RPM_DAMAGE_K=0
""")
W("power.lut","0|110\n300|109\n400|94\n500|80\n600|69\n700|61\n800|54\n900|49\n1000|41\n1100|24\n1190|0\n3000|0")
wing="\n".join(f"ZONE_{z}_C{c}=0" for z in("FRONT","REAR","LEFT","RIGHT") for c in"LD")
W("aero.ini",f"""
[HEADER]
VERSION=2
[WING_0]
NAME=BODY
CHORD=1
SPAN=1
POSITION=0,{.45-hb:.3f},{(ab-a):.3f}
LUT_AOA_CL=cl.lut
LUT_GH_CL=
CL_GAIN=0
LUT_AOA_CD=cda.lut
LUT_GH_CD=
CD_GAIN=1
ANGLE=0
{wing}
""")
W("cl.lut","-90|0\n90|0"); W("cda.lut","-90|1.5\n-15|0.25\n0|0.14\n15|0.25\n90|1.5")   # CdA 0.14 m2 ESTIMATE
W("electronics.ini","\n".join(f"[{n}]\nSLIP_RATIO_LIMIT=0.1\nCURVE=\nPRESENT=0\nACTIVE=0\nRATE_HZ=100\nMIN_SPEED_KMH=10" for n in("ABS","TRACTION_CONTROL")))
W("colliders.ini",f"[COLLIDER_0]\nCENTRE=0,{.13-hb:.3f},{(ab-a):.3f}\nSIZE=0.8,0.03,3.4\nGROUND_ENABLE=1")
W("lods.ini","[COCKPIT_HR]\nDISTANCE_SWITCH=7000\n[LOD_0]\nFILE=uw_sakura_2026.kn5\nIN=0\nOUT=2000")
W("damage.ini","[SCRATCHES]\nMAX_SPEED=20\nMIN_SPEED=0\n[OSCILLATIONS]\nENABLED=0\n"+"\n".join(f"[DAMAGE_GLASS_{s}]\nMIN_SPEED=500\nFULL_SPEED=900" for s in("FRONT","REAR","LEFT","RIGHT","CENTER"))+"\n[DAMAGE]\nINITIAL_LEVEL=0")
W("ambient_shadows.ini","[SETTINGS]\nWIDTH=0.75\nLENGTH=2.9")
# computer drivers only pull away once the rpm in neutral passes UP, so it must be below the motor's top speed
W("ai.ini","[HEADER]\nVERSION=3\n[GEARS]\nUP=600\nDOWN=-1\nSLIP_THRESHOLD=1\nGAS_CUTOFF_TIME=0\n[PEDALS]\nGASGAIN=2\nBRAKE_HINT=0.7\nTRAIL_HINT=0.2\n[STEER]\nSTEER_GAIN=1.5\n[LOOKAHEAD]\nBASE=15\nGAS_BRAKE_LOOKAHEAD=10\n[ULTRA_GRIP]\nVALUE=1.0\n[PHYSICS_HINTS]\nAERO_HINT=1")
W("driver3d.ini","[MODEL]\nNAME=uw_sakura_driver\nPOSITION=0,0,0\n[STEER_ANIMATION]\nNAME=steer.ksanim\nLOCK=360\n[SHIFT_ANIMATION]\nBLEND_TIME=100\nPOSITIVE_TIME=300\nSTATIC_TIME=100\nNEGATIVE_TIME=300\nPRELOAD_RPM=50000\nINVERT_SHIFTING_HANDS=0\n"+"\n".join(f"[HIDE_OBJECT_{i}]\nNAME=DRIVER:{n}" for i,n in enumerate(("HELMET","GEO_Driver_FACE","suit"))))      # cockpit view: only arms and hands are drawn
def cam(i,p,f,s): 
    n=math.sqrt(sum(x*x for x in f)); f=[x/n for x in f]; hz=math.hypot(f[0],f[2]); u=[-f[1]*f[0]/hz,hz,-f[1]*f[2]/hz]
    return f"[CAMERA_{i}]\nPOSITION={p[0]},{p[1]},{p[2]}\nFORWARD={f[0]:.5f},{f[1]:.5f},{f[2]:.5f}\nUP={u[0]:.5f},{u[1]:.5f},{u[2]:.5f}\nFOV=60\nEXPOSURE=28\nEXTERNAL_SOUND={s}"
W("cameras.ini","\n".join([cam(0,(0,1.35,0),(0,-.2,1),1),cam(1,(1.4,.6,.6),(-.35,-.15,1),1),cam(2,(-1.1,.5,-2.6),(.4,-.1,1),1),cam(3,(0,1.3,2.6),(0,-.25,-1),1),cam(4,(0,.9,1.2),(0,-.1,1),0),cam(5,(1.6,.5,-.9),(-.5,-.1,-1),1)]))
W("dash_cam.ini","[DASH_CAM]\nPOS=0,0.9,1.4"); W("fuel_cons.ini","[FUEL_EVAL]\nKM_PER_LITER=1000")
W("sounds.ini","[SKIDS]\nENTRY_POINT=0.4\nMIX_VOLUME=0.7\nPITCH_BASE=0.6\nPITCH_GAIN=0.14\n[WIND]\nSPEED_GAIN_0=0\nSPEED_GAIN_1=0.00015\nVOLUME_GAIN=0.6\nPITCH_REFERENCE=60\nPITCH_GAIN=0.3\n[TYRE_ROLLING]\nSPEED_GAIN_0=0.001\nSPEED_GAIN_1=0.00006\nVOLUME_GAIN=0.6\nPITCH_REFERENCE=55\nPITCH_GAIN=0.2\n[BACKFIRE]\nMAXGAS=0\nMINRPM=90000\nMAXRPM=120000\nTRIGGERGAS=1\nVOLUME_IN=0\nVOLUME_OUT=0\nVOLUME_SCALE_OUT=1\n[BODY_WORK]\nMIN=0.15\nGAIN=0.9\n[ENGINE]\nPOSITION=rear")
def st(n,tab,name,lo,hi,s,x,y,h): return f"[{n}]\nSHOW_CLICKS=0\nTAB={tab}\nNAME={name}\nMIN={lo}\nMAX={hi}\nSTEP={s}\nPOS_X={x}\nPOS_Y={y}\nHELP={h}"
# setup.ini spring rates are in N/mm, NOT N/m: AC multiplies them by 1000. Wrong units here made the car explode.
W("setup.ini","[DISPLAY_METHOD]\nSHOW_CLICKS=0\n"+"\n".join([st("PRESSURE_"+w,"TYRES","Pressure "+w,20,32,1,i%2,2+i//2*2,f"HELP_{w}_PRESSURE") for i,w in enumerate(("LF","RF","LR","RR"))]+[st("SPRING_RATE_"+w,"SUSPENSION","Wheel rate "+w,*( (15,70,1) if w[1]=="F" else (4,16,1)),i%2,2+i//2*2,"HELP_SPRING") for i,w in enumerate(("LF","RF","LR","RR"))]))
W("analog_instruments.ini",""); W("digital_instruments.ini",""); W("mirrors.ini",""); W("lights.ini","[HEADER]\nVERSION=2\n[BRAKE_0]\nNAME=BRAKE_LIGHTS\nCOLOR=350,8,4"); W("blurred_objects.ini",""); W("flames.ini","[HEADER]\nEDIT_MODE=0\nINTENSITY=0"); W("drs.ini",""); W("proview_nodes.ini","[NODES]"); W("wing_animations.ini","")
