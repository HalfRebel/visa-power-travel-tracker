#!/usr/bin/env python3
"""Pure-logic helpers for Visa Power Travel agents:
  1. extract_razorpay_otp(messages, anchor_epoch):
     Safely extracts the newest 6-digit visapowertravel.com login OTP from a
     Razorpay Gmail thread while avoiding the two classic automation bugs:
       - Picking an older OTP from the top of a multi-message Gmail thread.
       - Matching a 6-digit CSS hex color (e.g. #777777) in HTML mail bodies.
  2. classify_transaction(txn):
     Classifies a parsed card alert into 'counted', 'doubtful', or 'excluded'
     with a plain-language reason covering overseas vs. domestic, online/prepaid,
     ride-hailing, food/grocery delivery apps, hotel/car-rental holds,
     zero-amount verifications, ATM withdrawals, and reversals/declines.
"""

from __future__ import annotations

import re

# Matches "Your OTP: <b>482913</b>" or "Your OTP 482913", ignoring HTML tags
RAZORPAY_OTP = re.compile(r"Your\s+OTP\s*:?\s*(?:<[^>]*>\s*)*(\d{6})(?!\d)", re.I)

RIDE_HAILING = re.compile(
    r"\b(UBER(?!\s*EATS)|LYFT|CURB\s+MOBILITY|CURB\s+TAXI|GRAB(?!FOOD)\b|BOLT\.EU|BOLT\s+OPERATIONS|"
    r"GOJEK|FREENOW|OLA\s+CABS|CAREEM|CABIFY|DIDI\s+CHUXING|DIDI\s+MOBILITY|WAYMO)\b",
    re.I,
)

FOOD_DELIVERY = re.compile(
    r"\b(DOORDASH|UBER\s*EATS|DELIVEROO|GRUBHUB|JUST\s*EAT|GRABFOOD|FOODPANDA|"
    r"GLOVO|WOLT|INSTACART|POSTMATES|SEAMLESS|SKIPTHEDISHES|MENULOG)\b",
    re.I,
)

ONLINE_OR_PREPAID = re.compile(
    r"\b(PAYPAL|AMAZON\.|AMZN|APPLE\.COM/BILL|GOOGLE\s*\*|NETFLIX|SPOTIFY|OPENAI|CLAUDE\.AI|ANTHROPIC|"
    r"BOOKING\.COM|AGODA|EXPEDIA|HOTELS\.COM|AIRBNB|MAKEMYTRIP|KLOOK|VIATOR|GETYOURGUIDE|"
    r"STRIPE\.COM|RAZORPAY|BILLDESK|TICKETMASTER|STUBHUB)\b",
    re.I,
)

HOTEL_OR_RENTAL = re.compile(
    r"\b(HOTEL|HOTELS|SUITES|RESORT|MARRIOTT|HILTON|HYATT|HOLIDAY\s+INN|SHERATON|WESTIN|COURTYARD|"
    r"SPRINGHILL|HOMEWOOD|TOWNEPLACE|FAIRFIELD|HAMPTON\s+INN|DOUBLETREE|INTERCONTINENTAL|NOVOTEL|"
    r"IBIS|SOFITEL|PULLMAN|SWISSOTEL|FOUR\s+SEASONS|RITZ[- ]CARLTON|"
    r"HERTZ|AVIS|BUDGET\s+RENT|ENTERPRISE\s+RENT|SIXT|ALAMO|NATIONAL\s+CAR|EUROPCAR)\b",
    re.I,
)

ATM_CASH = re.compile(r"\b(ATM|CASH\s+WITHDRAWAL|CASH\s+ADVANCE)\b", re.I)

DOMESTIC_INDIA = re.compile(
    r"\b(DREAMFOLKS|ENCALM|PLAZA\s+PREMIUM\s+BLR|BLR\s+AIRPORT|DEL\s+AIRPORT|BOM\s+AIRPORT|"
    r"MUMBAI|BENGALURU|BANGALORE|NEW\s+DELHI|GURGAON|GURUGRAM|HYDERABAD|CHENNAI|KOLKATA|PUNE|"
    r"SWIGGY|ZOMATO|BLINKIT|ZEPTO|BIGBASKET|IRCTC|INDIGO\s+IN|UPI[-/])\b",
    re.I,
)


