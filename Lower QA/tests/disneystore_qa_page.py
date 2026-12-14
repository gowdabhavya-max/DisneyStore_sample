"""Page object for the Disney Store QA (lower) environment:
https://www.sfcc-qa.disneystore.com

A copy of the production page object (../../tests/disneystore_page.py) pointed
at QA, so QA changes never affect the production test.

All selectors live here. If the site changes and a step fails, re-record
that step with:
    python -m playwright codegen https://www.sfcc-qa.disneystore.com
and paste the new locator into the matching method below.
"""
import random
import re
import time
from datetime import datetime
from functools import reduce
from pathlib import Path

from playwright.sync_api import Page, expect

BASE_URL = "https://www.sfcc-qa.disneystore.com"
# Each run saves its step screenshots in its own folder: screenshots/<date-time>/
RUN_ID = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
SHOTS = Path(__file__).resolve().parent.parent / "screenshots" / RUN_ID

# Pop-ups / modals: the only places a generic "Close" button may be clicked.
DIALOGS = "[role=dialog], [role=alertdialog], dialog, [aria-modal=true], .modal"
# Size options that must not be chosen (placeholders or unavailable).
NOT_A_REAL_OPTION = re.compile(r"select|choose|sold out|out of stock|unavailable", re.I)


class DisneyStore:
    def __init__(self, page: Page):
        self.page = page
        SHOTS.mkdir(parents=True, exist_ok=True)
        # The "Sign Up via Text for Offers" pop-up can appear at any moment and
        # block clicks. Playwright runs this handler whenever it shows up.
        # no_wait_after: don't wait for the pop-up to disappear after the
        # handler runs (the handler removes it itself if it won't close).
        page.add_locator_handler(
            page.locator("#attentive_creative"), self._close_text_signup, no_wait_after=True
        )

    def _close_text_signup(self):
        frame = self.page.frame_locator("#attentive_creative")
        close = frame.get_by_role("button", name=re.compile(r"close|dismiss", re.I)).first
        try:
            close.click(timeout=2_000)
            closed = True
        except Exception:
            closed = False
        # Remove the dark overlay if it's left behind. If the close button
        # didn't work, remove the pop-up itself too, so it can't keep the
        # handler (and the test) waiting.
        ids = ["attentive_overlay"] if closed else ["attentive_overlay", "attentive_creative"]
        self.page.evaluate("ids => ids.forEach(id => document.getElementById(id)?.remove())", ids)

    def shot(self, name: str):
        self.page.screenshot(path=str(SHOTS / f"{name}.png"))

    # ---------- 1. Launch ----------
    def open_home(self):
        self.page.goto(BASE_URL, wait_until="domcontentloaded")
        self.dismiss_popups()
        expect(self.page).to_have_title(re.compile("disney", re.I))
        self.shot("01_home")

    def dismiss_popups(self):
        """Reject non-essential cookies and close any promo / sign-up modal."""
        dialogs = self.page.locator(DIALOGS)
        candidates = [
            self.page.locator("#onetrust-reject-all-handler"),
            self.page.get_by_role("button", name=re.compile(r"reject all|decline", re.I)),
            # Only "Close" buttons that belong to a pop-up, never one elsewhere on the page.
            dialogs.get_by_role("button", name=re.compile(r"^close$|close dialog|no thanks", re.I)),
        ]
        # Wait up to 3 s, once, for any of them to show up...
        try:
            reduce(lambda a, b: a.or_(b), candidates).first.wait_for(state="visible", timeout=3_000)
        except Exception:
            return  # no pop-up this time
        # ...then close every one that is showing.
        for loc in candidates:
            try:
                loc.first.wait_for(state="visible", timeout=1_000)
                loc.first.click(timeout=3_000)
            except Exception:
                pass

    # ---------- 2. Log in ----------
    def login_button(self):
        """The header's "Log In" control, whatever element type the site uses for it.

        Matches the exact text "Log In" only, so the promo banner's
        "Log In Required" doesn't count.
        """
        # Counted whether visible or not: in the narrow layout it sits inside the menu.
        return self.page.get_by_text(re.compile(r"^\s*log ?in\s*$", re.I))

    def is_logged_in(self) -> bool:
        # Wait for the header to render first (the bag icon is there whether or
        # not you're signed in); otherwise "no Log In link yet" would look like
        # "logged in". Once you are signed in, the header no longer shows "Log In".
        expect(self.page.locator(".minicart-quantity").first).to_be_attached(timeout=20_000)
        self.page.wait_for_timeout(1_000)
        return self.login_button().count() == 0

    # ---------- 3. Search ----------
    def search(self, term: str):
        box = self.page.locator("input[name='q']").or_(self.page.get_by_role("searchbox")).filter(visible=True).first
        if not box.is_visible():
            # On some layouts the field is behind the "SEARCH" pill / magnifier icon.
            opener = self.page.get_by_role("button", name=re.compile("search", re.I)).or_(
                self.page.get_by_text(re.compile(r"^\s*search\s*$", re.I))
            ).filter(visible=True).first
            opener.click()
            expect(box).to_be_visible(timeout=10_000)
        box.fill(term)
        box.press("Enter")
        self.page.wait_for_url(re.compile(r"search|q=", re.I))
        self.dismiss_popups()
        expect(self.product_links().first).to_be_visible()
        self.shot("03_search_results")

    def product_links(self):
        """Links to product detail pages inside the results grid."""
        # Each result card is <div class="product-grid__tile"> with the product
        # name in <a class="product__tile_link">. ":visible" skips the hidden
        # lazy-loaded cards further down the page.
        return self.page.locator(".product-grid__tile a.product__tile_link:visible")

    # ---------- 4. Select one ----------
    def open_random_product(self, max_tries: int = 3) -> str:
        """Scroll down the results and open a RANDOM product (never the first one).

        If the chosen product is sold out, go back and pick another one.
        (pytest --seed N / run_flow_qa.py --seed N repeats the same picks.)
        """
        results_url = self.page.url
        tried = set()
        for _ in range(max_tries):
            if tried:  # a previous pick was sold out: back to the results
                self.page.goto(results_url, wait_until="domcontentloaded")
                self.dismiss_popups()
            cards = self.page.locator(".product-grid__tile:visible")
            expect(cards.first).to_be_visible(timeout=20_000)
            choices = [i for i in range(1, cards.count()) if i not in tried]
            if not choices:
                break
            index = random.choice(choices)
            tried.add(index)
            print(f"\nPicking result #{index + 1} of {cards.count()} (random, not the first)")
            name = self.open_product(index)
            # Choose a size first: Add to Bag stays disabled until one is
            # picked, which would otherwise look like "sold out".
            self.choose_options_if_needed()
            if self.is_available():
                return name
            print(f"'{name}' is sold out - going back to pick another")
        raise AssertionError("Couldn't find an in-stock product in the results")

    def is_available(self) -> bool:
        add = self.page.locator("button.add-to-bag-button:visible").first
        try:
            expect(add).to_be_visible(timeout=10_000)
        except AssertionError:
            return False
        return add.is_enabled() and "sold out" not in add.inner_text().lower()

    def open_product(self, index: int = 0) -> str:
        # Scroll down to the product so you can see which one is picked, then
        # click its picture like a shopper would. (The name link is covered by
        # other layers of the card, so clicks on it get blocked.)
        card = self.page.locator(".product-grid__tile:visible").nth(index)
        card.scroll_into_view_if_needed()
        self.page.wait_for_timeout(1_500)
        card.locator(".product__tile_image_container").click()
        self.dismiss_popups()
        # The product page shows the name in <h1 class="product-name">.
        name = self.page.locator("h1.product-name")
        expect(name).to_be_visible(timeout=20_000)
        self.shot("04_product")
        self.product_name = name.inner_text().strip()
        # Product URLs end in "-<product id>.html", e.g. ...-for-adults-445031420517.html
        match = re.search(r"-(\d+)\.html", self.page.url)
        self.product_id = match.group(1) if match else None
        return self.product_name

    def choose_options_if_needed(self):
        """Some items need a size/variant before Add to Bag is enabled.

        Picks the first size that is enabled, in stock and not a placeholder
        such as "Select a size".
        """
        size = self.page.locator("select[id*='size' i], select[name*='size' i]").filter(visible=True)
        if size.count():
            options = size.first.locator("option").evaluate_all(
                "os => os.map(o => ({value: o.value, text: o.textContent.trim(), disabled: o.disabled}))"
            )
            for opt in options:
                if opt["disabled"] or not opt["value"] or NOT_A_REAL_OPTION.search(opt["text"]):
                    continue
                size.first.select_option(value=opt["value"])
                print(f"Chose size: {opt['text']}")
                break
        swatches = self.page.locator(
            "button.size-attribute, [data-attr='size'] button"
        ).filter(visible=True)
        for i in range(swatches.count()):
            swatch = swatches.nth(i)
            unavailable = (
                swatch.is_disabled()
                or swatch.get_attribute("aria-disabled") == "true"
                or "unselectable" in (swatch.get_attribute("class") or "")
                or NOT_A_REAL_OPTION.search(swatch.inner_text() or "")
            )
            if not unavailable:
                swatch.click()
                print(f"Chose size: {swatch.inner_text().strip()}")
                break

    # ---------- 5. Add to bag & go to checkout ----------
    def bag_count(self) -> int:
        """The number on the bag icon (0 when it's empty or not shown).

        The header has more than one counter (desktop + compact layout); use the highest.
        """
        counts = [0]
        for text in self.page.locator(".minicart-quantity").all_inner_texts():
            match = re.search(r"\d+", text)
            counts.append(int(match.group()) if match else 0)
        return max(counts)

    def _wait_for_bag_to_grow(self, before: int, seconds: float = 15):
        """Wait until the bag count is above `before`.

        Returns (grew, confirmed): confirmed = an "added to bag" message appeared.
        """
        added_msg = self.page.get_by_text(re.compile(r"added to (your )?bag", re.I)).filter(visible=True)
        confirmed = False
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            if self.bag_count() > before:
                return True, True
            confirmed = confirmed or added_msg.count() > 0
            self.page.wait_for_timeout(500)
        return False, confirmed

    def add_to_bag(self):
        # The page has two "Add to Bag" buttons (main + sticky bar); use the visible main one.
        add = self.page.locator("button.add-to-bag-button:visible").first
        expect(add).to_be_enabled(timeout=20_000)
        before = self.bag_count()
        print(f"Bag count before adding: {before}")

        # On smaller screens the button sits at the bottom edge: bring it
        # fully into view and let the page settle before clicking.
        add.scroll_into_view_if_needed()
        self.page.wait_for_timeout(1_000)
        add.click()
        grew, confirmed = self._wait_for_bag_to_grow(before)

        if not grew and confirmed:
            # The site said "added" - give the counter more time; don't click
            # again, that would add a second item.
            grew, _ = self._wait_for_bag_to_grow(before)
        elif not grew:
            # No count change and no confirmation. Re-read the count right
            # before retrying, in case the first click registered late.
            if self.bag_count() > before:
                grew = True
            else:
                print("\n(Add to Bag didn't register yet - clicking once more)")
                add.scroll_into_view_if_needed()
                add.click()
                grew, _ = self._wait_for_bag_to_grow(before)

        if not grew:
            raise AssertionError(f"Add to Bag didn't register - the bag count stayed at {before}")
        print(f"Bag count after adding: {self.bag_count()}")
        self.shot("05_added_to_bag")

    def go_to_checkout(self):
        self.page.goto(f"{BASE_URL}/my-bag", wait_until="domcontentloaded")
        self.dismiss_popups()
        # The bag page lists the product we just added.
        expect(self.page.get_by_text(self.product_name).first).to_be_visible(timeout=20_000)
        self.shot("06_bag")

        # Logged in: the bag shows a plain "Checkout" button.
        # Not logged in: it offers "Log In & Checkout" / "Guest Checkout" - we use Guest Checkout.
        logged_in = self.is_logged_in()
        name = r"^\s*(secure )?checkout\s*$" if logged_in else r"guest checkout"
        self.page.get_by_role("link", name=re.compile(name, re.I)).or_(
            self.page.get_by_role("button", name=re.compile(name, re.I))
        ).filter(visible=True).first.click()
        self.page.wait_for_url(re.compile(r"checkout|shipping|login", re.I), wait_until="domcontentloaded")
        # Landing on a login page is a failure, not "reached checkout".
        if re.search(r"login", self.page.url, re.I) and not re.search(r"checkout|shipping", self.page.url, re.I):
            self.shot("07_checkout_failed_login_page")
            raise AssertionError(f"Expected the checkout page but got a login page: {self.page.url}")
        self.dismiss_popups()
        # The checkout page must actually show (e.g. "Complete Your Order" / "Shipping").
        expect(self.checkout_heading()).to_be_visible(timeout=20_000)
        self.shot("07_checkout")

    def checkout_heading(self):
        return self.page.get_by_role(
            "heading", name=re.compile(r"complete your order|checkout|shipping", re.I)
        ).first

    # ---------- Clean-up (logged-in runs only; the QA test runs as a guest) ----------
    def empty_bag(self):
        """Take back out ONLY the item this test added (anything else in your bag is left alone)."""
        pid = getattr(self, "product_id", None)
        if not pid:
            return  # the test never got as far as opening a product
        self.page.goto(f"{BASE_URL}/my-bag", wait_until="domcontentloaded")
        self.dismiss_popups()
        remove_name = re.compile(r"^\s*remove\s*$", re.I)
        # The bag row for our product shows "ID: <product id>"; use the innermost block that has it.
        row = self.page.locator("div").filter(has_text=f"ID: {pid}").filter(
            has=self.page.get_by_role("link", name=remove_name).or_(self.page.get_by_role("button", name=remove_name))
        ).last
        if row.count() == 0:
            return
        row.get_by_role("link", name=remove_name).or_(row.get_by_role("button", name=remove_name)).first.click()
        # Some versions ask "Are you sure?" - confirm it.
        confirm = self.page.get_by_role("button", name=re.compile(r"^(yes|remove|confirm)", re.I)).filter(visible=True)
        try:
            confirm.first.click(timeout=3_000)
        except Exception:
            pass
        expect(self.page.get_by_text(f"ID: {pid}")).to_have_count(0, timeout=20_000)
        self.shot("08_bag_emptied")
