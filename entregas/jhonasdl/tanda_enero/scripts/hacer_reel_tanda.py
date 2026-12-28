# Reel 9:16 a partir de las láminas: duración ajustada a la música, fundido 0,6 s, audio a -16 LUFS.
# Uso: hacer_reel_tanda.py carpeta_reel musica.wav salida.mp4 [segundos_lamina_1] [duracion_max]
# duracion_max (opcional): corta la música con fundido para que cada lámina no pase de ~6,5 s.
# segundos_lamina_1 (opcional, recomendado 2.5): la 1.ª lámina (el gancho) dura menos y las demás se reparten
# el resto. Analytics 25-dic: la caída fuerte de todos los Shorts está en los segundos 1 a 5.
import sys, glob, subprocess
D, M, O = sys.argv[1:4]; d0 = float(sys.argv[4]) if len(sys.argv) > 4 else None
fs = sorted(glob.glob(f'{D}/[0-9][0-9].png')); N = len(fs); X = 0.6
dm = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', M]))
T = round(dm - 0.5, 2)
if len(sys.argv) > 5: T = min(T, float(sys.argv[5]))
if d0 is None or N < 2: durs = [(T - X) / N + X] * N
else: r = (T - d0 + X * (N - 1)) / (N - 1); durs = [d0] + [r] * (N - 1)
args = []; [args.extend(['-loop', '1', '-t', f'{d:.3f}', '-i', f]) for d, f in zip(durs, fs)]
fl = ''; prev = '0:v'; acc = 0.0
for k in range(1, N):
    acc += durs[k - 1] - X
    fl += f'[{prev}][{k}:v]xfade=transition=fade:duration={X}:offset={acc:.3f}[x{k}];'; prev = f'x{k}'
fl += f'[{N}:a]atrim=0:{T},afade=t=in:d=0.8,afade=t=out:st={T - 2.5}:d=2.5,loudnorm=I=-17:TP=-1.5:LRA=11[a]'
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *args, '-i', M, '-filter_complex', fl, '-map', f'[{prev}]', '-map', '[a]',
                '-t', str(T), '-c:v', 'libx264', '-crf', '20', '-pix_fmt', 'yuv420p', '-r', '30', '-c:a', 'aac', '-b:a', '160k', '-ar', '48000', O], check=True)
print(O, T, 's, láminas:', [round(d, 2) for d in durs])
