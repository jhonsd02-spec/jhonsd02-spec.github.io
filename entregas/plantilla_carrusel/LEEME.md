# Plantilla: carrusel de reflexión Jhonas.dl (aprobada 5-dic-2026)
Primer ejemplo: jhonasdl/carrusel_dios_te_saco (en el PC: C:\IA\ENTREGABLE\carruseles\c01_dios_te_saco).

## Estilo (lo que le gustó a Jhonatan)
- Fondo negro liso, letra Inter blanca, palabras clave en dorado (#e8b54d), rayita dorada arriba del texto.
- Arriba: JHONAS.DL a la izquierda y el contador n/N a la derecha. Portada con "Desliza →"; cierre con "Guárdalo para cuando lo necesites".
- 10–11 láminas: portada con gancho, desarrollo (1 idea por lámina), conclusión de "qué hay más allá", cierre con fe y "Sigue adelante, hermano".
- Nada de dibujos. Si se usa imagen: foto real de un hombre (de espaldas/sin cara) con capa negra al 70–80 % para que resalte el texto.
- Ideas de otras cuentas: se toma la idea y se reescribe con su voz; nunca copiar texto ni dejar publicidad ajena.
- Tono: hombre a hombre, con fe, sin atacar a las mujeres ni generalizar.

## Pasos
1. Escribir laminas.json (ver ejemplo_laminas.json). `<b>` = dorado, `<br>` = salto.
2. `node carrusel.js laminas.json salida` → salida/carrusel (4:5) y salida/reel (9:16). Necesita Playwright (se hace en la nube).
3. Música: `python musica_fondo.py piano_profundo carpeta` (su favorita) → `hacer_reel.sh salida/reel musica.wav reel_9x16.mp4`.
4. Carpeta final: 01..NN.png + reel_9x16.mp4 + publicar.json (clave, texto_ig, texto_fb, titulo_yt, descripcion_yt).
5. Mostrarle la vista previa y esperar su aprobación.
6. Publicar desde el PC: `python publicar_carrusel.py <carpeta>` → FB (post con todas), IG (carrusel; la API acepta máx. 10: si hay 11 quita la lámina de --quitar-ig), YouTube Short programado al próximo horario libre 8/15/21, TikTok a borradores (pegar texto_ig y publicar desde el celular).
