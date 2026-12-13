import pytest


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    """Normal desktop size and a US locale so the US store loads."""
    return {
        **browser_context_args,
        "viewport": {"width": 1440, "height": 900},
        "locale": "en-US",
        # Record video at full window size (the default is shrunk to 800px wide).
        "record_video_size": {"width": 1440, "height": 900},
    }


@pytest.fixture(autouse=True)
def longer_timeouts(page):
    """Retail pages are heavy; give actions and assertions more time."""
    page.set_default_timeout(30_000)
    page.set_default_navigation_timeout(60_000)
    yield
