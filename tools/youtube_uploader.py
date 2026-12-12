r"""
Sovereign YouTube Uploader & Weekly Scheduler ($0 USD · Zero AI Token Waste)
Supports 2 isolated subchannels (Spanish & English) under polydim.einsof@gmail.com.

Usage:
  py -3.15 E:\email_AGY\tools\youtube_uploader.py --check
  py -3.15 E:\email_AGY\tools\youtube_uploader.py --auth es
  py -3.15 E:\email_AGY\tools\youtube_uploader.py --auth en
  py -3.15 E:\email_AGY\tools\youtube_uploader.py --split-weekly
  py -3.15 E:\email_AGY\tools\youtube_uploader.py --upload --lang es --file "E:\SUITE\_______pptx\POLYDIM_SIN_TOKENS_NIVEL_INICIAL_2026_12.mp4" --privacy unlisted
  py -3.15 E:\email_AGY\tools\youtube_uploader.py --upload-weekly-series --lang es --start-date 2026-12-14 --dry-run
"""
import argparse
import datetime as dt
import json
import subprocess
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SECRETS_DIR = Path(r"E:\email_AGY\.secrets\polydim_einsof")
CLIENT_SECRETS = SECRETS_DIR / "credentials.json"
TOKEN_MAP = {
    "es": SECRETS_DIR / "token_youtube_es.json",
    "en": SECRETS_DIR / "token_youtube_en.json",
}
SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
]

BASE_DIR = Path(r"E:\SUITE\_______pptx")
FULL_VIDEOS = {
    "es": BASE_DIR / "POLYDIM_SIN_TOKENS_NIVEL_INICIAL_2026_12.mp4",
    "en": BASE_DIR / "POLYDIM_NO_TOKENS_INITIAL_LEVEL_2026_12.mp4",
    "es_pymes": BASE_DIR / "POLYDIM_PYMES_DATACENTERS_2026_12.mp4",
    "en_smes": BASE_DIR / "POLYDIM_SMES_DATACENTERS_2026_12.mp4",
}

PRINCIPAL_VIDEOS = [
    {
        "key": "es_init",
        "lang": "es",
        "file": BASE_DIR / "POLYDIM_SIN_TOKENS_NIVEL_INICIAL_2026_12.mp4",
        "thumb": BASE_DIR / "miniaturas" / "thumb_es_principal.jpg",
        "title": "IA sin Tokens (Nivel Inicial) — POLYDIM / PMTP explicado sin matemática",
        "desc": "Presentación introductoria sobre cómo POLYDIM y PMTP reemplazan el cuello de botella de tokens 1D por memoria continua.\nRepo: https://github.com/AGT1973/POLYDIM_EinSof\nAutor: Ariel García Traba (Independent Research / POLYDIM-EinsofOS).",
        "tags": ["POLYDIM", "PMTP", "Inteligencia Artificial", "Sin Tokens", "Computación Cuántica"],
    },
    {
        "key": "en_init",
        "lang": "en",
        "file": BASE_DIR / "POLYDIM_NO_TOKENS_INITIAL_LEVEL_2026_12.mp4",
        "thumb": BASE_DIR / "miniaturas" / "thumb_en_principal.jpg",
        "title": "AI Without Tokens (Initial Level) — POLYDIM / PMTP Explained Without Math",
        "desc": "Introductory presentation on how POLYDIM and PMTP replace the 1D token bottleneck with continuous manifold memory.\nRepo: https://github.com/AGT1973/POLYDIM_EinSof\nAuthor: Ariel García Traba (Independent Research / POLYDIM-EinsofOS).",
        "tags": ["POLYDIM", "PMTP", "AI", "No Tokens", "Quantum Computing"],
    },
    {
        "key": "es_pymes",
        "lang": "es",
        "file": BASE_DIR / "POLYDIM_PYMES_DATACENTERS_2026_12.mp4",
        "thumb": BASE_DIR / "miniaturas" / "thumb_pymes_es_principal.jpg",
        "title": "POLYDIM Parte 2: PyMEs, Datacenters 4x–5x y Computación Cuántica",
        "desc": "Impacto práctico en PyMEs, eficiencia 4x–5x en datacenters y desacople termodinámico en computación cuántica.\nRepo: https://github.com/AGT1973/POLYDIM_EinSof\nAutor: Ariel García Traba (Independent Research / POLYDIM-EinsofOS).",
        "tags": ["POLYDIM", "PMTP", "PyMEs", "Datacenters", "Computación Cuántica"],
    },
    {
        "key": "en_smes",
        "lang": "en",
        "file": BASE_DIR / "POLYDIM_SMES_DATACENTERS_2026_12.mp4",
        "thumb": BASE_DIR / "miniaturas" / "thumb_smes_en_principal.jpg",
        "title": "POLYDIM Part 2: SMEs, 4x–5x Datacenters & Quantum Computing",
        "desc": "Practical impact for SMEs, 4x–5x datacenter efficiency, and thermodynamic decoupling in quantum computing.\nRepo: https://github.com/AGT1973/POLYDIM_EinSof\nAuthor: Ariel García Traba (Independent Research / POLYDIM-EinsofOS).",
        "tags": ["POLYDIM", "PMTP", "SMEs", "Datacenters", "Quantum Computing"],
    },
]

