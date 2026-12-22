"""Behavior tests for scripts/parse_sms.py (Pushbullet privacy & transaction parser)."""

import datetime as dt
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import parse_sms  # noqa: E402


LO = dt.datetime(2026, 12, 1, 0, 0, tzinfo=dt.timezone.utc).timestamp()
HI = dt.datetime(2026, 12, 10, 0, 0, tzinfo=dt.timezone.utc).timestamp()
T1 = dt.datetime(2026, 12, 2, 10, 0, tzinfo=dt.timezone.utc).timestamp()
T2 = dt.datetime(2026, 12, 2, 10, 5, tzinfo=dt.timezone.utc).timestamp()


def _thread(tid: str, address: str, name: str = "", latest_ts: float = T1) -> dict:
    return {
        "id": tid,
        "recipients": [{"address": address, "name": name or address}],
        "latest": {"timestamp": latest_ts, "direction": "incoming", "body": ""},
    }


def _msg(body: str, ts: float = T1, direction: str = "incoming") -> dict:
    return {"timestamp": ts, "direction": direction, "body": body}


def test_blocks_personal_10_digit_numbers_and_promotional_headers():
    """Personal numbers, contact-name-only threads, -P promo headers, and -G gov headers are never parsed."""
    fake_bank_body = "Spent Rs.999.00 On HDFC Bank Card 1111 At COFFEE SHOP On 2026-12-02:15:30:00."
    phones = {
        "primary": {
            "device": "Pixel",
            "threads": [
                _thread("p1", "+919876543210", "HDFC RM"),
                _thread("p2", "9876543210", "Mom"),
                _thread("p3", "VM-HDFCBK-P", "VM-HDFCBK-P"),
                _thread("p4", "VM-HDFCBK-G", "VM-HDFCBK-G"),
                _thread("p5", "", "HDFC Relationship Manager"),
                _thread("b1", "AX-HDFCBK-S", "AX-HDFCBK-S"),
            ],
            "messages": {
                "p1": [_msg(fake_bank_body)],
                "p2": [_msg(fake_bank_body)],
                "p3": [_msg(fake_bank_body)],
                "p4": [_msg(fake_bank_body)],
                "p5": [_msg(fake_bank_body)],
                "b1": [_msg("Spent Rs.450.50 On HDFC Bank Card 1111 At PRET A MANGER On 2026-12-02:15:30:00.")],
            },
        }
    }

    out = parse_sms.collect(phones, {"1111"}, LO, HI)
    assert out["non_bank_threads_skipped"] == 5
    assert len(out["transactions"]) == 1
    txn = out["transactions"][0]
    assert txn["card"] == "1111"
    assert txn["amount"] == 450.50
    assert txn["merchant"] == "PRET A MANGER"
    assert "body" not in txn


