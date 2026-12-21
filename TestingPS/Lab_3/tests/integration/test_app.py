"""Интеграционные тесты HTTP-маршрутов приложения «Буква»."""

from shop.db import get_db


def register(client, name="Анна Читатель", email="anna@example.com", password="secret12"):
    return client.post(
        "/register",
        data={"name": name, "email": email, "password": password},
        follow_redirects=True,
    )


def login(client, email="anna@example.com", password="secret12"):
    return client.post(
        "/login",
        data={"email": email, "password": password},
        follow_redirects=True,
    )


def test_catalog_loads_products(client):
    response = client.get("/")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "Дюна" in body and "1984" in body and "Мастер и Маргарита" in body


def test_search_filters_catalog(client):
    response = client.get("/?q=дюна")
    body = response.get_data(as_text=True)
    assert "Дюна" in body
    assert "1984" not in body


def test_search_without_results(client):
    response = client.get("/?q=несуществующая")
    body = response.get_data(as_text=True)
    assert "не найдены" in body


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_register_validation_errors(client):
    assert "Укажите имя" in client.post("/register", data={"name": "", "email": "a@b.ru", "password": "secret12"}).get_data(as_text=True)
    assert "корректный email" in client.post("/register", data={"name": "А", "email": "bad", "password": "secret12"}).get_data(as_text=True)
    assert "минимум 6" in client.post("/register", data={"name": "А", "email": "a@b.ru", "password": "123"}).get_data(as_text=True)


def test_register_success_and_duplicate(client):
    response = register(client)
    assert "Аккаунт создан" in response.get_data(as_text=True)
    duplicate = register(client)
    assert "уже зарегистрирован" in duplicate.get_data(as_text=True)


def test_login_wrong_password(client):
    register(client)
    response = login(client, password="wrong-password")
    assert "Неверный email или пароль" in response.get_data(as_text=True)


def test_login_and_logout(client):
    register(client)
    response = login(client)
    assert "Вы вошли как Анна Читатель" in response.get_data(as_text=True)
    response = client.post("/logout", follow_redirects=True)
    assert "Вы вышли из системы" in response.get_data(as_text=True)


def test_cart_empty(client):
    response = client.get("/cart")
    assert "Корзина пуста" in response.get_data(as_text=True)


def test_add_to_cart_unknown_product_404(client):
    assert client.post("/cart/add/999").status_code == 404


def test_cart_add_update_remove(client):
    response = client.post("/cart/add/1", follow_redirects=True)
    assert "Товар добавлен в корзину" in response.get_data(as_text=True)
    cart_page = client.get("/cart").get_data(as_text=True)
    assert "590 ₽" in cart_page

    response = client.post("/cart/update/1", data={"qty": "3"}, follow_redirects=True)
    assert "Количество обновлено" in response.get_data(as_text=True)
    assert "1\u00a0770 ₽" in client.get("/cart").get_data(as_text=True)

    response = client.post("/cart/remove/1", follow_redirects=True)
    assert "Товар удалён из корзины" in response.get_data(as_text=True)
    assert "Корзина пуста" in client.get("/cart").get_data(as_text=True)


def test_cart_update_invalid_quantity(client):
    client.post("/cart/add/1")
    response = client.post("/cart/update/1", data={"qty": "11"}, follow_redirects=True)
    assert "от 1 до 10" in response.get_data(as_text=True)


def test_cart_update_unknown_item_404(client):
    assert client.post("/cart/update/1", data={"qty": "2"}).status_code == 404


def test_cart_add_limits_quantity_to_10(client):
    for _ in range(12):
        client.post("/cart/add/1")
    assert "Корзина (10)" in client.get("/").get_data(as_text=True)


def test_promo_requires_non_empty_cart(client):
    response = client.post("/cart/promo", data={"code": "BOOK10"}, follow_redirects=True)
    assert "Корзина пуста" in response.get_data(as_text=True)


def test_promo_invalid_valid_and_reset(client):
    client.post("/cart/add/4")
    response = client.post("/cart/promo", data={"code": "BAD"}, follow_redirects=True)
    assert "Неизвестный промокод" in response.get_data(as_text=True)

    response = client.post("/cart/promo", data={"code": "book10"}, follow_redirects=True)
    body = response.get_data(as_text=True)
    assert "Промокод применён" in body
    assert "89 ₽" in body and "801 ₽" in body

    response = client.post("/cart/promo", data={"code": ""}, follow_redirects=True)
    assert "Промокод сброшен" in response.get_data(as_text=True)


def test_checkout_requires_login(client):
    response = client.post("/checkout", follow_redirects=True)
    assert "Войдите, чтобы оформить заказ" in response.get_data(as_text=True)


def test_checkout_empty_cart_after_login(client):
    register(client)
    login(client)
    response = client.post("/checkout", follow_redirects=True)
    assert "Корзина пуста" in response.get_data(as_text=True)


def test_checkout_get_and_post_creates_order(app, client):
    register(client)
    login(client)
    client.post("/cart/add/2")
    client.post("/cart/update/2", data={"qty": "2"})
    client.post("/cart/promo", data={"code": "BOOK10"})

    checkout_page = client.get("/checkout").get_data(as_text=True)
    assert "Оформление заказа" in checkout_page
    assert "1\u00a0332 ₽" in checkout_page  # 1480 - 10% = 1332

    response = client.post("/checkout", follow_redirects=True)
    body = response.get_data(as_text=True)
    assert "Заказ оформлен" in body
    assert "К оплате:" in body

    with app.app_context():
        order = get_db().execute("SELECT * FROM orders").fetchone()
        items = get_db().execute("SELECT * FROM order_items").fetchall()
    # 74000 * 2 = 148000; 10% = 14800; к оплате 133200 копеек = 1 332 ₽
    assert order["total"] == 133200
    assert order["promo_code"] == "BOOK10"
    assert len(items) == 1 and items[0]["qty"] == 2
    assert "Корзина пуста" in client.get("/cart").get_data(as_text=True)


def test_order_detail_access_control(app, client):
    # гость перенаправляется на вход
    response = client.get("/orders/1", follow_redirects=True)
    assert "Войдите, чтобы посмотреть заказ" in response.get_data(as_text=True)

    register(client, email="first@example.com")
    login(client, email="first@example.com")
    client.post("/cart/add/1")
    client.post("/checkout")
    with app.app_context():
        order_id = get_db().execute("SELECT id FROM orders").fetchone()["id"]

    # несуществующий заказ
    assert client.get("/orders/9999").status_code == 404

    client.post("/logout")
    register(client, name="Другой", email="second@example.com")
    login(client, email="second@example.com")
    assert client.get(f"/orders/{order_id}").status_code == 403
