#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Rehabilitation & Legitimate Warm-Up Auditor for polydim.einsof@gmail.com.

Measures real Gmail reputation health signals via Gmail API:
- 7d and 30d outbound volume
- Reply engagement ratio (threads with inbound replies vs one-way outbound)
- Bounces / delivery failures
- Generic shortener usage in recent sent messages
Persists telemetry snapshot to PG16 active_vault.POLYDIM_EINSOF_WARMUP_STATUS.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import psycopg2
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

from deliverability_guard import find_shorteners

SCOPES = ["https://www.googleapis.com/auth/gmail.modify"]
TOKEN_FILE = Path(r"E:\email_AGY\.secrets\polydim_einsof\token.json")


def get_service():
    creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")
    return build("gmail", "v1", credentials=creds)


def audit_reputation() -> dict:
    svc = get_service()
    prof = svc.users().getProfile(userId="me").execute()
    email = prof.get("emailAddress")

    sent_7d_list = svc.users().messages().list(userId="me", q="in:sent newer_than:7d", maxResults=100).execute().get("messages", [])
    sent_30d_est = svc.users().messages().list(userId="me", q="in:sent newer_than:30d", maxResults=100).execute().get("resultSizeEstimate", 0)
    bounces_30d = svc.users().messages().list(userId="me", q="from:mailer-daemon newer_than:30d", maxResults=50).execute().get("messages", [])

    # Inspect up to 25 most recent sent threads to measure real two-way reply rate & shortener usage
    checked_threads = set()
    two_way_threads = 0
    shortener_hits = 0
    for item in sent_7d_list[:25]:
        m = svc.users().messages().get(userId="me", id=item["id"], format="metadata", metadataHeaders=["Subject", "To"]).execute()
        tid = m.get("threadId")
        snip = m.get("snippet", "")
        if find_shorteners(snip):
            shortener_hits += 1
        if tid and tid not in checked_threads:
            checked_threads.add(tid)
            th = svc.users().threads().get(userId="me", id=tid, format="metadata", metadataHeaders=["From"]).execute()
            senders = set()
            for tm in th.get("messages", []):
                for h in tm.get("payload", {}).get("headers", []):
                    if h["name"].lower() == "from":
                        senders.add(h["value"].lower())
            if len(senders) >= 2:
                two_way_threads += 1

    total_th = len(checked_threads)
    reply_rate = round((two_way_threads / total_th) * 100.0, 1) if total_th else 0.0

    # Determine phase
    if len(sent_7d_list) > 25 or reply_rate < 25.0 or shortener_hits > 0:
        phase = "PHASE_1_COOLDOWN_AND_REHAB"
    elif reply_rate < 50.0:
        phase = "PHASE_2_CONTROLLED_WARMUP"
    else:
        phase = "PHASE_3_HEALTHY_DIRECT_ONLY"

    report = {
        "audited_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "account": "polydim_einsof",
        "email": email,
        "sent_7d_sampled": len(sent_7d_list),
        "sent_30d_estimate": sent_30d_est,
        "bounces_30d": len(bounces_30d),
        "recent_threads_checked": total_th,
        "two_way_replied_threads": two_way_threads,
        "two_way_reply_rate_pct": reply_rate,
        "recent_shortener_hits": shortener_hits,
        "rehab_phase": phase,
        "policy": {
            "cold_outreach_allowed": False,
            "generic_shorteners_allowed": False,
            "max_direct_sends_per_day_during_rehab": 5,
            "required_manual_signals": [
                "Trusted recipients (ariel.garcia.traba@gmail.com, avrenzetti@gmail.com, facundo.garcia.renzetti.2006@gmail.com, rafalore@gmail.com) mark message as 'Not Spam'",
                "Add polydim.einsof@gmail.com to Google Contacts",
                "Reply with a natural 1-2 line message to create genuine two-way threads",
            ],
            "target_exit_criteria": {
                "cold_outreach_14d": 0,
                "shortener_hits_14d": 0,
                "two_way_reply_rate_pct_min": 50.0,
            },
        },
    }
    return report


def persist_pg16(report: dict) -> None:
    payload = json.dumps(report, ensure_ascii=False)
    conn = psycopg2.connect("dbname=polydim_active_db user=postgres host=localhost")
    cur = conn.cursor()
    cur.execute(
        "UPDATE active_vault SET value = %s, updated_at = NOW() WHERE category = 'reference_data' AND key_name = 'POLYDIM_EINSOF_WARMUP_STATUS'",
        (payload,),
    )
    if cur.rowcount == 0:
        cur.execute(
            "INSERT INTO active_vault (category, key_name, value, updated_at) VALUES ('reference_data', 'POLYDIM_EINSOF_WARMUP_STATUS', %s, NOW())",
            (payload,),
        )
    conn.commit()
    cur.close()
    conn.close()


if __name__ == "__main__":
    rep = audit_reputation()
    if "--no-persist" not in sys.argv:
        persist_pg16(rep)
    print(json.dumps(rep, indent=2, ensure_ascii=False))
