"""Rehace #85-#89 de Jhonas.dl en el PC (fotos reales Unsplash + piano real Salamander).
Uso: python hacer_todo.py   (desde esta carpeta; necesita Pillow, numpy y ffmpeg en el PATH)
Salida: <pieza>/carrusel/01..NN.jpg (IG/FB 4:5), <pieza>/reel_9x16.mp4 (YT/TikTok) y VISTA_PREVIA_85_89.jpg"""
import os, sys, json, glob, subprocess, urllib.request
D = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(D, 'scripts'); FOT = os.path.join(D, 'fotos'); SAL = os.path.join(D, 'salamander')
os.makedirs(FOT, exist_ok=True); os.makedirs(SAL, exist_ok=True)
UA = {'User-Agent': 'Mozilla/5.0'}
def bajar(url, dest):
    if os.path.exists(dest) and os.path.getsize(dest) > 10000: return
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as r, open(dest, 'wb') as f: f.write(r.read())
# 1) fotos (licencia Unsplash; créditos en creditos_fotos.txt)
for n, pid in json.load(open(os.path.join(D, 'fotos_unsplash.json'))).items():
    try: bajar(f'https://unsplash.com/photos/{pid}/download?force=true&w=2000', os.path.join(FOT, n + '.jpg')); print('foto', n)
    except Exception as e: print('FALTA FOTO', n, pid, e)
# 2) muestras de piano Salamander (CC-BY 3.0, Alexander Holm), notas 24-96, velocidades 5 y 9
base = 'https://huggingface.co/datasets/EinWWW/Accurate-Salamander-Grand-Piano-Yamaha-C5/resolve/main/AccurateSalamanderGrandPianoV6.2beta2_48khz24bit/48khz24bit/'
nombres = ['C', 'D#', 'F#', 'A']
for m in range(24, 97, 3):
    nota = nombres[(m % 12) // 3] + str(m // 12 - 1)
    for v in ('05', '09'):
        fn = f'{m:03d}_{nota}v{v}.wav'; bajar(base + fn.replace('#', '%23'), os.path.join(SAL, fn))
print('piano listo')
# 3) piezas
prev = []
for p in sorted(d for d in os.listdir(D) if d[:2].isdigit() and os.path.isdir(os.path.join(D, d))):
    P = os.path.join(D, p); cfg = json.load(open(os.path.join(P, 'laminas.json'), encoding='utf-8'))
    subprocess.run([sys.executable, os.path.join(S, 'render_fotos.py'), os.path.join(P, 'laminas.json'), FOT, P], check=True)
    wav = os.path.join(P, 'piano.wav')
    subprocess.run([sys.executable, os.path.join(S, 'piano_tanda.py'), cfg.get('musica', 'calla'), SAL, wav], check=True)
    subprocess.run([sys.executable, os.path.join(S, 'hacer_reel_tanda.py'), os.path.join(P, 'reel'), wav, os.path.join(P, 'reel_9x16.mp4')], check=True)
    prev.append(sorted(glob.glob(os.path.join(P, 'carrusel', '*.jpg'))))
# 4) vista previa (una fila por pieza)
from PIL import Image
w, h = 270, 338; cols = max(len(r) for r in prev)
V = Image.new('RGB', (cols * (w + 6), len(prev) * (h + 6)), (20, 20, 20))
for i, r in enumerate(prev):
    for j, f in enumerate(r): V.paste(Image.open(f).resize((w, h)), (j * (w + 6), i * (h + 6)))
V.save(os.path.join(D, 'VISTA_PREVIA_85_89.jpg'), quality=82); print('LISTO')
