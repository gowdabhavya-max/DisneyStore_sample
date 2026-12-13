# Disney Store – Automated Checkout Journey (Playwright)

## Summary
An automated end-to-end test that acts like a real shopper on **https://www.disneystore.com**:
it searches for Mickey ears, picks a product, adds it to the bag and goes to the checkout page.

| | |
|---|---|
| **Tool** | Microsoft Playwright 1.66 (Python) with pytest + pytest-playwright |
| **Browser** | Chromium (installed and controlled by Playwright) |
| **Test file** | `tests/test_mickey_ears_checkout.py` |
| **Page steps / selectors** | `tests/disneystore_page.py` |
| **Last result** | **PASSED** in 69 s – 13 Dec 2026 |
| **Evidence** | Video of the full run + screenshot of every step |
| **Safety** | Stops on the shipping page. No personal, address or payment details are entered and no order is placed. |

---

## The journey

```
 Home page ──► Search "Mickey ears" ──► Product page ──► Add to Bag ──► My Bag ──► Guest Checkout
    (1)               (2)                    (3)             (4)          (5)            (6)
```

| # | User step | What Playwright does | What the test checks (pass condition) | Evidence |
|---|---|---|---|---|
| 1 | **Launch the Disney Store** | Opens `https://www.disneystore.com`, rejects non-essential cookies, closes promo pop-ups | Page title contains "Disney" | `screenshots/01_home.png` |
| 2 | **Search for Mickey ears** | Types "Mickey ears" in the header search box and presses Enter | The results page opens and product cards are shown (50 products found) | `screenshots/02_search_results.png` |
| 3 | **Select one** | Clicks the picture of the first product | The product page opens and shows the product name (e.g. *Minnie Mouse Disco Ear Headband for Adults – $38.99*); the name contains "Ear" | `screenshots/03_product.png` |
| 4 | **Add to bag** | Clicks **Add to Bag** | The bag icon in the header shows at least 1 item | `screenshots/04_added_to_bag.png` |
| 5 | **Open the bag** | Goes to **My Bag** (`/my-bag`) | The selected product is listed in the bag (order total $48.94 incl. est. shipping) | `screenshots/05_bag.png` |
| 6 | **Go to checkout** | Clicks **Guest Checkout** | The **Complete Your Order → Shipping** page opens | `screenshots/06_checkout.png` |

Throughout the run Playwright also **automatically closes the "Sign Up via Text for Offers" pop-up** whenever it appears, so it can't block the test.

---

## How it works

```
 YOU start the test – either:
   • double-click run_test.bat, or
   • type one command in the VS Code terminal (inside disneystore-automation)
            │
            ▼
 pytest finds tests\test_mickey_ears_checkout.py
 and reads pytest.ini (Chromium, visible window, slow-motion, video on)
            │
            ▼
 Playwright opens a Chromium window  ──►  you WATCH it happen live
   1. opens disneystore.com                 (rejects cookies, closes promo pop-ups)
   2. searches "Mickey ears"                → 50 products found
   3. clicks the first product's picture    → e.g. Minnie Mouse Disco Ear Headband, $38.99
   4. clicks Add to Bag                     → bag icon shows 1 item
   5. opens My Bag                          → product listed, total $48.94
   6. clicks Guest Checkout                 → "Complete Your Order – Shipping" page
      STOPS here: no details entered, no order placed
            │   • checks every step with expect(...) – any miss = FAILED
            │   • closes the "Sign Up via Text for Offers" pop-up whenever it appears
            │   • takes a screenshot after each step
            │   • records a video the whole time
            ▼
 Browser closes → pytest prints PASSED or FAILED in the terminal
                  (last run: 1 passed in 69 s)
            │
            ▼
 Files saved in the disneystore-automation folder:
   screenshots\   → 01_home.png … 06_checkout.png (one picture per step)
   test-results\  → video.webm of the whole run
                    (+ test-failed-1.png and trace.zip only if it FAILED)
            │
            ▼
 run_test.bat opens the video in Edge automatically
```

## How it is built

- **Test (the "what")** – `test_mickey_ears_checkout.py` reads like the business journey:
  `open_home()` → `search("Mickey ears")` → `open_product()` → `add_to_bag()` → `go_to_checkout()`.
- **Page object (the "how")** – `disneystore_page.py` holds every Playwright command and selector
  (`page.goto`, `fill`, `click`, `expect(...)`, `page.screenshot`). When the website changes, only this file needs updating.
- **Configuration** – `pytest.ini` runs Chromium visibly and slowed down (good for demos), records a **video** of every run,
  and keeps a **screenshot + trace** if a step fails.

## How to run it

- **Easiest:** double-click `run_test.bat` – it runs the test, shows PASSED/FAILED and opens the video.
- **From the VS Code terminal** (inside the `disneystore-automation` folder):
  ```powershell
  & "C:\Users\bhavya.s.gowda\AppData\Local\Programs\Python\Python314\python.exe" -m pytest tests/test_mickey_ears_checkout.py -v -s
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
| Bag page is `/my-bag` and offers "Log In & Checkout" or "Guest Checkout" | Test uses Guest Checkout |

## Limitations & next steps

- It's a **live retail site**: layout changes, new pop-ups or bot protection can break a step. The trace and screenshots show exactly where.
- The first product in the results is picked; if it's out of stock, change `open_product(index=0)` to another index.
- Possible next steps: run without a visible browser (`--headed` removed) on a schedule or CI server, add Firefox/WebKit runs,
  search for other products, and add an HTML report (`pytest-html`).
