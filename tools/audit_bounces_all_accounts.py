#!/usr/bin/env python3
"""Reusable multi-account Gmail bounce auditor (strict SMTP Diagnostic-Code parser).

Follows email_deliverability_and_warmup.md Section 5:
- Scans ALL accounts under E:\\email_AGY\\.secrets\\*\\token.json with includeSpamTrash=True.
- Parses ONLY message/delivery-status (Status/Diagnostic-Code) or the remote SMTP response
  block ("The response was:" / "La respuesta fue:"), NEVER quoted ARC-Authentication-Results.
- Classifies into 5 strict classes:
  [SYNTHETIC], [TEMP_GOOGLE], [REMOTE_LOOP], [POLICY_DBEB], [HARD_INVALID] (+ [OTHER]).
- Read-only by default; pass --sync-pg to insert newly discovered hard bounces into PG16.
"""
from __future__ import annotations

import argparse
import base64
import json
import re
from collections import Counter
from pathlib import Path
from typing import Dict, List, Tuple

import psycopg2
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

SECRETS_ROOT = Path(r"E:\email_AGY\.secrets")
PG_DSN = "dbname=polydim_active_db user=postgres host=127.0.0.1 port=5432"

BOUNCE_QUERY = (
    '(from:mailer-daemon OR from:postmaster OR subject:"Delivery Status Notification" '
    'OR subject:"Undelivered Mail" OR "Mail Delivery Subsystem") -sota.scout'
)
BOUNCE_HDR_RE = re.compile(
    r"(mailer-daemon|postmaster|delivery status|undeliver|returned mail|"
    r"failure notice|delivery failure|no se ha entregado|mail delivery)",
    re.I,
)
EMAIL_RE = re.compile(r"([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})")


def extract_parts(payload: dict) -> Tuple[str, str]:
    """Return (delivery_status_text, plain_text) separately to avoid header pollution."""
    ds_chunks: List[str] = []
    plain_chunks: List[str] = []

    def walk(part: dict) -> None:
        mt = (part.get("mimeType") or "").lower()
        data = (part.get("body") or {}).get("data")
        if data:
            dec = base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")
            if mt == "message/delivery-status":
                ds_chunks.append(dec)
            elif mt == "text/plain":
                plain_chunks.append(dec)
        for sub in part.get("parts") or []:
            walk(sub)

    walk(payload)
    return "\n".join(ds_chunks), "\n".join(plain_chunks)


def extract_smtp_diag(ds_text: str, plain_text: str, snippet: str) -> str:
    """Extract ONLY the real SMTP diagnostic line, stopping before ARC/DKIM quoted headers."""
    if ds_text:
        m = re.search(r"Diagnostic-Code:\s*smtp;\s*(.+?)(?:\r?\n\S|\Z)", ds_text, re.I | re.S)
        if m:
            return " ".join(m.group(1).split())[:220]
    src = " ".join((plain_text or snippet).split())
    # Cut off quoted original message / ARC headers strictly
    for stop in ("ARC-Seal:", "ARC-Authentication-Results:", "DKIM-Signature:", "Received:", "Return-Path:"):
        idx = src.find(stop)
        if idx > 0:
            src = src[:idx]
    for pat in (
        r"The response(?: from the remote server)? was:\s*(.+?)(?:Last-Attempt-Date:|\Z)",
        r"La respuesta(?: del servidor remoto)?(?: fue)?:\s*(.+?)(?:Last-Attempt-Date:|\Z)",
        r"(\b[45]\d\d[- ]\d\.\d\.\d\s+.+?)(?:Last-Attempt-Date:|\Z)",
        r"(\b[45]\d\d\s+.+?)(?:Last-Attempt-Date:|\Z)",
    ):
        m = re.search(pat, src, re.I)
        if m:
            return m.group(1).strip()[:220]
    return src.strip()[:220]


def extract_recipient(hdrs: Dict[str, str], ds_text: str, plain_text: str) -> str:
    failed = (hdrs.get("X-Failed-Recipients") or "").strip()
    if failed:
        return failed.lower().rstrip(".,;>")
    if ds_text:
        m = re.search(r"Final-Recipient:\s*rfc822;\s*([^\s,;]+)", ds_text, re.I)
        if m:
            return m.group(1).lower().rstrip(".,;>")
    flat = " ".join(plain_text.split())
    for pat in (
        r"(?:wasn't delivered to|no se ha entregado a|could not be delivered to)\s+([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})",
        r"<([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})>:\s*(?:host|connect|said|5\d\d|4\d\d|\(expanded)",
    ):
        m = re.search(pat, flat, re.I)
        if m:
            return m.group(1).lower().rstrip(".,;>")
    return "?"


