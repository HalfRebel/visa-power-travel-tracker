# Automate Visa Power Travel With Your AI Agent

**Track multiple Indian Visa cards abroad, hit every ₹10,000 milestone without spreadsheets, and redeem vouchers automatically.**

With **[Visa Power Travel](https://www.visapowertravel.com)** (`visapowertravel.com`), each registered Indian Visa card can earn ₹20,500+ in Amazon Pay or Air India vouchers on ₹1,00,000 of overseas phone Tap-to-Pay spend — and up to ₹50,000 per card, *on top of* your bank's regular reward points.

### Why Visa Power Travel is worth setting up
On **each registered Indian Visa card** (credit, debit, prepaid — including **add-on cards** with distinct card numbers, up to 5 cards per account):

| Spend on 1 Card Abroad (Phone Tap-to-Pay) | Reward Earned |
|---|---|
| 10.5% on overseas phone-wallet taps (Google Pay / Apple Pay / Samsung Pay / CRED / PhonePe) | **₹10,500** on ₹1,00,000 |
| One-time **Jetsetter Milestone** (hit ≥ 20 in-person txns + ₹1,00,000 spend) | **+ ₹10,000** |
| **Total on ₹1,00,000 spend (per card)** | **₹20,500 (~20.5% back)** in Amazon Pay / Air India E-Gift Cards |

Continue earning **10.5%** past ₹1,00,000 up to the **₹50,000 reward cap per card**. Across 3–4 primary and add-on cards on a family trip, that easily adds up to **₹60,000–₹80,000+ in vouchers** on expenses you were already paying for — even after standard 2%–3.5% card forex markup.

### Why you need an agent to run it
Collecting that upside across multiple cards breaks down manually:
- The portal posts **15+ days late** and shows **no transaction list** — only aggregate totals.
- Hotel check-in holds, reversals, **ride-hailing** (Uber, Lyft, Grab, Bolt, Curb, Gojek, Careem, DiDi), **food/grocery delivery apps** (DoorDash, Uber Eats, Deliveroo, Grubhub, GrabFood, Foodpanda, Instacart), and other online/in-app checkouts trigger normal bank spend alerts — **but do not qualify because Visa treats in-app payments as online (card-not-present), not in-person POS taps**.
- Without automated tracking, it is easy to fail in both directions: **fall 1–2 taps or a few thousand rupees short** and lose a ₹10,000 milestone, or **keep overspending on one card** past ₹1,00,000 while other eligible cards sit unused — leaving extra ₹10,000 Jetsetter bonuses on the table.
- Vouchers unlock in ₹1,000 blocks **first-come, first-served** while campaign stocks last.

**Focus on your trip, not spreadsheets.** Point your AI agent (**Muse, Instinct, OpenClaw, Hermes, Claude Code, Codex**, etc.) at this repo and let it run the entire loop:

1. **Zero manual tracking:** Ingests card spend alerts automatically from Email (primary) and Android SMS via Pushbullet (secondary), while blocking 10-digit personal numbers, promotional (`-P`) and government (`-G`) headers, and payment OTPs.
2. **Never miss a ₹10,000 milestone by 1 tap:** Maintains a conservative per-card ledger that filters out hotel check-in holds, reversals, ride-hailing, food-delivery apps, e-commerce, and domestic charges — and sends one daily morning brief telling you which card to tap next.
3. **Automatic portal reconciliation:** Logs in to `visapowertravel.com` across multiple accounts using the login email OTP (sent from `do-not-reply@razorpay.com`, since **Razorpay/PoshVine operates the Visa Power Travel portal and voucher fulfillment for Visa India**) and reconciles posted totals against unposted spends.
4. **Seamless redemption:** Watches for ₹1,000+ unlocked reward blocks, redeems your chosen E-Gift Card (Amazon Pay or Air India) per your approval policy, verifies the `giftcards@razorpay.com` confirmation email, and sends you the confirmation.

---

## Setup

### 1. Before you fly
1. **Enroll every Visa card** (including add-ons — each distinct card number has its own 20-txn / ₹1L tracker and ₹50k cap) at [visapowertravel.com](https://www.visapowertravel.com).
   - *Constraint:* Max **5 cards per account**, with no remove/delete option once added. Tracking starts from the Monday of the enrollment week.
2. **Provision cards into your phone wallet while in India** — Google Pay, Samsung Pay, Apple Pay, CRED, or PhonePe. Bank provisioning OTPs frequently fail while roaming, and some banks require calling their helpline to complete card activation — which incurs high international roaming call charges.
3. **Enable Email transaction alerts** on every card (e.g., HDFC InstaAlert, ICICI, Axis, SBI). Email alerts are more reliable than roaming SMS.
4. **Enable International transactions — including Contactless (Tap-to-Pay)** — and verify international POS/contactless spend limits on every Visa card you plan to use for this program.
5. **Inform your banks of your overseas trip dates and destinations in advance** (via netbanking, mobile app, or customer care). This reduces the chance of automated fraud blocks, card declines, or bank verification calls while abroad (which also cost roaming money to answer).
6. **Enable International Roaming on your Indian SIM for incoming SMS/OTPs** — whether or not you buy an international data pack is up to you (using a local/travel eSIM for data and keeping your Indian SIM purely for incoming SMS works well).

#### Incoming SMS Abroad at Minimal Spend (Prepaid & Postpaid)

If you have already bought a full international roaming pack covering your destination and trip dates, you can use data, calls, and SMS normally within your pack — skip the restrictions below.

If you are **skipping a data roaming pack** (for example, using a local/travel eSIM or Wi-Fi for data and keeping your Indian SIM purely for bank SMS alerts and OTPs), follow two rules:
- **Activate International Roaming in your carrier app *before* leaving India** (activation often fails once you are off Indian towers).
- On your Indian SIM, keep **Data Roaming OFF**, route mobile data through your travel/local eSIM or Wi-Fi, and **do not answer calls, place calls, or send outgoing SMS** (without an active roaming pack, any of those triggers daily roaming or Pay-As-You-Go charges).

| Carrier | Postpaid (Minimal Spend) | Prepaid (Minimal Spend) |
|---|---|---|
| **Airtel** | Turn on International Roaming in the **Airtel Thanks** app before flying. Incoming SMS is free with Data Roaming OFF and no calls/outgoing SMS. *(Newer postpaid plans also include one complimentary 5-day IR pack/year per SIM after 90 days tenure.)* | Keep an active domestic validity plan + buy Airtel's low-cost **IR activation pack** (~₹118 / 28 days in the Airtel Thanks app) to enable foreign tower latching and free incoming SMS without a full data pack. |
| **Jio** | Enable IR in **MyJio → Mobile → International Roaming → International Activations** (or `jio.com → Settings → Manage service`) before flying. Incoming SMS is free; keep Data Roaming OFF and avoid calls/outgoing SMS. | Keep an active domestic base plan + enable IR in **MyJio** before flying. Incoming SMS is free, though reliable foreign tower registration may require a minimal IR pack/add-on for your destination *(pack usage/validity typically starts only on first call, data, or outgoing SMS)*. |
| **Vi (Vodafone Idea)** | Enable IR for free in the **Vi App** before flying. Incoming SMS is free across most supported countries; keep Data Roaming OFF and avoid calls/outgoing SMS. *(Select Vi Max postpaid tiers also include free IR days.)* | Keep an active domestic validity plan and enable IR in the **Vi App** before flying. Bare prepaid SIMs often fail to latch abroad without a pack — add Vi's lowest-cost destination IR pack if you rely on SMS OTPs. |

*Tariffs and activation packs change frequently — verify your destination country in your carrier's app before flying. Also do not rely on Wi-Fi Calling alone for Indian SMS abroad (behavior without cellular tower registration is inconsistent); turning on **bank Email alerts** guarantees coverage even if SMS stops.*

### 2. Connect alert sources
- **Email (Android & iPhone):** Grant your agent read access to the inbox(es) receiving bank transaction alerts and `visapowertravel.com` login OTPs (`do-not-reply@razorpay.com`).
- **Android SMS via Pushbullet (Optional, lower latency):**
  1. Install **Pushbullet** on Android, sign in with the **same Google account** used on your desktop browser (and Play Store), and enable SMS mirroring.
  2. **Let your agent generate the token automatically:** With your permission, the agent can open `pushbullet.com` in your desktop browser, sign in with that same Google account, go to **Settings → Account → Create Access Token** (free), and save the token directly into its secret vault, 1Password, or another password manager (`PUSHBULLET_TOKEN`) — without ever pasting it into chat or git. *(Or you can create the token yourself and store it in `PUSHBULLET_TOKEN`.)*
  3. Use [`scripts/parse_sms.py`](scripts/parse_sms.py), which drops 10-digit personal phone numbers, promotional (`-P`) and government (`-G`) headers, and OTP messages, returning only structured card transaction fields.
- **iPhone:** Pushbullet does not mirror iOS SMS. Use **Email alerts only** — the workflow runs cleanly without SMS.

### 3. Hand the repo to your agent
Give your agent a prompt along these lines:

> Read `SKILL.md`, `RULES.md`, and `scripts/portal_flow.md` from this repo and set up my Visa Power Travel tracker.
>
> - **Cards to track (last 4 digits only):** `1111` (Bank A, primary), `2222` (Bank A, add-on)
> - **Portal login email(s):** `you@example.com`
> - **Trip dates & destination timezone:** `2026-12-26` to `2027-01-10`, `Europe/London`
> - **Alert sources:** Gmail (primary) + Pushbullet via `PUSHBULLET_TOKEN` (secondary)
> - **Preferred reward brand:** Amazon Pay E-Gift Card (or Air India E-Gift Card)
> - **Redemption policy:** Ask me before redeeming *(or: auto-redeem any ₹1,000+ block as soon as available)*
>
> Keep state in a local `ledger.json` (gitignored), send one daily morning summary in my local trip timezone, and check the portal 1–2× daily once spends start posting.

---

## Two Simple Habits While Traveling

1. **Tap-to-Pay with your phone wherever you can:** Use Google Pay, Apple Pay, Samsung Pay, CRED, or PhonePe at every physical terminal abroad — phone taps earn **10.5%** (vs. 0.5% for tapping or inserting the physical plastic card) and count toward the 20-transaction / ₹1,00,000 Jetsetter milestone.
2. **Keep online overseas spends on a different card:** Use a separate card (one you are *not* tracking for Visa Power Travel) for Uber/Lyft/DoorDash/Uber Eats, prepaid hotels, attraction websites, and online bookings. Because Visa's portal shows no transaction list, keeping your Visa Power Travel cards strictly for in-person Tap-to-Pay keeps your alerts clean and minimizes tracking errors.

---

## Operating Cadence

The agent runs on two lightweight loops:

1. **During the trip — Daily Morning Brief (08:00 local trip time):**
   - Pulls new Email + SMS alerts since the `read_until` cursor.
   - Classifies holds, reversals, ride-hailing, food-delivery apps, online spends, and domestic ₹2 checks out of the safe count.
   - Sends **one concise message** in your current local timezone showing **portal posted** vs. **safe estimate** per card, any held-out doubtful items, and which card to prioritize that day.
2. **During & after the trip — Portal Watch + Redemption (1–2× daily):**
   - Logs in to `visapowertravel.com` via email OTP and reads every card's posted count, qualifying spend, and `Amount to Redeem`.
   - When a **₹1,000+ block** unlocks, redeems it (or prompts you for approval), verifies the `giftcards@razorpay.com` confirmation email, and logs the redemption.

---

## Operational Lessons (Built Into the Playbook)

Derived from running this workflow across **multiple primary/add-on Visa cards, portal logins, and phones** on an international trip:

* **Treat Email as primary, SMS as secondary:** Bank SMS alerts can silently stop for days while roaming even as bank email alerts keep arriving within seconds. Pushbullet's API also caps at ~30 threads / ~40 messages per thread, dropping older alerts silently. Pairing Email + Pushbullet (with gap detection) eliminates blind spots and keeps the flow viable on iOS.
* **Deduplicate carefully across sources:** Match Email and SMS on `(card_last4, amount, timestamp ±3 min)` so cross-source alerts don't double-count, while back-to-back identical taps (e.g., two transit or coffee purchases minutes apart) stay distinct.
* **Never include doubtful charges in safe totals:** Hotel check-in incidental holds, ride-hailing charges, and refunded purchases all trigger standard spend alerts. Isolating them in a `doubtful` bucket prevents switching off a card prematurely and missing the ₹10,000 Jetsetter threshold by 1 transaction.
* **Build in a small buffer:** Target **21–22 taps** and **₹1,02,000+** per card rather than stopping at exact minimums — FX movement between authorization and VisaNet settlement or a late merchant adjustment can push a borderline card below ₹1,00,000.
* **Persist state in `ledger.json`, not chat history:** Long agent sessions compact and drop earlier counts. Storing cursors (`read_until`), classified line items, portal snapshots, and redemptions in a single local JSON file keeps every run deterministic.
* **Handle the two Razorpay OTP failure modes:** All login OTP emails from `do-not-reply@razorpay.com` land in one Gmail thread (reading the first message returns an expired code), and naive 6-digit regexes match CSS hex colors (e.g., `#777777`) in the HTML body. Both fixes are coded in [`scripts/vpt_helpers.py`](scripts/vpt_helpers.py) and documented in [`scripts/portal_flow.md`](scripts/portal_flow.md).
* **Explicitly log out between accounts:** When checking multiple portal logins in one browser profile, always use `Account Settings → Logout`; otherwise a cached session silently reads the previous account's cards.
* **Handle transient redemption errors calmly:** Right after a spend batch posts, the portal occasionally returns a temporary mapping error; waiting for the next scheduled check resolves it without duplicate clicks.

---

## Privacy & Security Model

This setup is designed around least-privilege defaults — with explicit honesty about trade-offs:

* **No personal SMSs parsed:** `scripts/parse_sms.py` drops all 10-digit mobile numbers, personal contacts, promotional (`-P`), and government (`-G`) headers. It only inspects alphanumeric Indian bank Service (`-S`) and Transactional (`-T`) sender addresses (e.g., `XY-HDFCBK-S`, `XY-ICICIB-T`) and prints **parsed fields only**, never raw SMS text.
* **Pushbullet token scope (important trade-off):** Pushbullet does **not** offer read-only or bank-only scoped tokens — a Pushbullet Access Token grants full API access to your Pushbullet account. `scripts/parse_sms.py` enforces filtering locally, but you should still store the token securely, **revoke it in Pushbullet settings once your trip and posting window end**, or skip Pushbullet altogether and use **Email-only** (even better: auto-forward only bank alerts and Razorpay OTPs to a dedicated inbox/label).
* **Read-only email access:** Grant your agent **read-only** inbox access (or use a dedicated forwarding inbox) rather than full send/delete permissions.
* **No payment OTPs touched:** Any SMS or email containing OTP or payment-authorization wording is skipped by the spend parser. The **only** OTP the agent reads is the `visapowertravel.com` login code from `do-not-reply@razorpay.com`.
* **Never store full card numbers or CVVs:** The ledger only uses card **last 4 digits**. Enroll cards on `visapowertravel.com` yourself manually.
* **Protect gift card PINs:** Redemption confirmation screens/PDFs and `giftcards@razorpay.com` emails contain live voucher codes. Never log them in plaintext, commit them to git, or post them to shared groups.
* **Cloud LLM notice:** Structured transaction fields or portal output read by a cloud-hosted AI agent are sent to your chosen model provider under their privacy policy. Use a local model or zero-retention tier if you prefer not to send spend metadata to a third-party LLM.
* **Gitignored local state:** `.gitignore` blocks `ledger.json`, `.env`, tokens, logs, cookies, screenshots, and PDFs so you never accidentally push personal data if you fork this repo.

---

## Repository Contents

| File | Purpose |
|---|---|
| [`SKILL.md`](SKILL.md) | Drop-in agent instructions (onboarding, ledger schema, classification rules, portal checks, redemption protocol) |
| [`RULES.md`](RULES.md) | Visa Power Travel rules, milestones, caps, exclusions, and caveats |
| [`scripts/parse_sms.py`](scripts/parse_sms.py) | Standalone Python 3 (stdlib-only) Pushbullet bank-SMS fetcher & privacy-filtered parser |
| [`scripts/vpt_helpers.py`](scripts/vpt_helpers.py) | Pure-logic Razorpay OTP extractor (immune to CSS hex colors & Gmail threading) + overseas/online/hold transaction classifier |
| [`scripts/portal_flow.md`](scripts/portal_flow.md) | Browser automation & Gmail OTP extraction guide for `visapowertravel.com` (with all real-world gotchas) |
| [`examples/ledger.example.json`](examples/ledger.example.json) | Sample `ledger.json` showing posted vs. safe-estimate vs. doubtful/excluded items |
| [`tests/`](tests/) | Unit & regression tests for SMS privacy filtering, Pushbullet gaps, OTP bugs, and transaction classification |

---

## Disclaimer & Legal Notice

* **Unofficial / No Affiliation:** This is an independent, unofficial open-source project and is not affiliated with, sponsored by, or endorsed by Visa, Razorpay, PoshVine, Pushbullet, Amazon, Air India, Google, Apple, or any bank or telecom carrier. All trademarks belong to their respective owners.
* **Not Financial, Tax, or Legal Advice:** Provided strictly for personal productivity and educational purposes. Campaign dates, caps, partner lists, voucher stock, bank forex fees, and telecom roaming tariffs change without notice — verify all live Terms & Conditions directly on `visapowertravel.com` and with your bank and carrier.
* **Terms of Service & Authorization:** You are solely responsible for ensuring that any email, SMS, or browser automation you run complies with the Terms of Service of your bank, email provider, Pushbullet, and `visapowertravel.com`, and for accessing only accounts you own or are explicitly authorized to access.
* **Use at Your Own Risk:** You are solely responsible for securing your API tokens, OAuth credentials, password managers, and gift card PINs, and for verifying all redemptions. This repository is provided **"AS IS"**, without warranty of any kind, and the authors and contributors accept zero liability for missed rewards, declined cards, roaming charges, account restrictions, or data/credential exposure. See [LICENSE](LICENSE) (MIT).
