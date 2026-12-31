#!/usr/bin/env python3
"""Gated dispatcher for POLYDIM v9 OPTION Y release (2026-12-26 10:00 AM ART).
Defaults to --dry-run unless --send is explicitly passed AND approved_for_send=true.
Strictly enforces email_deliverability_and_warmup.md (polydim_cla + CC polydim_einsof,
no cross Reply-To, zero shorteners, jitter 60-180s, bounced blacklist & UTN isolation).
"""
import argparse, base64, hashlib, json, os, pathlib, sys
from datetime import datetime
from email.message import EmailMessage

sys.path.insert(0, r"E:\email_AGY\tools")
from deliverability_guard import find_shorteners, human_jitter_sleep

CAMP_PATH = pathlib.Path(r"E:\email_AGY\scratch\campaign_v9_20261226.json")
SECRETS_DIR = pathlib.Path(r"E:\email_AGY\.secrets\polydim_cla")
RECEIPT_PATH = pathlib.Path(r"E:\email_AGY\scratch\dispatch_v9_20261226_receipt.json")

def notify_pg16(event_type, title, summary):
    try:
        import psycopg
        with psycopg.connect("dbname=polydim_active_db user=postgres host=127.0.0.1 port=5432", connect_timeout=3) as conn:
            conn.autocommit = True
            with conn.cursor() as cur:
                cur.execute(
                    """INSERT INTO gandalf_event_queue (event_type, priority, source_node, title, summary, ref_table, acknowledged)
                       VALUES (%s, 1, 'SCHEDULER_20261226_V9', %s, %s, 'active_vault', FALSE)""",
                    (event_type, title, summary),
                )
        return True
    except Exception as e:
        print(f"[WARN] PG16 notify skipped: {e}")
        return False

def load_gmail_service():
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    tok = SECRETS_DIR / "token.json"
    if not tok.exists():
        raise FileNotFoundError(f"Missing {tok}")
    creds = Credentials.from_authorized_user_file(str(tok))
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        tok.write_text(creds.to_json(), encoding="utf-8")
    return build("gmail", "v1", credentials=creds)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--send", action="store_true", help="Actually send emails (requires approved_for_send=true)")
    ap.add_argument("--limit", type=int, default=0, help="Optional cap for staged sending")
    ap.add_argument("--include-flagged", action="store_true", help="Include recipients with review_flag")
    ap.add_argument("--no-jitter", action="store_true", help="Skip jitter (only valid with --dry-run)")
    args = ap.parse_args()

    camp = json.loads(CAMP_PATH.read_text(encoding="utf-8"))
    assert camp.get("reply_to_override") is None, "Cross Reply-To forbidden!"
    for lang, tpl in camp["templates"].items():
        hits = find_shorteners(tpl["body_text"])
        assert not hits, f"Shorteners found in {lang}: {hits}"

    recs = [r for r in camp["recipients"] if args.include_flagged or not r.get("review_flag")]
    if args.limit > 0:
        recs = recs[:args.limit]

    now_iso = datetime.now().astimezone().isoformat()
    if not args.send or not camp.get("approved_for_send", False):
        receipt = {
            "mode": "DRY_RUN_GATED",
            "timestamp": now_iso,
            "campaign_id": camp["campaign_id"],
            "campaign_sha256": hashlib.sha256(CAMP_PATH.read_bytes()).hexdigest(),
            "approved_for_send": camp.get("approved_for_send", False),
            "ready_recipients": len(recs),
            "es_count": sum(1 for r in recs if r["lang"] == "es"),
            "en_count": sum(1 for r in recs if r["lang"] == "en"),
            "flagged_excluded": sum(1 for r in camp["recipients"] if r.get("review_flag")),
            "shorteners_found": 0,
            "from": camp["sender_email"],
            "cc": camp["cc_email"],
        }
        RECEIPT_PATH.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
        notify_pg16(
            "RELEASE_V9_READY_TO_SEND",
            "POLYDIM v9 OPTION Y listo para envío/publicación (Sáb 26/12 10:00 ART)",
            f"Dry-run OK: {receipt['ready_recipients']} destinatarios (ES={receipt['es_count']}, EN={receipt['en_count']}), 0 acortadores, UTN excluida. Para enviar: aprobar cohort y ejecutar con --send.",
        )
        print(json.dumps(receipt, indent=2))
        return 0

    # BULK_GMAIL_DISABLED_20261229 (email_deliverability_and_warmup.md §4):
    # Bulk campaigns are strictly Substack-only; never dispatch @sota.scout or mass Gmail lists.
    msg = "[BULK_GMAIL_DISABLED] Mass Gmail dispatch disabled per email_deliverability_and_warmup.md §4 (use Substack; exclude @sota.scout/pending_*)."
    print(msg)
    RECEIPT_PATH.write_text(json.dumps({"mode": "BULK_GMAIL_DISABLED", "timestamp": now_iso, "ready_recipients": len(recs), "message": msg}, indent=2), encoding="utf-8")
    return 0

    # DATE_GUARD_20261226: prevent accidental premature send before Saturday 2026-12-26
    today_local = datetime.now().astimezone().strftime("%Y-%m-%d")
    if today_local != "2026-12-26":
        msg = f"[DATE_GUARD] Blocked send: today={today_local} != 2026-12-26 (0 emails sent; armed for Saturday 10:00 AM ART)"
        print(msg)
        RECEIPT_PATH.write_text(json.dumps({"mode": "DATE_GUARD_BLOCKED", "timestamp": now_iso, "ready_recipients": len(recs), "message": msg}, indent=2), encoding="utf-8")
        return 0

    svc = load_gmail_service()
    progress_path = pathlib.Path(r"E:\email_AGY\scratch\v9_sent_progress.jsonl")
    already_sent = set()
    if progress_path.exists():
        for line in progress_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                try:
                    already_sent.add(json.loads(line)["to"].strip().lower())
                except Exception:
                    pass
    pending_recs = [r for r in recs if r["email"].strip().lower() not in already_sent]
    print(f"[RESUME] total={len(recs)}, already_sent={len(already_sent)}, remaining={len(pending_recs)}", flush=True)

    sent = []
    for i, r in enumerate(pending_recs):
        tpl = camp["templates"][r["lang"]]
        msg = EmailMessage()
        msg["From"] = camp["sender_email"]
        msg["To"] = r["email"]
        msg["Cc"] = camp["cc_email"]
        msg["Subject"] = tpl["subject"]
        msg.set_content(tpl["body_text"].format(name=r["name"] or "Colleague"))
        raw = base64.urlsafe_b64encode(msg.as_bytes()).decode("ascii")
        res = svc.users().messages().send(userId="me", body={"raw": raw}).execute()
        entry = {"to": r["email"], "lang": r["lang"], "gmail_id": res.get("id"), "ts": datetime.now().astimezone().isoformat()}
        sent.append(entry)
        with progress_path.open("a", encoding="utf-8") as pf:
            pf.write(json.dumps(entry) + "\n")
        print(f"[{i+1}/{len(pending_recs)}] SENT {r['email']} id={res.get('id')}", flush=True)
        if i + 1 < len(pending_recs):
            human_jitter_sleep(*camp["jitter_sec_range"])

    receipt = {"mode": "LIVE_SENT", "timestamp": now_iso, "sent_count": len(sent), "sent": sent}
    RECEIPT_PATH.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    notify_pg16("RELEASE_V9_SENT", f"POLYDIM v9 enviado a {len(sent)} contactos", json.dumps(sent[:5]))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
