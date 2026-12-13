from pathlib import Path

import pytest

# Saved login session, created once by `python save_login.py` (kept out of git).
AUTH_FILE = Path(__file__).resolve().parent.parent / "auth.json"


@pytest.fixture(scope="session")
def saved_login():
    """Path to the saved login, or None to run the journey as a guest."""
    if AUTH_FILE.exists():
        return AUTH_FILE
    print("\n(No auth.json - running as a GUEST. Run `python save_login.py` to test logged in.)")
    return None


@pytest.fixture(scope="session")
def browser_type_launch_args(browser_type_launch_args):
    """Open the browser maximized, so it always fits the screen it runs on."""
    return {
        **browser_type_launch_args,
        "args": [*browser_type_launch_args.get("args", []), "--start-maximized"],
    }


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    """Let the page fill the maximized window (no fixed page size), US locale."""
    args = {k: v for k, v in browser_context_args.items() if k != "viewport"}
    if AUTH_FILE.exists():
        # Start every test already logged in.
        args["storage_state"] = str(AUTH_FILE)
    return {
        **args,
        # No fixed page size: a fixed 1440x900 page ran off the right of a
        # 1280x800 laptop screen. The page now takes the window's real size.
        "no_viewport": True,
        "locale": "en-US",
        # Video size (the default would shrink it to 800px wide).
        "record_video_size": {"width": 1280, "height": 720},
    }


@pytest.fixture(autouse=True)
def longer_timeouts(page):
    """Retail pages are heavy; give actions and assertions more time."""
    page.set_default_timeout(30_000)
    page.set_default_navigation_timeout(60_000)
    yield
