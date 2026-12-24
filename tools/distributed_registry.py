#!/usr/bin/env python3
"""Auditable PostgreSQL 16 Distributed Resource Registry (zero plaintext secrets).

Tracks Gmail accounts mapped to GitHub / Google Drive / Hugging Face / Kaggle
services with explicit quota, phone verification, cooldown, and asset assignment.
Never stores passwords, OAuth tokens, or API key values (only vault_ref pointers).
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import psycopg

DSN = os.environ.get("POLYDIM_PG_DSN", "dbname=polydim_active_db user=postgres host=localhost")
SECRETS_ROOT = Path(r"E:\email_AGY\.secrets")

DDL = """
CREATE TABLE IF NOT EXISTS distributed_accounts (
    email TEXT PRIMARY KEY,
    account_group TEXT NOT NULL CHECK (account_group IN ('core', 'polydim_pool', 'cursos', 'tnt', 'excluded')),
    chrome_profile_dir TEXT,
    chrome_display_name TEXT,
    secrets_dir TEXT,
    phone_verified BOOLEAN,
    is_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS distributed_service_slots (
    id SERIAL PRIMARY KEY,
    email TEXT NOT NULL REFERENCES distributed_accounts(email) ON DELETE CASCADE,
    service TEXT NOT NULL CHECK (service IN ('gmail', 'github', 'gdrive', 'huggingface', 'kaggle')),
    handle TEXT,
    status TEXT NOT NULL CHECK (status IN ('ACTIVE', 'PROFILE_ONLY', 'NOT_CONFIGURED', 'NEEDS_PHONE_VERIFY', 'COOLDOWN', 'SUSPENDED', 'BLOCKED_DNS')),
    quota_unit TEXT,
    quota_limit NUMERIC,
    quota_used NUMERIC NOT NULL DEFAULT 0,
    assigned_asset TEXT,
    vault_ref_category TEXT,
    vault_ref_key TEXT,
    cooldown_until TIMESTAMPTZ,
    last_verified_at TIMESTAMPTZ,
    notes TEXT,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (email, service)
);

CREATE TABLE IF NOT EXISTS distributed_unmapped_vault_refs (
    vault_category TEXT NOT NULL,
    vault_key TEXT NOT NULL,
    service TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'UNMAPPED_EMAIL',
    notes TEXT,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (vault_category, vault_key)
);

CREATE OR REPLACE VIEW v_distributed_pool_summary AS
SELECT
    a.account_group,
    s.service,
    s.status,
    COUNT(*) AS slots,
    COALESCE(SUM(s.quota_limit), 0) AS total_quota_limit,
    COALESCE(SUM(s.quota_used), 0) AS total_quota_used,
    COUNT(*) FILTER (WHERE s.assigned_asset IS NOT NULL) AS assigned_count
FROM distributed_accounts a
JOIN distributed_service_slots s ON s.email = a.email
WHERE a.is_enabled = TRUE
GROUP BY a.account_group, s.service, s.status
ORDER BY a.account_group, s.service, s.status;
"""

# Known exact mappings (verified in session / PG16 active_vault — zero secrets!)
SECRETS_MAP = {
    "ariel.garcia.traba@gmail.com": "ariel_gmail",
    "cursos.agt@gmail.com": "cursos_agt",
    "cursos.agt.ia@gmail.com": "cursos_agt_ia",
    "cursos.ai.agt@gmail.com": "cursos_ai_agt",
    "polydim.cla.44@gmail.com": "mpat_designer",
    "polidim.ai.einsof@gmail.com": "polidim_ai_einsof",
    "polydim.cla@gmail.com": "polydim_cla",
    "polydim.einsof@gmail.com": "polydim_einsof",
    "polydim.startup@gmail.com": "polydim_startup",
    "polydim.team@gmail.com": "polydim_team",
}

KNOWN_KAGGLE = {
    "ariel.garcia.traba@gmail.com": ("arielgarciat", "ACTIVE", True, "kaggle_api", "kaggle_token_ariel_garcia_traba", "EINSOF3 account_1 (Qwen3-1.7B COMPLETE)"),
    "agt1973@gmail.com": ("agt1973gmailcom", "ACTIVE", True, "kaggle_api", "kaggle_token_agt1973", "EINSOF3 account_2 (granite-4.0-micro COMPLETE)"),
    "polydim.cla@gmail.com": ("arielhgarciatraba", "ACTIVE", True, "kaggle_api", "kaggle_token_polydim_cla", "EINSOF3 account_3 (MiMo-VL-7B v3 FP16 overflow)"),
    "cursos.agt@gmail.com": ("cursosagt", "ACTIVE", True, "kaggle_api", "kaggle_token_cursos_agt", "EINSOF3 account_4 (gemma-4-31B-it v4 COMPLETE + val v2 RUNNING)"),
}

def classify_email(email: str, display_name: str) -> str:
    if email in ("ariel.garcia.traba@gmail.com", "agt1973@gmail.com"):
        return "core"
    if email.startswith(("polydim", "polidim", "einsof")):
        return "polydim_pool"
    if email.startswith("cursos"):
        return "cursos"
    if display_name.upper() == "TNT" or "tradingnewtech" in email:
        return "tnt"
    return "excluded"

def cmd_init_and_sync(_args: argparse.Namespace) -> None:
    ls_path = Path(os.environ["LOCALAPPDATA"]) / r"Google\Chrome\User Data\Local State"
    cache = json.loads(ls_path.read_text(encoding="utf-8", errors="replace")).get("profile", {}).get("info_cache", {})

    with psycopg.connect(DSN) as conn:
        with conn.cursor() as cur:
            cur.execute(DDL)

            synced = 0
            excluded = 0
            for pdir, info in sorted(cache.items()):
                email = (info.get("user_name") or "").strip().lower()
                name = (info.get("name") or "").strip()
                if not email:
                    continue
                grp = classify_email(email, name)
                if grp == "excluded":
                    excluded += 1
                    continue

                sec_dir = SECRETS_MAP.get(email)
                has_token = False
                if sec_dir and (SECRETS_ROOT / sec_dir / "token.json").exists():
                    has_token = True
                phone_ver = KNOWN_KAGGLE[email][2] if email in KNOWN_KAGGLE else (False if grp == "tnt" else None)

                cur.execute(
                    """
                    INSERT INTO distributed_accounts
                        (email, account_group, chrome_profile_dir, chrome_display_name, secrets_dir, phone_verified, is_enabled, notes, updated_at)
                    VALUES (%s, %s, %s, %s, %s, %s, TRUE, %s, NOW())
                    ON CONFLICT (email) DO UPDATE SET
                        account_group = EXCLUDED.account_group,
                        chrome_profile_dir = EXCLUDED.chrome_profile_dir,
                        chrome_display_name = EXCLUDED.chrome_display_name,
                        secrets_dir = COALESCE(EXCLUDED.secrets_dir, distributed_accounts.secrets_dir),
                        phone_verified = COALESCE(EXCLUDED.phone_verified, distributed_accounts.phone_verified),
                        updated_at = NOW()
                    """,
                    (email, grp, pdir, name, sec_dir, phone_ver, "Synced from Chrome Local State (family/edu excluded)"),
                )

                # Ensure 5 service rows exist without clobbering manual updates
                gmail_status = "ACTIVE" if has_token else "PROFILE_ONLY"
                gmail_notes = f"OAuth token.json in .secrets/{sec_dir}" if has_token else "Chrome profile only (no OAuth token.json yet)"
                cur.execute(
                    """
                    INSERT INTO distributed_service_slots (email, service, status, quota_unit, quota_limit, notes)
                    VALUES (%s, 'gmail', %s, 'sends_day', 100, %s)
                    ON CONFLICT (email, service) DO UPDATE SET
                        status = EXCLUDED.status,
                        notes = EXCLUDED.notes,
                        updated_at = NOW()
                    """,
                    (email, gmail_status, gmail_notes),
                )
                # gdrive default 15 GB free quota
                cur.execute(
                    """
                    INSERT INTO distributed_service_slots (email, service, status, quota_unit, quota_limit, notes)
                    VALUES (%s, 'gdrive', 'PROFILE_ONLY', 'GB', 15, 'Google Drive free tier (15 GB)')
                    ON CONFLICT (email, service) DO NOTHING
                    """,
                    (email,),
                )
                # github
                gh_handle = "AGT1973" if email == "agt1973@gmail.com" else None
                gh_status = "ACTIVE" if gh_handle else "NOT_CONFIGURED"
                cur.execute(
                    """
                    INSERT INTO distributed_service_slots (email, service, handle, status, quota_unit, quota_limit, notes)
                    VALUES (%s, 'github', %s, %s, 'release_file_GiB', 2, 'GitHub Release max 2 GiB/file')
                    ON CONFLICT (email, service) DO NOTHING
                    """,
                    (email, gh_handle, gh_status),
                )
                # huggingface
                hf_handle = "Polydim-Einsof" if email == "polydim.einsof@gmail.com" else None
                hf_status = "ACTIVE" if hf_handle else "NOT_CONFIGURED"
                hf_vcat = "api_keys" if hf_handle else None
                hf_vkey = "HuggingFace_Polydim_Einsof" if hf_handle else None
                cur.execute(
                    """
                    INSERT INTO distributed_service_slots (email, service, handle, status, quota_unit, quota_limit, vault_ref_category, vault_ref_key, notes)
                    VALUES (%s, 'huggingface', %s, %s, 'public_repo_downloads', NULL, %s, %s, 'Public weights free; hosted inference paid')
                    ON CONFLICT (email, service) DO NOTHING
                    """,
                    (email, hf_handle, hf_status, hf_vcat, hf_vkey),
                )
                # kaggle
                if email in KNOWN_KAGGLE:
                    kh, kst, _kp, kvcat, kvkey, knote = KNOWN_KAGGLE[email]
                    cur.execute(
                        """
                        INSERT INTO distributed_service_slots
                            (email, service, handle, status, quota_unit, quota_limit, vault_ref_category, vault_ref_key, last_verified_at, notes)
                        VALUES (%s, 'kaggle', %s, %s, 'gpu_hours_week', 30, %s, %s, NOW(), %s)
                        ON CONFLICT (email, service) DO UPDATE SET
                            handle = EXCLUDED.handle,
                            status = EXCLUDED.status,
                            vault_ref_category = EXCLUDED.vault_ref_category,
                            vault_ref_key = EXCLUDED.vault_ref_key,
                            notes = EXCLUDED.notes,
                            updated_at = NOW()
                        """,
                        (email, kh, kst, kvcat, kvkey, knote),
                    )
                elif grp == "tnt":
                    cur.execute(
                        """
                        INSERT INTO distributed_service_slots
                            (email, service, handle, status, quota_unit, quota_limit, vault_ref_category, vault_ref_key, notes)
                        VALUES (%s, 'kaggle', 'tradingnewtech', 'BLOCKED_DNS', 'gpu_hours_week', 30, 'kaggle_api', 'kaggle_token_tradingnewtech', 'EINSOF3 account_5: air-gapped DNS pending Kaggle phone verification')
                        ON CONFLICT (email, service) DO UPDATE SET
                            status = EXCLUDED.status,
                            notes = EXCLUDED.notes,
                            updated_at = NOW()
                        """,
                        (email,),
                    )
                else:
                    cur.execute(
                        """
                        INSERT INTO distributed_service_slots (email, service, status, quota_unit, quota_limit, notes)
                        VALUES (%s, 'kaggle', 'NOT_CONFIGURED', 'gpu_hours_week', 30, 'Requires manual account + phone verification')
                        ON CONFLICT (email, service) DO NOTHING
                        """,
                        (email,),
                    )
                synced += 1

            # Track unmapped active_vault HF pool keys (honest: do not guess which email owns each)
            cur.execute("SELECT category, key_name FROM active_vault WHERE category='api_keys' AND key_name LIKE 'HuggingFace_Pool_%' ORDER BY key_name")
            for cat, kn in cur.fetchall():
                cur.execute(
                    """
                    INSERT INTO distributed_unmapped_vault_refs (vault_category, vault_key, service, status, notes)
                    VALUES (%s, %s, 'huggingface', 'UNMAPPED_EMAIL', 'Assign owner email once confirmed')
                    ON CONFLICT (vault_category, vault_key) DO NOTHING
                    """,
                    (cat, kn),
                )
        conn.commit()
    print(f"SYNC_OK accounts_synced={synced} excluded_non_pool={excluded}")

def cmd_summary(_args: argparse.Namespace) -> None:
    with psycopg.connect(DSN) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT account_group, COUNT(*) FROM distributed_accounts WHERE is_enabled=TRUE GROUP BY 1 ORDER BY 1")
            print("=== DISTRIBUTED ACCOUNTS BY GROUP ===")
            tot = 0
            for g, c in cur.fetchall():
                print(f"  {g:15s}: {c}")
                tot += c
            print(f"  {'TOTAL':15s}: {tot}")

            cur.execute("SELECT account_group, service, status, slots, total_quota_limit, total_quota_used, assigned_count FROM v_distributed_pool_summary")
            print("\n=== SERVICE SLOTS SUMMARY ===")
            for r in cur.fetchall():
                print(f"  {r[0]:13s} | {r[1]:11s} | {r[2]:18s} | slots={r[3]:2d} | quota={r[5]}/{r[4]} | assigned={r[6]}")

            cur.execute("SELECT vault_key, service, status FROM distributed_unmapped_vault_refs ORDER BY 1")
            unm = cur.fetchall()
            print(f"\n=== UNMAPPED VAULT REFS ({len(unm)}) ===")
            for k, svc, st in unm:
                print(f"  {k:28s} | {svc:12s} | {st}")

def cmd_list(args: argparse.Namespace) -> None:
    with psycopg.connect(DSN) as conn:
        with conn.cursor() as cur:
            q = """
                SELECT a.email, a.account_group, a.chrome_profile_dir, s.service, s.handle, s.status, s.quota_used, s.quota_limit, s.assigned_asset
                FROM distributed_accounts a
                JOIN distributed_service_slots s ON s.email = a.email
                WHERE (%s = '' OR s.service = %s)
                  AND (%s = '' OR s.status = %s)
                  AND (%s = '' OR a.account_group = %s)
                ORDER BY a.account_group, a.email, s.service
                LIMIT %s
            """
            cur.execute(q, (args.service, args.service, args.status, args.status, args.group, args.group, args.limit))
            for r in cur.fetchall():
                print(f"  {r[0]:28s} | {r[1]:12s} | {str(r[2]):11s} | {r[3]:11s} | {str(r[4] or '-'):18s} | {r[5]:15s} | q={r[6]}/{r[7]} | asset={r[8] or '-'}")

def cmd_set_service(args: argparse.Namespace) -> None:
    with psycopg.connect(DSN) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE distributed_service_slots
                SET handle = COALESCE(%s, handle),
                    status = COALESCE(%s, status),
                    assigned_asset = COALESCE(%s, assigned_asset),
                    quota_used = COALESCE(%s, quota_used),
                    notes = COALESCE(%s, notes),
                    last_verified_at = NOW(),
                    updated_at = NOW()
                WHERE email = %s AND service = %s
                RETURNING email, service, handle, status, assigned_asset
                """,
                (args.handle, args.status, args.asset, args.quota_used, args.notes, args.email.lower(), args.service),
            )
            row = cur.fetchone()
            if not row:
                raise SystemExit(f"Not found: email={args.email} service={args.service}")
        conn.commit()
    print("UPDATED:", row)

