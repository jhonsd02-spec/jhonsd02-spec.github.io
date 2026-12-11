# -*- coding: utf-8 -*-
"""
Publica reels en TikTok a través de Buffer (socio oficial de TikTok, app ya auditada).
Buffer guarda el video en sus servidores y lo publica a la hora indicada: el PC y el
navegador pueden estar apagados a esa hora. Solo hace falta internet al momento de programar.

Configuración (una sola vez):
  1) Crear secretos\\buffer.json  ->  {"api_key": "LA_CLAVE_DE_BUFFER"}
     (clave en https://publish.buffer.com/settings/api)
  2) python publicar_tiktok_buffer.py --configurar
     -> busca la organización y el canal de TikTok y los guarda en buffer.json

Uso:
  python publicar_tiktok_buffer.py --cola cola_tiktok.json            (simula: no sube nada)
  python publicar_tiktok_buffer.py --cola cola_tiktok.json --confirmo (sube y programa)
  python publicar_tiktok_buffer.py --estado                           (qué hay programado / publicado / con error)
  python publicar_tiktok_buffer.py --esquema                          (diagnóstico de la API)

cola_tiktok.json = [{"clave": "c03_de_frente", "video": "C:\\\\...\\\\reel_9x16.mp4",
                     "publicar_json": "C:\\\\...\\\\publicar.json",   (usa texto_ig)  o  "texto": "...",
                     "cuando": "2026-12-12 19:00"}]                  (hora Colombia; "ahora" = ya)
Registro de lo ya enviado: publicacion\\tiktok_registro.json (no repite claves).
"""
import base64, json, sys, time, argparse
from datetime import datetime, timedelta, timezone
from pathlib import Path
import requests

BASE = Path(r"C:\IA\NO TOCA IA")
SEC = BASE / "secretos" / "buffer.json"
REG = BASE / "publicacion" / "tiktok_registro.json"
API = "https://api.buffer.com"
UPL = "https://uploads.buffer.com/uploads"
COL = timezone(timedelta(hours=-5))  # Colombia, sin horario de verano


def cfg():
    if not SEC.exists():
        sys.exit(f"Falta {SEC} con {{\"api_key\": \"...\"}}. Clave en https://publish.buffer.com/settings/api")
    return json.loads(SEC.read_text(encoding="utf-8"))


def gql(c, query, variables=None):
    r = requests.post(API, timeout=90, json={"query": query, "variables": variables or {}},
                      headers={"Authorization": f"Bearer {c['api_key']}", "Content-Type": "application/json"})
    try:
        j = r.json()
    except Exception:
        raise RuntimeError(f"Buffer HTTP {r.status_code}: {r.text[:300]}")
    if r.status_code >= 400 and "errors" not in j:
        raise RuntimeError(f"Buffer HTTP {r.status_code}: {str(j)[:300]}")
    return j


def configurar():
    c = cfg()
    j = gql(c, "query { account { organizations { id name } } }")
    if "errors" in j:
        sys.exit(f"Error: {j['errors']}")
    orgs = j["data"]["account"]["organizations"]
    print("Organizaciones:", orgs)
    org = orgs[0]["id"]
    j = gql(c, "query($i: ChannelsInput!) { channels(input: $i) { id name service isDisconnected } }",
            {"i": {"organizationId": org}})
    if "errors" in j:
        sys.exit(f"Error: {j['errors']}")
    chans = j["data"]["channels"]
    for ch in chans:
        print(" -", ch)
    tk = [ch for ch in chans if ch["service"].lower() == "tiktok"]
    if not tk:
        sys.exit("No hay canal de TikTok conectado en Buffer. Conéctalo en publish.buffer.com y repite.")
    c.update(organization_id=org, channel_id=tk[0]["id"], canal=tk[0]["name"])
    SEC.write_text(json.dumps(c, indent=2), encoding="utf-8")
    print(f"Listo: TikTok = {tk[0]['name']} ({tk[0]['id']}) guardado en {SEC}")


def esquema():
    c = cfg()
    q = """query($n: String!) { __type(name: $n) { name inputFields { name type { name kind ofType { name kind ofType { name kind ofType { name } } } } } enumValues { name } } }"""
    for n in ["CreatePostInput", "AssetsInput", "PostInputAssets", "VideoAssetInput", "PostInputMetaData",
              "TikTokPostMetadataInput", "SchedulingType", "ShareMode", "PostStatus"]:
        print(n, json.dumps(gql(c, q, {"n": n}).get("data"), ensure_ascii=False))


def subir_video(c, video: Path):
    size = video.stat().st_size
    meta = ",".join(f"{k} {base64.b64encode(v.encode()).decode()}" for k, v in
                    [("filename", video.name), ("organizationId", c["organization_id"])])
    with open(video, "rb") as fh:
        r = requests.post(UPL, data=fh, timeout=1800, headers={
            "Authorization": f"Bearer {c['api_key']}", "Tus-Resumable": "1.0.0",
            "Content-Type": "application/offset+octet-stream", "Upload-Length": str(size), "Upload-Metadata": meta})
    if r.status_code not in (200, 201):
        raise RuntimeError(f"Subida a Buffer {r.status_code}: {r.text[:300]}")
    a = r.json()
    aid = a.get("id") or (a.get("asset") or {}).get("id")
    # esperar a que quede lista (normalmente ya llega "ready")
    espera = 5
    while a.get("status") == "processing":
        time.sleep(espera); espera = min(espera * 2, 60)
        j = gql(c, "query($i: AssetsInput!) { assets(input: $i) { id status } }",
                {"i": {"organizationId": c["organization_id"], "ids": [aid]}})
        a = (j.get("data") or {}).get("assets", [{}])[0] or {}
        if a.get("status") == "failed":
            raise RuntimeError("Buffer no pudo procesar el video")
    return aid


