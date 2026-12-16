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
UPLOAD_LEDGER_PATH = SECRETS_DIR / "youtube_upload_ledger.json"
EXPECTED_CHANNEL_ID = "UCjeUvw09Y1YfyLTIygXGYMw"
OAUTH_TIMEOUT_SEC = 300
TOKEN_MAP = {
    "es": SECRETS_DIR / "token_youtube_es.json",
    "en": SECRETS_DIR / "token_youtube_en.json",
}
SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/youtube.force-ssl",
]

BASE_DIR = Path(r"E:\SUITE\_______pptx")
PLAYLIST_IDS = {
    "es": "PLIeHeZFkwdKg",
    "en": "PLSBqsAlYqygc",
}

EXISTING_LIVE_THUMBS = [
    ("Occki2mjnUw", "es_init", BASE_DIR / "miniaturas" / "thumb_es_principal.jpg"),
    ("Rn2igREFZ4k", "en_init", BASE_DIR / "miniaturas" / "thumb_en_principal.jpg"),
    ("QTAtBCAk28k", "es_pymes", BASE_DIR / "miniaturas" / "thumb_pymes_es_principal.jpg"),
    ("OJW6KAPg_J8", "en_smes", BASE_DIR / "miniaturas" / "thumb_smes_en_principal.jpg"),
]

MVM_LAB_DIR = Path(r"E:\SUITE\einsof_mvm_lab")
VIDEO3_VIDEOS = [
    {
        "key": "es_mvms",
        "lang": "es",
        "file": BASE_DIR / "POLYDIM_VIDEO3_MVMS_ES_2026_12.mp4",
        "thumb": BASE_DIR / "miniaturas" / "thumb_mvms_es_principal.jpg",
        "playlist_id": PLAYLIST_IDS["es"],
        "title": "POLYDIM Parte 3: MVMs (Micro Vector Models) — 0.318 MB RAM y 0 Tokens Internos",
        "tags": ["POLYDIM", "PMTP", "Mathesis", "MVM", "Inteligencia Artificial", "Sin Tokens", "Agentes IA"],
    },
    {
        "key": "en_mvms",
        "lang": "en",
        "file": BASE_DIR / "POLYDIM_VIDEO3_MVMS_EN_2026_12.mp4",
        "thumb": BASE_DIR / "miniaturas" / "thumb_mvms_en_principal.jpg",
        "playlist_id": PLAYLIST_IDS["en"],
        "title": "POLYDIM Part 3: MVMs (Micro Vector Models) — 0.318 MB RAM & 0 Internal Tokens",
        "tags": ["POLYDIM", "PMTP", "Mathesis", "MVM", "AI", "No Tokens", "AI Agents"],
    },
]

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