def classify_smtp(email: str, diag: str) -> str:
    e = email.lower()
    d = diag.lower()
    if "sota.scout" in e or e.startswith("pending_"):
        return "[SYNTHETIC]"
    if any(k in d for k in (
        "daily user sending limit", "limit for sending mail", "you have reached a limit",
        "too many messages", "421 ", "450 ", "451 ", "452 ", "4.7.", "4.2.1", "4.3.2",
        "temporary", "deferred", "try again",
    )):
        return "[TEMP_GOOGLE]"
    if any(k in d for k in (
        "5.4.14", "hop count exceeded", "mail loop", "invalid credentials for relay",
        "did not accept our requests to connect", "connection refused", "connection timed out",
    )):
        return "[REMOTE_LOOP]"
    if any(k in d for k in (
        "5.4.1", "exosmtperrors", "security filter", "enterprise policy",
        "policy block", "blocked by recipient",
    )):
        return "[POLICY_DBEB]"
    if any(k in d for k in (
        "5.1.1", "5.1.0", "5.1.2", "5.2.1", "5.4.4", "551 5.1", "553 ",
        "invalid-recipient", "address does not exist", "does not exist",
        "user unknown", "no such user", "not exist", "destinatario inexistente",
        "mailbox unavailable", "inactive", "disableduser", "nxdomain", "address rejected",
        "recipient not found",
    )):
        return "[HARD_INVALID]"
    if any(k in d for k in ("5.7.", "spam", "unsolicited", "reputation", "blocklist", "blacklist")):
        return "[POLICY_DBEB]"
    return "[OTHER]"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sync-pg", action="store_true", help="Insert newly found [HARD_INVALID] rows into outreach_bounced_blacklist")
    ap.add_argument("--json", action="store_true", help="Emit JSON summary")
    args = ap.parse_args()

    conn = psycopg2.connect(PG_DSN)
    conn.autocommit = True
    cur = conn.cursor()
    cur.execute("SELECT LOWER(email), bounce_reason FROM outreach_bounced_blacklist")
    blacklist = dict(cur.fetchall())

    accts = sorted(p.name for p in SECRETS_ROOT.iterdir() if p.is_dir() and (p / "token.json").exists())
    sota_counts: Dict[str, int] = {}
    class_counts: Counter = Counter()
    findings: List[dict] = []

    for acct in accts:
        tok = SECRETS_ROOT / acct / "token.json"
        try:
            svc = build("gmail", "v1", credentials=Credentials.from_authorized_user_file(str(tok)))
            rs = svc.users().messages().list(
                userId="me", q="(from:mailer-daemon OR from:postmaster) sota.scout",
                includeSpamTrash=True, maxResults=500,
            ).execute()
            if rs.get("messages"):
                sota_counts[acct] = len(rs["messages"])

            ids: List[str] = []
            pt = None
            while True:
                rr = svc.users().messages().list(
                    userId="me", q=BOUNCE_QUERY, includeSpamTrash=True, maxResults=200, pageToken=pt,
                ).execute()
                ids.extend(x["id"] for x in rr.get("messages", []))
                pt = rr.get("nextPageToken")
                if not pt or len(ids) >= 300:
                    break

            for mid in ids:
                m = svc.users().messages().get(userId="me", id=mid, format="full").execute()
                hdrs = {h["name"]: h["value"] for h in m.get("payload", {}).get("headers", [])}
                if not BOUNCE_HDR_RE.search((hdrs.get("From", "") + " " + hdrs.get("Subject", ""))):
                    continue
                ds_txt, plain_txt = extract_parts(m.get("payload", {}))
                rec = extract_recipient(hdrs, ds_txt, plain_txt)
                diag = extract_smtp_diag(ds_txt, plain_txt, m.get("snippet", ""))
                cls = classify_smtp(rec, diag)
                class_counts[cls] += 1
                findings.append({
                    "account": acct,
                    "msg_id": mid,
                    "date": hdrs.get("Date", "")[:22],
                    "email": rec,
                    "class": cls,
                    "in_blacklist": rec in blacklist,
                    "diag": diag,
                })
        except Exception as exc:
            findings.append({"account": acct, "class": "[ERROR]", "email": "?", "diag": str(exc)[:140], "in_blacklist": False})

    synced = 0
    if args.sync_pg:
        for f in findings:
            if f["class"] == "[HARD_INVALID]" and f["email"] != "?" and not f["in_blacklist"]:
                reason = f"[HARD_INVALID] {f['diag']} ({f['account']} {f['date']})"
                cur.execute(
                    "INSERT INTO outreach_bounced_blacklist (email, bounce_reason) VALUES (%s, %s) ON CONFLICT (email) DO NOTHING",
                    (f["email"], reason),
                )
                synced += cur.rowcount

    conn.close()

    if args.json:
        print(json.dumps({
            "accounts_scanned": len(accts),
            "sota_scout_counts": sota_counts,
            "class_counts": dict(class_counts),
            "synced_new_hard_invalid": synced,
            "findings": findings,
        }, indent=2, ensure_ascii=False))
    else:
        print(f"ACCOUNTS_SCANNED: {len(accts)} | SOTA_SCOUT: {sota_counts}")
        print(f"CLASS_COUNTS: {dict(class_counts)} | SYNCED_NEW_HARD_INVALID: {synced}")
        for f in findings:
            if f["class"] != "[HARD_INVALID]" or not f["in_blacklist"]:
                print(f"  {f['class']} {f['account']} | BL={f['in_blacklist']} | {f['email']} :: {f['diag'][:110]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
