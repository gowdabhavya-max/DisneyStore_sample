# Disney Store – Automated Checkout Journey (Playwright)

## Summary
An automated end-to-end test that acts like a real shopper on **https://www.disneystore.com**:
it searches for Mickey ears, scrolls down and picks a **random** product (never the first one),
adds it to the bag and goes to the checkout page. It runs as a **guest**, or **logged in**
when a saved login (`auth.json`) is present.

| | |
|---|---|
| **Tool** | Microsoft Playwright 1.66 (Python) with pytest + pytest-playwright |
| **Browser** | Chromium (installed and controlled by Playwright), opened maximized to fit the screen |
| **Test file** | `tests/test_mickey_ears_checkout.py` |
| **Page steps / selectors** | `tests/disneystore_page.py` |
| **Last result** | Guest: **PASSED** in 73 s – 13 Dec 2026 (picked result #5 of 24: *Minnie Mouse "Winter Vibes" Holiday Ear Headband*) |
| **Evidence** | Video of every run (`videos/run-<date-time>.webm`) + screenshot of every step |
| **Login (optional)** | Saved session: log in once by hand with `python save_login.py` → `auth.json`; runs then start signed in. No password in code or files; `auth.json` is kept out of git. *Status: Disney's sign-in form did not open on this PC (bot protection), so the logged-in mode is built but not yet verified.* |
| **Safety** | Stops on the checkout page. No address or payment details are entered and no order is placed. When logged in, the test removes the item it added from the bag. |

---

## The journey

```
 Home ──► (Logged in?) ──► Search "Mickey ears" ──► Random product ──► Add to Bag ──► My Bag ──► Checkout ──► (Remove item)
  (1)          (2)                 (3)                    (4)               (5)          (6)         (7)       (logged-in clean-up)
```

| # | User step | What Playwright does | What the test checks (pass condition) | Evidence |
|---|---|---|---|---|
| 1 | **Launch the Disney Store** | Opens `https://www.disneystore.com` in a maximized window, rejects non-essential cookies, closes promo pop-ups | Page title contains "Disney" | `screenshots/01_home.png` |
| 2 | **Logged in** *(only with `auth.json`)* | Browser starts with the saved session | No **Log In** link on the page; otherwise fails with "session expired – run save_login.py" | `screenshots/02_logged_in.png` |
| 3 | **Search for Mickey ears** | Types "Mickey ears" in the search box and presses Enter | Results page opens with product cards | `screenshots/03_search_results.png` |
| 4 | **Select one (random)** | Scrolls down the results and clicks a **random** product that isn't the first; if it's sold out, goes back and picks another | The product page opens and shows a product name; the button isn't "Sold Out" | `screenshots/04_product.png` |
| 5 | **Add to bag** | Scrolls **Add to Bag** fully into view and clicks it (retries once if it didn't register) | A bag counter shows at least 1 item | `screenshots/05_added_to_bag.png` |
| 6 | **Open the bag** | Goes to **My Bag** (`/my-bag`) | The selected product is listed in the bag | `screenshots/06_bag.png` |
| 7 | **Go to checkout** | Clicks **Guest Checkout** – or **Checkout** when logged in | The checkout page opens | `screenshots/07_checkout.png` |
| – | **Clean-up** *(logged in only)* | Back to **My Bag**, clicks **Remove** on *only* the item the test added (matched by product ID), even if a step failed | That product's row is gone | `screenshots/08_bag_emptied.png` |

Throughout the run Playwright also **automatically closes the "Sign Up via Text for Offers" pop-up** whenever it appears, so it can't block the test.

---

## How it works

```
 OPTIONAL, ONE TIME – save your login (to test logged in):
   python save_login.py  →  a normal Google Chrome window opens (fresh profile,
   not your work account), YOU log in by hand  →  press Enter  →  auth.json saved
   (auth.json = session cookies, no password; private, never committed to git)
            │
            ▼
 YOU start the test – either:
   • double-click run_test.bat, or
   • in a terminal (inside disneystore-automation):
       powershell -ExecutionPolicy Bypass -File .\run_test.ps1
   → prints "runs as a GUEST" or "runs LOGGED IN" (auth.json present)
            │
            ▼
 pytest finds tests\test_mickey_ears_checkout.py
 and reads pytest.ini (Chromium, slow-motion, video on)
 + conftest.py: maximized window that fits any screen, loads auth.json if present
            │
            ▼
 Playwright opens a Chromium window  ──►  you WATCH it happen live
   1. opens disneystore.com                 (rejects cookies, closes promo pop-ups)
   2. logged in? (only with auth.json)      → no "Log In" link on the page
   3. searches "Mickey ears"                → results page (24 products shown)
   4. scrolls down, picks a RANDOM product  → e.g. result #5 of 24:
      (never the first; sold out? pick       "Winter Vibes" Holiday Ear Headband
       another)
   5. clicks Add to Bag                     → bag counter shows 1 item
   6. opens My Bag                          → product listed
   7. clicks Guest Checkout                 → checkout page
      (Checkout when logged in)
      STOPS here: no address/payment entered, no order placed
   ✓ logged in only: back to My Bag → Remove only the item the test added
            │   • checks every step with expect(...) – any miss = FAILED
            │   • closes the "Sign Up via Text for Offers" pop-up whenever it appears
            │   • takes a screenshot after each step
            │   • records a video the whole time
            ▼
 Browser closes → pytest prints PASSED or FAILED in the terminal
                  (last run: 1 passed in 73 s)
            │
            ▼
 Files saved in the disneystore-automation folder:
   screenshots\   → 01_home.png … 07_checkout.png (one picture per step)
   videos\        → run-<date-time>.webm  (a copy of every run's video, kept)
   test-results\  → the run's video.webm (+ test-failed-1.png and trace.zip if it FAILED)
                    note: emptied every time pytest starts – that's why videos\ keeps a copy
            │
            ▼
 The runner opens the video in Edge automatically
```

## How it is built

- **Test (the "what")** – `test_mickey_ears_checkout.py` reads like the business journey:
  `open_home()` → (`confirm_logged_in()`) → `search("Mickey ears")` → `open_random_product()` → `add_to_bag()` → `go_to_checkout()`.
- **Page object (the "how")** – `disneystore_page.py` holds every Playwright command and selector
  (`page.goto`, `fill`, `click`, `expect(...)`, `page.screenshot`). When the website changes, only this file needs updating.
- **Configuration** – `pytest.ini` runs Chromium visibly and slowed down (good for demos), records a **video** of every run,
  and keeps a **screenshot + trace** if a step fails.

## How to run it

- **Once:** save your login – `python save_login.py`, log in by hand in the window, press Enter.
- **Easiest:** double-click `run_test.bat` – runs the test, shows PASSED/FAILED and opens the video
  (does the one-time login step first if `auth.json` is missing).
- **From the VS Code terminal** (inside the `disneystore-automation` folder):
  ```powershell
  powershell -ExecutionPolicy Bypass -File .\run_test.ps1
  ```
- **Plain pytest** (after `auth.json` exists):
  ```powershell
  python -m pytest tests/test_mickey_ears_checkout.py -v -s
  ```

## Results & evidence

| Output | Where |
|---|---|
| Pass / fail | Terminal: `1 passed in 69.35s` |
| Video of the run | `test-results/<test name>/video.webm` |
| Step screenshots | `screenshots/01_home.png` … `06_checkout.png` |
| Failure details (only if it fails) | `test-results/<test name>/test-failed-1.png` and `trace.zip` (replay with `playwright show-trace`) |

## Challenges solved while building it

| Problem found on the live site | Fix |
|---|---|
| Product cards used different names than expected (`product-grid__tile`) | Selectors updated from the Playwright trace of the real page |
| Product name link was covered by other layers of the card | Test clicks the product picture, like a shopper |
| "Sign Up via Text for Offers" pop-up blocked clicks | Playwright `add_locator_handler` closes it automatically whenever it appears |
| Product page has two Add to Bag buttons (main + sticky bar) | Test clicks the visible one |
| Bag page is `/my-bag` and offers "Log In & Checkout" or "Guest Checkout" | Logged in: test clicks Checkout; otherwise Guest Checkout |
| Disney's login is protected against automated browsers – the sign-in form didn't open, not even for a person clicking in the Playwright-launched browser | Saved login: a person logs in once by hand in a normal Edge window (`save_login.py`), Playwright stores the session in `auth.json`, and the test reuses it – the bot check is never bypassed |
| Browser window was cut off on the right on a 1280×800 (150 %) laptop screen | Browser opens maximized and the page takes the window's real size instead of a fixed 1440×900 |
| Logging in uses a real account, so the test item would stay in that account's bag | Clean-up step removes only the item the test added, even when a step fails |

## Limitations & next steps

- It's a **live retail site**: layout changes, new pop-ups or bot protection can break a step. The trace and screenshots show exactly where.
- The first product in the results is picked; if it's out of stock, change `open_product(index=0)` to another index.
- Possible next steps: run without a visible browser (`--headed` removed) on a schedule or CI server, add Firefox/WebKit runs,
  search for other products, and add an HTML report (`pytest-html`).
