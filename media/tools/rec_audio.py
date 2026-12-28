"""rec_audio.py <pid> <out.wav>: records the sound of that one program only, until a line arrives on stdin"""
import sys,time,wave,numpy as np,proctap,json
L=[]; t=[]
def on(b,*a): t.append(time.time()); L.append(b)
c=proctap.ProcessAudioCapture(int(sys.argv[1]),on_data=on); c.start(); sys.stdin.readline(); c.stop()
x=np.frombuffer(b"".join(L),"<f4"); w=wave.open(sys.argv[2],"wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(48000); w.writeframes((np.clip(x,-1,1)*32767).astype("<i2").tobytes()); w.close()
first=t[0]-len(L[0])/8/48000 if t else None; json.dump(dict(audio_t0=first,seconds=len(x)/2/48000,wall=t[-1]-first if t else 0,peak=float(abs(x).max()) if len(x) else 0),open(sys.argv[2]+".json","w"))
