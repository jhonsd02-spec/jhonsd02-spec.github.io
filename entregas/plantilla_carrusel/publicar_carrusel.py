"""Publica un carrusel de reflexión de Jhonas.dl en todas sus redes — 5-dic-2026.
  Facebook: post con todas las láminas · Instagram: carrusel · YouTube: el reel 9:16 como Short (programado al
  próximo horario libre 8/15/21) · TikTok: el reel a BORRADORES (allí se pega el texto y se publica desde el celular).
Uso: python publicar_carrusel.py <carpeta> [--solo fb,ig,yt,tt] [--quitar-ig 4] [--simular]
  <carpeta> trae: 01.png..NN.png (4:5), reel_9x16.mp4, publicar.json =
     {"clave": "c01_dios_te_saco", "texto_ig": "...", "texto_fb": "...", "titulo_yt": "...", "descripcion_yt": "..."}
No repite lo ya hecho: estado en publicacion\\carruseles_publicados.json."""
import datetime as dt, json, pathlib, sys, time, requests
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
SCR = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(SCR))
BASE = pathlib.Path(r"C:\IA"); PUB = BASE / "NO TOCA IA" / "publicacion"; HECHOS = PUB / "carruseles_publicados.json"
SEC = BASE / "NO TOCA IA" / "herramientas" / "secretos"
COL = dt.timezone(dt.timedelta(hours=-5)); G = "https://graph.facebook.com/v25.0"
args = sys.argv[1:]; carpeta = pathlib.Path(args[0]); simular = "--simular" in args
solo = args[args.index("--solo") + 1].split(",") if "--solo" in args else ["fb", "ig", "yt", "tt"]
info = json.loads((carpeta / "publicar.json").read_text(encoding="utf-8"))
laminas = sorted(p for p in carpeta.glob("[0-9][0-9].png")); reel = carpeta / "reel_9x16.mp4"
todo = json.loads(HECHOS.read_text(encoding="utf-8")) if HECHOS.exists() else {}; h = todo.setdefault(info["clave"], {})
print(f"{info['clave']}: {len(laminas)} láminas, reel {'sí' if reel.exists() else 'NO'}", flush=True)
QUITAR_IG = int(args[args.index("--quitar-ig") + 1]) if "--quitar-ig" in args else 4  # lámina que sale de IG si la API solo acepta 10


def anotar(k, v):
    v["fecha"] = f"{dt.datetime.now(COL):%Y-%m-%d %H:%M}"; h[k] = v
    if not simular:
        HECHOS.write_text(json.dumps(todo, ensure_ascii=False, indent=1), encoding="utf-8")
    print(k, "ok", json.dumps(v, ensure_ascii=False), flush=True)


# ---------- Meta (Facebook + Instagram) ----------
if ("fb" in solo and "fb" not in h) or ("ig" in solo and "ig" not in h):
    CFG = json.loads((SEC / "meta.json").read_text(encoding="utf-8")); TOK = CFG["page_token"]

    def api(m, ruta, files=None, **d):
        d["access_token"] = TOK
        j = requests.request(m, f"{G}/{ruta}", data=d if m == "POST" else None, params=d if m == "GET" else None,
                             files=files, timeout=180).json()
        if "error" in j:
            raise RuntimeError(f'{ruta}: {j["error"].get("message", j)}')
        return j

    def foto(png):  # foto sin publicar en la página: sirve para el post de FB y da una URL pública para IG
        with open(png, "rb") as fh:
            return api("POST", f'{CFG["page_id"]}/photos', files={"source": (png.name, fh, "image/png")}, published="false")["id"]

    if not simular:
        fotos = h.get("_fotos") or [foto(p) for p in laminas]
        h["_fotos"] = fotos
    if "fb" in solo and "fb" not in h:
        if simular:
            print("simulado fb", len(laminas))
        else:
            d = {f"attached_media[{i}]": json.dumps({"media_fbid": f}) for i, f in enumerate(fotos)}
            r = api("POST", f'{CFG["page_id"]}/feed', message=info["texto_fb"], **d)
            anotar("fb", {"post_id": r["id"], "enlace": f'https://www.facebook.com/{r["id"]}'})
    if "ig" in solo and "ig" not in h:
        if simular:
            print("simulado ig", len(laminas))
        else:
            def esperar(c):
                for _ in range(36):
                    st = api("GET", c, fields="status_code").get("status_code")
                    if st == "FINISHED":
                        return
                    if st == "ERROR":
                        raise RuntimeError(f"IG no procesó {c}")
                    time.sleep(5)
            hijos = []
            for f in fotos:
                url = api("GET", f, fields="images")["images"][0]["source"]
                c = api("POST", f'{CFG["ig_id"]}/media', image_url=url, is_carousel_item="true")["id"]; esperar(c); hijos.append(c)
            nota = ""
            for intento in range(4):  # IG a veces responde 400 ProcessingFailedError y al reintentar sale
                if intento == 1 and len(hijos) > 10:  # la API de IG históricamente acepta máx. 10 imágenes
                    hijos = hijos[:QUITAR_IG - 1] + hijos[QUITAR_IG:]; nota = f"IG sin la lámina {QUITAR_IG} (límite de 10)"
                    print(nota, flush=True)
                try:
                    c = api("POST", f'{CFG["ig_id"]}/media', media_type="CAROUSEL", children=",".join(hijos), caption=info["texto_ig"])["id"]
                    esperar(c); m = api("POST", f'{CFG["ig_id"]}/media_publish', creation_id=c)["id"]; break
                except RuntimeError as e:
                    print("ig intento", intento + 1, "falló:", e, flush=True); time.sleep(20)
            else:
                raise RuntimeError("Instagram no aceptó el carrusel tras 3 intentos")
            anotar("ig", {"id": m, "enlace": api("GET", m, fields="permalink").get("permalink", ""), "nota": nota})