def _load_upload_ledger() -> dict:
    if UPLOAD_LEDGER_PATH.exists():
        try:
            return json.loads(UPLOAD_LEDGER_PATH.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def _save_upload_ledger(ledger: dict) -> None:
    UPLOAD_LEDGER_PATH.parent.mkdir(parents=True, exist_ok=True)
    UPLOAD_LEDGER_PATH.write_text(json.dumps(ledger, ensure_ascii=False, indent=2), encoding="utf-8")


def _verify_target_channel(yt) -> dict:
    """Fail-closed guard: ensures OAuth token belongs to @EinSofPolydim before any mutation."""
    resp = yt.channels().list(part="snippet,contentDetails", mine=True).execute()
    items = resp.get("items", [])
    if not items:
        raise RuntimeError("No se encontró ningún canal de YouTube para el token OAuth actual.")
    ch = items[0]
    cid = ch.get("id")
    title = (ch.get("snippet") or {}).get("title")
    if cid != EXPECTED_CHANNEL_ID:
        raise RuntimeError(
            f"GUARDIA DE CANAL ABORTADA: token pertenece a '{cid}' ({title}), "
            f"esperado '{EXPECTED_CHANNEL_ID}' (@EinSofPolydim)."
        )
    return ch


def _list_existing_uploads_by_title(yt, ch: dict) -> dict:
    """Returns {normalized_title: video_id} for recent uploads on the verified channel."""
    uploads_pl = (ch.get("contentDetails") or {}).get("relatedPlaylists", {}).get("uploads")
    if not uploads_pl:
        return {}
    existing = {}
    page_token = None
    for _ in range(4):  # up to 200 recent videos
        resp = yt.playlistItems().list(
            part="snippet", playlistId=uploads_pl, maxResults=50, pageToken=page_token
        ).execute()
        for it in resp.get("items", []):
            sn = it.get("snippet") or {}
            t = (sn.get("title") or "").strip().lower()
            vid = (sn.get("resourceId") or {}).get("videoId")
            if t and vid:
                existing[t] = vid
        page_token = resp.get("nextPageToken")
        if not page_token:
            break
    return existing


def get_service(lang: str, interactive: bool = False):
    tok_path = TOKEN_MAP[lang]
    if not tok_path.exists() and lang == "en" and TOKEN_MAP["es"].exists():
        # Canal único @EinSofPolydim aloja ES y EN bajo el mismo OAuth token
        tok_path = TOKEN_MAP["es"]
    creds = None
    if tok_path.exists():
        creds = Credentials.from_authorized_user_file(str(tok_path), SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
            tok_path.write_text(creds.to_json(), encoding="utf-8")
        elif interactive:
            import http.server
            import secrets
            import time
            import urllib.parse
            flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRETS), SCOPES)
            code_box = {}
            expected_state = secrets.token_urlsafe(32)

            class _CbHandler(http.server.BaseHTTPRequestHandler):
                def do_GET(self):
                    qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
                    if "error" in qs:
                        code_box["error"] = qs["error"][0]
                        self.send_response(400)
                        self.send_header("Content-Type", "text/html; charset=utf-8")
                        self.end_headers()
                        self.wfile.write(b"<h2>Autorizacion cancelada o rechazada por el usuario.</h2>")
                        return
                    got_state = (qs.get("state") or [None])[0]
                    if "code" in qs and got_state and secrets.compare_digest(got_state, expected_state):
                        code_box["code"] = qs["code"][0]
                        self.send_response(200)
                        self.send_header("Content-Type", "text/html; charset=utf-8")
                        self.end_headers()
                        self.wfile.write(b"<h2>Autorizacion YouTube OK. Ya podes cerrar esta pestana.</h2>")
                    else:
                        self.send_response(400)
                        self.send_header("Content-Type", "text/html; charset=utf-8")
                        self.end_headers()
                        self.wfile.write(b"<h2>Error OAuth: state invalido o codigo ausente.</h2>")
                def log_message(self, fmt, *args):
                    return

            srv = http.server.HTTPServer(("127.0.0.1", 0), _CbHandler)
            srv.timeout = 1.0
            port = srv.server_address[1]
            flow.redirect_uri = f"http://localhost:{port}/"
            auth_url, _ = flow.authorization_url(
                prompt="select_account consent",
                access_type="offline",
                state=expected_state,
            )
            print(f"[AUTH {lang.upper()}] Elegi polydim.einsof@gmail.com -> canal @EinSofPolydim y hace clic en Permitir.", flush=True)
            print(f"OAUTH_URL={auth_url}", flush=True)
            subprocess.Popen(
                ["py", "-3.15", r"E:\email_AGY\tools\launch_profile.py", "--open", "einsof", auth_url],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            deadline = time.monotonic() + OAUTH_TIMEOUT_SEC
            try:
                while "code" not in code_box and "error" not in code_box:
                    if time.monotonic() > deadline:
                        raise TimeoutError(f"OAuth callback timeout tras {OAUTH_TIMEOUT_SEC}s sin autorizacion.")
                    srv.handle_request()
            finally:
                srv.server_close()
            if "error" in code_box:
                raise RuntimeError(f"OAuth rechazado por Google/usuario: {code_box['error']}")
            flow.fetch_token(code=code_box["code"])
            creds = flow.credentials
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


def _validate_upload_policy(title: str, description: str, allow_no_chapters: bool = False) -> None:
    """Enforces e:\\YouTube\\diseños a tener en cuenta.md before any new YouTube upload."""
    t_low = title.lower()
    if any(ext in t_low for ext in (".mp4", ".mov", ".mkv", ".avi", ".webm")):
        raise ValueError(f"Título inválido (contiene extensión de archivo): {title!r}")
    if "<" in description or ">" in description:
        raise ValueError("La descripción contiene '<' o '>' (YouTube API v3 los rechaza con invalidDescription; usá '≤'/'≥').")
    if not allow_no_chapters and "0:00" not in description and "00:00" not in description:
        raise ValueError(
            "La descripción debe incluir capítulos manuales desde 0:00 (diseños a tener en cuenta.md §3). "
            "Usá --allow-no-chapters solo para Shorts (<60s)."
        )


def _prepare_thumbnail_jpeg(thumb_path: Path) -> Path:
    """Converts/resizes any PNG/JPG thumbnail to 1280x720 RGB JPEG (<2MB) for YouTube thumbnails.set."""
    from PIL import Image
    out_jpg = thumb_path.with_suffix(".yt_1280x720.jpg")
    with Image.open(thumb_path) as im:
        im = im.convert("RGB")
        if im.size != (1280, 720):
            im = im.resize((1280, 720), Image.Resampling.LANCZOS)
        im.save(out_jpg, format="JPEG", quality=92, optimize=True)
    return out_jpg


STUDIO_UI_MANUAL_CHECKLIST = [
    "1. Audiencia: API ya fijó selfDeclaredMadeForKids=False.",
    "2. Doblaje automático IA: en YouTube Studio activar 'Revisión manual antes de publicar'.",
    "3. Capítulos: capítulos manuales 0:00 incluidos en descripción; en Studio desmarcar 'Permitir capítulos automáticos'.",
    "4. Conceptos automáticos y Ubicación: ubicación omitida vía API; en Studio desmarcar 'Conceptos automáticos'.",
    "5. Notificar a suscriptores: controlado vía --notify-subscribers (False por defecto para demos/fuera de serie).",
    "6. Visibilidad: --privacy por defecto 'unlisted'; revisar antes de pasar a 'public' o programar.",
    "7. Remezclas (Shorts): en Studio dejar solo 'Permitir remezclas de audio' o desactivar video.",
    "8. Detección de semejanza: revisar en Studio > Detección de contenido.",
    "9. Pantallas finales: en Studio > Editor > Pantallas finales agregar video recomendado + Suscribirse.",
]


def upload_video(
    yt,
    lang: str,
    file_path: Path,
    title: str,
    description: str,
    tags: list,
    privacy: str,
    publish_at: str = None,
    thumb_path: Path = None,
    dry_run: bool = False,
    notify_subscribers: bool = False,
    allow_no_chapters: bool = False,
):
    _validate_upload_policy(title, description, allow_no_chapters=allow_no_chapters)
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
            "embeddable": True,
            "publicStatsViewable": True,
            "license": "youtube",
        },
    }
    if publish_at:
        body["status"]["publishAt"] = publish_at
    if dry_run:
        return {
            "dry_run": True,
            "file": str(file_path),
            "thumb": str(thumb_path) if thumb_path else None,
            "size": file_path.stat().st_size,
            "notifySubscribers": notify_subscribers,
            "body": body,
            "studio_ui_manual_checklist": STUDIO_UI_MANUAL_CHECKLIST,
        }
    media = MediaFileUpload(str(file_path), chunksize=4 * 1024 * 1024, resumable=True, mimetype="video/mp4")
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media, notifySubscribers=notify_subscribers)
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    vid = resp.get("id")
    thumb_ok = False
    if vid and thumb_path and thumb_path.exists():
        jpg_path = thumb_path if thumb_path.suffix.lower() in (".jpg", ".jpeg") else _prepare_thumbnail_jpeg(thumb_path)
        yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(jpg_path), mimetype="image/jpeg")).execute()
        thumb_ok = True
    return {
        "video_id": vid,
        "url": f"https://youtu.be/{vid}",
        "thumb_set": thumb_ok,
        "notifySubscribers": notify_subscribers,
        "status": resp.get("status"),
        "studio_ui_manual_checklist": STUDIO_UI_MANUAL_CHECKLIST,
    }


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


