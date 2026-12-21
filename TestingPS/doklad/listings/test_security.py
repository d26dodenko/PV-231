"""Пример security-тестов для раннего обнаружения дефектов.

Фрагмент интеграционных тестов приложения «Буква» (TestingPS, ЛР3).
"""

from shop.db import get_db


def test_password_is_hashed_not_plaintext(app, client):
    response = client.post(
        "/register",
        data={
            "name": "Михаил",
            "email": "mikhail@example.com",
            "password": "secret12",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200

    with app.app_context():
        row = get_db().execute(
            "SELECT password_hash FROM users WHERE email = ?",
            ("mikhail@example.com",),
        ).fetchone()

    assert row is not None
    assert row["password_hash"] != "secret12"
    assert row["password_hash"].startswith(("scrypt:", "pbkdf2:"))


def test_other_user_cannot_open_order(app, client):
    client.post(
        "/register",
        data={"name": "Первый", "email": "first@example.com", "password": "secret12"},
    )
    client.post(
        "/login",
        data={"email": "first@example.com", "password": "secret12"},
    )
    client.post("/cart/add/1")
    client.post("/checkout")

    with app.app_context():
        order_id = get_db().execute("SELECT id FROM orders").fetchone()["id"]

    client.post("/logout")
    client.post(
        "/register",
        data={"name": "Второй", "email": "second@example.com", "password": "secret12"},
    )
    client.post(
        "/login",
        data={"email": "second@example.com", "password": "secret12"},
    )

    assert client.get(f"/orders/{order_id}").status_code == 403