WEEKLY_CHAPTERS = {
    "es": [
        (1, 0.0, 70.0, "Parte 1: ¿Y si no tokenizamos más… cómo nos cobran? (Taller de LEGO)",
         "Capítulo 1 de 6: La pregunta clave de negocio y la analogía del Taller de LEGO.\nRepo: https://github.com/AGT1973/POLYDIM_EinSof\nAutor: Ariel García Traba (Independent Research / POLYDIM-EinsofOS)."),
        (2, 70.0, 149.0, "Parte 2: El viaje clásico — Texto → Tokens → Vector → Embudo NLP 1D",
         "Capítulo 2 de 6: Cómo viaja una frase hoy y por qué el texto en fila india frena a la IA.\nRepo: https://github.com/AGT1973/POLYDIM_EinSof\nAutor: Ariel García Traba (Independent Research / POLYDIM-EinsofOS)."),
        (3, 149.0, 223.0, "Parte 3: Por qué el 80–90% del gasto se va en traducciones y relecturas",
         "Capítulo 3 de 6: Agentes hablando en texto, retrabajos y efecto bola de nieve.\nRepo: https://github.com/AGT1973/POLYDIM_EinSof\nAutor: Ariel García Traba (Independent Research / POLYDIM-EinsofOS)."),
        (4, 223.0, 284.0, "Parte 4: POLYDIM / PMTP — Memoria virtual continua y Cowork Humano 1D",
         "Capítulo 4 de 6: Llaves de memoria en lugar de texto y colapso 1D solo para humanos.\nRepo: https://github.com/AGT1973/POLYDIM_EinSof\nAutor: Ariel García Traba (Independent Research / POLYDIM-EinsofOS)."),
        (5, 284.0, 325.0, "Parte 5: Éxito en Cuántica — Todo queda dentro de la QPU hasta el final",
         "Capítulo 5 de 6: Analogía del cuarto oscuro y medición única final al silicio.\nRepo: https://github.com/AGT1973/POLYDIM_EinSof\nAutor: Ariel García Traba (Independent Research / POLYDIM-EinsofOS)."),
        (6, 325.0, 377.0, "Parte 6: Cómo nos cobran sin tokens + Ejemplo cotidiano y cierre",
         "Capítulo 6 de 6: Tres modelos de facturación sin peaje por palabra.\nRepo: https://github.com/AGT1973/POLYDIM_EinSof\nAutor: Ariel García Traba (Independent Research / POLYDIM-EinsofOS)."),
    ],
    "en": [
        (1, 0.0, 61.0, "Part 1: What If We Stop Tokenizing… How Do They Charge Us? (LEGO Workshop)",
         "Episode 1 of 6: The core billing question and the LEGO workshop analogy.\nRepo: https://github.com/AGT1973/POLYDIM_EinSof\nAuthor: Ariel García Traba (Independent Research / POLYDIM-EinsofOS)."),
        (2, 61.0, 133.0, "Part 2: The Classic Trip — Text → Tokens → Vector → 1D NLP Funnel",
         "Episode 2 of 6: How prompts travel today and why single-file text slows AI down.\nRepo: https://github.com/AGT1973/POLYDIM_EinSof\nAuthor: Ariel García Traba (Independent Research / POLYDIM-EinsofOS)."),
        (3, 133.0, 200.0, "Part 3: Why 80–90% of Agent Spend Goes to Translation & Re-Reading",
         "Episode 3 of 6: Text-based agent loops, ambiguity rework, and the re-reading snowball.\nRepo: https://github.com/AGT1973/POLYDIM_EinSof\nAuthor: Ariel García Traba (Independent Research / POLYDIM-EinsofOS)."),
        (4, 200.0, 254.0, "Part 4: POLYDIM / PMTP — Continuous Virtual Memory & 1D Human Cowork",
         "Episode 4 of 6: Tiny memory keys instead of text and 1D collapse strictly for humans.\nRepo: https://github.com/AGT1973/POLYDIM_EinSof\nAuthor: Ariel García Traba (Independent Research / POLYDIM-EinsofOS)."),
        (5, 254.0, 291.0, "Part 5: Quantum Success — Everything Stays Inside the QPU Until the End",
         "Episode 5 of 6: The photo darkroom analogy and single final readout to silicon.\nRepo: https://github.com/AGT1973/POLYDIM_EinSof\nAuthor: Ariel García Traba (Independent Research / POLYDIM-EinsofOS)."),
        (6, 291.0, 342.0, "Part 6: Billing Without Tokens + Everyday Workflow & Takeaways",
         "Episode 6 of 6: Three transparent billing models without word tolls.\nRepo: https://github.com/AGT1973/POLYDIM_EinSof\nAuthor: Ariel García Traba (Independent Research / POLYDIM-EinsofOS)."),
    ],
}


