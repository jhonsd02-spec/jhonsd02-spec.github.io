# Render reel "Déjalo ganar". Uso: python render.py <insumos_dir> <salida_dir> <musica.wav>
import sys, os, json, subprocess, re
from PIL import Image, ImageDraw, ImageFont
INS, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
W,H=1080,1920; GOLD=(232,181,77); WHITE=(255,255,255)
_D=os.path.dirname(os.path.abspath(__file__)); FB=os.path.join(_D,'Inter-Bold.otf'); FS=os.path.join(_D,'Inter-SemiBold.otf')
SHOTS=[ # clip, voz, texto, grade ('frio'|'neutro'|'calido')
 ('c9_lluvia','v1','Si alguien juega<br>a perderte…<br><b>déjalo ganar.</b>','frio',0.45),
 ('c2_cama','v2','Quien te ama<br><b>no juega</b><br>con tu corazón.','frio',0.45),
 ('c3_celular','v3','Mentiras. Engaños.<br>Celos a propósito.<br><b>Eso no es amor.</b>','frio',0.25),
 ('c4_pensativo','v4','En ese juego<br>solo pierdes tú…<br><b>si te quedas.</b>','frio',0.32),
 ('c5_calle_noche','v5','No compitas.<br>No ruegues.<br><b>No te desgastes.</b>','neutro',0.40),
 ('c6_niebla_noche','v6','<b>Suéltalo.</b><br>Déjalo ganar.','neutro',0.40),
 ('c7_atardecer','v7','Quien juega a perderte…<br><b>te pierde de verdad.</b>','calido',0.15),
 ('c8_amanecer','v8','Lo que Dios tiene para ti<br><b>nunca te hará rogar.</b>','calido',0.22),
]
def dur(f): return float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f]).decode())
def overlay_png(texto, path):
    im=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(im)
    f=ImageFont.truetype(FB,78); lines=[l for l in texto.split('<br>')]
    lh=104; y0=H//2-len(lines)*lh//2-40
    top=y0-330; bot=y0+len(lines)*lh+290
    band=Image.new('L',(1,H),0)
    for yy in range(max(0,top),min(H,bot)):
        e=min(1,min(yy-top,bot-yy)/260.0); e=e*e*(3-2*e); band.putpixel((0,yy),int(140*e))
    im.paste(Image.new('RGBA',(W,H),(0,0,0,255)),(0,0),band.resize((W,H)))
    d=ImageDraw.Draw(im)
    for i,l in enumerate(lines):
        gold=l.startswith('<b>'); t=re.sub('</?b>','',l)
        w=d.textlength(t,font=f); x=(W-w)/2; y=y0+i*lh
        for dx,dy in [(0,4),(0,2)]: d.text((x+dx,y+dy),t,font=f,fill=(0,0,0,150))
        d.text((x,y),t,font=f,fill=GOLD if gold else WHITE)
    # rayita dorada y marca
    d.rectangle([W//2-50,y0-50,W//2+50,y0-44],fill=GOLD)
    fm=ImageFont.truetype(FS,34); m='JHONAS.DL'; d.text(((W-d.textlength(m,font=fm))/2,150),m,font=fm,fill=(255,255,255,170))
    im.save(path)
SS={'c7_atardecer':None}  # segundo de inicio fijo por clip (None = automático)
GR={'frio':"colorbalance=rs=-0.06:bs=0.08:rm=-0.04:bm=0.05,eq=saturation=0.8",
    'neutro':"colorbalance=bs=0.03,eq=saturation=0.8",
    'calido':"colorbalance=rs=0.06:bs=-0.05:rm=0.04:bm=-0.03,eq=saturation=1.12"}
segs=[]; tl=[]; t=0.0
for i,(c,v,txt,g,velo) in enumerate(SHOTS):
    vd=dur(f'{INS}/{v}.mp3'); d=max(3.8,vd+1.0)
    if i==len(SHOTS)-1: d+=2.0
    png=f'{OUT}/t{i+1}.png'; overlay_png(txt,png)
    cd=dur(f'{INS}/{c}.mp4'); ss=SS.get(c) if SS.get(c) is not None else max(0,min(1.0,cd-d-0.1))
    seg=f'{OUT}/s{i+1}.mp4'
    vf=(f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps=30,setsar=1,{GR[g]},"
        f"drawbox=c=black@{velo}:t=fill,vignette=PI/4{',eq=saturation=1.3' if c=='c7_atardecer' else ''}[b];[1:v]format=rgba,fade=in:st=0.15:d=0.5:alpha=1,fade=out:st={d-0.45:.2f}:d=0.4:alpha=1[o];[b][o]overlay=0:0,"
        f"fade=in:st=0:d=0.35,fade=out:st={d-0.35:.2f}:d=0.35,format=yuv420p[v]")
    subprocess.run(['ffmpeg','-y','-v','error','-ss',str(ss),'-t',f'{d:.3f}','-i',f'{INS}/{c}.mp4','-loop','1','-t',f'{d:.3f}','-i',png,
        '-filter_complex',vf,'-map','[v]','-c:v','libx264','-crf','19','-preset','medium','-r','30','-an',seg],check=True)
    segs.append(seg); tl.append((t,v,d)); t+=d
open(f'{OUT}/lista.txt','w').write(''.join(f"file '{os.path.abspath(s).replace(chr(92),'/')}'\n" for s in segs))
subprocess.run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',f'{OUT}/lista.txt','-c','copy',f'{OUT}/video_mudo.mp4'],check=True)
total=t
# audio: voz (cada frase a 0.35 s del inicio de su toma) + musica
mus=sys.argv[3]
args=['ffmpeg','-y','-v','error','-i',mus]; fc=[]
for k,(st,v,d) in enumerate(tl):
    args+=['-i',f'{INS}/{v}.mp3']; ms=int((st+0.35)*1000)
    fc.append(f"[{k+1}:a]aresample=44100,adelay={ms}|{ms},apad[a{k}]")
vo=''.join(f'[a{k}]' for k in range(len(tl)))
fc.append(f"{vo}amix=inputs={len(tl)}:normalize=0,atrim=0:{total:.3f},highpass=f=80,acompressor=threshold=-20dB:ratio=3[voz]")
fc.append(f"[0:a]atrim=0:{total:.3f},afade=t=out:st={total-2.5:.2f}:d=2.5[m]")
fc.append("[m][voz]sidechaincompress=threshold=0.05:ratio=4:attack=20:release=400[mduck]")
fc.append("[voz]asplit[v1][v2]")
fc[-2]="[m][v2]sidechaincompress=threshold=0.05:ratio=4:attack=20:release=400[mduck]"
fc.append("[mduck]volume=0.55[mm];[v1][mm]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[out]")
subprocess.run(args+['-filter_complex',';'.join(fc),'-map','[out]','-ar','44100','-c:a','aac','-b:a','192k',f'{OUT}/audio_voz.m4a'],check=True)
subprocess.run(['ffmpeg','-y','-v','error','-i',mus,'-af',f"atrim=0:{total:.3f},afade=t=out:st={total-2.5:.2f}:d=2.5,loudnorm=I=-15:TP=-1.5",'-ar','44100','-c:a','aac','-b:a','192k',f'{OUT}/audio_musica.m4a'],check=True)
for a,name in [('audio_voz.m4a','dejalo_ganar_voz_temporal.mp4'),('audio_musica.m4a','dejalo_ganar_solo_musica.mp4')]:
    subprocess.run(['ffmpeg','-y','-v','error','-i',f'{OUT}/video_mudo.mp4','-i',f'{OUT}/{a}','-map','0:v','-map','1:a','-c:v','copy','-c:a','copy','-shortest','-movflags','+faststart',f'{OUT}/{name}'],check=True)
json.dump([{'toma':i+1,'inicio':round(s,2),'duracion':round(d,2),'voz':v} for i,(s,v,d) in enumerate(tl)],open(f'{OUT}/tiempos.json','w'),indent=1,ensure_ascii=False)
print('total',round(total,2))