def test_skips_otps_and_parses_multibank_purchases_reversals_and_declines():
    """OTP texts are counted and discarded; HDFC/ICICI/Axis purchases, reversals, and declines parse cleanly."""
    phones = {
        "primary": {
            "device": "Galaxy",
            "threads": [
                _thread("h1", "JD-HDFCBK-S"),
                _thread("i1", "VM-ICICIB-T"),
                _thread("a1", "AX-AXISBK-S"),
            ],
            "messages": {
                "h1": [
                    _msg("Your OTP is 482913 for txn of Rs.12,000 on HDFC Bank Card 1111.", T1),
                    _msg("Spent Rs.2.00 On HDFC Bank Card 1111 At AIRPORT LOUNGE On 2026-12-02:15:00:00.", T1),
                    _msg("Transaction Reversed!On HDFC Bank CREDIT Card xx1111 Amt: Rs.2.00 By AIRPORT LOUNGE On 2026-12-02:15:02:00", T2),
                    _msg("Spent Rs.500.00 On HDFC Bank Card 9999 At UNTRACKED CARD On 2026-12-02:15:05:00.", T2),
                ],
                "i1": [
                    _msg("INR 2,450.75 spent on ICICI Bank Card XX2222 on 02-Dec-26 at TOKYO STATION SHOP. Avl Limit: INR 1,00,000.", T1),
                    _msg("Transaction declined on ICICI Bank Card XX2222 for USD 15.00 due to international limit.", T2),
                ],
                "a1": [
                    _msg("Spent USD 18.50 on Axis Bank Card no. XX3333 at MUSEUM CAFE on 02-12-26. Not you? Call bank.", T1),
                ],
            },
        }
    }

    out = parse_sms.collect(phones, {"1111", "2222", "3333"}, LO, HI)
    assert out["otp_ignored"] == 1
    assert [(r["type"], r["card"], r["currency"], r["amount"], r["merchant"]) for r in out["transactions"]] == [
        ("purchase", "1111", "INR", 2.0, "AIRPORT LOUNGE"),
        ("reversal", "1111", "INR", 2.0, "AIRPORT LOUNGE"),
        ("purchase", "2222", "INR", 2450.75, "TOKYO STATION SHOP"),
        ("purchase", "3333", "USD", 18.5, "MUSEUM CAFE"),
        ("decline", "2222", "USD", 15.0, None),
    ]


def test_deduplicates_across_two_phones_and_flags_pushbullet_truncation_gaps():
    """Identical alert on two phones appears once with both phone labels; >=30 threads or >=40 msgs triggers gap warning."""
    same_body = "Spent Rs.1,200.00 On HDFC Bank Card 1111 At BAKERY NYC On 2026-12-02:16:00:00."
    thirty_threads = [_thread(f"t{i}", "AX-HDFCBK-S" if i == 0 else f"+9198000000{i:02d}", latest_ts=T2) for i in range(30)]
    forty_msgs = [_msg(same_body, T1 + i) for i in range(40)]

    phones = {
        "primary": {
            "device": "PhoneA",
            "threads": thirty_threads,
            "messages": {"t0": forty_msgs},
        },
        "spouse": {
            "device": "PhoneB",
            "threads": [_thread("s0", "AX-HDFCBK-S", latest_ts=T2)],
            "messages": {"s0": [_msg(same_body, T1)]},
        },
    }

    out = parse_sms.collect(phones, {"1111"}, LO, HI)
    assert len(out["transactions"]) == 1
    assert out["transactions"][0]["phones"] == ["primary", "spouse"]
    gaps = out["coverage"]["primary"]["gaps"]
    assert any("30-thread" in g for g in gaps)
    assert any("40-message" in g for g in gaps)
    assert out["coverage"]["spouse"]["gaps"] == []


def test_preserves_distinct_back_to_back_identical_amount_purchases():
    """Two genuine taps of the exact same amount minutes apart (e.g. two coffees/metro fares) must NOT collapse."""
    phones = {
        "primary": {
            "device": "Pixel",
            "threads": [_thread("h1", "AX-HDFCBK-S", latest_ts=T2)],
            "messages": {
                "h1": [
                    _msg("Spent Rs.120.66 On HDFC Bank Card 1111 At PRET A MANGER On 2026-12-02:15:30:00.", T1),
                    _msg("Spent Rs.120.66 On HDFC Bank Card 1111 At PRET A MANGER On 2026-12-02:15:32:10.", T2),
                ]
            },
        }
    }

    out = parse_sms.collect(phones, {"1111"}, LO, HI)
    assert len(out["transactions"]) == 2


def test_cli_exits_2_when_token_env_missing_without_network(monkeypatch, capsys):
    """CLI fails cleanly with exit code 2 when PUSHBULLET_TOKEN is unset."""
    monkeypatch.delenv("PUSHBULLET_TOKEN", raising=False)
    rc = parse_sms.main(["--cards", "1111", "--since", "2026-12-01T00:00:00+05:30"])
    assert rc == 2
    assert "PUSHBULLET_TOKEN" in capsys.readouterr().err
