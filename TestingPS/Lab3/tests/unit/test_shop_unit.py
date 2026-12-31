from app.shop import ShopService


def test_register_and_login():
    shop = ShopService()
    assert shop.register("user@test.com", "secret123") is True
    assert shop.register("user@test.com", "secret123") is False
    assert shop.register("bad-email", "123") is False
    assert shop.login("user@test.com", "secret123") is True
    assert shop.login("user@test.com", "wrong") is False


def test_search_and_cart():
    shop = ShopService()
    results = shop.search("lap")
    assert len(results) == 1
    assert results[0]["name"] == "Laptop"
    assert shop.add_to_cart(1) is True
    assert shop.add_to_cart(999) is False


def test_checkout_and_logout():
    shop = ShopService()
    assert shop.checkout() == 0.0
    shop.register("a@b.com", "123456")
    shop.login("a@b.com", "123456")
    shop.add_to_cart(2)
    shop.add_to_cart(3)
    assert shop.checkout() == 100.0
    shop.logout()
    assert shop.current_user is None