def _video3_description(lang: str) -> str:
    manifest_p = MVM_LAB_DIR / "video3_media_manifest.json"
    ch_lines = ""
    if manifest_p.exists():
        mf = json.loads(manifest_p.read_text(encoding="utf-8"))
        t = mf[lang]["timings"]
        if lang == "es":
            ch_lines = (
                f"\nCapítulos:\n"
                f"{t[0]['start_mmss']} Bloque 1 · Portada y camión 1D vs. hormigas digitales\n"
                f"{t[3]['start_mmss']} Bloque 2 · Las 10 MVMs reales (everyday_mvms.py) y Stiefel\n"
                f"{t[5]['start_mmss']} Bloque 3 · Benchmarks 1 y 2: latencia, tokens y 0.318 MB CPU\n"
                f"{t[8]['start_mmss']} Bloque 4 · Benchmark 4 vs. Ollama CPU + alcance honesto\n"
                f"{t[12]['start_mmss']} Bloque 5 · Red-Team 100% fail-closed, impacto y serie\n"
            )
        else:
            ch_lines = (
                f"\nChapters:\n"
                f"{t[0]['start_mmss']} Block 1 · Cover & 1D text truck vs. digital ants\n"
                f"{t[3]['start_mmss']} Block 2 · The 10 real MVMs (everyday_mvms.py) & Stiefel\n"
                f"{t[5]['start_mmss']} Block 3 · Benchmarks 1 & 2: latency, tokens & 0.318 MB CPU\n"
                f"{t[8]['start_mmss']} Block 4 · Benchmark 4 vs. CPU Ollama + honest scope\n"
                f"{t[12]['start_mmss']} Block 5 · Red-Team 100% fail-closed, impact & series\n"
            )
    if lang == "es":
        return (
            "Nivel Alto: 10 MVMs (Micro Vector Models) reemplazan cadenas de texto JSON 1D por ruteo vectorial "
            "sin tokens internos, dejando al LLM solo para redactar al humano.\n"
            "Nivel Bajo (Silicio): 10 MVMs en CPU local (413.1 ms totales, 0.318 MB RAM pico, 0 tokens internos, "
            "100% fail-closed 8/8) vs. baseline Ollama CPU en nodo LAN ALADIN (qwen3:1.7b 16,449.5 ms / "
            "mathesis-quantum:1.5b 17,418.1 ms → 39.82x–42.16x; comparación cross-node entre ruteo St(4,64) y decodificación autorregresiva).\n"
            f"{ch_lines}\n"
            "Repo: https://github.com/AGT1973/POLYDIM_EinSof\n"
            "DOI: https://doi.org/10.5281/zenodo.21209973\n"
            "Autor: Ariel García Traba (Independent Research / POLYDIM-EinsofOS)."
        )
    return (
        "High-Level: 10 MVMs (Micro Vector Models) replace 1D JSON text chains with zero-token vector routing, "
        "reserving LLMs strictly for open-ended human prose.\n"
        "Low-Level (Silicon): 10 MVMs on local CPU (413.1 ms total, 0.318 MB peak RAM, 0 internal tokens, "
        "100% fail-closed 8/8) vs. ALADIN LAN CPU Ollama baseline (qwen3:1.7b 16,449.5 ms / "
        "mathesis-quantum:1.5b 17,418.1 ms → 39.82x–42.16x; cross-node comparison of deterministic St(4,64) routing vs. autoregressive decoding).\n"
        f"{ch_lines}\n"
        "Repo: https://github.com/AGT1973/POLYDIM_EinSof\n"
        "DOI: https://doi.org/10.5281/zenodo.21209973\n"
        "Author: Ariel García Traba (Independent Research / POLYDIM-EinsofOS)."
    )


