"""Run the QA journey as a plain script (no pytest) - same steps as the test.

    python run_flow_qa.py               # a new random pick each time
    python run_flow_qa.py --seed 1234   # repeat a run's pick exactly
    python run_flow_qa.py --headless    # no window, full speed

Opens https://www.sfcc-qa.disneystore.com as a GUEST, searches Mickey ears,
picks a random product (never the first), adds it to the bag and stops on the
checkout page (no address/payment, no order). Records a video to videos/ and
a trace to trace.zip.

QA has no saved login: the production auth.json belongs to www.disneystore.com,
so it is deliberately not loaded here and no bag clean-up is needed.
"""
import argparse
import random
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "tests"))
from disneystore_qa_page import SHOTS, DisneyStore  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seed", type=int, help="random seed, to repeat the same product pick")
    parser.add_argument("--headless", action="store_true", help="run without a visible window, at full speed")
    args = parser.parse_args()

    seed = args.seed if args.seed is not None else random.randrange(1_000_000)
    random.seed(seed)
    print(f"Random seed: {seed}  (repeat this pick with --seed {seed})")

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=args.headless,
            slow_mo=0 if args.headless else 300,
            args=["--start-maximized"],
        )
        context = browser.new_context(
            no_viewport=True,
            locale="en-US",
            record_video_dir=str(HERE / "videos"),
            record_video_size={"width": 1280, "height": 720},
        )
        context.tracing.start(screenshots=True, snapshots=True)
        page = context.new_page()
        page.set_default_timeout(45_000)
        page.set_default_navigation_timeout(90_000)
        store = DisneyStore(page)
        ok = False
        try:
            store.open_home()
            store.search("Mickey ears")
            print(f"Selected product: {store.open_random_product()}")
            store.add_to_bag()
            store.go_to_checkout()
            ok = True
            print("PASSED - reached the checkout page")
        except Exception as error:
            print(f"FAILED - {error}")
        finally:
            context.tracing.stop(path=str(HERE / "trace.zip"))
            context.close()
            browser.close()
            print(f"Video: {page.video.path()}")
            print(f"Screenshots: {SHOTS}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
