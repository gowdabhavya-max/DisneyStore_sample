"""QA (lower) environment, end-to-end, always as a GUEST:
launch https://www.sfcc-qa.disneystore.com -> search Mickey ears -> scroll down
and pick a random product (not the first) -> add to bag -> checkout page.

Same journey as the production test, run only against QA. It never logs in
(the production saved login, auth.json, doesn't apply to QA). It stops on the
checkout page: it never enters an address or payment details and never
places an order. Use `--seed N` to repeat the same random pick.
"""
import re

from playwright.sync_api import Page, expect

from disneystore_qa_page import BASE_URL, DisneyStore


def test_qa_search_mickey_ears_add_to_bag_and_reach_checkout(page: Page):
    store = DisneyStore(page)

    # 1) Launch the Disney Store QA site
    store.open_home()
    expect(page).to_have_url(re.compile(re.escape(BASE_URL.split("//")[1])))

    # 2) Search for Mickey ears
    store.search("Mickey ears")
    assert store.product_links().count() > 0, "Search returned no products on QA"

    # 3) Select one: scroll down and pick a random in-stock product (not the first)
    product_name = store.open_random_product()
    print(f"\nSelected product: {product_name}")
    assert product_name, "The product page didn't show a product name"

    # 4) Add to bag (the bag count must go up) and go to the checkout page
    store.add_to_bag()
    store.go_to_checkout()

    # Guest checkout reached: a checkout/shipping URL (a login page is a failure)
    # and the checkout page's heading is showing.
    expect(page).to_have_url(re.compile(r"checkout|shipping", re.I))
    expect(store.checkout_heading()).to_be_visible()