MUT = """mutation($input: CreatePostInput!) { createPost(input: $input) {
  ... on PostActionSuccess { post { id dueAt } }
  ... on MutationError { message } } }"""


def crear_post(c, aid, texto, due):
    base = {"channelId": c["channel_id"], "text": texto, "schedulingType": "automatic"}
    if due is None:
        base["mode"] = "shareNow"
    else:
        base.update(mode="customScheduled", dueAt=due.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z"))
    formas = [  # la doc de Buffer muestra assets con un video por id; se prueban las variantes conocidas
        {"assets": [{"video": {"id": aid, "metadata": {"thumbnailOffset": 1500}}}]},
        {"assets": {"videos": [{"id": aid, "metadata": {"thumbnailOffset": 1500}}]}},
        {"assets": [{"video": {"id": aid}}]},
        {"assets": {"videos": [{"id": aid}]}},
    ]
    ult = None
    for f in formas:
        j = gql(c, MUT, {"input": {**base, **f}})
        if "errors" in j:
            ult = j["errors"]; continue
        res = j["data"]["createPost"]
        if res.get("message"):
            raise RuntimeError(f"Buffer rechazó la publicación: {res['message']}")
        return res["post"]
    raise RuntimeError(f"createPost no aceptó ninguna forma (corre --esquema y envía el resultado): {ult}")


def estado():
    c = cfg()
    q = """query($i: PostsInput!) { posts(input: $i, first: 30) { edges { node { id status dueAt sentAt text error { message } } } } }"""
    j = gql(c, q, {"i": {"organizationId": c["organization_id"], "filter": {"channelIds": [c["channel_id"]]}}})
    if "errors" in j:  # campos opcionales que puedan no existir
        q = q.replace(" error { message }", "").replace(" sentAt", "")
        j = gql(c, q, {"i": {"organizationId": c["organization_id"], "filter": {"channelIds": [c["channel_id"]]}}})
    if "errors" in j:
        sys.exit(f"Error: {j['errors']}")
    for e in j["data"]["posts"]["edges"]:
        n = e["node"]
        print(f"{n.get('status','?'):10} {n.get('dueAt')}  {(n.get('text') or '')[:50]!r}  {n.get('error') or ''}")


def cola(path, confirmo):
    c = cfg()
    if "channel_id" not in c:
        sys.exit("Primero: --configurar")
    reg = json.loads(REG.read_text(encoding="utf-8")) if REG.exists() else {}
    for it in json.loads(Path(path).read_text(encoding="utf-8")):
        clave = it["clave"]
        if clave in reg:
            print(f"= {clave}: ya enviado ({reg[clave].get('dueAt')})"); continue
        video = Path(it.get("video") or Path(it["carpeta"]) / "reel_9x16.mp4")
        if not video.exists() and it.get("buscar"):  # buscar la carpeta por nombre dentro de ENTREGABLE
            hall = sorted(Path(r"C:\IA\ENTREGABLE").rglob(f"*{it['buscar']}*/**/reel_9x16.mp4")) + \
                   sorted(Path(r"C:\IA\ENTREGABLE").rglob(f"*{it['buscar']}*/reel_9x16.mp4"))
            if hall:
                video = hall[0]
        if not it.get("texto") and not it.get("publicar_json"):
            for cand in [video.parent / "publicar.json", video.parent.parent / "publicar.json"]:
                if cand.exists():
                    it["publicar_json"] = str(cand); break
        if not video.exists():
            print(f"! {clave}: no encuentro {video}"); continue
        texto = it.get("texto") or json.loads(Path(it["publicar_json"]).read_text(encoding="utf-8"))["texto_ig"]
        texto = texto[:2200]
        due = None if it.get("cuando", "ahora") == "ahora" else \
            datetime.strptime(it["cuando"], "%Y-%m-%d %H:%M").replace(tzinfo=COL)
        if due and due < datetime.now(COL) + timedelta(minutes=10):
            print(f"! {clave}: la hora {it['cuando']} ya pasó o es muy pronto; cámbiala o pon \"ahora\""); continue
        mb = video.stat().st_size / 1e6
        if not confirmo:
            print(f"(simulado) {clave}: {video.name} {mb:.1f} MB -> {it.get('cuando','ahora')} | {texto[:60]!r}"); continue
        print(f"> {clave}: subiendo {mb:.1f} MB ...", flush=True)
        aid = subir_video(c, video)
        post = crear_post(c, aid, texto, due)
        reg[clave] = {"post_id": post["id"], "dueAt": post.get("dueAt"), "enviado": datetime.now(COL).isoformat(timespec="minutes")}
        REG.parent.mkdir(parents=True, exist_ok=True)
        REG.write_text(json.dumps(reg, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"  OK programado en Buffer: {post}")
    if not confirmo:
        print("\nSimulación. Para subir de verdad agrega --confirmo")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--configurar", action="store_true")
    p.add_argument("--esquema", action="store_true")
    p.add_argument("--estado", action="store_true")
    p.add_argument("--cola")
    p.add_argument("--confirmo", action="store_true")
    a = p.parse_args()
    if a.configurar: configurar()
    elif a.esquema: esquema()
    elif a.estado: estado()
    elif a.cola: cola(a.cola, a.confirmo)
    else: p.print_help()
