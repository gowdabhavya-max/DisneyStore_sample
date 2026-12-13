# Disney Store – Playwright checkout journey

Automated end-to-end test (Microsoft Playwright + pytest, Python) that opens
https://www.disneystore.com, searches for **Mickey ears**, scrolls down and
picks a **random** product (never the first), adds it to the bag and goes to
**Checkout**. It stops on the checkout page (no address/payment entered, no
order placed). It runs as a **guest**, or logged in when `auth.json` exists
(then it also removes the item it added from your bag).

**Login (optional):** Disney protects its sign-in with bot checks, so the script
never types a password. Instead you log in **once by hand** with
`python save_login.py` (opens a normal Chrome window); Playwright saves the
session to `auth.json` (kept out of git) and later runs start logged in.
*On the PC this was built on, Disney's sign-in form wouldn't open, so the
logged-in mode is built but not yet verified.*

**Full write-up, flow diagram and results:** see [JOURNEY.md](JOURNEY.md).
**Step screenshots from a passing run:** see [screenshots/](screenshots).

## Setup
```powershell
python -m pip install -r requirements.txt
python -m playwright install chromium
```

## Run
Double-click `run_test.bat`, or in a terminal:
```powershell
powershell -ExecutionPolicy Bypass -File .\run_test.ps1
```
It runs the test (guest, or logged in if `auth.json` exists), saves a copy of
the video to `videos/run-<date-time>.webm` and opens it.

A visible Chromium window plays the journey. Results:
- terminal: `PASSED` / `FAILED`
- `screenshots/` – one picture per step
- `test-results/<test>/video.webm` – video of the run (+ `trace.zip` if it failed:
  `python -m playwright show-trace <path-to-trace.zip>`)

## Project layout
| File | Purpose |
|---|---|
| `tests/test_mickey_ears_checkout.py` | The test – the business journey step by step |
| `tests/disneystore_page.py` | Page object – all Playwright actions and selectors |
| `tests/conftest.py` | Loads the saved login (`auth.json`), maximized browser, locale, timeouts, video size |
| `save_login.py` | One-time: log in by hand and save the session to `auth.json` |
| `run_test.ps1` / `run_test.bat` | Run the test (one-time login first if needed) and open the video |
| `pytest.ini` | Run options (Chromium, headed, slow-mo, video, trace) |
| `run_flow.py` | Same journey as a plain script (no pytest) |
| `PROMPT.md` | Prompt for an AI agent using Playwright MCP |
