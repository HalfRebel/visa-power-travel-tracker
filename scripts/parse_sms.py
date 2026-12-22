#!/usr/bin/env python3
"""Privacy-filtered Pushbullet SMS reader for Indian bank card transactions.

Reads SMS threads from Pushbullet (Android) and outputs ONLY structured card
transaction fields (card last 4, amount, currency, merchant, timestamp, type)
as JSON — never raw SMS bodies, never OTPs, and never personal 10-digit SMSs.

Privacy & safety rules enforced in code:
  1. Ignores all 10-digit (and general numeric) personal mobile numbers.
  2. Ignores Indian DLT promotional (`-P`) and government (`-G`) headers;
     only allows Service (`-S`) and Transactional (`-T`) bank headers
     (Indian banks split card spend alerts across `-S` and `-T`).
  3. Only inspects allowed alphanumeric bank sender headers (e.g. XY-HDFCBK-S,
     XY-ICICIB-T, AXISBK, SBICRD, HSBCIN, KOTAKB, IDFCFB, etc.).
  4. Hard-skips any message containing OTP or payment-authorization wording
     (counted only as `otp_ignored`, never parsed or returned).
  5. Deduplicates identical alerts seen across multiple phones.
  6. Explicitly reports Pushbullet's ~30-thread / ~40-message coverage gaps so
     your agent knows when to rely on Email alerts instead.

Usage:
  export PUSHBULLET_TOKEN="o.xxxxxxxxxxxxxxxx"
  python3 scripts/parse_sms.py --cards 1111,2222 --since 2026-12-01T00:00:00+05:30

Multiple phones (e.g. primary + spouse):
  export PUSHBULLET_PRIMARY="o.xxx"
  export PUSHBULLET_SPOUSE="o.yyy"
  python3 scripts/parse_sms.py \\
    --token-env primary=PUSHBULLET_PRIMARY \\
    --token-env spouse=PUSHBULLET_SPOUSE \\
    --cards 1111,2222 --since 2026-12-01T00:00:00+05:30

Exit codes:
  0: success (JSON printed to stdout)
  2: invalid CLI arguments or missing token env var
  4: Pushbullet API unreachable or authentication failed
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import datetime as dt
import json
import os
import re
import sys
import urllib.error
import urllib.request
from zoneinfo import ZoneInfo

API = "https://api.pushbullet.com/v2"
IST = ZoneInfo("Asia/Kolkata")
UTC = dt.timezone.utc

# Default Indian bank sender core tokens (matched case-insensitively against
# alphanumeric DLT headers like AX-HDFCBK-S, VM-ICICIB-T, JD-AXISBK-S, etc.)
DEFAULT_BANK_CORES = (
    "HDFCBK",
    "HDFC",
    "ICICIB",
    "ICICI",
    "AXISBK",
    "AXIS",
    "SBICRD",
    "SBIINB",
    "SBIPSG",
    "HSBCIN",
    "HSBC",
    "KOTAKB",
    "KOTAK",
    "IDFCFB",
    "IDFC",
    "YESBNK",
    "YESB",
    "BOBCRD",
    "BOBTXN",
    "SCBANK",
    "INDUSB",
    "RBLBNK",
    "AUBANK",
    "FEDBNK",
)

# Indian DLT header: two-letter operator/circle + '-' + 3-8 char entity + optional '-S/-T/-G/-P'
DLT_HEADER = re.compile(r"^([a-z]{2})-([a-z0-9]{3,8})(?:-([a-z]))?$", re.I)
# Personal mobile numbers (10-digit Indian or E.164 international phone numbers)
PHONE_NUMBER = re.compile(r"^\+?\d[\d\s\-()]{6,}$")

# OTP / sign-in / payment verification guard — never parsed by this tool
OTP_WORD = re.compile(
    r"\b(OTP|one[- ]time|verification\s+code|passcode|login\s+code|sign[- ]in\s+code)\b",
    re.I,
)
SIGN_IN_WORD = re.compile(
    r"\b(verify|verification|authenticate|authentication|login|log\s+in|sign\s+in|password)\b",
    re.I,
)
CODE_NUMBER = re.compile(r"(?<!\d)(?<!\d[.,])\d{4,8}(?!\d|[.,]\d)")

AMT = r"(Rs\.?|INR|USD|US\$|\$|EUR|GBP|SGD|AED|JPY|AUD|CAD|CHF|THB|MYR)\s*([\d,]+(?:\.\d{1,2})?)"
ISO_WHEN = r"(\d{4}-\d{2}-\d{2}):(\d{2}:\d{2}:\d{2})"

# Pattern 1: HDFC purchase
# "Spent Rs.1,234.56 On HDFC Bank Card 1111 At MERCHANT NAME On 2026-12-01:14:22:05.Not You? ..."
HDFC_SPENT = re.compile(
    r"Spent\s+" + AMT + r"\s+On\s+HDFC\s+Bank\s+(?:\w+\s+)?Card\s+(?:x+)?(\d{4})\s+At\s+(.+?)\s+On\s+" + ISO_WHEN,
    re.I | re.S,
)

# Pattern 2: HDFC reversal
# "Transaction Reversed!On HDFC Bank CREDIT Card xx1111 Amt: Rs.2.00 By MERCHANT On 2026-12-01:14:25:00"
HDFC_REVERSED = re.compile(
    r"Reversed!?\s*On\s+HDFC\s+Bank\s+\w+\s+Card\s+(?:x+)?(\d{4})\s+Amt:\s*" + AMT + r"\s+By\s+(.+?)\s+On\s+" + ISO_WHEN,
    re.I | re.S,
)

# Pattern 3: Generic Indian bank purchase (ICICI, Axis, SBI, HSBC, Kotak, IDFC, etc.)
GENERIC_SPENT_PATTERNS = (
    # "INR 2,500.00 spent on ICICI Bank Card XX1111 on 01-Dec-26 at MERCHANT."
    re.compile(
        AMT
        + r"\s+(?:has\s+been\s+)?(?:spent|debited|used|charged)\s+(?:on|using)\s+(?:your\s+)?[\w\s]{0,35}?Card\s*(?:no\.?\s*)?(?:ending\s*(?:in|with)?\s*)?(?:x+|\*+)?(\d{4})\b.*?\b(?:at|@)\s+([^.\n]+?)(?:\s+on\s+\d|\.|Avl|Available|Not\s+you|$)",
        re.I | re.S,
    ),
    # "Spent USD 25.00 on Axis Bank Card no. XX1111 at MERCHANT on 01-12-26"
    re.compile(
        r"(?:Spent|Transaction\s+of|Purchase\s+of|Used)\s+"
        + AMT
        + r"\s+(?:on|using)\s+(?:your\s+)?[\w\s]{0,35}?Card\s*(?:no\.?\s*)?(?:ending\s*(?:in|with)?\s*)?(?:x+|\*+)?(\d{4})\b.*?\b(?:at|@)\s+([^.\n]+?)(?:\s+on\s+\d|\.|Avl|Available|Not\s+you|$)",
        re.I | re.S,
    ),
    # "Your HSBC Credit Card ending 1111 was used for USD 18.50 at MERCHANT"
    re.compile(
        r"Card\s*(?:no\.?\s*)?(?:ending\s*(?:in|with)?\s*)?(?:x+|\*+)?(\d{4})\b[^.\n]{0,40}?\b(?:used\s+for|spent|charged|debited(?:\s+for)?)\s+"
        + AMT
        + r"\s+(?:at|@)\s+([^.\n]+?)(?:\s+on\s+\d|\.|Avl|Available|Not\s+you|$)",
        re.I | re.S,
    ),
)

REVERSAL_HINT = re.compile(r"\b(revers(?:ed|al)|refund(?:ed)?|credited\s+back)\b", re.I)
DECLINE_HINT = re.compile(r"\bdeclin(?:ed|e)\b", re.I)
CARD_LAST4 = re.compile(r"Card\s*(?:no\.?\s*)?(?:ending\s*(?:in|with)?\s*)?(?:x+|\*+)?(\d{4})\b", re.I)
MERCHANT_AFTER_AT = re.compile(r"\b(?:at|by|from)\s+([^.\n]+?)(?:\s+on\s+\d|\.|Avl|Available|Not\s+you|$)", re.I)


def norm_currency(token: str) -> str:
    t = token.strip().upper()
    if t.startswith(("RS", "INR")):
        return "INR"
    if t in ("$", "US$", "USD"):
        return "USD"
    return t


def _clean_merchant(text: str | None) -> str | None:
    if not text:
        return None
    cleaned = " ".join(text.split()).strip(" .,-;:")
    return cleaned or None


def is_allowed_bank_sender(recipients: list[dict], bank_cores: tuple[str, ...] = DEFAULT_BANK_CORES) -> tuple[bool, str]:
    """Return (allowed, sender_label) while strictly rejecting personal numbers, -P promos, and -G gov headers.

    Matches only on sender `address`/`number` (never on contact `name` alone, so a saved contact
    named e.g. 'HDFC RM' without an alphanumeric bank sender ID is never parsed).
    """
    cores_upper = tuple(c.upper() for c in bank_cores)
    addresses: list[str] = []
    for rec in recipients or []:
        for key in ("address", "number"):
            raw = str(rec.get(key) or "").strip()
            if not raw:
                continue
            # Reject if ANY address/number is a personal phone number (e.g. 10-digit mobile)
            if PHONE_NUMBER.fullmatch(raw):
                return False, ""
            addresses.append(raw)

    if not addresses:
        return False, ""

    for val in addresses:
        m = DLT_HEADER.fullmatch(val)
        if m:
            core = m.group(2).upper()
            suffix = (m.group(3) or "").upper()
            # Only allow Service (-S) and Transactional (-T) DLT headers (or legacy suffixless bank headers);
            # reject promotional (-P), government (-G), and all-digit cores.
            if (suffix and suffix not in ("S", "T")) or core.isdigit():
                return False, ""
            if any(bc in core or core in bc for bc in cores_upper):
                return True, val
        else:
            compact = re.sub(r"[^A-Za-z0-9]", "", val).upper()
            if not compact or compact.isdigit():
                continue
            if any(bc in compact for bc in cores_upper):
                return True, val

    return False, ""


def parse_body(body: str) -> dict | None:
    """Parse one bank SMS body into structured fields only, skipping OTPs.

    Returns:
      - {'type': 'otp-ignored'} for any OTP/sign-in code text (body discarded)
      - {'type': 'purchase'|'reversal'|'decline', 'card', 'currency', 'amount', 'merchant', 'when'}
      - None if the SMS is not a card transaction alert (e.g. balance/limit/autopay notice)
    """
    text = body or ""
    if OTP_WORD.search(text) or (SIGN_IN_WORD.search(text) and CODE_NUMBER.search(text)):
        return {"type": "otp-ignored"}

    m = HDFC_SPENT.search(text)
    if m:
        cur, amt, card, merchant, day, clock = m.groups()
        when = dt.datetime.strptime(f"{day} {clock}", "%Y-%m-%d %H:%M:%S").replace(tzinfo=IST)
        return {
            "type": "purchase",
            "card": card,
            "currency": norm_currency(cur),
            "amount": float(amt.replace(",", "")),
            "merchant": _clean_merchant(merchant),
            "when": when,
        }

    m = HDFC_REVERSED.search(text)
    if m:
        card, cur, amt, merchant, day, clock = m.groups()
        when = dt.datetime.strptime(f"{day} {clock}", "%Y-%m-%d %H:%M:%S").replace(tzinfo=IST)
        return {
            "type": "reversal",
            "card": card,
            "currency": norm_currency(cur),
            "amount": float(amt.replace(",", "")),
            "merchant": _clean_merchant(merchant),
            "when": when,
        }

    if REVERSAL_HINT.search(text):
        c = CARD_LAST4.search(text)
        a = re.search(AMT, text, re.I)
        if c and a:
            merch = MERCHANT_AFTER_AT.search(text)
            return {
                "type": "reversal",
                "card": c.group(1),
                "currency": norm_currency(a.group(1)),
                "amount": float(a.group(2).replace(",", "")),
                "merchant": _clean_merchant(merch.group(1)) if merch else None,
                "when": None,
            }

    if DECLINE_HINT.search(text):
        c = CARD_LAST4.search(text)
        if c:
            a = re.search(AMT, text, re.I)
            return {
                "type": "decline",
                "card": c.group(1),
                "currency": norm_currency(a.group(1)) if a else None,
                "amount": float(a.group(2).replace(",", "")) if a else None,
                "merchant": None,
                "when": None,
            }

    for idx, pat in enumerate(GENERIC_SPENT_PATTERNS):
        m = pat.search(text)
        if not m:
            continue
        if idx == 2:
            card, cur, amt, merchant = m.groups()
        else:
            cur, amt, card, merchant = m.groups()
        return {
            "type": "purchase",
            "card": card,
            "currency": norm_currency(cur),
            "amount": float(amt.replace(",", "")),
            "merchant": _clean_merchant(merchant),
            "when": None,
        }

    return None


def collect(
    phones: dict[str, dict],
    cards: set[str],
    lo: float,
    hi: float,
    bank_cores: tuple[str, ...] = DEFAULT_BANK_CORES,
) -> dict:
    """Filter, parse, and deduplicate bank card SMSs from Pushbullet payloads.

    phones shape:
      {phone_label: {'device': str | None, 'threads': [thread, ...], 'messages': {thread_id: [msg, ...]}}}
    """
    seen: dict[tuple, dict] = {}
    otp_ignored = 0
    personal_or_promo_skipped = 0
    coverage: dict[str, dict] = {}

    for phone, data in phones.items():
        threads = data.get("threads") or []
        messages_by_thread = data.get("messages") or {}
        gaps: list[str] = []
        bank_threads: list[tuple[dict, str]] = []

        for t in threads:
            allowed, sender_label = is_allowed_bank_sender(t.get("recipients") or [], bank_cores)
            if allowed:
                bank_threads.append((t, sender_label))
            else:
                personal_or_promo_skipped += 1

        if len(threads) >= 30 and min(float(t.get("latest", {}).get("timestamp", 0)) for t in threads) >= lo:
            gaps.append("thread list at Pushbullet ~30-thread limit: older bank threads may be missing (use Email)")

        for t, sender_label in bank_threads:
            tid = t.get("id")
            msgs = messages_by_thread.get(tid)
            if msgs is None:
                gaps.append(f"thread {tid} ({sender_label}) not readable")
                continue
            if len(msgs) >= 40 and min(float(x.get("timestamp", 0)) for x in msgs) >= lo:
                gaps.append(
                    f"thread {tid} ({sender_label}) at Pushbullet ~40-message limit: older alerts in this period may be missing (use Email)"
                )
            for msg in msgs:
                ts = float(msg.get("timestamp", 0))
                if msg.get("direction") != "incoming" or not (lo <= ts <= hi):
                    continue
                row = parse_body(msg.get("body") or "")
                if row is None:
                    continue
                if row["type"] == "otp-ignored":
                    otp_ignored += 1
                    continue
                if cards and row["card"] not in cards:
                    continue
                when = row["when"] or dt.datetime.fromtimestamp(ts, UTC)
                when_utc = when.astimezone(UTC)
                # Deduplicate identical alerts received on multiple phones (within 1-second precision)
                key = (
                    row["type"],
                    row["card"],
                    row["currency"],
                    row["amount"],
                    int(when_utc.timestamp()),
                    (row["merchant"] or "").upper(),
                )
                if key in seen:
                    seen[key]["phones"] = sorted(set(seen[key]["phones"]) | {phone})
                    continue
                seen[key] = {
                    "type": row["type"],
                    "card": row["card"],
                    "currency": row["currency"],
                    "amount": row["amount"],
                    "merchant": row["merchant"],
                    "sender": sender_label,
                    "timestamp_utc": when_utc.isoformat(timespec="seconds"),
                    "timestamp_ist": when.astimezone(IST).isoformat(timespec="seconds"),
                    "phones": [phone],
                }

        coverage[phone] = {
            "device": data.get("device"),
            "threads_total": len(threads),
            "bank_threads": len(bank_threads),
            "gaps": gaps,
        }

    rows = sorted(seen.values(), key=lambda r: (r["timestamp_utc"], r["card"]))
    return {
        "transactions": rows,
        "otp_ignored": otp_ignored,
        "non_bank_threads_skipped": personal_or_promo_skipped,
        "coverage": coverage,
    }


def _api_get(url: str, token: str) -> dict:
    req = urllib.request.Request(url, headers={"Access-Token": token})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def _device_threads(dev: dict, token: str) -> list[dict] | None:
    try:
        return _api_get(f"{API}/permanents/{dev['iden']}_threads", token).get("threads", [])
    except urllib.error.HTTPError:
        return None


def fetch_phone(token: str, bank_cores: tuple[str, ...] = DEFAULT_BANK_CORES) -> dict:
    """Fetch bank SMS threads from the active SMS-capable phone with the newest message."""
    devices = [
        d
        for d in _api_get(f"{API}/devices?active=true", token).get("devices", [])
        if d.get("has_sms")
    ]
    if not devices:
        return {"device": None, "threads": [], "messages": {}}

    with ThreadPoolExecutor(max_workers=max(1, len(devices))) as pool:
        fetched = list(pool.map(lambda d: _device_threads(d, token), devices))

    best = max(
        ((d, th) for d, th in zip(devices, fetched) if th),
        key=lambda pair: max(float(t.get("latest", {}).get("timestamp", 0)) for t in pair[1]),
        default=None,
    )
    if best is None:
        return {"device": None, "threads": [], "messages": {}}

    dev, threads = best
    # Only fetch message bodies for threads from allowed bank senders!
    allowed_threads = [t for t in threads if is_allowed_bank_sender(t.get("recipients") or [], bank_cores)[0]]

    def _thread_messages(thread: dict) -> list[dict] | None:
        try:
            return _api_get(f"{API}/permanents/{dev['iden']}_thread_{thread['id']}", token).get("thread", [])
        except urllib.error.HTTPError:
            return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        msgs = dict(zip([t["id"] for t in allowed_threads], pool.map(_thread_messages, allowed_threads)))

    return {
        "device": dev.get("nickname") or dev.get("model"),
        "threads": threads,
        "messages": msgs,
    }


def _parse_token_spec(spec: str) -> tuple[str, str]:
    if "=" in spec:
        label, env_name = spec.split("=", 1)
        return label.strip(), env_name.strip()
    return "default", spec.strip()


def _parse_iso(value: str) -> float:
    parsed = dt.datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.timestamp()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Read Indian bank card transaction SMSs via Pushbullet (structured fields only; skips personal numbers & OTPs)."
    )
    parser.add_argument(
        "--cards",
        required=True,
        help="Comma-separated last 4 digits of cards to include (e.g. 1111,2222)",
    )
    parser.add_argument(
        "--since",
        required=True,
        help="ISO-8601 start timestamp with timezone (e.g. 2026-12-01T00:00:00+05:30)",
    )
    parser.add_argument(
        "--until",
        help="Optional ISO-8601 end timestamp with timezone (defaults to now)",
    )
    parser.add_argument(
        "--token-env",
        action="append",
        help="Env var holding a Pushbullet token, or label=ENV_VAR for multiple phones (default: PUSHBULLET_TOKEN)",
    )
    parser.add_argument(
        "--senders",
        help="Optional comma-separated bank sender core overrides (e.g. HDFCBK,ICICIB,AXISBK)",
    )
    args = parser.parse_args(argv)

    try:
        lo = _parse_iso(args.since)
        hi = _parse_iso(args.until) if args.until else dt.datetime.now(UTC).timestamp()
    except ValueError as exc:
        print(f"parse_sms: invalid ISO timestamp: {exc}", file=sys.stderr)
        return 2

    cards = {c.strip() for c in args.cards.split(",") if c.strip()}
    if not cards or not all(re.fullmatch(r"\d{4}", c) for c in cards):
        print("parse_sms: --cards must be comma-separated 4-digit card suffixes", file=sys.stderr)
        return 2

    bank_cores = (
        tuple(s.strip().upper() for s in args.senders.split(",") if s.strip())
        if args.senders
        else DEFAULT_BANK_CORES
    )

    specs = [_parse_token_spec(s) for s in (args.token_env or ["PUSHBULLET_TOKEN"])]
    tokens: dict[str, str] = {}
    for label, env_name in specs:
        tok = os.environ.get(env_name, "").strip()
        if not tok:
            print(f"parse_sms: environment variable {env_name} is not set", file=sys.stderr)
            return 2
        tokens[label] = tok

    try:
        phones = {label: fetch_phone(tok, bank_cores) for label, tok in tokens.items()}
    except (urllib.error.URLError, urllib.error.HTTPError, OSError, ValueError) as exc:
        print(f"parse_sms: Pushbullet API error ({type(exc).__name__})", file=sys.stderr)
        return 4

    result = collect(phones, cards, lo, hi, bank_cores)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
