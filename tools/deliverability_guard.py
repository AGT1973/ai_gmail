#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Outbound Deliverability & Anti-Spam Guard for E:\\email_AGY.

Enforces:
1. Generic URL shortener detection & expansion (blocks tinyurl.com, bit.ly, etc.).
2. Account role separation (protects direct/team accounts from cold-outreach burn).
3. Daily cold-outreach cap (<= 8/day per account) verified against PG16 comms_dispatch_history.
4. Reply-To vs From alignment check.
5. Randomized human-like jitter (60-180s) for multi-recipient dispatches.
"""

from __future__ import annotations

import json
import random
import re
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Iterable, List, Optional, Tuple

import psycopg2

SHORTENER_DOMAINS = (
    "tinyurl.com",
    "bit.ly",
    "t.co",
    "rb.gy",
    "ow.ly",
    "goo.gl",
    "shorturl.at",
    "cutt.ly",
    "is.gd",
)

URL_RE = re.compile(r"https?://[^\s<>\"')]+", re.IGNORECASE)

# Account role policy: protect high-trust / team accounts from cold outreach bursts
PROTECTED_DIRECT_ACCOUNTS = {"polydim_einsof", "polydim_team", "polydim_startup", "polydim_equipo", "cursos_agt", "cursos_ai_agt", "cursos_agt_ia"}
DEFAULT_COLD_DAILY_CAP = 8
DEFAULT_JITTER_RANGE_SEC = (60, 180)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def resolve_final_url(url: str, max_hops: int = 5, timeout: int = 8) -> str:
    """Follow HTTP 30x redirects without downloading full bodies to obtain canonical destination URL."""
    current = url
    opener = urllib.request.build_opener(_NoRedirect)
    for _ in range(max_hops):
        req = urllib.request.Request(current, method="HEAD", headers={"User-Agent": "Mozilla/5.0"})
        try:
            resp = opener.open(req, timeout=timeout)
            loc = resp.headers.get("Location")
            if not loc:
                return current
            current = urllib.parse.urljoin(current, loc)
        except urllib.error.HTTPError as exc:
            if exc.code in (301, 302, 303, 307, 308):
                loc = exc.headers.get("Location")
                if not loc:
                    return current
                current = urllib.parse.urljoin(current, loc)
            else:
                return current
        except Exception:
            return current
    return current


def find_shorteners(text: str) -> List[str]:
    found: List[str] = []
    for url in URL_RE.findall(text or ""):
        low = url.lower()
        if any(f"://{dom}/" in low or f"://www.{dom}/" in low for dom in SHORTENER_DOMAINS):
            found.append(url)
    return found


def sanitize_and_expand_urls(text: str) -> Tuple[str, List[Tuple[str, str]]]:
    """Expand any generic URL shortener found in text to its canonical destination URL."""
    replacements: List[Tuple[str, str]] = []
    out = text
    for short_url in dict.fromkeys(find_shorteners(text)):
        final_url = resolve_final_url(short_url)
        if final_url and final_url != short_url:
            out = out.replace(short_url, final_url)
            replacements.append((short_url, final_url))
    return out, replacements


@dataclass
class DeliverabilityResult:
    ok: bool
    warnings: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    daily_sent_count: int = 0
    expanded_urls: List[Tuple[str, str]] = field(default_factory=list)


def get_24h_sent_count(sender_account: str, dsn: str = "dbname=polydim_active_db user=postgres host=localhost") -> int:
    """Return distinct outbound message count sent by sender_account in the last 24 hours."""
    try:
        conn = psycopg2.connect(dsn)
        cur = conn.cursor()
        cur.execute(
            """
            SELECT column_name FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = 'comms_dispatch_history'
            """
        )
        cols = {row[0] for row in cur.fetchall()}
        ts_col = next((c for c in ("dispatched_at", "sent_at", "created_at") if c in cols), None)
        if not ts_col:
            cur.close()
            conn.close()
            return -1
        cur.execute(
            f"""
            SELECT count(DISTINCT COALESCE(NULLIF(gmail_message_id, ''), id::text))
            FROM comms_dispatch_history
            WHERE sender_account = %s
              AND {ts_col} >= NOW() - INTERVAL '24 hours'
            """,
            (sender_account,),
        )
        n = int(cur.fetchone()[0])
        cur.close()
        conn.close()
        return n
    except Exception:
        return -1


def check_outbound_deliverability(
    sender_account: str,
    from_email: str,
    subject: str,
    body: str,
    reply_to: Optional[str] = None,
    is_cold_outreach: bool = False,
    cold_daily_cap: int = DEFAULT_COLD_DAILY_CAP,
) -> DeliverabilityResult:
    res = DeliverabilityResult(ok=True)

    # 1. Generic shorteners
    shorts = find_shorteners(subject + "\n" + body)
    if shorts:
        res.ok = False
        res.errors.append(
            f"SHORTENER_BLOCKED: generic URL shortener(s) detected {shorts}. Call sanitize_and_expand_urls() first."
        )

    # 2. Protected account cold-outreach guard
    if is_cold_outreach and sender_account in PROTECTED_DIRECT_ACCOUNTS:
        res.ok = False
        res.errors.append(
            f"ACCOUNT_ROLE_VIOLATION: '{sender_account}' is reserved for direct/team/platform comms; do not send cold outreach from it."
        )

    # 3. Reply-To mismatch warning
    if reply_to and from_email and reply_to.strip().lower() != from_email.strip().lower():
        res.warnings.append(
            f"REPLY_TO_MISMATCH: From='{from_email}' != Reply-To='{reply_to}' (adds spam score on @gmail.com accounts)."
        )

    # 4. 24h volume cap for cold outreach
    sent_24h = get_24h_sent_count(sender_account)
    res.daily_sent_count = sent_24h
    if is_cold_outreach and sent_24h >= cold_daily_cap:
        res.ok = False
        res.errors.append(
            f"DAILY_CAP_REACHED: sender '{sender_account}' already sent {sent_24h} msgs in last 24h (cap={cold_daily_cap})."
        )

    return res


def human_jitter_sleep(min_s: int = DEFAULT_JITTER_RANGE_SEC[0], max_s: int = DEFAULT_JITTER_RANGE_SEC[1]) -> float:
    delay = random.uniform(min_s, max_s)
    time.sleep(delay)
    return delay


def persist_policy_pg16(dsn: str = "dbname=polydim_active_db user=postgres host=localhost") -> None:
    policy = {
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "protected_direct_accounts": sorted(PROTECTED_DIRECT_ACCOUNTS),
        "blocked_shorteners": list(SHORTENER_DOMAINS),
        "cold_outreach_daily_cap": DEFAULT_COLD_DAILY_CAP,
        "multi_send_jitter_sec": list(DEFAULT_JITTER_RANGE_SEC),
        "rules": [
            "Never mix cold outreach with direct team/family communications on the same @gmail.com account.",
            "Always expand generic URL shorteners (tinyurl.com, bit.ly, etc.) to canonical destination URLs before sending.",
            "Avoid Reply-To mismatch on @gmail.com accounts unless explicitly required.",
            "Space multi-recipient sends by 60-180s random jitter and personalize subject/body.",
        ],
    }
    payload = json.dumps(policy, ensure_ascii=False)
    conn = psycopg2.connect(dsn)
    cur = conn.cursor()
    cur.execute(
        "UPDATE active_vault SET value = %s, updated_at = NOW() WHERE category = 'reference_data' AND key_name = 'EMAIL_DELIVERABILITY_POLICY'",
        (payload,),
    )
    if cur.rowcount == 0:
        cur.execute(
            "INSERT INTO active_vault (category, key_name, value, updated_at) VALUES ('reference_data', 'EMAIL_DELIVERABILITY_POLICY', %s, NOW())",
            (payload,),
        )
    conn.commit()
    cur.close()
    conn.close()


if __name__ == "__main__":
    import sys

    if "--persist" in sys.argv:
        persist_policy_pg16()
        print("PG16_POLICY_SAVED | EMAIL_DELIVERABILITY_POLICY")

    url_arg = None
    if "--expand" in sys.argv:
        idx = sys.argv.index("--expand")
        if idx + 1 < len(sys.argv):
            url_arg = sys.argv[idx + 1]
    if url_arg:
        print("EXPANDED_URL:", resolve_final_url(url_arg))

    if "--self-test" in sys.argv:
        r1 = check_outbound_deliverability(
            "polydim_einsof",
            "polydim.einsof@gmail.com",
            "Test",
            "Link: https://tinyurl.com/iquhack27-remote",
            is_cold_outreach=True,
        )
        assert not r1.ok and len(r1.errors) >= 2, f"Expected block, got {r1}"
        r2 = check_outbound_deliverability(
            "polydim_einsof",
            "polydim.einsof@gmail.com",
            "Direct team msg",
            "Link: https://docs.google.com/forms/d/e/example/viewform",
            is_cold_outreach=False,
        )
        assert r2.ok, f"Expected pass, got {r2}"
        print("SELF_TEST_OK | blocked_bad=True | allowed_clean=True | sent_24h=", r2.daily_sent_count)
