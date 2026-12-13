# Disney Store – Playwright checkout journey

Automated end-to-end test (Microsoft Playwright + pytest, Python) that opens
https://www.disneystore.com, searches for **Mickey ears**, selects a product,
adds it to the bag and goes to **Guest Checkout**. It stops on the shipping
page: no details are entered and no order is placed.

**Full write-up, flow diagram and results:** see [JOURNEY.md](JOURNEY.md).
**Step screenshots from a passing run:** see [screenshots/](screenshots).

## Setup
```powershell
python -m pip install -r requirements.txt
python -m playwright install chromium
```

## Run
```powershell
python -m pytest tests/test_mickey_ears_checkout.py -v -s
```
or double-click `run_test.bat` (runs the test and opens the video).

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
| `tests/conftest.py` | Browser size, locale, timeouts, video size |
| `pytest.ini` | Run options (Chromium, headed, slow-mo, video, trace) |
| `run_flow.py` | Same journey as a plain script (no pytest) |
| `PROMPT.md` | Prompt for an AI agent using Playwright MCP |
