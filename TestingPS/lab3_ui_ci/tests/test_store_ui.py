import os
import pytest
from playwright.sync_api import Page, expect

BASE_URL = os.getenv("STORE_URL", "http://127.0.0.1:3000")

@pytest.fixture
def store(page: Page):
    page.goto(BASE_URL, wait_until="domcontentloaded")
    return page

def test_homepage_opens(store: Page):
    # Smoke test: уточните селектор после запуска выбранного магазина.
    expect(store.locator("body")).to_be_visible()
    assert store.title() != ""

def test_product_search_control_exists(store: Page):
    # Селектор намеренно общий; адаптируйте к фактическому интерфейсу магазина.
    search = store.locator('input[type="search"], input[placeholder*="Search" i]').first
    expect(search).to_be_visible()

def test_cart_control_exists(store: Page):
    cart = store.get_by_role("link", name="Cart").or_(store.get_by_text("Cart", exact=True)).first
    expect(cart).to_be_visible()