def get_service(lang: str, interactive: bool = False):
    tok_path = TOKEN_MAP[lang]
    creds = None
    if tok_path.exists():
        creds = Credentials.from_authorized_user_file(str(tok_path), SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
            tok_path.write_text(creds.to_json(), encoding="utf-8")
        elif interactive:
            flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRETS), SCOPES)
            print(f"[AUTH {lang.upper()}] En el navegador elegí el subcanal {'ESPAÑOL' if lang == 'es' else 'ENGLISH'} al autorizar.")
            creds = flow.run_local_server(port=0, prompt="select_account consent", access_type="offline")
            tok_path.write_text(creds.to_json(), encoding="utf-8")
        else:
            raise RuntimeError(f"Falta autorizar el subcanal '{lang}'. Ejecutá: py -3.15 {__file__} --auth {lang}")
    return build("youtube", "v3", credentials=creds)


def cmd_check():
    status = {"client_secrets_exists": CLIENT_SECRETS.exists(), "channels": {}}
    for lang, tok_path in TOKEN_MAP.items():
        if not tok_path.exists():
            status["channels"][lang] = {"authorized": False, "token_file": str(tok_path)}
        else:
            try:
                yt = get_service(lang, interactive=False)
                resp = yt.channels().list(part="snippet", mine=True).execute()
                items = resp.get("items", [])
                ch = items[0] if items else {}
                status["channels"][lang] = {
                    "authorized": True,
                    "channel_id": ch.get("id"),
                    "title": (ch.get("snippet") or {}).get("title"),
                    "custom_url": (ch.get("snippet") or {}).get("customUrl"),
                }
            except Exception as e:
                status["channels"][lang] = {"authorized": False, "error": str(e)}
    print(json.dumps(status, ensure_ascii=False, indent=2))


def cmd_auth(lang: str):
    yt = get_service(lang, interactive=True)
    resp = yt.channels().list(part="snippet", mine=True).execute()
    items = resp.get("items", [])
    ch = items[0] if items else {}
    print(json.dumps({
        "lang": lang,
        "status": "AUTHORIZED",
        "channel_id": ch.get("id"),
        "title": (ch.get("snippet") or {}).get("title"),
        "custom_url": (ch.get("snippet") or {}).get("customUrl"),
    }, ensure_ascii=False, indent=2))


def cmd_split_weekly():
    summary = {}
    for lang, src in ((k, FULL_VIDEOS[k]) for k in ("es", "en")):
        if not src.exists():
            raise FileNotFoundError(src)
        out_dir = BASE_DIR / f"semanal_{lang}"
        out_dir.mkdir(parents=True, exist_ok=True)
        parts_info = []
        for num, t0, t1, title, _ in WEEKLY_CHAPTERS[lang]:
            out_file = out_dir / f"parte_{num:02d}_{lang}.mp4"
            dur = round(t1 - t0, 3)
            subprocess.run(
                [
                    "ffmpeg", "-y", "-v", "error",
                    "-ss", f"{t0:.3f}", "-i", str(src), "-t", f"{dur:.3f}",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "128k",
                    "-movflags", "+faststart",
                    str(out_file),
                ],
                check=True,
            )
            parts_info.append({"part": num, "file": out_file.name, "bytes": out_file.stat().st_size, "sec": dur})
        summary[lang] = parts_info
    print(json.dumps(summary, ensure_ascii=False, indent=2))


