# Piano real (muestras Salamander Grand Piano, CC-BY 3.0) - pieza suave original en Do mayor
import sys, glob, os, numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly, butter, sosfilt, fftconvolve
SR=44100
NOM={"C":0,"Ds":3,"Fs":6,"A":9}
S={}
for p in glob.glob('/tmp/piano/wav/*.wav'):
    n=os.path.basename(p)[:-4]; nombre,oct_=n[:-1],int(n[-1])
    midi=12*(oct_+1)+NOM[nombre]; sr,x=wavfile.read(p); S[midi]=x.astype(np.float32)/32768
NOTAS={"C":0,"C#":1,"D":2,"D#":3,"E":4,"F":5,"F#":6,"G":7,"G#":8,"A":9,"A#":10,"B":11}
def midi(n): return 12*(int(n[-1])+1)+NOTAS[n[:-1]]
def nota(n,dur,vel):
    m=midi(n); base=min(S,key=lambda k:abs(k-m)); x=S[base]; d=m-base
    if d!=0:
        r=2**(d/12); up,down=int(round(1000)),int(round(1000*r))
        x=resample_poly(x,up,down,axis=0).astype(np.float32)
    L=int((dur+1.2)*SR); x=x[:L].copy()
    rel=int(1.0*SR); x[-rel:]*=np.linspace(1,0,rel)[:,None]**2
    # piano suave: menos brillo cuanto más suave
    x=sosfilt(butter(1,2500+5000*vel,'low',fs=SR,output='sos'),x,axis=0)
    return x*vel
DUR=float(sys.argv[2]) if len(sys.argv)>2 else 27.0
out=np.zeros((int((DUR+3)*SR),2),np.float32)
def put(n,t,dur,vel):
    x=nota(n,dur,vel); i=int(t*SR); j=min(len(out),i+len(x)); out[i:j]+=x[:j-i]
B=0.86  # negra (72 bpm), más lento y emotivo
# acordes: bajo + arpegio en corcheas (raíz, quinta, octava, décima)
prog=[["A2","E3","A3","C4"],["F2","C3","F3","A3"],["C3","G3","C4","E4"],["G2","D3","G3","B3"],
      ["F2","C3","F3","A3"],["G2","D3","G3","B3"],["C2","G2","C3","E3"]]
# melodía con apoyaturas; (nota, pulso, duración, tercera_abajo)
mel=[[("E5",0,1.5,None),("D5",1.5,.5,None),("C5",2,2,None)],
     [("C5",0,1,None),("A4",1,1,None),("C5",2,1,None),("F5",3,1,None)],
     [("E5",0,3,None),("D5",3,1,None)],
     [("D5",0,2,None),("B4",2,1,None),("C5",3,1,None)],
     [("A5",0,1.5,"F5"),("G5",1.5,.5,None),("F5",2,1,"C5"),("E5",3,1,None)],
     [("D5",0,1,"B4"),("G5",1,2,"D5"),("F5",3,1,None)],
     [("E5",0.15,7,"C5"),("G4",0.3,7,None)]]
prog=prog[:6]+prog[:6]+prog[6:]; mel=mel[:6]+mel[:6]+mel[6:]
din=[0.7,0.75,0.8,0.8,0.9,0.9, 0.95,1.0,1.05,1.05,1.2,1.15,0.8]   # crece en la segunda mitad y se apaga al final
rng=np.random.default_rng(3)
for i,(arp,m) in enumerate(zip(prog,mel)):
    t0=i*4*B; v=din[i]; final=i==len(prog)-1
    put(arp[0],t0,4*B*(2 if final else 1),0.30*v)
    if final: put(arp[0][:-1]+str(int(arp[0][-1])-1),t0,8*B,0.18)
    orden=[0,1,2,3,2,1,2,3] if not final else [1,2,3]
    for k,idx in enumerate(orden):
        tt=t0+(k+1)*B*0.5*(1 if not final else 1.4)
        put(arp[idx],tt+rng.uniform(-.008,.008),2.5*B,(0.14+0.02*(k%2==0))*v)
    for n,b,d,ter in m:
        tt=t0+b*B+rng.uniform(0,.012)
        put(n,tt,d*B,0.36*v)
        if ter: put(ter,tt+0.02,d*B,0.20*v)
# reverb de sala suave
n=int(3.2*SR); t=np.arange(n)/SR; r=np.random.default_rng(1)
wet=np.zeros_like(out)
for c in range(2):
    ir=r.standard_normal(n)*np.exp(-t*6.9/3.2); ir[:int(.015*SR)]*=np.linspace(0,1,int(.015*SR))
    ir=sosfilt(butter(2,4500,'low',fs=SR,output='sos'),ir); ir/=np.sqrt(np.sum(ir**2))
    wet[:,c]=fftconvolve(out[:,c],ir)[:len(out)]
mix=0.74*out+0.36*wet
mix=mix[:int(DUR*SR)]
fo=int(2.5*SR); mix[-fo:]*=np.linspace(1,0,fo)[:,None]
mix/=np.max(np.abs(mix))*1.12
wavfile.write(sys.argv[1],SR,(mix*32767).astype(np.int16))
print("ok")
