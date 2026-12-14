# Lower QA – Disney Store QA environment test

Part of the **DisneyStore_sample** repo. The same automated journey as the
production test, run only against the **QA (lower) environment**:
https://www.sfcc-qa.disneystore.com

**Journey (always as a guest):** Home → search "Mickey ears" → scroll down and
pick a **random** product (never the first; if it needs a size, the first
in-stock size is chosen; if it's sold out, another product is picked) → Add to
Bag (the bag count must go **up**) → My Bag → Guest Checkout → the checkout page
("Complete Your Order") must show. It stops there: no address or payment
details, no order placed.

It never logs in: the production saved login (`auth.json`) belongs to
www.disneystore.com, not QA. The production test (`..\tests\`) is not changed
or used by this folder.

## Run it

**Demo** – visible browser, slowed down, always recorded, video opens at the end.
Double-click `run_qa_test.bat`, or in a terminal inside `Lower QA`:

```powershell
powershell -ExecutionPolicy Bypass -File .\run_qa_test.ps1
```

**CI / quick check** – headless, full speed; video, trace and screenshot are
kept only if it fails (these are the `pytest.ini` defaults):

```powershell
python -m pytest
```

To watch a plain pytest run, add the demo flags yourself:
`python -m pytest --headed --slowmo 300 --video on`

**Repeat a run's product pick** – every run prints `Random seed: N`; pass it back:

```powershell
python -m pytest --seed 4242
powershell -ExecutionPolicy Bypass -File .\run_qa_test.ps1 --seed 4242
```

**Without pytest** – `python run_flow_qa.py` (options: `--seed N`, `--headless`).

`run_qa_test.ps1` / `.bat` exit with pytest's exit code (0 = passed), so CI or
another script can tell pass from fail. They use the `py -3` launcher if it's
installed, otherwise `python` from PATH.

## Results

| What | Where |
|---|---|
| Pass / fail | The terminal (`PASSED` / `FAILED`, and `Result:` at the end of the demo run) |
| Video | Demo: `videos\qa-run-<date-time>.webm` for every run (play in Edge or Chrome). CI: `test-results\` only when it fails |
| Step screenshots | `screenshots\<date-time>\` – a new folder per run (not committed to git) |
| Failure details | `test-results\` – screenshot + `trace.zip` when a step fails (open with `python -m playwright show-trace`) |

Step screenshots (guest run, so no 02 login / 08 clean-up step):
`01_home`, `03_search_results`, `04_product`, `05_added_to_bag`, `06_bag`, `07_checkout`.
Samples from a passing run are in [`docs/screenshots/`](docs/screenshots/).

**Last result (13 Dec 2026):** PASSED – headless 55 s, demo 61 s (both `--seed 4242`, which picks result #15 of 24).

## What the test checks

| Step | Pass condition |
|---|---|
| Launch | Page title contains "Disney" and the URL is the QA site |
| Search | The results page shows product cards |
| Random product | A product page opens with a name; Add to Bag is enabled (size chosen first if needed) |
| Add to Bag | The bag count goes up from what it was before the click. It clicks a second time only if the count is unchanged **and** no "added to bag" message appeared |
| My Bag | The chosen product is listed |
| Checkout | The URL contains `checkout` or `shipping` (a login page is a failure) **and** a checkout heading is showing |

Pop-ups (cookie banner, promos, "Sign Up via Text for Offers") are closed
automatically; a generic "Close" button is only clicked inside a pop-up.

## Files

| File | Purpose |
|---|---|
| `tests\test_mickey_ears_checkout_qa.py` | The QA test (the journey steps) |
| `tests\disneystore_qa_page.py` | Page object: every Playwright command and selector, pointed at QA |
| `tests\conftest.py` | Browser settings (maximized, video size, longer QA timeouts) and the `--seed` option |
| `pytest.ini` | CI defaults: Chromium, headless, video/trace only on failure |
| `run_qa_test.ps1` / `run_qa_test.bat` | Demo run: visible, slowed down, recorded; keeps and opens the video |
| `run_flow_qa.py` | The same journey as a plain Python script |
| `docs\screenshots\` | Sample screenshots for this README |
