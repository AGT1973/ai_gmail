r"""
Launcher y Registro Oficial de Perfiles Brave / Chrome (8 cuentas prioritarias).
Sin tocar cookies ni sandboxes: abre directamente el perfil nativo de Brave o Chrome.
Uso:
  py -3.15 E:\email_AGY\tools\launch_profile.py --list
  py -3.15 E:\email_AGY\tools\launch_profile.py --sync-db
  py -3.15 E:\email_AGY\tools\launch_profile.py --open einsof https://www.kaggle.com
  py -3.15 E:\email_AGY\tools\launch_profile.py --open ariel_brave https://discord.com
"""

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

EXECUTABLES = {
    "Chrome": r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "Brave": r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
}

PROFILES = [
    {
        "alias": "ariel_brave",
        "priority": 1,
        "email": "ariel.garcia.traba@gmail.com",
        "browser": "Brave",
        "profile_dir": "Default",
        "display_name": "Brave Default (Principal)",
        "role": "Cuenta principal (Brave — máxima prioridad)",
    },
    {
        "alias": "ariel_chrome",
        "priority": 1,
        "email": "ariel.garcia.traba@gmail.com",
        "browser": "Chrome",
        "profile_dir": "Profile 11",
        "display_name": "0",
        "role": "Cuenta principal en Chrome (respaldo)",
    },
    {
        "alias": "einsof",
        "priority": 2,
        "email": "polydim.einsof@gmail.com",
        "browser": "Chrome",
        "profile_dir": "Profile 101",
        "display_name": "__Polydim.Einsof",
        "role": "Investigación EinsofOS / SOTA / Kaggle / Perplexity",
    },
    {
        "alias": "cla",
        "priority": 3,
        "email": "polydim.cla@gmail.com",
        "browser": "Chrome",
        "profile_dir": "Profile 62",
        "display_name": "polydim.cla.00",
        "role": "Oficial POLYDIM / Evaluadores VIP",
    },
    {
        "alias": "agt1973",
        "priority": 4,
        "email": "agt1973@gmail.com",
        "browser": "Chrome",
        "profile_dir": "Profile 9",
        "display_name": "AGT1973",
        "role": "GitHub / Discord / Hackathones",
    },
    {
        "alias": "cursos_agt",
        "priority": 5,
        "email": "cursos.agt@gmail.com",
        "browser": "Chrome",
        "profile_dir": "Default",
        "display_name": "Cursos agt",
        "role": "Cursos / Cátedra principal",
    },
    {
        "alias": "cursos_ai",
        "priority": 6,
        "email": "cursos.ai.agt@gmail.com",
        "browser": "Chrome",
        "profile_dir": "Profile 3",
        "display_name": "cursos.ai.agt",
        "role": "Cursos IA avanzados",
    },
    {
        "alias": "cursos_agt_ia",
        "priority": 7,
        "email": "cursos.agt.ia@gmail.com",
        "browser": "Chrome",
        "profile_dir": "Profile 7",
        "display_name": "Cursos.AGT.IA",
        "role": "Cursos AGT IA alternativo",
    },
    {
        "alias": "mithril",
        "priority": 8,
        "email": "cursos.mithril@gmail.com",
        "browser": "Chrome",
        "profile_dir": "Profile 48",
        "display_name": "Cursos Mithril",
        "role": "Cursos Mithril",
    },
    {
        "alias": "codegeist_owner",
        "priority": 9,
        "email": "polidim.ai.einsof@gmail.com",
        "browser": "Chrome",
        "profile_dir": "Profile 73",
        "display_name": "polydim.cla.01",
        "role": "Owner de Devpost Codegeist 2026 (submission 1351236)",
    },
]


def inspect_brave_default():
    brave_ls = os.path.expandvars(
        r"%LOCALAPPDATA%\BraveSoftware\Brave-Browser\User Data\Local State"
    )
    if not os.path.exists(brave_ls):
        return None
    with open(brave_ls, "r", encoding="utf-8", errors="ignore") as f:
        data = json.load(f)
    cache = data.get("profile", {}).get("info_cache", {})
    return {k: {"name": v.get("name"), "user_name": v.get("user_name")} for k, v in cache.items()}


def sync_to_pg16():
    import psycopg2

    payload = {
        "executables": EXECUTABLES,
        "brave_info_cache": inspect_brave_default(),
        "priority_profiles": PROFILES,
    }
    conn = psycopg2.connect("dbname=polydim_active_db user=postgres host=localhost port=5432")
    cur = conn.cursor()
    val_json = json.dumps(payload, ensure_ascii=False)
    cur.execute(
        "UPDATE active_vault SET value = %s, updated_at = NOW() WHERE key_name = %s;",
        (val_json, "BROWSER_PROFILES_MAP"),
    )
    if cur.rowcount == 0:
        cur.execute(
            "INSERT INTO active_vault (category, key_name, value) VALUES (%s, %s, %s);",
            ("reference_data", "BROWSER_PROFILES_MAP", val_json),
        )
    conn.commit()
    cur.execute(
        "SELECT key_name, length(value) FROM active_vault WHERE key_name = %s;",
        ("BROWSER_PROFILES_MAP",),
    )
    row = cur.fetchone()
    cur.close()
    conn.close()
    return row