# ---------- YouTube (Short programado) ----------
if "yt" in solo and "yt" not in h and reel.exists():
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    from yt_auth import credenciales
    yt = build("youtube", "v3", credentials=credenciales(pedir_si_falta=False))
    up = yt.channels().list(part="contentDetails", mine=True).execute()["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    ids, tok = [], None
    while True:
        r = yt.playlistItems().list(part="contentDetails", playlistId=up, maxResults=50, pageToken=tok).execute()
        ids += [i["contentDetails"]["videoId"] for i in r["items"]]; tok = r.get("nextPageToken")
        if not tok:
            break
    ocupados = set()
    for k in range(0, len(ids), 50):
        for v in yt.videos().list(part="status", id=",".join(ids[k:k + 50])).execute()["items"]:
            if v["status"].get("publishAt"):
                ocupados.add(dt.datetime.fromisoformat(v["status"]["publishAt"].replace("Z", "+00:00")).astimezone(COL).replace(second=0, microsecond=0))
    t = dt.datetime.now(COL) + dt.timedelta(minutes=90); dia = t.date(); hora = None
    while hora is None:
        for hh in [8, 15, 21]:
            c = dt.datetime(dia.year, dia.month, dia.day, hh, tzinfo=COL)
            if c > t and c not in ocupados:
                hora = c; break
        dia += dt.timedelta(days=1)
    if simular:
        print("simulado yt", hora)
    else:
        body = {"snippet": {"title": info["titulo_yt"][:100], "description": info["descripcion_yt"], "categoryId": "22",
                            "tags": ["shorts", "reflexiones", "fe", "amorpropio", "JhonasDL"], "defaultLanguage": "es"},
                "status": {"privacyStatus": "private", "publishAt": hora.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                           "selfDeclaredMadeForKids": False, "containsSyntheticMedia": False}}  # sin voz IA: solo texto y música propia
        req = yt.videos().insert(part="snippet,status", body=body, media_body=MediaFileUpload(str(reel), resumable=True))
        r = None
        while r is None:
            _, r = req.next_chunk(num_retries=5)
        anotar("yt", {"id": r["id"], "hora": f"{hora:%Y-%m-%d %H:%M}", "enlace": "https://youtube.com/shorts/" + r["id"]})

# ---------- TikTok (a borradores) ----------
if "tt" in solo and "tt" not in h and reel.exists():
    if simular:
        print("simulado tt")
    else:
        API = "https://open.tiktokapis.com/v2"; cfg = json.loads((SEC / "tiktok.json").read_text(encoding="utf-8"))
        if time.time() >= cfg.get("expira", 0):
            r = requests.post(f"{API}/oauth/token/", timeout=60, data={"client_key": cfg["client_key"], "client_secret": cfg["client_secret"],
                              "grant_type": "refresh_token", "refresh_token": cfg["refresh_token"]}).json()
            if "access_token" not in r:
                raise RuntimeError(f"TikTok: no se pudo renovar el token: {r.get('error')}")
            cfg.update(access_token=r["access_token"], refresh_token=r.get("refresh_token", cfg["refresh_token"]),
                       expira=int(time.time()) + int(r.get("expires_in", 86400)) - 300)
            (SEC / "tiktok.json").write_text(json.dumps(cfg, indent=2), encoding="utf-8")
        H = {"Authorization": f"Bearer {cfg['access_token']}", "Content-Type": "application/json; charset=UTF-8"}
        size = reel.stat().st_size
        r = requests.post(f"{API}/post/publish/inbox/video/init/", headers=H, timeout=60, json={
            "source_info": {"source": "FILE_UPLOAD", "video_size": size, "chunk_size": size, "total_chunk_count": 1}}).json()
        if r.get("error", {}).get("code") not in (None, "ok"):
            raise RuntimeError(f'TikTok init: {r["error"].get("code")} {r["error"].get("message", "")[:200]}')
        with open(reel, "rb") as fh:
            u = requests.put(r["data"]["upload_url"], data=fh, timeout=900, headers={"Content-Type": "video/mp4",
                             "Content-Length": str(size), "Content-Range": f"bytes 0-{size - 1}/{size}"})
        if u.status_code >= 300:
            raise RuntimeError(f"TikTok subida {u.status_code}")
        anotar("tt", {"publish_id": r["data"]["publish_id"], "estado": "a borradores: pegar texto_ig y publicar desde el celular"})

if not simular and "_fotos" in h:
    HECHOS.write_text(json.dumps(todo, ensure_ascii=False, indent=1), encoding="utf-8")
print("LISTO", json.dumps({k: v for k, v in h.items() if not k.startswith("_")}, ensure_ascii=False))
