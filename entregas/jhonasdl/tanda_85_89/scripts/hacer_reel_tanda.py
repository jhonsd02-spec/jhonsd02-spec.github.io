# Reel 9:16 a partir de las láminas: duración ajustada a la música, fundido 0,6 s, audio a -16 LUFS.
# Uso: hacer_reel_tanda.py carpeta_reel musica.wav salida.mp4
import sys, glob, subprocess, json
D, M, O = sys.argv[1:4]; fs = sorted(glob.glob(f'{D}/[0-9][0-9].png')); N = len(fs)
dm = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', M]))
T = round(min(dm, dm - 0.5), 2); d = (T - 0.6) / N + 0.6; paso = d - 0.6
args = []; [args.extend(['-loop', '1', '-t', f'{d:.3f}', '-i', f]) for f in fs]
fl = ''; prev = '0:v'
for k in range(1, N):
    fl += f'[{prev}][{k}:v]xfade=transition=fade:duration=0.6:offset={k * paso:.3f}[x{k}];'; prev = f'x{k}'
fl += f'[{N}:a]atrim=0:{T},afade=t=in:d=0.8,afade=t=out:st={T - 2.5}:d=2.5,loudnorm=I=-17:TP=-1.5:LRA=11[a]'
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *args, '-i', M, '-filter_complex', fl, '-map', f'[{prev}]', '-map', '[a]',
                '-t', str(T), '-c:v', 'libx264', '-crf', '20', '-pix_fmt', 'yuv420p', '-r', '30', '-c:a', 'aac', '-b:a', '160k', '-ar', '48000', O], check=True)
print(O, T, 's,', round(d, 2), 's por lámina')
