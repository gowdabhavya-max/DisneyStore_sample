"""One-time step: log in to Disney Store by hand and save the session to auth.json.

Run:  python save_login.py
  1. A normal Google Chrome window (or Edge InPrivate) opens on disneystore.com.
  2. Click "Log In" and sign in yourself (complete any check or code).
  3. Come back to the terminal and press Enter.

Why not Playwright's own browser? Disney blocks sign-in in browsers under automation
control (the Log In button does nothing there). This script starts Chrome
as a plain browser with its own temporary profile, you log in like
normal, and only afterwards Playwright connects to copy the logged-in
session into auth.json. The test then starts already logged in.

auth.json holds your session cookies (not your password). Keep it private:
it is listed in .gitignore so it never goes to GitHub. When the session
expires, just run this script again.
"""
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
AUTH_FILE = HERE / "auth.json"
URL = "https://www.disneystore.com"
PORT = 9335  # local-only port Playwright uses to talk to the login window


def find_browser() -> tuple[str, list[str]]:
    """Prefer Google Chrome (no automatic work sign-in); fall back to Edge InPrivate."""
    chrome = [
        shutil.which("chrome"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",  # macOS
        shutil.which("google-chrome"),  # Linux
    ]
    for c in chrome:
        if c and os.path.exists(c):
            return c, []
    edge = [
        shutil.which("msedge"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",  # macOS
    ]
    for c in edge:
        if c and os.path.exists(c):
            # InPrivate: don't use the signed-in (work) Edge profile or its passwords.
            return c, ["--inprivate"]
    raise SystemExit("Neither Google Chrome nor Microsoft Edge was found on this PC.")


def logged_in(page) -> bool:
    # Signed in = no "Log In" link anywhere on the page (counted even when it's
    # tucked inside the menu in the narrow layout).
    return page.get_by_text(re.compile(r"^\s*log ?in\s*$", re.I)).count() == 0


def main():
    profile = tempfile.mkdtemp(prefix="disney_login_")  # fresh profile: no saved work logins
    exe, extra = find_browser()
    name = "Google Chrome" if "chrome" in exe.lower() else "Microsoft Edge (InPrivate)"
    edge = subprocess.Popen([
        exe,
        *extra,
        f"--remote-debugging-port={PORT}",
        f"--user-data-dir={profile}",
        "--no-first-run",
        "--no-default-browser-check",
        "--start-maximized",
        URL,
    ])
    try:
        print("\n" + "=" * 64)
        print(f" A {name} window has opened on disneystore.com.")
        print(" Wait for the page to finish loading, close any pop-up, then click")
        print(" 'Log In' ONCE and wait 10-15 seconds for the MyDisney sign-in page.")
        print(" (Narrow window? 'Log In' is inside the menu icon at the top left.)")
        print(" Sign in with your Disney account, then come back here.")
        print(" Complete any check or code Disney asks for.")
        print("=" * 64)

        with sync_playwright() as p:
            browser = None
            for _ in range(30):
                try:
                    browser = p.chromium.connect_over_cdp(f"http://127.0.0.1:{PORT}")
                    break
                except Exception:
                    time.sleep(1)
            if browser is None:
                raise SystemExit("Could not connect to the browser window.")
            while True:
                input("\nPress Enter here once you are logged in... ")
                found = [(c, pg) for c in browser.contexts for pg in c.pages if "disneystore" in pg.url]
                if not found:
                    print("Couldn't find the Disney Store tab - keep it open and try again.")
                    continue
                context, page = found[0]
                if logged_in(page):
                    break
                answer = input("The page still has a 'Log In' link. Are you sure you're logged in? Save anyway? (y/N) ")
                if answer.strip().lower() == "y":
                    break
                print("OK - finish logging in in the browser, then press Enter again.")

            context.storage_state(path=str(AUTH_FILE))
            print(f"\nSaved your login session to: {AUTH_FILE}")
            print("You can now run the test (run_test.bat or run_test.ps1).")
            browser.close()
    finally:
        edge.terminate()
        shutil.rmtree(profile, ignore_errors=True)


if __name__ == "__main__":
    main()
