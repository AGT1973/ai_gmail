#!/usr/bin/env python3
"""Monthly SOTA Model Registry Sync & Drift Auditor (read-only on code).

Scheduled via Windows Task Scheduler: \\POLYDIM_SOTA_Models_Monthly_Sync
Runs on the 15th of every month at 09:00 local time.

What it does safely (zero paid API calls, zero auto-edits to code/hooks):
  1. Fetches public OpenRouter live catalog (https://openrouter.ai/api/v1/models).
  2. Compares newest models per tracked family against PG16 active_vault
     (category='reference_data', key_name='SOTA_MODEL_REGISTRY').
  3. Scans recent Gmail model-release alerts (read-only, last 35 days).
  4. Saves a JSON + Markdown drift report in E:\\email_AGY\\DOCUMENTACION\\SOTA\\.
  5. Logs a non-blocking notification row in gandalf_event_queue if new/unlisted
     or potentially retired models are detected.
  6. Never mutates sabios_dispatcher.py, SKILL.md, or CAG hook scripts automatically.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

import psycopg2

OPENROUTER_URL = "https://openrouter.ai/api/v1/models"
REPORT_DIR = Path(r"E:\email_AGY\DOCUMENTACION\SOTA")
SECRETS_DIR = Path(r"E:\email_AGY\.secrets")
GMAIL_ACCOUNTS = ("ariel_gmail", "polydim_einsof", "mpat_designer", "cursos_agt")

FAMILIES = {
    "anthropic": lambda mid: mid.startswith("anthropic/"),
    "google": lambda mid: mid.startswith("google/") and "gemini" in mid,
    "zhipu_glm": lambda mid: mid.startswith("z-ai/") or "glm" in mid.lower(),
    "kimi_moonshot": lambda mid: mid.startswith("moonshotai/") or "kimi" in mid.lower(),
    "openai": lambda mid: mid.startswith("openai/") and any(x in mid for x in ("gpt-5", "gpt-6", "astra", "sol", "terra")),
    "qwen": lambda mid: mid.startswith("qwen/") and any(x in mid for x in ("qwen3.8", "qwen3.9", "qwen4", "qwen5")),
    "deepseek": lambda mid: mid.startswith("deepseek/") and any(x in mid for x in ("v4", "v5", "r2", "r3")),
    "minimax": lambda mid: mid.startswith("minimax/"),
    "xai_grok": lambda mid: mid.startswith("x-ai/"),
    "mistral": lambda mid: mid.startswith("mistralai/") and any(x in mid for x in ("mistral-5", "mistral-6", "large-4", "large-5")),
    "meta": lambda mid: mid.startswith("meta/") or (mid.startswith("meta-llama/") and "llama-4" in mid),
}


def fetch_openrouter_models(timeout: int = 25) -> list[dict]:
    req = urllib.request.Request(OPENROUTER_URL, headers={"User-Agent": "polydim-sota-monthly-sync/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read().decode("utf-8", errors="replace"))
    return payload.get("data", [])


def scan_gmail_alerts(days: int = 35, max_per_acct: int = 12) -> list[dict]:
    alerts: list[dict] = []
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
    except Exception as exc:
        return [{"error": f"google-api unavailable: {exc}"}]

    query = (
        f'newer_than:{days}d ("introducing" OR "now available" OR "new model" OR "deprecated" '
        'OR "retired" OR "artificial analysis" OR "gemini 4" OR "gemini 5" OR "claude opus" '
        'OR "glm-5" OR "kimi k3" OR "mistral 5" OR "muse")'
    )
    skip_re = re.compile(r"kaggle|zulip|arxiv|physlib|mathlib|github|urgente24|academia|belly fat", re.I)
    seen_subjects: set[str] = set()

    for acct in GMAIL_ACCOUNTS:
        tok = SECRETS_DIR / acct / "token.json"
        if not tok.exists():
            continue
        try:
            creds = Credentials.from_authorized_user_file(str(tok))
            if creds.expired and creds.refresh_token:
                creds.refresh(Request())
            svc = build("gmail", "v1", credentials=creds, cache_discovery=False)
            res = svc.users().messages().list(userId="me", q=query, maxResults=max_per_acct).execute()
            for item in res.get("messages", []):
                meta = svc.users().messages().get(
                    userId="me", id=item["id"], format="metadata", metadataHeaders=["From", "Subject", "Date"]
                ).execute()
                hdrs = {h["name"]: h["value"] for h in meta.get("payload", {}).get("headers", [])}
                subj = (hdrs.get("Subject") or "").strip()
                frm = (hdrs.get("From") or "").strip()
                if skip_re.search(subj + " " + frm):
                    continue
                key = subj.lower()[:80]
                if key in seen_subjects:
                    continue
                seen_subjects.add(key)
                alerts.append({
                    "account": acct,
                    "msg_id": item["id"],
                    "date": (hdrs.get("Date") or "")[:25],
                    "from": frm[:80],
                    "subject": subj[:140],
                })
        except Exception as exc:
            alerts.append({"account": acct, "error": str(exc)[:140]})
    return alerts


def compute_diff(models: list[dict], reg: dict) -> dict:
    reg_str = json.dumps(reg).lower()
    live_ids = {m.get("id", "").lower() for m in models}
    cutoff_ts = int((datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=45)).timestamp())

    new_models: dict[str, list[dict]] = {}
    for fam, pred in FAMILIES.items():
        fam_list = [
            m for m in models
            if pred(m.get("id", ""))
            and not m.get("id", "").endswith((":batch", ":extended", ":tee"))
        ]
        fam_list.sort(key=lambda x: x.get("created") or 0, reverse=True)
        for m in fam_list[:6]:
            mid = m.get("id", "")
            created = int(m.get("created") or 0)
            if mid.lower() not in reg_str and created >= cutoff_ts:
                pr = m.get("pricing") or {}
                pin = round(float(pr.get("prompt") or 0) * 1e6, 4)
                pout = round(float(pr.get("completion") or 0) * 1e6, 4)
                new_models.setdefault(fam, []).append({
                    "id": mid,
                    "created_utc": datetime.datetime.fromtimestamp(created, datetime.timezone.utc).strftime("%Y-%m-%d"),
                    "ctx": m.get("context_length"),
                    "usd_per_1m_in": pin,
                    "usd_per_1m_out": pout,
                })

    # Detect OpenRouter IDs explicitly listed in registry that vanished from live catalog
    referenced_or_ids = sorted(set(re.findall(r'"([a-z0-9_.-]+/[a-z0-9_.:-]+)"', reg_str)))
    missing_live = [
        mid for mid in referenced_or_ids
        if "/" in mid
        and mid.split("/")[0] in {
            "anthropic", "google", "z-ai", "moonshotai", "openai", "qwen",
            "deepseek", "minimax", "x-ai", "mistralai", "meta",
        }
        and not mid.endswith(":free")
        and mid not in live_ids
    ]

    return {
        "total_openrouter_live": len(models),
        "new_last_45d_unlisted": new_models,
        "missing_from_openrouter_live": missing_live,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Monthly SOTA model registry drift audit")
    parser.add_argument("--dry-run", action="store_true", help="Do not write PG16 event or report file")
    parser.add_argument("--skip-gmail", action="store_true", help="Skip Gmail release alert scan")
    args = parser.parse_args()

    now_local = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3)))
    stamp = now_local.strftime("%Y%m%d_%H%M%S")

    conn = psycopg2.connect(
        host="localhost",
        dbname="polydim_active_db",
        user="postgres",
        password=os.environ.get("PGPASSWORD", ""),
    )
    cur = conn.cursor()
    cur.execute(
        "SELECT value FROM active_vault WHERE category='reference_data' AND key_name='SOTA_MODEL_REGISTRY' LIMIT 1"
    )
    row = cur.fetchone()
    if not row:
        print("ERROR: SOTA_MODEL_REGISTRY not found in active_vault", file=sys.stderr)
        conn.close()
        return 2
    reg = json.loads(row[0])

    models = fetch_openrouter_models()
    diff = compute_diff(models, reg)
    gmail_alerts = [] if args.skip_gmail else scan_gmail_alerts()

    new_count = sum(len(v) for v in diff["new_last_45d_unlisted"].values())
    miss_count = len(diff["missing_from_openrouter_live"])
    report = {
        "checked_at": now_local.isoformat(timespec="seconds"),
        "dry_run": args.dry_run,
        "summary": {
            "total_openrouter_live": diff["total_openrouter_live"],
            "new_unlisted_45d_count": new_count,
            "missing_from_live_count": miss_count,
            "gmail_alerts_count": len(gmail_alerts),
        },
        "new_last_45d_unlisted": diff["new_last_45d_unlisted"],
        "missing_from_openrouter_live": diff["missing_from_openrouter_live"],
        "gmail_alerts": gmail_alerts[:25],
    }

    print(json.dumps(report, ensure_ascii=False, indent=2))

    if not args.dry_run:
        REPORT_DIR.mkdir(parents=True, exist_ok=True)
        out_json = REPORT_DIR / f"SOTA_MODELS_MONTHLY_DIFF_{stamp}.json"
        out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

        # Record latest status in active_vault (audit key, never overwrites registry silently)
        cur.execute(
            "SELECT id FROM active_vault WHERE category='MONITORING_STATE' AND key_name='SOTA_MODELS_MONTHLY_SYNC_LATEST' LIMIT 1"
        )
        m_row = cur.fetchone()
        val_str = json.dumps({
            "checked_at": report["checked_at"],
            "report_file": str(out_json),
            **report["summary"],
        }, ensure_ascii=False)
        if m_row:
            cur.execute(
                "UPDATE active_vault SET value=%s, updated_at=NOW(), notes='Monthly OpenRouter+Gmail SOTA model diff' WHERE id=%s",
                (val_str, m_row[0]),
            )
        else:
            cur.execute(
                "INSERT INTO active_vault (category, key_name, value, notes, updated_at) VALUES ('MONITORING_STATE', 'SOTA_MODELS_MONTHLY_SYNC_LATEST', %s, 'Monthly OpenRouter+Gmail SOTA model diff', NOW())",
                (val_str,),
            )

        # Queue Gandalf event only if drift detected
        if new_count > 0 or miss_count > 0:
            title = f"SOTA Models Monthly Drift: {new_count} new / {miss_count} missing"
            summary = (
                f"OpenRouter live={diff['total_openrouter_live']}. "
                f"New(45d unlisted)={new_count}, Missing={miss_count}, Gmail alerts={len(gmail_alerts)}. "
                f"Report: {out_json}"
            )
            cur.execute(
                """
                INSERT INTO gandalf_event_queue
                  (event_type, priority, source_node, title, summary, ref_table, acknowledged, created_at)
                VALUES ('SOTA_MODEL_DRIFT', 'MEDIUM', 'LOCAL_WIN', %s, %s, 'active_vault', FALSE, NOW())
                """,
                (title, summary),
            )
        conn.commit()
        print(f"\nSAVED_REPORT={out_json}")

    conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