def extract_razorpay_otp(
    messages: list[dict],
    anchor_epoch: float,
    grace_seconds: float = 15.0,
    window_seconds: float = 180.0,
) -> str | None:
    """Return the newest valid 6-digit Razorpay login OTP after anchor_epoch, or None.

    Each item in `messages` has:
      {'from': str, 'epoch': float, 'body': str}
    """
    lo = anchor_epoch - grace_seconds
    hi = anchor_epoch + window_seconds
    candidates: list[tuple[float, str]] = []

    for msg in messages:
        sender = (msg.get("from") or "").lower()
        if "do-not-reply@razorpay.com" not in sender:
            continue
        ts = float(msg.get("epoch") or 0)
        if not (lo <= ts <= hi):
            continue
        m = RAZORPAY_OTP.search(msg.get("body") or "")
        if m:
            candidates.append((ts, m.group(1)))

    if not candidates:
        return None
    candidates.sort(key=lambda pair: pair[0])
    return candidates[-1][1]


def classify_transaction(txn: dict) -> dict:
    """Classify one card alert into {'status': 'counted'|'doubtful'|'excluded', 'reason': str}.

    Expected keys in `txn`:
      - type: 'purchase' | 'reversal' | 'decline'
      - merchant: str | None
      - amount: float | None
      - currency: str | None
      - is_online: bool (optional hint from email alert wording)
      - is_domestic: bool (optional hint from trip/location context)
      - hotel_checkout_confirmed: bool (optional — True once final folio settles)
    """
    kind = (txn.get("type") or "purchase").lower()
    merchant = (txn.get("merchant") or "").strip()
    amount = txn.get("amount")

    if kind == "decline":
        return {"status": "excluded", "reason": "declined transaction"}
    if kind == "reversal":
        return {"status": "excluded", "reason": "reversal/refund (also exclude matching original charge)"}

    if amount is not None and amount <= 0:
        return {"status": "excluded", "reason": "zero-amount card verification"}

    # Domestic ₹2 airport lounge verification or explicit domestic India merchant
    if txn.get("is_domestic"):
        return {"status": "excluded", "reason": "domestic India transaction (overseas only)"}
    if amount is not None and (txn.get("currency") or "INR").upper() == "INR" and amount <= 2.5:
        if "AIRPORT" in merchant.upper() or "LOUNGE" in merchant.upper() or DOMESTIC_INDIA.search(merchant):
            return {"status": "excluded", "reason": "domestic ₹2 airport lounge verification"}
    if merchant and DOMESTIC_INDIA.search(merchant):
        return {"status": "excluded", "reason": "domestic India merchant (overseas only)"}

    if merchant and ATM_CASH.search(merchant):
        return {"status": "excluded", "reason": "ATM cash withdrawal (earns 0.5% base only; excluded from 20/₹1L milestone)"}

    if merchant and FOOD_DELIVERY.search(merchant):
        return {"status": "excluded", "reason": "food/grocery delivery app is an online (card-not-present) transaction and excluded"}

    if merchant and RIDE_HAILING.search(merchant):
        return {"status": "excluded", "reason": "ride-hailing is classified as online (card-not-present) by Visa and excluded"}

    if txn.get("is_online") or (merchant and ONLINE_OR_PREPAID.search(merchant)):
        return {"status": "excluded", "reason": "online/e-commerce/prepaid spend (not in-person POS)"}

    if merchant and HOTEL_OR_RENTAL.search(merchant) and not txn.get("hotel_checkout_confirmed"):
        return {
            "status": "doubtful",
            "reason": "hotel/car-rental charge — may be an incidental authorization hold or prepaid booking; confirm on final checkout folio before counting",
        }

    return {"status": "counted", "reason": "overseas in-person POS purchase"}
