"""Standalone version (no pytest): Disney Store -> search Mickey ears -> pick one -> add to bag -> checkout page.

Run:  python run_flow.py
Stops on the checkout page; it never enters address or payment details.
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent / "tests"))
from disneystore_page import DisneyStore  # noqa: E402


def main():
    with sync_playwright() as p:
        # Maximized window + no fixed page size, so it fits any screen.
        browser = p.chromium.launch(headless=False, slow_mo=300, args=["--start-maximized"])
        context = browser.new_context(
            no_viewport=True,
            locale="en-US",
            record_video_dir="videos",  # a .webm file is saved here when the browser closes
            record_video_size={"width": 1280, "height": 720},
        )
        context.tracing.start(screenshots=True, snapshots=True)
        page = context.new_page()
        page.set_default_timeout(30_000)
        page.set_default_navigation_timeout(60_000)
        store = DisneyStore(page)

        try:
            print("1) Launching Disney Store...")
            store.open_home()

            print("2) Searching for 'Mickey ears'...")
            store.search("Mickey ears")

            print("3) Selecting a random in-stock result (not the first)...")
            print("   Selected:", store.open_random_product())

            print("4) Adding to bag and going to checkout...")
            store.add_to_bag()
            store.go_to_checkout()
            print("Done - reached:", page.url)
            input("Press Enter to close the browser...")
        finally:
            context.tracing.stop(path="trace.zip")
            context.close()  # the video file is finished and saved on close
            print("Video saved:", page.video.path())
            browser.close()


if __name__ == "__main__":
    main()
