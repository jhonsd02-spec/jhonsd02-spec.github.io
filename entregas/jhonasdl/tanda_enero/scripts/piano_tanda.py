# Piezas originales de piano real (muestras Accurate Salamander Grand Piano, CC-BY 3.0, Alexander Holm).
# Tres estilos para la tanda semanal Jhonas.dl (dic-2026). Uso: piano_tanda.py <estilo> <muestras_dir> <salida.wav>
#   estilo: diciembre (Re menor) | calla (La menor) | soltar (Sol mayor) | enero (Do mayor, esperanzado) | cansado (Mi menor) | fe (Fa mayor)
import sys, glob, os, re, subprocess, numpy as np
SR = 48000; EST, D, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
def load(p):
    b = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', p, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'])
    return np.frombuffer(b, np.float32).reshape(-1, 2).copy()
S = {}
for p in glob.glob(f'{D}/*.wav'):
    m = re.match(r'(\d+)_.*v(\d+)\.wav', os.path.basename(p)); S.setdefault(int(m[1]), {})[int(m[2])] = load(p)
N = {'C':0,'C#':1,'Db':1,'D':2,'D#':3,'Eb':3,'E':4,'F':5,'F#':6,'Gb':6,'G':7,'G#':8,'Ab':8,'A':9,'A#':10,'Bb':10,'B':11}
def midi(n): return n if isinstance(n, int) else 12 * (int(n[-1]) + 1) + N[n[:-1]]
def shift(x, semis):
    if semis == 0: return x
    r = 2 ** (semis / 12); idx = np.arange(0, len(x) - 1, r)
    return np.stack([np.interp(idx, np.arange(len(x)), x[:, c]) for c in (0, 1)], 1).astype(np.float32)
_c = {}
def nota(n, dur, vel):
    m = midi(n); base = min(S, key=lambda k: abs(k - m)); key = (m, round(vel, 2), round(dur, 2))
    if key in _c: return _c[key]
    lo, hi = S[base][5], S[base][9]; w = np.clip((vel - 0.35) / 0.5, 0, 1)
    L = min(len(lo), len(hi)); x = lo[:L] * (1 - w) + hi[:L] * w
    x = shift(x, m - base); x = x[:int((dur + 1.5) * SR)].copy()
    rel = int(1.4 * SR); k0 = max(0, len(x) - rel); x[k0:] *= np.linspace(1, 0, len(x) - k0)[:, None] ** 2
    pan = np.clip((m - 60) / 60, -0.35, 0.35); x[:, 0] *= 1 - pan; x[:, 1] *= 1 + pan
    _c[key] = x * (0.55 + 0.6 * vel); return _c[key]
def acorde(nombre, oct_bajo=2):
    # 'Dm', 'Bb', 'A', 'Gm', 'Em', 'C/E'... -> [bajo, quinta, raíz, tercera, quinta, raíz+8]
    raiz = re.match(r'[A-G][b#]?', nombre)[0]; menor = nombre[len(raiz):].startswith('m')
    r = N[raiz]; b = 12 * (oct_bajo + 1) + r
    if b > 45: b -= 12
    t = 3 if menor else 4
    return [b, b + 7, b + 12, b + 12 + t, b + 19, b + 24]
