"""Regression tests for real-world Visa Power Travel automation failure modes."""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import vpt_helpers  # noqa: E402


ANCHOR = 1_765_000_000.0


def test_otp_ignores_css_hex_colors_and_old_thread_messages():
    """Regresses two live failures: CSS color #777777 matched as OTP, and old Gmail thread head returned."""
    thread_messages = [
        # Old OTP from yesterday in the same Gmail thread
        {
            "from": "Razorpay <do-not-reply@razorpay.com>",
            "epoch": ANCHOR - 3600,
            "body": '<div style="color:#777777">Your OTP: <b>111222</b></div>',
        },
        # Unrelated mail with a 6-digit number right after anchor
        {
            "from": "alerts@otherbank.com",
            "epoch": ANCHOR + 5,
            "body": "Your OTP: 999888 for login.",
        },
        # Newest Razorpay mail containing CSS color #777777 BEFORE the real OTP
        {
            "from": "Razorpay <do-not-reply@razorpay.com>",
            "epoch": ANCHOR + 12,
            "body": '<p style="color:#777777;background:#123456">Hello, Your OTP: <b>482913</b> (valid 3 min).</p>',
        },
    ]

    assert vpt_helpers.extract_razorpay_otp(thread_messages, ANCHOR) == "482913"


def test_otp_returns_none_when_only_expired_or_css_digits_present():
    """Never misreads a CSS color or an out-of-window OTP when no valid Razorpay OTP arrived."""
    messages = [
        {
            "from": "do-not-reply@razorpay.com",
            "epoch": ANCHOR + 10,
            "body": '<div style="color:#777777">Welcome to Visa Power Travel</div>',
        },
        {
            "from": "do-not-reply@razorpay.com",
            "epoch": ANCHOR + 240,  # past 3-minute validity
            "body": "Your OTP: <b>654321</b>",
        },
    ]

    assert vpt_helpers.extract_razorpay_otp(messages, ANCHOR) is None


def test_classifies_ineligible_transactions_holds_and_genuine_overseas_pos():
    """Guards against counting holds, ride-hailing, online/prepaid, $0 checks, domestic ₹2, ATM, and reversals."""
    cases = [
        # Genuine overseas in-person POS -> counted
        ({"type": "purchase", "merchant": "PRET A MANGER HEATHROW", "amount": 485.50, "currency": "INR"}, "counted"),
        ({"type": "purchase", "merchant": "TARGET STORE #1234", "amount": 5400.00, "currency": "INR"}, "counted"),
        # Hotel check-in hold -> doubtful until checkout folio confirms
        ({"type": "purchase", "merchant": "HILTON GARDEN INN", "amount": 25000.0, "currency": "INR"}, "doubtful"),
        ({"type": "purchase", "merchant": "GRAND RESORT HOTEL", "amount": 12500.0, "currency": "INR"}, "doubtful"),
        # Hotel final folio confirmed at checkout -> counted
        (
            {
                "type": "purchase",
                "merchant": "HILTON GARDEN INN",
                "amount": 14200.0,
                "currency": "INR",
                "hotel_checkout_confirmed": True,
            },
            "counted",
        ),
        # Ride-hailing (in-app = online = excluded by Visa) -> excluded
        ({"type": "purchase", "merchant": "CURB MOBILITY", "amount": 1400.0, "currency": "INR"}, "excluded"),
        ({"type": "purchase", "merchant": "UBER TRIP", "amount": 2100.0, "currency": "INR"}, "excluded"),
        ({"type": "purchase", "merchant": "LYFT RIDE", "amount": 1850.0, "currency": "INR"}, "excluded"),
        ({"type": "purchase", "merchant": "BOLT.EU", "amount": 950.0, "currency": "INR"}, "excluded"),
        # Food & grocery delivery apps (in-app = online = excluded) -> excluded
        ({"type": "purchase", "merchant": "DOORDASH*THAI KITCHEN", "amount": 3200.0, "currency": "INR"}, "excluded"),
        ({"type": "purchase", "merchant": "UBER EATS", "amount": 2400.0, "currency": "INR"}, "excluded"),
        ({"type": "purchase", "merchant": "DELIVEROO LONDON", "amount": 1900.0, "currency": "INR"}, "excluded"),
        ({"type": "purchase", "merchant": "GRABFOOD SINGAPORE", "amount": 1100.0, "currency": "INR"}, "excluded"),
        ({"type": "purchase", "merchant": "INSTACART", "amount": 4100.0, "currency": "INR"}, "excluded"),
        # Online / e-commerce / $0 PayPal verification -> excluded
        ({"type": "purchase", "merchant": "PAYPAL", "amount": 0.0, "currency": "USD"}, "excluded"),
        ({"type": "purchase", "merchant": "BOOKING.COM", "amount": 18000.0, "currency": "INR"}, "excluded"),
        ({"type": "purchase", "merchant": "LOCAL MUSEUM WEB", "amount": 1500.0, "currency": "INR", "is_online": True}, "excluded"),
        # Domestic India & ₹2 airport lounge verification -> excluded
        ({"type": "purchase", "merchant": "ENCALM AIRPORT LOUNGE", "amount": 2.0, "currency": "INR"}, "excluded"),
        ({"type": "purchase", "merchant": "SWIGGY BANGALORE", "amount": 640.0, "currency": "INR"}, "excluded"),
        # ATM cash withdrawal -> excluded from 20/₹1L milestone
        ({"type": "purchase", "merchant": "CHASE ATM WITHDRAWAL", "amount": 16500.0, "currency": "INR"}, "excluded"),
        # Reversal and decline -> excluded
        ({"type": "reversal", "merchant": "MARRIOTT SUITES", "amount": 4500.0, "currency": "INR"}, "excluded"),
        ({"type": "decline", "merchant": None, "amount": 1500.0, "currency": "INR"}, "excluded"),
    ]

    for txn, expected_status in cases:
        result = vpt_helpers.classify_transaction(txn)
        assert result["status"] == expected_status, f"{txn} -> {result}"
