"""End-to-end: launch Disney Store (logged in) -> search Mickey ears -> pick one
-> add to bag -> checkout page -> remove the item again.

The test stops on the checkout page. It never enters an address or payment
details and never places an order. It starts logged in using the session
saved by `python save_login.py` (auth.json) - no password is used here.
"""
import re

from playwright.sync_api import Page, expect

from disneystore_page import DisneyStore


def test_search_mickey_ears_add_to_bag_and_reach_checkout(page: Page, saved_login):
    store = DisneyStore(page)

    # 1) Launch the Disney Store (already signed in via the saved session)
    store.open_home()

    # 2) Logged in? With a saved login (auth.json) confirm it; otherwise run as a guest.
    if saved_login:
        store.confirm_logged_in()

    try:
        # 3) Search for Mickey ears
        store.search("Mickey ears")
        assert store.product_links().count() > 0, "Search returned no products"

        # 4) Select one: scroll down and pick a random in-stock product (not the first)
        product_name = store.open_random_product()
        print(f"\nSelected product: {product_name}")
        assert product_name, "The product page didn't show a product name"

        # 5) Add to bag and go to the checkout page
        store.add_to_bag()
        store.go_to_checkout()
        expect(page).to_have_url(re.compile(r"checkout|shipping|login", re.I))
    finally:
        # Clean-up when logged in to your real account: take the item back out
        # of the bag even if a step above failed. (A guest bag is thrown away
        # when the browser closes anyway.)
        if saved_login:
            store.empty_bag()