def cmd_set_existing_thumbs():
    yt = get_service("es", interactive=True)
    _verify_target_channel(yt)
    results = []
    for vid, key, tpath in EXISTING_LIVE_THUMBS:
        if not tpath.exists():
            raise FileNotFoundError(tpath)
        resp = yt.thumbnails().set(
            videoId=vid,
            media_body=MediaFileUpload(str(tpath), mimetype="image/jpeg"),
        ).execute()
        results.append({
            "key": key,
            "video_id": vid,
            "thumb": tpath.name,
            "thumb_set": True,
            "items_count": len(resp.get("items", [])),
        })
    print(json.dumps(results, ensure_ascii=False, indent=2))


def cmd_upload_video3(privacy: str, dry_run: bool):
    yt = None if dry_run else get_service("es", interactive=True)
    ch = None if dry_run else _verify_target_channel(yt)
    existing_by_title = {} if dry_run else _list_existing_uploads_by_title(yt, ch)
    ledger = _load_upload_ledger()
    results = []
    for item in VIDEO3_VIDEOS:
        fpath = item["file"]
        tpath = item["thumb"]
        if not fpath.exists():
            raise FileNotFoundError(fpath)
        if not tpath.exists():
            raise FileNotFoundError(tpath)
        desc = _video3_description(item["lang"])
        key = item["key"]
        norm_title = item["title"][:100].strip().lower()

        # Idempotency guard: skip duplicate videos().insert if already in ledger or channel uploads
        prior_vid = (ledger.get(key) or {}).get("video_id") or existing_by_title.get(norm_title)
        if not dry_run and prior_vid:
            res = {
                "video_id": prior_vid,
                "url": f"https://youtu.be/{prior_vid}",
                "skipped_duplicate": True,
                "key": key,
                "playlist_id": item["playlist_id"],
            }
            if not (ledger.get(key) or {}).get("thumb_set") and tpath.exists():
                yt.thumbnails().set(
                    videoId=prior_vid,
                    media_body=MediaFileUpload(str(tpath), mimetype="image/jpeg"),
                ).execute()
                res["thumb_set"] = True
            else:
                res["thumb_set"] = True
            if not (ledger.get(key) or {}).get("playlist_added"):
                yt.playlistItems().insert(
                    part="snippet",
                    body={
                        "snippet": {
                            "playlistId": item["playlist_id"],
                            "resourceId": {"kind": "youtube#video", "videoId": prior_vid},
                        }
                    },
                ).execute()
                res["playlist_added"] = True
            else:
                res["playlist_added"] = True
            ledger[key] = res
            _save_upload_ledger(ledger)
            results.append(res)
            continue

        res = upload_video(
            yt, item["lang"], fpath, item["title"], desc, item["tags"],
            privacy=privacy, thumb_path=tpath, dry_run=dry_run,
        )
        res["key"] = key
        res["playlist_id"] = item["playlist_id"]
        if not dry_run and res.get("video_id"):
            # Persist immediately after upload so a playlist failure cannot cause duplicate uploads on retry
            ledger[key] = dict(res, playlist_added=False)
            _save_upload_ledger(ledger)
            yt.playlistItems().insert(
                part="snippet",
                body={
                    "snippet": {
                        "playlistId": item["playlist_id"],
                        "resourceId": {"kind": "youtube#video", "videoId": res["video_id"]},
                    }
                },
            ).execute()
            res["playlist_added"] = True
            ledger[key] = res
            _save_upload_ledger(ledger)
        results.append(res)
    print(json.dumps(results, ensure_ascii=False, indent=2))


