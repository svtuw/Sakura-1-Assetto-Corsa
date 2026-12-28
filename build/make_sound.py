"""Synthesises the car's sound loops. Usage: make_sound.py <outdir>
Everything is built from whole cycles per loop, so the loops repeat without a seam. Playback pitch and volume are set in ext/audio.lua."""
import sys,os,wave,numpy as np
SR=48000; R=np.random.default_rng(86)
REF_KMH=32; WHEEL_R=.278; POLE_PAIRS=16          # pole pairs ASSUMED for the hub motor
FE=REF_KMH/3.6/WHEEL_R/(2*np.pi)*POLE_PAIRS      # electrical frequency at the reference speed (81 Hz)
def noise(sec,gain):
    """periodic noise with the given amplitude over frequency"""
    n=int(sec*SR); f=np.fft.rfftfreq(n,1/SR); s=gain(np.maximum(f,1))*np.exp(2j*np.pi*R.random(len(f))); s[0]=0; s[-1]=0; x=np.fft.irfft(s,n); return x/x.std()
def bell(f,c,w): return 1/(1+((f/c-c/f)*c/w)**2)  # resonance at c Hz, about w Hz wide
def slow(sec,depth,top):
    """slow periodic level variation around 1"""
    return 1+depth*np.clip(noise(sec,lambda f:(f<top)*1.),-2.5,2.5)/2.5
def motor(sec=4):
    n=int(sec*SR); t=np.arange(n)/SR; x=np.zeros(n)
    for order,a in((1,.05),(2,.07),(3,.16),(6,1.),(12,.42),(18,.17),(24,.07),(36,.03)):
        for det,b in((0,1),(-1,.22),(1,.22),(2,.10)):                       # close partials: slight beating, like real windings
            f=round((order*FE+det*(.5+order/24))*sec)/sec; x+=a*b*np.sin(2*np.pi*f*t+R.uniform(0,2*np.pi))
    x*=slow(sec,.10,7)
    air=noise(sec,lambda f:bell(f,6*FE,90)+.5*bell(f,12*FE,160)+.05*(f>300)*(f<5000)); return x/x.std()+.10*air
def road_low(sec=8):
    def g(f): return (f/45)**2/(1+(f/45)**2)*(1/(1+(f/260)**2.2))*(.35+1.5*bell(f,62,22)+1.7*bell(f,96,18)+1.2*bell(f,148,26)+1.0*bell(f,214,30)+.7*bell(f,335,50)+.4*bell(f,520,90))*(f>24)
    return noise(sec,g)*slow(sec,.35,5)
def road_high(sec=8):
    x=noise(sec,lambda f:(f/500)/(1+(f/500)**2)**.5*1/(1+(f/2600)**2.4)*(1+.9*bell(f,950,420)+.5*bell(f,1900,900)))
    n=int(sec*SR); k=np.zeros(n); i=R.integers(0,n,int(260*sec)); k[i]=R.normal(size=len(i))*R.exponential(1,len(i))    # stones and coarse texture
    f=np.fft.rfftfreq(n,1/SR); f[0]=1; g=np.fft.irfft(np.fft.rfft(k)*(bell(f,1300,700)+.6*bell(f,3100,1500)),n); return x*slow(sec,.18,12)+.45*g/g.std()
def rattle(sec=6):
    """loose panels and fasteners: short ringing ticks in irregular groups"""
    n=int(sec*SR); x=np.zeros(n); t=np.arange(int(.05*SR))/SR
    for g in range(int(5*sec)):
        s=R.uniform(0,n)
        for j in range(R.integers(1,5)):
            f=R.choice([410,730,1180,1750,2600])*R.uniform(.96,1.04); a=R.exponential(.6); e=a*np.exp(-t*R.uniform(70,160))*np.sin(2*np.pi*f*t)*(1-np.exp(-t*3000)); x[(int(s+j*R.uniform(.02,.05)*SR)+np.arange(len(t)))%n]+=e
    return x/x.std()
def save(path,x,rms):
    x=x-x.mean(); x*=10**(rms/20)/x.std(); lim=10**(-1.5/20); x=np.where(np.abs(x)>.6*lim,np.sign(x)*lim*(.6+.4*np.tanh((np.abs(x)/lim-.6)/.4)),x)   # soft limit
    with wave.open(path,"wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x*32767).round().astype("<i2").tobytes())
def main(out):
    os.makedirs(out,exist_ok=True)
    for name,fn,rms in(("motor_whir",motor,-14),("road_low",road_low,-13),("road_high",road_high,-15),("rattle",rattle,-22)): save(f"{out}/{name}.wav",fn(),rms)
if __name__=="__main__": main(sys.argv[1])