def find_profile(query: str):
    q = query.strip().lower()
    for p in PROFILES:
        if q in (p["alias"].lower(), p["email"].lower(), p["profile_dir"].lower()):
            return p
    for p in PROFILES:
        if q in p["email"].lower() or q in p["alias"].lower():
            return p
    return None


def _detect_running_brave():
    """Detect active Brave --user-data-dir and --remote-debugging-port on Windows."""
    if os.name != "nt":
        return None, None
    try:
        ps = (
            "Get-CimInstance Win32_Process -Filter \"Name='brave.exe'\" | "
            "Where-Object { $_.CommandLine -and $_.CommandLine -notmatch '--type=' } | "
            "Select-Object -ExpandProperty CommandLine"
        )
        out = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command", ps],
            text=True,
            errors="ignore",
            timeout=5,
        )
        for line in out.splitlines():
            line = line.strip()
            if not line:
                continue
            m_dir = re.search(r'--user-data-dir=(?:"([^"]+)"|(\S+))', line)
            m_port = re.search(r'--remote-debugging-port=(\d+)', line)
            user_data_dir = (m_dir.group(1) or m_dir.group(2)) if m_dir else None
            port = int(m_port.group(1)) if m_port else None
            if user_data_dir or port:
                return user_data_dir, port
    except Exception:
        pass
    return None, None


def _cdp_list_pages(port: int):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=2) as r:
            return [t for t in json.loads(r.read().decode("utf-8", errors="ignore")) if t.get("type") == "page"]
    except Exception:
        return None


def launch_profile(query: str, url: str = None):
    prof = find_profile(query)
    if not prof:
        print(f"ERROR: Perfil no encontrado para '{query}'. Usa --list.")
        sys.exit(1)
    exe = EXECUTABLES[prof["browser"]]
    if not os.path.exists(exe):
        print(f"ERROR: Ejecutable no encontrado: {exe}")
        sys.exit(1)

    cmd = [exe]
    cdp_port = None
    before_ids = set()

    if prof["browser"] == "Brave" and prof["profile_dir"] == "Default":
        user_data_dir, cdp_port = _detect_running_brave()
        if user_data_dir:
            cmd.append(f"--user-data-dir={user_data_dir}")
        elif os.path.isdir(r"E:\brave_debug_profile"):
            cmd.append(r"--user-data-dir=E:\brave_debug_profile")
        if cdp_port:
            pages = _cdp_list_pages(cdp_port)
            if pages is not None:
                before_ids = {p.get("id") for p in pages}

    cmd.append(f"--profile-directory={prof['profile_dir']}")
    if url:
        cmd.append(url)

    popen_kwargs = {"close_fds": True}
    if os.name == "nt":
        popen_kwargs["creationflags"] = (
            subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
        )

    subprocess.Popen(cmd, **popen_kwargs)

    activated_title = None
    if cdp_port and url:
        for _ in range(15):
            time.sleep(0.3)
            pages = _cdp_list_pages(cdp_port) or []
            new_pages = [p for p in pages if p.get("id") not in before_ids]
            if new_pages:
                target = new_pages[0]
                try:
                    urllib.request.urlopen(
                        f"http://127.0.0.1:{cdp_port}/json/activate/{target['id']}",
                        timeout=2,
                    ).read()
                except Exception:
                    pass
                activated_title = f"{target.get('title', '')} | {target.get('url', '')}"
                break

    print(
        f"LAUNCHED: {prof['browser']} [{prof['profile_dir']}] ({prof['email']})"
        + (f" -> {url}" if url else "")
    )
    if activated_title:
        print(f"VERIFIED_TAB_ACTIVE: {activated_title}")


def main():
    parser = argparse.ArgumentParser(description="Launcher de perfiles Brave/Chrome prioritarios.")
    parser.add_argument("--list", action="store_true", help="Mostrar tabla de perfiles.")
    parser.add_argument("--sync-db", action="store_true", help="Persistir tabla en PostgreSQL 16.")
    parser.add_argument("--open", metavar="ALIAS_OR_EMAIL", help="Abrir perfil específico.")
    parser.add_argument("url", nargs="?", default=None, help="URL opcional al abrir.")
    args = parser.parse_args()

    if args.sync_db:
        row = sync_to_pg16()
        print("PG16_SYNC_OK:", row)
        print("BRAVE_CACHE:", inspect_brave_default())

    if args.list or (not args.sync_db and not args.open):
        print(f"{'ALIAS':<15} | {'BROWSER':<6} | {'PROFILE DIR':<12} | {'EMAIL':<30} | {'NOMBRE PERFIL'}")
        print("-" * 92)
        for p in PROFILES:
            print(
                f"{p['alias']:<15} | {p['browser']:<6} | {p['profile_dir']:<12} | {p['email']:<30} | {p['display_name']}"
            )

    if args.open:
        launch_profile(args.open, args.url)


if __name__ == "__main__":
    main()
