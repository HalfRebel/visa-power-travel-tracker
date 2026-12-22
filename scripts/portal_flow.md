# `visapowertravel.com` — Portal Automation & OTP Guide

Reference flow for browser-capable AI agents (Playwright, Chrome DevTools MCP, or your agent's built-in browser) to log in to `visapowertravel.com`, read every enrolled card's progress, and redeem unlocked E-Gift Cards reliably.

---

## 1. Login & Email OTP Flow

1. Open `https://www.visapowertravel.com` and wait for network idle.
2. Check current page state:
   - If body text contains `Total Qualifying Spends`, a session is already signed in.
   - **Multi-account safety:** If you manage more than one email login in the same browser profile, **always log out first** (`Account Settings` → `Logout`) so you never accidentally read Account A's cards while thinking you are in Account B.
3. Click the `Login` button (`role=button`, exact name `Login`).
4. Fill the email input (`placeholder` matching `/email/i`) with the target login email.
5. **Note the current UTC epoch (`anchor`) BEFORE clicking Send OTP.**
6. Click `data-testid="login-send-otp-button"`.
7. Wait for the first OTP box (`role=textbox`, name `Enter OTP character 1`).

### Reading the Razorpay OTP from Gmail (Avoid the 2 Classic Bugs!)
- **Why Razorpay?** Razorpay (via PoshVine) operates the `visapowertravel.com` portal and voucher fulfillment for Visa India — so login OTPs come from `do-not-reply@razorpay.com` and redeemed vouchers arrive from `giftcards@razorpay.com`.
- **Sender:** `from:do-not-reply@razorpay.com newer_than:1d`
- **Validity:** **3 minutes** (usually arrives in ~8–15 seconds).
- **Bug #1 — Gmail Threading:** All login OTP emails from `do-not-reply@razorpay.com` land in **one Gmail thread**. If you read the thread's first message, you get an old/expired OTP.
  - **Fix:** Fetch the thread, take the **LAST (newest) message** whose `Date` header is `>= anchor - 15s`.
- **Bug #2 — HTML Color Codes:** Naive regexes like `\b\d{6}\b` on raw HTML match CSS colors (e.g., `#777777` → `777777`)!
  - **Fix:** Match specifically after the label:
    ```regex
    Your OTP:?\s*(?:<[^>]*>\s*)*([0-9]{6})
    ```
    (case-insensitive).

### Entering the OTP
1. Click `role=textbox` named `Enter OTP character 1` and type the 6 digits with a small delay (`~80ms` per digit — the 6 boxes auto-advance).
2. Click `data-testid="login-verify-otp-button"`.
3. Wait until body text contains `Total Qualifying Spends` (success) or `invalid`/`expired` (fail — do not loop endlessly; report and stop after 1 retry).
4. **No CAPTCHA** is normally shown on login. If one ever appears, stop and hand over to the human immediately.

---

## 2. Discovering & Reading Every Card

1. On the dashboard, locate the card switcher button matching `/(?:••••|\*{4})\s*\d{4}\s*$/`.
2. Click it to list all `role=menuitem` entries (each shows bank name, card tier, and `**** 1234`). Collect every Visa card's last 4 digits.
3. For each card:
   - Switch to it via the menuitem ending in `<last4>`, and wait until `<main>` displays `**** <last4>` and `Total Qualifying Spends`.
   - Parse from `<main>` inner text:
     - **Transaction count:** `/\b(\d+)\s*\/\s*20\s+Spend at least/i`
     - **Total Qualifying Spends:** `/Total Qualifying Spends\s*(₹\s*[\d,]+(?:\.\d+)?)/i`
     - **Selected Reward:** `/Selection\s*([^\n]+)/i`
   - Optional: open **Your Activity** to inspect the breakdown between `Visa Partners (10.5%)` (phone wallet taps) and `General Spend & ATM (0.5%)` (physical card taps), plus past redemptions.
   - Click `Redeem E-Gift Card` (`role=button`, exact name) and wait for `Amount to Redeem`:
     - Parse `/Amount to Redeem\s*(₹\s*[\d,]+(?:\.\d+)?)/i`.
     - Check whether `Redeem Rewards` (`role=button`, exact name) is **enabled** or **disabled**.
     - Navigate back to the dashboard before switching to the next card.

---

## 3. Setting Reward Type & Redeeming Safely

Only proceed when `Amount to Redeem >= ₹1,000`, `Redeem Rewards` is **enabled**, AND the user has approved redemption (either per-redemption or via standing approval for a specific brand):

1. If the rewards page says `Select a reward type`:
   - Select the user's preferred brand — exact portal strings: **`Amazon Pay E Gift Card`** *(no hyphen)* or **`Air India E-Gift Card`** *(with hyphen)*.
   - Click `Apply Changes` once and confirm the page now displays `You have selected <Brand>`.
2. Save a `before` screenshot in your gitignored `proofs/` folder.
3. Click `Redeem Rewards` **once** and confirm.
   - **Expected confirmation:** `Reward Confirmed` / `Your E Gift Card details have been shared with you on your registered email`.
   - **Transient error handling:** If you see `BAD_REQUEST_REWARD_MAPPING_NOT_FOUND` (known occasional backend glitch right after a batch posts), do **not** retry in a tight loop — log it and retry on the next scheduled check.
4. **Verify voucher email arrival:** Within 1–2 minutes, an email from `giftcards@razorpay.com` with subject containing `Order Confirmation` arrives in that login's inbox with the matching `Total Amount`.
5. **Protect voucher PINs:**
   - The post-redemption screen/PDF and `giftcards@razorpay.com` email contain live gift card codes/PINs.
   - Never print voucher codes into shared chats, public logs, or git-tracked files.
   - If you save any post-redemption proof locally, store it in gitignored `proofs/` with `chmod 600`.

---

## 4. Clean Teardown

1. If sharing a browser profile across multiple emails, click `Account Settings` → `Logout` and confirm the `Login` button reappears.
2. Close only the tabs you opened (never close the user's own tabs).
