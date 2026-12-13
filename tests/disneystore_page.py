"""Page object for shopdisney / Disney Store (https://www.disneystore.com).

All selectors live here. If the site changes and a step fails, re-record
that step with:
    python -m playwright codegen https://www.disneystore.com
and paste the new locator into the matching method below.
"""
import re
from pathlib import Path

from playwright.sync_api import Page, expect

BASE_URL = "https://www.disneystore.com"
SHOTS = Path(__file__).resolve().parent.parent / "screenshots"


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
        # If it is still there, remove the marketing overlay so the test can go on.
        self.page.evaluate("document.getElementById('attentive_overlay')?.remove()")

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
        for loc in candidates:
            try:
                if loc.first.is_visible(timeout=3_000):
                    loc.first.click()
            except Exception:
                pass  # popup not shown this time

    # ---------- 2. Search ----------
    def search(self, term: str):
        box = self.page.locator("input[name='q']").or_(self.page.get_by_role("searchbox")).first
        if not box.is_visible():
            # On some layouts the search field is behind a magnifier icon.
            self.page.get_by_role("button", name=re.compile("search", re.I)).first.click()
        box.fill(term)
        box.press("Enter")
        self.page.wait_for_url(re.compile(r"search|q=", re.I))
        self.dismiss_popups()
        expect(self.product_links().first).to_be_visible()
        self.shot("02_search_results")

    def product_links(self):
        """Links to product detail pages inside the results grid."""
        # Each result card is <div class="product-grid__tile"> with the product
        # name in <a class="product__tile_link">. ":visible" skips the hidden
        # lazy-loaded cards further down the page.
        return self.page.locator(".product-grid__tile a.product__tile_link:visible")

    # ---------- 3. Select one ----------
    def open_product(self, index: int = 0) -> str:
        # Click the product picture, like a shopper would. (The name link is
        # covered by other layers of the card, so clicks on it get blocked.)
        card = self.page.locator(".product-grid__tile:visible").nth(index)
        card.locator(".product__tile_image_container").click()
        self.dismiss_popups()
        # The product page shows the name in <h1 class="product-name">.
        name = self.page.locator("h1.product-name")
        expect(name).to_be_visible(timeout=20_000)
        self.shot("03_product")
        self.product_name = name.inner_text().strip()
        return self.product_name

    def choose_options_if_needed(self):
        """Some items need a size/variant before Add to Bag is enabled."""
        size = self.page.locator("select[id*='size' i], select[name*='size' i]")
        if size.count() and size.first.is_visible():
            size.first.select_option(index=1)
        swatch = self.page.locator("button.size-attribute:not([disabled]), [data-attr='size'] button:not([disabled])")
        if swatch.count():
            swatch.first.click()

    # ---------- 4. Add to cart & go to checkout ----------
    def add_to_bag(self):
        self.choose_options_if_needed()
        # The page has two "Add to Bag" buttons (main + sticky bar); use the visible main one.
        add = self.page.locator("button.add-to-bag-button:visible").first
        expect(add).to_be_enabled(timeout=20_000)
        add.click()
        # Success = the bag icon in the header counts at least 1 item.
        expect(self.page.locator(".minicart-quantity").first).to_have_text(re.compile(r"[1-9]"), timeout=20_000)
        self.shot("04_added_to_bag")

    def go_to_checkout(self):
        self.page.goto(f"{BASE_URL}/my-bag", wait_until="domcontentloaded")
        self.dismiss_popups()
        # The bag page lists the product we just added.
        expect(self.page.get_by_text(self.product_name).first).to_be_visible(timeout=20_000)
        self.shot("05_bag")

        # The bag offers "Log In & Checkout" and "Guest Checkout"; we check out as a guest.
        self.page.get_by_role("link", name=re.compile(r"guest checkout", re.I)).or_(
            self.page.get_by_role("button", name=re.compile(r"guest checkout", re.I))
        ).filter(visible=True).first.click()
        self.page.wait_for_url(re.compile(r"checkout|shipping|login", re.I), wait_until="domcontentloaded")
        self.dismiss_popups()
        self.shot("06_checkout")
