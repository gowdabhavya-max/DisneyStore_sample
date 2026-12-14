"""Page object for shopdisney / Disney Store (https://www.disneystore.com).

All selectors live here. If the site changes and a step fails, re-record
that step with:
    python -m playwright codegen https://www.disneystore.com
and paste the new locator into the matching method below.
"""
import random
import re
from pathlib import Path

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError, expect

BASE_URL = "https://www.disneystore.com"
SHOTS = Path(__file__).resolve().parent.parent / "screenshots"
# Highest number shown by any bag counter on the page (desktop or compact header); 0 if none.
BAG_COUNT_JS = (
    "Math.max(0, ...Array.from(document.querySelectorAll('.minicart-quantity'),"
    " e => parseInt(e.textContent.replace(/\\D/g, '')) || 0))"
)


class DisneyStore:
    def __init__(self, page: Page):
        self.page = page
        SHOTS.mkdir(exist_ok=True)
        # The "Sign Up via Text for Offers" pop-up can appear at any moment and
        # block clicks. Playwright runs this handler whenever it shows up.
        page.add_locator_handler(page.locator("#attentive_creative"), self._close_text_signup)

    def _close_text_signup(self):
        frame = self.page.frame_locator("#attentive_creative")
        close = frame.get_by_role("button", name=re.compile(r"close|dismiss", re.I)).first
        try:
            close.click(timeout=2_000)
        except Exception:
            pass
        # If it is still there, remove the pop-up and its overlay so the test can go on.
        # (Both must go: Playwright waits for #attentive_creative to disappear after this handler.)
        self.page.evaluate(
            "['attentive_overlay', 'attentive_creative'].forEach(id => document.getElementById(id)?.remove())"
        )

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
        candidates = [
            self.page.locator("#onetrust-reject-all-handler"),
            self.page.get_by_role("button", name=re.compile(r"reject all|decline", re.I)),
            self.page.get_by_role("button", name=re.compile(r"^close$|close dialog|no thanks", re.I)),
        ]
        # is_visible() never waits (its timeout is ignored), so first give pop-ups
        # up to 3 s to appear, then close whichever ones are showing.
        any_popup = candidates[0].or_(candidates[1]).or_(candidates[2]).filter(visible=True).first
        try:
            any_popup.wait_for(state="visible", timeout=3_000)
        except Exception:
            return  # no pop-up this time
        for loc in candidates:
            try:
                if loc.first.is_visible():
                    loc.first.click()
            except Exception:
                pass  # closed already, or gone before the click

    # ---------- 2. Log in ----------
    def login_button(self):
        """The header's "Log In" control, whatever element type the site uses for it.

        Matches the exact text "Log In" only, so the promo banner's
        "Log In Required" doesn't count.
        """
        # Counted whether visible or not: in the narrow layout it sits inside the menu.
        return self.page.get_by_text(re.compile(r"^\s*log ?in\s*$", re.I))

    def is_logged_in(self) -> bool:
        # Once you are signed in, the header no longer shows "Log In".
        self.page.wait_for_load_state("domcontentloaded")
        return self.login_button().count() == 0

    def confirm_logged_in(self):
        """Check we're signed in, using the session saved by save_login.py (auth.json).

        Disney protects its sign-in form with bot checks (reCAPTCHA / codes), so the
        test doesn't type a password: you log in once by hand with save_login.py and
        every run reuses that session. If it has expired, this step fails clearly.
        """
        # Give the header time to render (the bag icon is there whether or not
        # you're signed in), then make sure "Log In" isn't shown.
        expect(self.page.locator(".minicart-quantity").first).to_be_attached(timeout=20_000)
        self.page.wait_for_timeout(1_500)
        if not self.is_logged_in():
            self.shot("02_not_logged_in")
            raise AssertionError(
                "Not logged in - the saved session has expired. "
                "Run `python save_login.py`, log in again, then re-run the test."
            )
        self.shot("02_logged_in")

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
        """Some items need a size/variant before Add to Bag is enabled."""
        size = self.page.locator("select[id*='size' i], select[name*='size' i]")
        if size.count() and size.first.is_visible():
            size.first.select_option(index=1)
        swatch = self.page.locator("button.size-attribute:not([disabled]), [data-attr='size'] button:not([disabled])")
        if swatch.count():
            swatch.first.click()

    # ---------- 5. Add to bag & go to checkout ----------
    def add_to_bag(self):
        self.choose_options_if_needed()
        # The page has two "Add to Bag" buttons (main + sticky bar); use the visible main one.
        add = self.page.locator("button.add-to-bag-button:visible").first
        expect(add).to_be_enabled(timeout=20_000)
        # Success = the bag counter goes UP. (Checking only "at least 1" passed
        # without the click working when a logged-in bag already had items.)
        before = self.page.evaluate(BAG_COUNT_JS)
        for attempt in range(2):
            # On smaller screens the button sits at the bottom edge: bring it
            # fully into view and let the page settle before clicking.
            add.scroll_into_view_if_needed()
            self.page.wait_for_timeout(1_000)
            add.click()
            try:
                self.page.wait_for_function(f"before => {BAG_COUNT_JS} > before", arg=before, timeout=15_000)
                break
            except PlaywrightTimeoutError:
                if attempt == 1:
                    raise AssertionError(f"Add to Bag didn't register - the bag count stayed at {before}")
                print("\n(Add to Bag didn't register yet - clicking once more)")
        self.shot("05_added_to_bag")

    def go_to_checkout(self):
        self.page.goto(f"{BASE_URL}/my-bag", wait_until="domcontentloaded")
        self.dismiss_popups()
        # The bag page lists the product we just added.
        expect(self.page.get_by_text(self.product_name).first).to_be_visible(timeout=20_000)
        self.shot("06_bag")

        # Logged in: the bag shows a plain "Checkout" button.
        # Not logged in: it offers "Log In & Checkout" / "Guest Checkout" - we use Guest Checkout.
        name = r"^\s*(secure )?checkout\s*$" if self.is_logged_in() else r"guest checkout"
        self.page.get_by_role("link", name=re.compile(name, re.I)).or_(
            self.page.get_by_role("button", name=re.compile(name, re.I))
        ).filter(visible=True).first.click()
        self.page.wait_for_url(re.compile(r"checkout|shipping|login", re.I), wait_until="domcontentloaded")
        self.dismiss_popups()
        self.shot("07_checkout")

    # ---------- Clean-up ----------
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
