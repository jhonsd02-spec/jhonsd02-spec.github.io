// Plantilla "Carrusel de reflexión Jhonas.dl" (aprobada 5-dic-2026).
// Uso: node carrusel.js laminas.json carpeta_salida
// laminas.json = {"marca":"JHONAS.DL","laminas":[{"t":"texto principal","s":"texto secundario","big":true,"foot":"Desliza →"}]}
//   <b>...</b> = palabras en dorado; <br> = salto de línea. "big" = portada o cierre (letra más grande).
// Saca carrusel 4:5 (1080x1350) en salida/carrusel/NN.png y láminas 9:16 (1080x1920) en salida/reel/NN.png.
// El reel: ver hacer_reel.sh (fundido 0,6 s, 5 s por lámina, música piano_profundo de musica_fondo.py).
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
const [, , archivo, salida] = process.argv; const cfg = JSON.parse(fs.readFileSync(archivo, 'utf8'));
const S = cfg.laminas, MARCA = cfg.marca || 'JHONAS.DL';
const css = h => `*{margin:0;box-sizing:border-box}body{width:1080px;height:${h}px;background:#000;color:#f2f2f2;font-family:Inter,Arial,sans-serif;overflow:hidden}
.w{position:absolute;inset:0;padding:0 110px;display:flex;flex-direction:column;justify-content:center}
.bar{width:70px;height:5px;background:#d9a441;margin-bottom:48px;border-radius:3px}
.t{font-weight:600;font-size:60px;line-height:1.28;letter-spacing:-.5px}
.big .t{font-size:76px;font-weight:700;line-height:1.18}
.s{margin-top:44px;font-weight:400;font-size:48px;line-height:1.38;color:#cfcfcf}
.big .s{font-size:56px;color:#fff;font-weight:500}
b{color:#e8b54d;font-weight:700}
.top{position:absolute;top:70px;left:110px;right:110px;display:flex;justify-content:space-between;font-size:28px;color:#777;letter-spacing:3px;font-weight:500}
.foot{position:absolute;bottom:80px;left:110px;font-size:30px;color:#8a8a8a;font-weight:500}`;
(async () => {
  const b = await chromium.launch();
  for (const [dir, h, reel] of [['carrusel', 1350, false], ['reel', 1920, true]]) {
    fs.mkdirSync(path.join(salida, dir), { recursive: true });
    const p = await b.newPage({ viewport: { width: 1080, height: h } });
    for (let i = 0; i < S.length; i++) {
      const x = S[i]; const foot = reel && /desliza/i.test(x.foot || '') ? '' : (x.foot || '');
      await p.setContent(`<style>${css(h)}</style><div class="top"><span>${MARCA}</span><span>${i + 1}/${S.length}</span></div><div class="w ${x.big ? 'big' : ''}"><div class="bar"></div><div class="t">${x.t}</div>${x.s ? `<div class="s">${x.s}</div>` : ''}</div>${foot ? `<div class="foot">${foot}</div>` : ''}`);
      await p.waitForTimeout(100);
      await p.screenshot({ path: path.join(salida, dir, `${String(i + 1).padStart(2, '0')}.png`) });
    }
  }
  await b.close();
})();