def cmd_upload_all4(privacy: str, dry_run: bool):
    services = {}
    verified = set()
    ledger = _load_upload_ledger()
    results = []
    for item in PRINCIPAL_VIDEOS:
        fpath = item["file"]
        if not fpath.exists():
            raise FileNotFoundError(fpath)
        lang = item["lang"]
        key = item["key"]
        yt = None
        if not dry_run:
            if lang not in services:
                services[lang] = get_service(lang, interactive=False)
            yt = services[lang]
            if lang not in verified:
                _verify_target_channel(yt)
                verified.add(lang)
            prior_vid = (ledger.get(key) or {}).get("video_id")
            if prior_vid:
                results.append({"key": key, "video_id": prior_vid, "url": f"https://youtu.be/{prior_vid}", "skipped_duplicate": True})
                continue
        res = upload_video(
            yt, lang, fpath, item["title"], item["desc"], item["tags"],
            privacy=privacy, thumb_path=item["thumb"], dry_run=dry_run,
        )
        res["key"] = key
        if not dry_run and res.get("video_id"):
            ledger[key] = res
            _save_upload_ledger(ledger)
        results.append(res)
    print(json.dumps(results, ensure_ascii=False, indent=2))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--auth", choices=["es", "en"])
    ap.add_argument("--split-weekly", action="store_true")
    ap.add_argument("--upload", action="store_true")
    ap.add_argument("--upload-all4", action="store_true")
    ap.add_argument("--set-existing-thumbs", action="store_true")
    ap.add_argument("--upload-video3", action="store_true")
    ap.add_argument("--upload-weekly-series", action="store_true")
    ap.add_argument("--lang", choices=["es", "en"], default="es")
    ap.add_argument("--file")
    ap.add_argument("--title")
    ap.add_argument("--desc-file")
    ap.add_argument("--privacy", choices=["private", "unlisted", "public"], default="unlisted")
    ap.add_argument("--publish-at")
    ap.add_argument("--thumb")
    ap.add_argument("--tags", help="Lista de tags separada por coma")
    ap.add_argument("--playlist-id", help="Playlist ID (default según --lang, o 'none' para omitir)")
    ap.add_argument("--ledger-key", help="Clave opcional para persistir en youtube_upload_ledger.json")
    ap.add_argument("--notify-subscribers", action="store_true", help="Notificar suscriptores al publicar (default: False)")
    ap.add_argument("--allow-no-chapters", action="store_true", help="Permitir descripción sin capítulos 0:00 (solo Shorts)")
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
        if not args.dry_run:
            _verify_target_channel(yt)
        tags = [t.strip() for t in args.tags.split(",") if t.strip()] if args.tags else (["POLYDIM", "PMTP", "AI"] if args.lang == "en" else ["POLYDIM", "PMTP", "IA"])
        tpath = Path(args.thumb) if args.thumb else None
        res = upload_video(
            yt, args.lang, Path(args.file), args.title, desc, tags, args.privacy,
            args.publish_at, tpath, args.dry_run,
            notify_subscribers=args.notify_subscribers,
            allow_no_chapters=args.allow_no_chapters,
        )
        pl_id = None if args.playlist_id == "none" else (args.playlist_id or PLAYLIST_IDS.get(args.lang))
        if not args.dry_run and res.get("video_id") and pl_id:
            yt.playlistItems().insert(
                part="snippet",
                body={"snippet": {"playlistId": pl_id, "resourceId": {"kind": "youtube#video", "videoId": res["video_id"]}}},
            ).execute()
            res["playlist_id"] = pl_id
            res["playlist_added"] = True
        if not args.dry_run and res.get("video_id") and args.ledger_key:
            ledger = _load_upload_ledger()
            res["key"] = args.ledger_key
            ledger[args.ledger_key] = res
            _save_upload_ledger(ledger)
        print(json.dumps(res, ensure_ascii=False, indent=2))
    elif args.upload_all4:
        cmd_upload_all4(args.privacy, args.dry_run)
    elif args.set_existing_thumbs:
        cmd_set_existing_thumbs()
    elif args.upload_video3:
        cmd_upload_video3(args.privacy, args.dry_run)
    elif args.upload_weekly_series:
        cmd_upload_weekly_series(args.lang, args.start_date, args.privacy, args.dry_run)
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
