"""CLI setup & verification for arielgarciat@frba.utn.edu.ar (IMAP/SMTP SSL + PG16)."""

from __future__ import annotations

import argparse
import getpass
import json
from pathlib import Path
import sys

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "skills" / "gmail_a2a" / "scripts"
SECRETS_DIR = Path(__file__).resolve().parent.parent / ".secrets" / "frba_utn"
sys.path.insert(0, str(SCRIPTS_DIR))

import imap_smtp_bridge  # noqa: E402


def _upsert_vault_key(var_name: str, secret_value: str) -> Path:
    vault_dir = Path.home() / ".gandalf_vault"
    vault_dir.mkdir(parents=True, exist_ok=True)
    keys_file = vault_dir / "keys.env"
    lines = keys_file.read_text(encoding="utf-8", errors="replace").splitlines() if keys_file.exists() else []
    new_lines: list[str] = []
    replaced = False
    for line in lines:
        if line.strip().startswith(f"{var_name}="):
            new_lines.append(f"{var_name}={secret_value}")
            replaced = True
        else:
            new_lines.append(line)
    if not replaced:
        new_lines.append(f"{var_name}={secret_value}")
    keys_file.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    return keys_file


def _update_pg16_status(status: str) -> None:
    try:
        import psycopg2
        from datetime import datetime, timezone

        conn = psycopg2.connect("dbname=polydim_active_db user=postgres host=localhost")
        with conn.cursor() as cur:
            cur.execute("SELECT value FROM active_vault WHERE key_name = %s FOR UPDATE;", ("FRBA_UTN_MAIL_CONFIG",))
            row = cur.fetchone()
            if row:
                data = json.loads(row[0]) if isinstance(row[0], str) else dict(row[0])
                data["status"] = status
                data["updated_at"] = datetime.now(timezone.utc).isoformat()
                cur.execute(
                    "UPDATE active_vault SET value = %s, updated_at = NOW() WHERE key_name = %s;",
                    (json.dumps(data, ensure_ascii=False), "FRBA_UTN_MAIL_CONFIG"),
                )
        conn.commit()
        conn.close()
    except Exception as exc:
        print(f"[WARN] No se pudo actualizar active_vault en PG16: {exc}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Setup & verify FRBA UTN email (IMAP/SMTP SSL)")
    parser.add_argument("--check-tls", action="store_true", help="Verify live SSL/TLS handshake to imap/smtp.gmail.com")
    parser.add_argument("--set-app-password", action="store_true", help="Store Google App Password in ~/.gandalf_vault/keys.env and verify login")
    parser.add_argument("--test", action="store_true", help="Test live IMAP & SMTP login for frba_utn")
    args = parser.parse_args()

    if not (args.check_tls or args.set_app_password or args.test):
        parser.print_help()
        return 0

    if args.check_tls:
        res = imap_smtp_bridge.test_tls_endpoints()
        print(json.dumps(res, ensure_ascii=False, indent=2))
        if not res["ok"]:
            return 1

    if args.set_app_password:
        pw = getpass.getpass("Google App Password (16 chars) para arielgarciat@frba.utn.edu.ar: ").strip().replace(" ", "")
        if not pw:
            print("ERROR: App Password vacía. Abortado.")
            return 1
        vault_path = _upsert_vault_key("FRBA_UTN_APP_PASSWORD", pw)
        print(f"OK: FRBA_UTN_APP_PASSWORD guardada localmente en {vault_path}")
        res = imap_smtp_bridge.test_credentials(str(SECRETS_DIR))
        print(json.dumps(res, ensure_ascii=False, indent=2))
        if res.get("ok"):
            _update_pg16_status("ACTIVE_IMAP_SMTP_VERIFIED")
            return 0
        _update_pg16_status("APP_PASSWORD_FAILED_CHECK")
        return 1

    if args.test:
        res = imap_smtp_bridge.test_credentials(str(SECRETS_DIR))
        print(json.dumps(res, ensure_ascii=False, indent=2))
        if res.get("ok"):
            _update_pg16_status("ACTIVE_IMAP_SMTP_VERIFIED")
            return 0
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
