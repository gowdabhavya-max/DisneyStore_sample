"""End-to-end: launch Disney Store -> search Mickey ears -> pick one -> add to bag -> checkout page.

The test stops on the checkout page. It never enters an address or payment
details and never places an order.
"""
import re

from playwright.sync_api import Page, expect

from disneystore_page import DisneyStore


def test_search_mickey_ears_add_to_bag_and_reach_checkout(page: Page):
    store = DisneyStore(page)

    # 1) Launch the Disney Store
    store.open_home()

    # 2) Search for Mickey ears
    store.search("Mickey ears")
    assert store.product_links().count() > 0, "Search returned no products"

    # 3) Select one (the first result)
    product_name = store.open_product(index=0)
    print(f"\nSelected product: {product_name}")
    assert re.search(r"ear", product_name, re.I), f"Unexpected product: {product_name}"

    # 4) Add to cart and go to the checkout page
    store.add_to_bag()
    store.go_to_checkout()
    expect(page).to_have_url(re.compile(r"checkout|login", re.I))
