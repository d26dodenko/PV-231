"""E2E-сценарии магазина «Буква» (Playwright + Page Object)."""

from pages import AccountPage, CartPage, CatalogPage, OrderPage


def test_user_registration(page, live_server, unique_email):
    account = AccountPage(page, live_server).open_register()
    account.register("Тестовый Покупатель", unique_email, "secret12")

    assert page.url.endswith("/login")
    assert "Аккаунт создан" in " ".join(account.flash_texts())


def test_user_login_and_logout(page, live_server, unique_email):
    account = AccountPage(page, live_server).open_register()
    account.register("Иван Книголюб", unique_email, "secret12")
    account.login(unique_email, "secret12")

    assert "Вы вошли как Иван Книголюб" in " ".join(account.flash_texts())
    assert account.greeting().inner_text() == "Привет, Иван Книголюб"

    account.logout()
    assert "Вы вышли из системы" in " ".join(account.flash_texts())
    assert page.get_by_role("link", name="Войти").is_visible()


def test_login_with_wrong_password(page, live_server, unique_email):
    account = AccountPage(page, live_server).open_register()
    account.register("Иван Книголюб", unique_email, "secret12")
    account.login(unique_email, "wrong-password")

    assert "Неверный email или пароль" in " ".join(account.flash_texts())
    assert account.greeting().count() == 0


def test_catalog_search(page, live_server):
    catalog = CatalogPage(page, live_server).open()
    assert len(catalog.product_titles()) == 4

    catalog.search("дюна")
    assert catalog.product_titles() == ["Дюна"]

    catalog.search("Стругацкие")
    assert catalog.product_titles() == ["Пикник на обочине"]

    catalog.search("нет такой книги")
    assert catalog.product_titles() == []
    assert page.get_by_test_id("empty-search").is_visible()


def test_add_to_cart_and_update_quantity(page, live_server):
    catalog = CatalogPage(page, live_server).open()
    catalog.add_to_cart("1984")
    assert "Товар добавлен в корзину" in " ".join(page.get_by_test_id("flash").all_inner_texts())
    assert catalog.cart_link_text() == "Корзина (1)"

    cart = CartPage(page, live_server).open()
    assert cart.total() == "590 ₽"
    cart.update_quantity("1984", 3)
    assert cart.total() == "1\u00a0770 ₽"
    assert cart.payable() == "1\u00a0770 ₽"

    cart.remove("1984")
    assert page.get_by_test_id("empty-cart").is_visible()


def test_promo_code_discount(page, live_server):
    catalog = CatalogPage(page, live_server).open()
    catalog.add_to_cart("Дюна")
    cart = CartPage(page, live_server).open()
    assert cart.total() == "890 ₽"

    cart.apply_promo("BOOK10")
    assert "Промокод применён" in " ".join(page.get_by_test_id("flash").all_inner_texts())
    assert cart.discount() == "89 ₽"
    assert cart.payable() == "801 ₽"

    cart.apply_promo("BADCODE")
    assert "Неизвестный промокод" in " ".join(page.get_by_test_id("flash").all_inner_texts())
    assert cart.payable() == "801 ₽"


def test_guest_checkout_redirects_to_login(page, live_server):
    catalog = CatalogPage(page, live_server).open()
    catalog.add_to_cart("1984")
    CartPage(page, live_server).open().checkout()

    assert page.url.endswith("/login")
    assert "Войдите, чтобы оформить заказ" in " ".join(
        page.get_by_test_id("flash").all_inner_texts()
    )


def test_full_checkout_and_logout(page, live_server, unique_email):
    account = AccountPage(page, live_server).open_register()
    account.register("Мария Заказчица", unique_email, "secret12")
    account.login(unique_email, "secret12")

    catalog = CatalogPage(page, live_server).open()
    catalog.add_to_cart("Мастер и Маргарита")
    cart = CartPage(page, live_server).open()
    cart.checkout()

    assert "/checkout" in page.url
    assert "740 ₽" in page.get_by_test_id("confirm-order").page.content()
    cart.confirm_order()

    order = OrderPage(page)
    assert "оформлен" in order.title()
    assert order.total() == "740 ₽"
    assert page.get_by_test_id("cart-link").inner_text() == "Корзина (0)"

    account.logout()
    assert "Вы вышли из системы" in " ".join(account.flash_texts())
