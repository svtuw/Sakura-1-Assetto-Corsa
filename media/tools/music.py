"""Original backing track, all synthesised here. The melody is the traditional 'Sakura Sakura' (public domain). track(bpm,bars,arr) -> stereo float array at 48 kHz"""
import numpy as np
from scipy.signal import butter,sosfilt,fftconvolve
SR=48000; rng=np.random.default_rng(86)
def lp(x,f,o=2): return sosfilt(butter(o,f,"low",fs=SR,output="sos"),x)
def hp(x,f,o=2): return sosfilt(butter(o,f,"high",fs=SR,output="sos"),x)
def hz(m): return 440*2**((m-69)/12)
def koto(m,d=1.6,g=1.):
    f=hz(m); n=int(SR/f); N=int(d*SR); b=rng.uniform(-1,1,n); b=b-np.roll(b,max(1,n//7)); out=np.zeros(N); buf=b.copy()
    for i in range(0,N,n): k=min(n,N-i); out[i:i+k]=buf[:k]; buf=.996*(.55*buf+.45*np.roll(buf,1))
    return g*out*np.exp(-np.arange(N)/SR*2.2)*.6
def kick(): t=np.arange(int(.32*SR))/SR; return np.sin(2*np.pi*(48*t+11*(1-np.exp(-t*32))))*np.exp(-t*11)
def clap(): t=np.arange(int(.22*SR))/SR; return hp(lp(rng.normal(size=t.size),7000),900)*(np.exp(-t*24)+.5*np.exp(-abs(t-.012)*300))*.5
def hat(o=0): t=np.arange(int((.16 if o else .05)*SR))/SR; return hp(rng.normal(size=t.size),8000)*np.exp(-t*(22 if o else 90))*.22
def bass(m,d): t=np.arange(int(d*SR))/SR; f=hz(m); x=np.sin(2*np.pi*f*t)+.35*np.sign(np.sin(2*np.pi*f*t)); return lp(x,500)*np.minimum(1,t*200)*np.minimum(1,(d-t)*60)*.42
def pad(ms,d):
    t=np.arange(int(d*SR))/SR; x=sum(np.sin(2*np.pi*hz(m)*k*t*(1+e))/k for m in ms for k in(1,2,3) for e in(-.002,.002)); return lp(x,1400)*np.minimum(1,t*3)*np.minimum(1,(d-t)*3)*.03
# quarter notes, None = hold
MEL=[69,69,71,None, 69,69,71,None, 69,71,72,71, 69,(71,69),65,None, 64,60,64,65, 64,(64,60),59,None, 69,71,72,71, 69,(71,69),65,None]
CH=[(45,(57,60,64)),(45,(57,60,64)),(41,(57,60,65)),(41,(53,57,60)),(48,(55,60,64)),(40,(52,56,59)),(41,(57,60,65)),(45,(57,60,64))]
def track(bpm,bars,level):
    """level(bar) -> set of parts out of 'k' kick 'c' clap 'h' hats 'b' bass 'm' melody 'p' pad"""
    q=60/bpm; N=int((bars*4*q+3)*SR); dry,wet,low=np.zeros(N),np.zeros(N),np.zeros(N)
    def put(a,x,t,g=1.): i=int(t*SR); k=min(len(x),N-i); a[i:i+k]+=g*x[:k]
    duck=np.ones(N); K,C,H,O=kick(),clap(),hat(),hat(1)
    for b in range(bars):
        L=level(b); t0=b*4*q; root,ch=CH[b%8]
        for i in range(4):
            if "k" in L: put(dry,K,t0+i*q,.95); j=int((t0+i*q)*SR); w=int(.24*SR); duck[j:j+w]=np.minimum(duck[j:j+w],np.linspace(.25,1,w)[:len(duck[j:j+w])])
            if "c" in L and i%2: put(dry,C,t0+i*q,.8)
            if "h" in L: put(dry,O,t0+(i+.5)*q,.8); [put(dry,H,t0+(i+e)*q,.8) for e in(.25,.75)]
            if "b" in L: [put(low,bass(root-12*(root>43)+(12 if e>.6 else 0),q*.4),t0+(i+e)*q) for e in(.5,.75)]
            if "m" in L:
                m=MEL[(b%8)*4+i]
                if m: [put(wet,koto(n_)+.35*koto(n_+12),t0+(i+z*.5)*q,.8) for z,n_ in enumerate(m if isinstance(m,tuple) else (m,))]
        if "p" in L: put(low,pad(ch,4*q),t0)
    ir=lambda: rng.normal(size=int(1.6*SR))*np.exp(-np.arange(int(1.6*SR))/SR*4.2)
    out=[]
    for s in(0,1): r=hp(fftconvolve(wet+.12*dry,ir())[:N],250)*.018; out.append(dry+low*duck+wet*.75+r)
    x=np.stack(out,1); return np.tanh(x*.9)*.8
if __name__=="__main__":
    import wave,sys; x=track(120,8,lambda b:"mp" if b<2 else "kchbmp"); w=wave.open(sys.argv[1],"wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x*32767).astype("<i2").tobytes()); print(x.shape,abs(x).max(),np.sqrt((x**2).mean()))
