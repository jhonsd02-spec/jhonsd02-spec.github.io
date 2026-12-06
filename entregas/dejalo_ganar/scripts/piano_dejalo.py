# Piano triste en La menor (Am-F-C-G) con cuerdas que crecen al final. Uso: python piano_dejalo.py salida.wav [duracion]
import sys, numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile
SR=44100; DUR=float(sys.argv[2]) if len(sys.argv)>2 else 52
n=int(SR*DUR); L=np.zeros(n); R=np.zeros(n); P=np.zeros(n)
NOTES={'C':0,'C#':1,'D':2,'D#':3,'E':4,'F':5,'F#':6,'G':7,'G#':8,'A':9,'A#':10,'B':11}
def hz(s):
    nm=s[:-1]; o=int(s[-1]); return 440*2**((NOTES[nm]+12*(o+1)-69)/12)
def piano(f,d,v):
    t=np.arange(int(SR*d))/SR
    env=np.exp(-t*(1.6+f/900))*(1-np.exp(-t*400))
    w=sum(a*np.sin(2*np.pi*f*k*t*(1+0.0004*k*k))*np.exp(-t*k*0.5) for k,a in [(1,1),(2,.45),(3,.22),(4,.12),(5,.06)])
    return w*env*v
def pad(fs,d,v):
    t=np.arange(int(SR*d))/SR
    env=np.minimum(1,t/1.8)*np.minimum(1,(d-t)/1.5).clip(0)
    w=sum(np.sin(2*np.pi*f*t+np.sin(2*np.pi*5*t)*0.002*f)+0.3*np.sin(2*np.pi*2*f*t) for f in fs)
    return w*env*v/len(fs)
def put(buf,x,t0):
    i=int(t0*SR); j=min(n,i+len(x))
    if i<n: buf[i:j]+=x[:j-i]
beat=60/66; bar=beat*4
chords=[('A2',['A3','C4','E4']),('F2',['F3','A3','C4']),('C3',['C4','E4','G4']),('G2',['G3','B3','D4'])]
mel=[[('E5',0,2),('C5',2,1),('B4',3,1)],[('A4',0,3),('C5',3,1)],[('G4',0,2),('E5',2,2)],[('D5',0,3),('B4',3,1)],
     [('E5',0,1.5),('A5',1.5,1.5),('G5',3,1)],[('F5',0,2),('E5',2,1),('C5',3,1)],[('E5',0,2),('G5',2,2)],[('D5',0,4)]]
nb=int(DUR/bar)+1
for b in range(nb):
    t0=b*bar; bass,ch=chords[b%4]
    put(L,piano(hz(bass)/1,4,.28),t0)
    for k,idx in enumerate([0,1,2,1,0,1,2,1]):
        put(L,piano(hz(ch[idx]),2.2,.10),t0+k*beat/2)
    if b>=1:
        for nt,s,d in mel[(b-1)%8]:
            put(R,piano(hz(nt),d*beat+1.4,.26),t0+s*beat)
    grow=0 if b<3 else min(1,(b-2)/5)
    if grow: put(P,pad([hz(bass)*2]+[hz(c) for c in ch],bar+1.6,.5*grow),t0)
mix=sosfilt(butter(2,5000,'low',fs=SR,output='sos'),L+R)
def rev(x,sec,wet,seed):
    rng=np.random.default_rng(seed); t=np.arange(int(SR*sec))/SR
    ir=rng.standard_normal(len(t))*np.exp(-t*6.9/sec); ir/=np.sqrt((ir**2).sum())
    return x*(1-wet)+fftconvolve(x,ir)[:len(x)]*wet*1.4
st=np.stack([rev(mix,3.2,.4,1)+rev(P,4,.5,3),rev(mix,3.2,.4,2)+rev(P,4,.5,4)],1)
fade=np.ones(n); fl=int(SR*3); fade[-fl:]=np.linspace(1,0,fl); fade[:int(SR*.3)]=np.linspace(0,1,int(SR*.3))
st*=fade[:,None]; st=sosfilt(butter(2,50,'high',fs=SR,output='sos'),st,axis=0)
st/=np.abs(st).max()*1.12
wavfile.write(sys.argv[1],SR,(st*32767).astype(np.int16))