def main() -> None:
    p = argparse.ArgumentParser(description="PG16 Distributed Resource Pool Registry")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("sync-chrome", help="Create schema & sync eligible Gmail accounts from Chrome Local State")
    sub.add_parser("summary", help="Print aggregated summary by group/service/status")
    lp = sub.add_parser("list", help="List service slots")
    lp.add_argument("--service", default="")
    lp.add_argument("--status", default="")
    lp.add_argument("--group", default="")
    lp.add_argument("--limit", type=int, default=100)
    sp = sub.add_parser("set-service", help="Update a service slot")
    sp.add_argument("--email", required=True)
    sp.add_argument("--service", required=True, choices=["gmail", "github", "gdrive", "huggingface", "kaggle"])
    sp.add_argument("--handle", default=None)
    sp.add_argument("--status", default=None)
    sp.add_argument("--asset", default=None)
    sp.add_argument("--quota-used", type=float, default=None)
    sp.add_argument("--notes", default=None)
    args = p.parse_args()
    if args.cmd == "sync-chrome":
        cmd_init_and_sync(args)
    elif args.cmd == "summary":
        cmd_summary(args)
    elif args.cmd == "list":
        cmd_list(args)
    elif args.cmd == "set-service":
        cmd_set_service(args)

if __name__ == "__main__":
    main()