ESTILOS = {
  'diciembre': dict(bpm=70, secc=[(['Dm', 'Bb'], 'negras', 0.26, None),
                                  (['Dm', 'Bb', 'F', 'C'], 'corcheas', 0.34, ['A5', 'F5', 'A5', 'G5']),
                                  (['Gm', 'A'], 'lleno', 0.48, ['D6', 'C#6']),
                                  (['Bb', 'Dm'], 'final', 0.40, ['F5', 'D5'])]),
  'calla':     dict(bpm=66, secc=[(['Am', 'F'], 'negras', 0.24, None),
                                  (['Am', 'F', 'C', 'G'], 'corcheas', 0.33, ['E5', 'C5', 'E5', 'D5']),
                                  (['F', 'G'], 'lleno', 0.50, ['A5', 'B5']),
                                  (['F', 'Am'], 'final', 0.40, ['C6', 'A5'])]),
  'soltar':    dict(bpm=74, secc=[(['G', 'D'], 'negras', 0.27, None),
                                  (['Em', 'C', 'G', 'D'], 'corcheas', 0.36, ['B5', 'G5', 'B5', 'A5']),
                                  (['C', 'D'], 'lleno', 0.50, ['E6', 'F#6']),
                                  (['D', 'G'], 'final', 0.44, ['A5', 'B5'])]),
  'enero':     dict(bpm=76, secc=[(['C', 'G'], 'negras', 0.27, None),
                                  (['Am', 'F', 'C', 'G'], 'corcheas', 0.36, ['E5', 'C5', 'E5', 'D5']),
                                  (['F', 'G'], 'lleno', 0.50, ['A5', 'B5']),
                                  (['G', 'C'], 'final', 0.44, ['D5', 'E5'])]),
  'cansado':   dict(bpm=72, secc=[(['Em', 'C'], 'negras', 0.24, None),
                                  (['Em', 'C', 'G', 'D'], 'corcheas', 0.33, ['B5', 'G5', 'B5', 'A5']),
                                  (['C', 'D'], 'lleno', 0.48, ['E6', 'F#6']),
                                  (['C', 'Em'], 'final', 0.40, ['G5', 'E5'])]),
  'fe':        dict(bpm=72, secc=[(['F', 'C'], 'negras', 0.25, None),
                                  (['Dm', 'Bb', 'F', 'C'], 'corcheas', 0.34, ['A5', 'F5', 'A5', 'G5']),
                                  (['Bb', 'C'], 'lleno', 0.50, ['D6', 'E6']),
                                  (['C', 'F'], 'final', 0.42, ['G5', 'A5'])]),
}
E = ESTILOS[EST]; B = 60 / E['bpm']; BAR = 4 * B; secc = E['secc']
tot = sum(len(c) for c, *_ in secc) * BAR + 6
out = np.zeros((int(tot * SR), 2), np.float32); rng = np.random.default_rng(11)
def put(n, t, dur, vel):
    x = nota(n, dur, float(np.clip(vel * rng.uniform(0.92, 1.05), 0.05, 1))); i = max(0, int((t + rng.uniform(-0.008, 0.008)) * SR))
    j = min(len(out), i + len(x)); out[i:j] += x[:j - i]
t = 0.0
for acordes, pat, inten, mel in secc:
    for k, a in enumerate(acordes):
        c = acorde(a); v = inten
        if pat == 'final' and k == len(acordes) - 1:
            for q, n in enumerate(c): put(n, t + q * 0.11, BAR * 1.6, v * (0.9 - q * 0.05))
            put(mel[k], t + 0.6, BAR * 1.6, v * 0.8); t += BAR; break
        put(c[0], t, BAR, v * 1.05)
        if pat == 'lleno' and c[0] - 12 >= 24: put(c[0] - 12, t, BAR, v * 0.7)
        if pat == 'negras': arp, step = [c[2], c[4], c[3], c[4]], B
        else: arp, step = [c[1], c[2], c[4], c[3], c[5], c[3], c[4], c[2]], B / 2
        for q, n in enumerate(arp):
            acc = 1.0 if q % (4 if step < B else 2) == 0 else 0.82
            put(n, t + q * step, step * 2.5, v * 0.8 * acc)
        if mel:
            put(mel[k], t + B * 0.02, BAR * 1.1, v * 0.62)
            if pat == 'lleno': put(midi(mel[k]) - 12, t + B * 2, BAR * 0.5, v * 0.42)
        t += BAR
ir_len = int(2.4 * SR); tt = np.arange(ir_len) / SR
ir = np.stack([rng.standard_normal(ir_len) * np.exp(-tt / 0.55) for _ in (0, 1)], 1).astype(np.float32)
ir[:int(0.02 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum(0))
def conv(a, b):
    n = 1 << int(np.ceil(np.log2(len(a) + len(b)))); return np.fft.irfft(np.fft.rfft(a, n) * np.fft.rfft(b, n), n)[:len(a)]
wet = np.stack([conv(out[:, c], ir[:, c]) for c in (0, 1)], 1)
y = out * 0.8 + wet * 0.35; y /= np.abs(y).max() / 0.8
raw = OUT + '.raw'; (y * 32767).astype(np.int16).tofile(raw)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', str(SR), '-ac', '2', '-i', raw,
                '-af', 'highpass=f=45,equalizer=f=2500:t=q:w=1:g=-2', '-ar', str(SR), OUT], check=True); os.remove(raw)
print(EST, 'piano', round(t, 1), 's')