def upload_video(yt, lang: str, file_path: Path, title: str, description: str, tags: list, privacy: str, publish_at: str = None, thumb_path: Path = None, dry_run: bool = False):
    body = {
        "snippet": {
            "title": title[:100],
            "description": description[:5000],
            "tags": tags,
            "categoryId": "28",  # Science & Technology
            "defaultLanguage": lang,
            "defaultAudioLanguage": lang,
        },
        "status": {
            "privacyStatus": "private" if publish_at else privacy,
            "selfDeclaredMadeForKids": False,
        },
    }
    if publish_at:
        body["status"]["publishAt"] = publish_at
    if dry_run:
        return {"dry_run": True, "file": str(file_path), "thumb": str(thumb_path) if thumb_path else None, "size": file_path.stat().st_size, "body": body}
    media = MediaFileUpload(str(file_path), chunksize=4 * 1024 * 1024, resumable=True, mimetype="video/mp4")
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    vid = resp.get("id")
    thumb_ok = False
    if vid and thumb_path and thumb_path.exists():
        yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(thumb_path), mimetype="image/jpeg")).execute()
        thumb_ok = True
    return {"video_id": vid, "url": f"https://youtu.be/{vid}", "thumb_set": thumb_ok, "status": resp.get("status")}


def cmd_upload_weekly_series(lang: str, start_date: str, privacy: str, dry_run: bool):
    yt = None if dry_run else get_service(lang, interactive=False)
    base_dt = dt.datetime.strptime(start_date, "%Y-%m-%d").replace(hour=15, minute=0, second=0, tzinfo=dt.timezone.utc)
    tags = ["POLYDIM", "PMTP", "AI", "Quantum Computing", "Zero Math"] if lang == "en" else ["POLYDIM", "PMTP", "Inteligencia Artificial", "Computación Cuántica", "Sin Matemática"]
    out_dir = BASE_DIR / f"semanal_{lang}"
    thumb_dir = BASE_DIR / "miniaturas"
    results = []
    for num, _, _, title, desc in WEEKLY_CHAPTERS[lang]:
        fpath = out_dir / f"parte_{num:02d}_{lang}.mp4"
        if not fpath.exists():
            raise FileNotFoundError(f"Ejecutá primero --split-weekly (falta {fpath})")
        tpath = thumb_dir / f"thumb_parte_{num:02d}_{lang}.jpg"
        pub_dt = (base_dt + dt.timedelta(days=7 * (num - 1))).strftime("%Y-%m-%dT%H:%M:%SZ")
        res = upload_video(yt, lang, fpath, title, desc, tags, privacy=privacy, publish_at=pub_dt, thumb_path=tpath, dry_run=dry_run)
        results.append(res)
    print(json.dumps(results, ensure_ascii=False, indent=2))


def cmd_upload_all4(privacy: str, dry_run: bool):
    services = {}
    results = []
    for item in PRINCIPAL_VIDEOS:
        fpath = item["file"]
        if not fpath.exists():
            raise FileNotFoundError(fpath)
        lang = item["lang"]
        yt = None
        if not dry_run:
            if lang not in services:
                services[lang] = get_service(lang, interactive=False)
            yt = services[lang]
        res = upload_video(
            yt, lang, fpath, item["title"], item["desc"], item["tags"],
            privacy=privacy, thumb_path=item["thumb"], dry_run=dry_run,
        )
        res["key"] = item["key"]
        results.append(res)
    print(json.dumps(results, ensure_ascii=False, indent=2))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--auth", choices=["es", "en"])
    ap.add_argument("--split-weekly", action="store_true")
    ap.add_argument("--upload", action="store_true")
    ap.add_argument("--upload-all4", action="store_true")
    ap.add_argument("--upload-weekly-series", action="store_true")
    ap.add_argument("--lang", choices=["es", "en"], default="es")
    ap.add_argument("--file")
    ap.add_argument("--title")
    ap.add_argument("--desc-file")
    ap.add_argument("--privacy", choices=["private", "unlisted", "public"], default="unlisted")
    ap.add_argument("--publish-at")
    ap.add_argument("--thumb")
    ap.add_argument("--start-date", default="2026-12-14")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if args.check:
        cmd_check()
    elif args.auth:
        cmd_auth(args.auth)
    elif args.split_weekly:
        cmd_split_weekly()
    elif args.upload:
        if not args.file or not args.title:
            raise SystemExit("--upload requiere --file y --title")
        desc = Path(args.desc_file).read_text(encoding="utf-8") if args.desc_file else args.title
        yt = None if args.dry_run else get_service(args.lang, interactive=False)
        tags = ["POLYDIM", "PMTP", "AI"] if args.lang == "en" else ["POLYDIM", "PMTP", "IA"]
        tpath = Path(args.thumb) if args.thumb else None
        print(json.dumps(upload_video(yt, args.lang, Path(args.file), args.title, desc, tags, args.privacy, args.publish_at, tpath, args.dry_run), ensure_ascii=False, indent=2))
    elif args.upload_all4:
        cmd_upload_all4(args.privacy, args.dry_run)
    elif args.upload_weekly_series:
        cmd_upload_weekly_series(args.lang, args.start_date, args.privacy, args.dry_run)
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
