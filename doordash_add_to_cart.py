#!/usr/bin/env python3
"""Automate adding a DoorDash order to cart with Playwright.

This script is intentionally conservative:
- It pauses for manual login (avoids handling your credentials in code).
- It searches by visible text so you can adapt selectors without reverse engineering APIs.

Usage:
    python doordash_add_to_cart.py --restaurant "Chipotle" --item "Burrito Bowl"

Optional customization:
    python doordash_add_to_cart.py \
      --restaurant "Chipotle" \
      --item "Burrito Bowl" \
      --quantity 2 \
      --headless false
"""

from __future__ import annotations

import argparse
import re
import sys
import time
from dataclasses import dataclass

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError, sync_playwright


@dataclass
class OrderRequest:
    restaurant: str
    item: str
    quantity: int = 1
    headless: bool = False


def wait_for_manual_login(page: Page) -> None:
    print("Opening DoorDash. Please complete login in the browser window...")
    page.goto("https://www.doordash.com/", wait_until="domcontentloaded")

    deadline = time.time() + 180
    while time.time() < deadline:
        if "consumer" in page.url or "store" in page.url:
            print("Login/session detected. Continuing.")
            return
        # Logged-in homepage often has address/order UI; sign-in button disappears.
        sign_in = page.get_by_role("link", name="Sign In")
        if sign_in.count() == 0:
            print("Sign-in link not visible. Assuming you're logged in.")
            return
        page.wait_for_timeout(1000)

    raise RuntimeError(
        "Timed out waiting for login. Re-run and finish login within 3 minutes."
    )


def open_restaurant(page: Page, restaurant_name: str) -> None:
    search = page.get_by_placeholder("Search DoorDash")
    if search.count() == 0:
        # fallback for layout variations
        search = page.get_by_role("textbox").first

    search.click()
    search.fill(restaurant_name)
    page.keyboard.press("Enter")

    result = page.get_by_role(
        "link", name=re.compile(re.escape(restaurant_name), re.IGNORECASE)
    )
    result.first.wait_for(timeout=20000)
    result.first.click()


def add_menu_item(page: Page, item_name: str, quantity: int) -> None:
    item = page.get_by_role(
        "button", name=re.compile(re.escape(item_name), re.IGNORECASE)
    )
    if item.count() == 0:
        # Some menus expose items as text + container click
        item = page.get_by_text(item_name, exact=False)

    item.first.wait_for(timeout=20000)
    item.first.click()

    add_button = page.get_by_role(
        "button", name=re.compile("add to order", re.IGNORECASE)
    )
    add_button.wait_for(timeout=20000)

    if quantity > 1:
        plus = page.get_by_role(
            "button", name=re.compile("increase", re.IGNORECASE)
        )
        for _ in range(quantity - 1):
            plus.click()

    add_button.click()


def verify_cart(page: Page, item_name: str) -> None:
    cart = page.get_by_role(
        "button", name=re.compile("view cart", re.IGNORECASE)
    )
    cart.wait_for(timeout=20000)
    cart.click()

    try:
        page.get_by_text(item_name, exact=False).first.wait_for(timeout=10000)
        print(f"✅ Added '{item_name}' to cart.")
    except PlaywrightTimeoutError as exc:
        raise RuntimeError(
            "Couldn't verify the item in cart. UI may have changed; check selectors."
        ) from exc


def parse_args() -> OrderRequest:
    parser = argparse.ArgumentParser(description="Add a DoorDash item to cart.")
    parser.add_argument("--restaurant", required=True, help="Restaurant name")
    parser.add_argument("--item", required=True, help="Menu item name")
    parser.add_argument("--quantity", type=int, default=1, help="Item quantity")
    parser.add_argument(
        "--headless",
        type=lambda v: str(v).lower() == "true",
        default=False,
        help="Run browser headless (true/false). Default false.",
    )

    args = parser.parse_args()
    if args.quantity < 1:
        parser.error("--quantity must be >= 1")

    return OrderRequest(
        restaurant=args.restaurant,
        item=args.item,
        quantity=args.quantity,
        headless=args.headless,
    )


def main() -> int:
    order = parse_args()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=order.headless)
        context = browser.new_context()
        page = context.new_page()

        try:
            wait_for_manual_login(page)
            open_restaurant(page, order.restaurant)
            add_menu_item(page, order.item, order.quantity)
            verify_cart(page, order.item)
            return 0
        except Exception as exc:  # noqa: BLE001
            print(f"❌ {exc}")
            return 1
        finally:
            context.close()
            browser.close()


if __name__ == "__main__":
    sys.exit(main())
