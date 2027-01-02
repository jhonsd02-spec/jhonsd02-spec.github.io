"""Carrusel de fotos reales Jhonas.dl (modelo estados estéticos en 4:5 y 9:16).
Uso: python render_fotos.py laminas.json carpeta_fotos salida
Cada lámina: foto (nombre sin extensión), pos top/bottom, t (<b>..</b> = dorado), s, foot."""
import sys, os, json, glob, re
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageOps
CFG, FOT, OUT = sys.argv[1:4]
FD = os.path.dirname(os.path.abspath(__file__))
GOLD, WHITE = (232, 181, 77), (255, 255, 255)
F = lambda n, t: ImageFont.truetype(os.path.join(FD, n), t)
cfg = json.load(open(CFG, encoding='utf-8')); L = cfg['laminas']; N = len(L)
def cubrir(im, W, H, fy=0.5, fx=0.5):
    r = max(W / im.width, H / im.height); im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
    x = int((im.width - W) * fx); y = int((im.height - H) * fy); return im.crop((x, y, x + W, y + H))
def calido(im):
    im = ImageEnhance.Color(im).enhance(1.06); im = ImageEnhance.Brightness(im).enhance(0.88)
    r, g, b = im.split(); r = r.point(lambda v: min(255, int(v * 1.05 + 4))); b = b.point(lambda v: int(v * 0.92))
    return Image.merge('RGB', (r, g, b))
def palabras(t):  # [(palabra, oro)]
    out, oro = [], False
    for tok in re.split(r'(<b>|</b>|<br>|\s+)', t):
        if tok == '<b>': oro = True
        elif tok == '</b>': oro = False
        elif tok == '<br>': out.append(('\n', oro))
        elif tok and not tok.isspace(): out.append((tok, oro))
    return out
def lineas(d, pal, f, ancho):
    ls, cur = [], []
    for w in pal:
        if w[0] == '\n': ls.append(cur); cur = []; continue
        prueba = ' '.join(x for x, _ in cur + [w])
        if cur and d.textlength(prueba, font=f) > ancho: ls.append(cur); cur = [w]
        else: cur.append(w)
    return ls + [cur] if cur else ls
def render(x, i, W, H):
    src = ImageOps.exif_transpose(Image.open(glob.glob(os.path.join(FOT, '*' + x['foto'] + '*'))[0])).convert('RGB')
    im = calido(cubrir(src, W, H, x.get('fy', 0.5), x.get('fx', 0.5))).convert('RGBA')
    im = Image.alpha_composite(im, Image.new('RGBA', (W, H), (0, 0, 0, 40)))
    top = x.get('pos', 'top') == 'top'
    g = Image.new('L', (1, H))
    for y in range(H):
        u = y / H if top else 1 - y / H
        g.putpixel((0, y), int((215 if top else 235) * max(0, 1 - u / (0.62 if top else 0.72)) ** 1.3))
    im = Image.composite(Image.new('RGBA', (W, H), (0, 0, 0, 255)), im, g.resize((W, H)))
    d = ImageDraw.Draw(im); M = 90; sz = 78 if i == 0 else 66; f = F('Inter-Bold.otf', sz); lh = int(sz * 1.22)
    ls = lineas(d, palabras(x['t']), f, W - 2 * M); fs = F('Inter-SemiBold.otf', 44)
    alto = 40 + len(ls) * lh + (90 if x.get('s') else 0)
    y0 = int(H * (0.13 if top else 0.95)) if top else int(H * 0.88) - alto - (40 if x.get('foot') else 0)
    d.rounded_rectangle([M, y0, M + 70, y0 + 6], 3, fill=GOLD); y = y0 + 40
    for ln in ls:
        xx = M
        for w, oro in ln:
            d.text((xx + 2, y + 3), w, font=f, fill=(0, 0, 0, 150)); d.text((xx, y), w, font=f, fill=GOLD if oro else WHITE)
            xx += d.textlength(w + ' ', font=f)
        y += lh
    if x.get('s'): d.text((M, y + 30), x['s'], font=fs, fill=(255, 255, 255, 235))
    fm = F('Inter-SemiBold.otf', 30)
    d.text((M, 60), cfg.get('marca', 'JHONAS.DL'), font=fm, fill=(255, 255, 255, 215))
    c = f'{i + 1}/{N}'; d.text((W - M - d.textlength(c, font=fm), 60), c, font=fm, fill=(255, 255, 255, 190))
    foot = x.get('foot', '')
    if H > 1500 and 'esliza' in foot: foot = ''
    ff = F('Inter-SemiBold.otf', 32)
    if foot: d.text((M, H - 95), foot, font=ff, fill=(255, 255, 255, 220))
    h = '@jhonas.dl'; d.text((W - M - d.textlength(h, font=ff), H - 95), h, font=ff, fill=(255, 255, 255, 220))
    return im.convert('RGB')
for dr, W, H in [('carrusel', 1080, 1350), ('reel', 1080, 1920)]:
    os.makedirs(os.path.join(OUT, dr), exist_ok=True)
    for i, x in enumerate(L):
        render(x, i, W, H).save(os.path.join(OUT, dr, f'{i + 1:02d}.' + ('jpg' if dr == 'carrusel' else 'png')), quality=93)
print('ok', N)
