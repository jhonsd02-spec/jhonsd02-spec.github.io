"""Estados/historias 1080x1920 Jhonas.dl. Uso: python render_estados.py <carpeta_fotos> <salida>
Fotos: <carpeta_fotos>/NN.jpg (una por estado, vertical o recortable). Texto en estados.json (misma carpeta del script)."""
import sys, os, json, glob
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
FOT, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
D = os.path.dirname(os.path.abspath(__file__)); W, H = 1080, 1920
GOLD, WHITE = (232, 181, 77), (255, 255, 255)
def fuente(nombres, t):
    for n in nombres:
        for p in [os.path.join(D, n)] + glob.glob(rf"C:\IA\**\{n}", recursive=True)[:1] + [os.path.join(r"C:\Windows\Fonts", n)]:
            if os.path.exists(p): return ImageFont.truetype(p, t)
    return ImageFont.load_default()
FB = lambda t: fuente(["Inter-Bold.otf", "segoeuib.ttf", "arialbd.ttf"], t)
FS = lambda t: fuente(["Inter-SemiBold.otf", "segoeui.ttf", "arial.ttf"], t)
def cubrir(im, fx=0.5):
    r = max(W / im.width, H / im.height); im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
    x, y = int((im.width - W) * fx), (im.height - H) // 2; return im.crop((x, y, x + W, y + H))
def calido(im):  # tono calido suave, sin filtro fuerte
    im = ImageEnhance.Color(im).enhance(1.05); r, g, b = im.split()
    r = r.point(lambda v: min(255, int(v * 1.04))); b = b.point(lambda v: int(v * 0.95)); return Image.merge("RGB", (r, g, b))
def envolver(d, txt, f, ancho):
    out, dentro = [], False  # dentro = estamos dentro de <b>...</b> (oro)
    for parte in txt.split("<br>"):
        if "<b>" in parte: dentro = True
        gold = dentro
        if "</b>" in parte: dentro = False
        palabras, linea = parte.replace("<b>", "").replace("</b>", "").split(), ""
        for p in palabras:
            if d.textlength((linea + " " + p).strip(), font=f) > ancho and linea: out.append((linea, gold)); linea = p
            else: linea = (linea + " " + p).strip()
        out.append((linea, gold))
    return out
for e in json.load(open(os.path.join(D, "estados.json"), encoding="utf-8")):
    fs = glob.glob(os.path.join(FOT, e["n"] + ".*"))
    if not fs: print("falta foto", e["n"]); continue
    im = calido(cubrir(Image.open(fs[0]).convert("RGB"), e.get("fx", 0.5)))  # fx: 0 izquierda, 1 derecha
    im = Image.alpha_composite(im.convert("RGBA"), Image.new("RGBA", (W, H), (0, 0, 0, 55)))  # velo suave 0.2
    # banda degradada solo detras del texto (centro)
    banda = Image.new("L", (1, H))
    for y in range(H):
        c = abs(y - H * 0.5) / (H * 0.28); banda.putpixel((0, y), int(150 * max(0, 1 - c) ** 1.2))
    im = Image.composite(Image.new("RGBA", (W, H), (0, 0, 0, 255)), im, banda.resize((W, H)))
    d = ImageDraw.Draw(im); f = FB(74); lin = envolver(d, e["texto"], f, W - 170); lh = 96
    # oro por linea: lineas que venian de un fragmento con <b>
    y0 = H * 0.5 - len(lin) * lh / 2
    for i, (t, g) in enumerate(lin):
        x = (W - d.textlength(t, font=f)) / 2; y = y0 + i * lh
        d.text((x, y + 3), t, font=f, fill=(0, 0, 0, 160)); d.text((x, y), t, font=f, fill=GOLD if g else WHITE)
    fa = FS(44); a = e["abajo"]; d.text(((W - d.textlength(a, font=fa)) / 2, H * 0.5 + len(lin) * lh / 2 + 70), a, font=fa, fill=(255, 255, 255, 235))
    fm = FS(34); m = "JHONAS.DL"; d.text(((W - d.textlength(m, font=fm)) / 2, 170), m, font=fm, fill=(255, 255, 255, 190))
    fm2 = FS(36); m2 = "@jhonas.dl"; d.text(((W - d.textlength(m2, font=fm2)) / 2, H - 260), m2, font=fm2, fill=(255, 255, 255, 210))
    im.convert("RGB").save(os.path.join(OUT, f'estado_{e["n"]}.jpg'), quality=92); print("ok", e["n"])
