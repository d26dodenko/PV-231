import os
import pytest
from pages.shop_page import ShopPage

BASE_URL = os.getenv("APP_BASE_URL", "http://localhost:3000")


@pytest.mark.skipif(
    os.getenv("RUN_E2E") != "1",
    reason="Define RUN_E2E=1 cuando la app web esté corriendo en APP_BASE_URL",
)
class TestShopE2E:
    def test_1_register_user(self, page):
        shop = ShopPage(page, BASE_URL)
        shop.open()
        shop.register("student@test.com", "Password123!")
        assert page.url != ""

    def test_2_login_user(self, page):
        shop = ShopPage(page, BASE_URL)
        shop.open()
        shop.login("student@test.com", "Password123!")
        assert shop.logout_button.first.is_visible()

    def test_3_search_product(self, page):
        shop = ShopPage(page, BASE_URL)
        shop.open()
        shop.search_product("Laptop")
        assert page.locator("text=Laptop").first.is_visible()

    def test_4_add_to_cart(self, page):
        shop = ShopPage(page, BASE_URL)
        shop.open()
        shop.search_product("Laptop")
        shop.add_first_product_to_cart()
        shop.cart_link.first.click()
        assert page.locator("text=Laptop").first.is_visible()

    def test_5_checkout(self, page):
        shop = ShopPage(page, BASE_URL)
        shop.open()
        shop.login("student@test.com", "Password123!")
        shop.search_product("Laptop")
        shop.add_first_product_to_cart()
        shop.checkout()
        assert page.locator("text=Order").first.is_visible()

    def test_6_logout(self, page):
        shop = ShopPage(page, BASE_URL)
        shop.open()
        shop.login("student@test.com", "Password123!")
        shop.logout()
        assert shop.login_link.first.is_visible()