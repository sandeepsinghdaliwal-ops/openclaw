# DoorDash add-to-cart bot (Playwright)

This repo includes a starter script that opens DoorDash, lets you log in manually, then searches a restaurant and adds an item to your cart.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install playwright
playwright install chromium
```

## Run

```bash
python doordash_add_to_cart.py --restaurant "Chipotle" --item "Burrito Bowl" --quantity 1
```

Notes:
- Keep `--headless false` while developing so you can see what the bot is doing.
- DoorDash UI changes often; you may need to tweak selectors in the script.
- This script does **not** place the final order; it only adds item(s) to the cart.
