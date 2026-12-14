"""Browser settings for the QA test.

The QA test always runs as a GUEST: the production saved login (auth.json)
belongs to www.disneystore.com and is not used here.
"""
import random

import pytest


def pytest_addoption(parser):
    parser.addoption(
        "--seed", type=int, default=None,
        help="Random seed for the product pick, to repeat a run exactly (default: a new one each run)",
    )


@pytest.fixture(autouse=True)
def random_seed(request):
    # Every run prints its seed, so any run can be repeated with --seed N.
    seed = request.config.getoption("--seed")
    if seed is None:
        seed = random.randrange(1_000_000)
    random.seed(seed)
    print(f"\nRandom seed: {seed}  (repeat this pick with --seed {seed})")
    yield seed


@pytest.fixture(scope="session")
def browser_type_launch_args(browser_type_launch_args):
    # Open the browser maximized so the page fits your screen.
    return {**browser_type_launch_args, "args": [*browser_type_launch_args.get("args", []), "--start-maximized"]}


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    # No fixed page size (it follows the maximized window); record the video at 1280x720.
    args = {k: v for k, v in browser_context_args.items() if k != "viewport"}
    return {**args, "no_viewport": True, "locale": "en-US", "record_video_size": {"width": 1280, "height": 720}}


@pytest.fixture(autouse=True)
def longer_timeouts(page):
    # QA environments are often slower than production.
    page.set_default_timeout(45_000)
    page.set_default_navigation_timeout(90_000)
    yield
