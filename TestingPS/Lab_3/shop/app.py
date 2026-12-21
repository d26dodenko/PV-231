"""Flask-приложение книжного магазина «Буква»."""

from __future__ import annotations

import os
import sqlite3

from flask import (
    Flask,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from .db import close_db, get_db, init_db
from .services import (
    PROMO_CODES,
    cart_total,
    discount_for,
    format_price,
    search_products,
    validate_quantity,
)


def _cart() -> dict[int, int]:
    """Возвращает корзину из сессии в виде {product_id: quantity}."""
    raw = session.get("cart")
    if not isinstance(raw, dict):
        return {}
    return {int(key): int(value) for key, value in raw.items() if int(value) > 0}


def _save_cart(cart: dict[int, int]) -> None:
    session["cart"] = {str(key): value for key, value in cart.items() if value > 0}


def _current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    return get_db().execute("SELECT id, name, email FROM users WHERE id = ?", (user_id,)).fetchone()


def _cart_items(db, cart: dict[int, int]):
    """Возвращает позиции корзины с данными товаров, сумму и скидку."""
    if not cart:
        return [], 0, 0, 0
    all_rows = db.execute(
        "SELECT id, title, author, price FROM products ORDER BY id"
    ).fetchall()
    rows = [row for row in all_rows if row["id"] in cart]
    price_by_id = {row["id"]: row["price"] for row in rows}
    items = [
        {
            "product": dict(row),
            "qty": cart[row["id"]],
            "sum": row["price"] * cart[row["id"]],
            "sum_formatted": format_price(row["price"] * cart[row["id"]]),
            "price_formatted": format_price(row["price"]),
        }
        for row in rows
    ]
    total = cart_total(cart, price_by_id)
    promo = session.get("promo")
    try:
        discount = discount_for(total, promo)
    except ValueError:
        session.pop("promo", None)
        promo = None
        discount = 0
    return items, total, discount, total - discount


def create_app(test_config: dict | None = None) -> Flask:
    """Создаёт Flask-приложение с переданной конфигурацией."""
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-secret-key-change-me"),
        DATABASE=os.environ.get(
            "SHOP_DB", os.path.join(app.instance_path, "shop.sqlite3")
        ),
    )
    if test_config:
        app.config.update(test_config)

    database = app.config["DATABASE"]
    if not database.startswith(":memory:"):
        directory = os.path.dirname(database)
        if directory:
            os.makedirs(directory, exist_ok=True)

    app.teardown_appcontext(close_db)
    with app.app_context():
        init_db()

    @app.context_processor
    def inject_globals():
        return {
            "cart_count": sum(_cart().values()),
            "current_user": _current_user(),
            "format_price": format_price,
        }

    @app.get("/")
    def catalog():
        query = request.args.get("q", "")
        rows = get_db().execute(
            "SELECT id, title, author, price, description FROM products ORDER BY id"
        ).fetchall()
        products = []
        for row in rows:
            item = dict(row)
            item["price_formatted"] = format_price(item["price"])
            products.append(item)
        products = search_products(products, query)
        return render_template("catalog.html", products=products, query=query)

    @app.post("/cart/add/<int:product_id>")
    def cart_add(product_id: int):
        db = get_db()
        product = db.execute("SELECT id FROM products WHERE id = ?", (product_id,)).fetchone()
        if product is None:
            abort(404)
        cart = _cart()
        cart[product_id] = min(cart.get(product_id, 0) + 1, 10)
        _save_cart(cart)
        flash("Товар добавлен в корзину")
        return redirect(url_for("catalog"))

    @app.get("/cart")
    def cart():
        db = get_db()
        items, total, discount, payable = _cart_items(db, _cart())
        return render_template(
            "cart.html",
            items=items,
            total=total,
            discount=discount,
            payable=payable,
            promo=session.get("promo"),
            total_formatted=format_price(total),
            discount_formatted=format_price(discount),
            payable_formatted=format_price(payable),
        )

    @app.post("/cart/update/<int:product_id>")
    def cart_update(product_id: int):
        cart = _cart()
        if product_id not in cart:
            abort(404)
        try:
            quantity = validate_quantity(int(request.form.get("qty", "0")))
        except (TypeError, ValueError):
            flash("Количество должно быть целым числом от 1 до 10")
            return redirect(url_for("cart"))
        cart[product_id] = quantity
        _save_cart(cart)
        flash("Количество обновлено")
        return redirect(url_for("cart"))

    @app.post("/cart/remove/<int:product_id>")
    def cart_remove(product_id: int):
        cart = _cart()
        cart.pop(product_id, None)
        _save_cart(cart)
        flash("Товар удалён из корзины")
        return redirect(url_for("cart"))

    @app.post("/cart/promo")
    def cart_promo():
        code = request.form.get("code", "").strip().upper()
        if not _cart():
            flash("Корзина пуста")
            return redirect(url_for("cart"))
        if not code:
            session.pop("promo", None)
            flash("Промокод сброшен")
        elif code in PROMO_CODES:
            session["promo"] = code
            flash("Промокод применён")
        else:
            flash("Неизвестный промокод")
        return redirect(url_for("cart"))

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            error = None
            if not name:
                error = "Укажите имя"
            elif "@" not in email or "." not in email.split("@")[-1]:
                error = "Укажите корректный email"
            elif len(password) < 6:
                error = "Пароль должен содержать минимум 6 символов"
            if error is None:
                db = get_db()
                try:
                    db.execute(
                        "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                        (name, email, generate_password_hash(password)),
                    )
                    db.commit()
                except sqlite3.IntegrityError:
                    error = "Пользователь с таким email уже зарегистрирован"
                else:
                    flash("Аккаунт создан. Теперь войдите.")
                    return redirect(url_for("login"))
            flash(error)
        return render_template("register.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            user = get_db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
            if user is None or not check_password_hash(user["password_hash"], password):
                flash("Неверный email или пароль")
                return render_template("login.html")
            session["user_id"] = user["id"]
            flash(f"Вы вошли как {user['name']}")
            return redirect(url_for("catalog"))
        return render_template("login.html")

    @app.post("/logout")
    def logout():
        session.clear()
        flash("Вы вышли из системы")
        return redirect(url_for("catalog"))

    @app.route("/checkout", methods=["GET", "POST"])
    def checkout():
        if not session.get("user_id"):
            flash("Войдите, чтобы оформить заказ")
            return redirect(url_for("login"))
        db = get_db()
        cart_dict = _cart()
        items, total, discount, payable = _cart_items(db, cart_dict)
        if not items:
            flash("Корзина пуста")
            return redirect(url_for("catalog"))
        if request.method == "POST":
            cursor = db.execute(
                "INSERT INTO orders (user_id, total, promo_code) VALUES (?, ?, ?)",
                (session["user_id"], payable, session.get("promo")),
            )
            order_id = cursor.lastrowid
            for item in items:
                db.execute(
                    "INSERT INTO order_items (order_id, product_id, qty, price) VALUES (?, ?, ?, ?)",
                    (order_id, item["product"]["id"], item["qty"], item["product"]["price"]),
                )
            db.commit()
            session.pop("cart", None)
            session.pop("promo", None)
            flash("Заказ оформлен")
            return redirect(url_for("order_detail", order_id=order_id))
        return render_template(
            "checkout.html",
            items=items,
            total_formatted=format_price(total),
            discount_formatted=format_price(discount),
            payable_formatted=format_price(payable),
        )

    @app.get("/orders/<int:order_id>")
    def order_detail(order_id: int):
        if not session.get("user_id"):
            flash("Войдите, чтобы посмотреть заказ")
            return redirect(url_for("login"))
        db = get_db()
        order = db.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
        if order is None:
            abort(404)
        if order["user_id"] != session["user_id"]:
            abort(403)
        rows = db.execute(
            "SELECT oi.qty, oi.price, p.title FROM order_items oi "
            "JOIN products p ON p.id = oi.product_id WHERE oi.order_id = ? ORDER BY p.id",
            (order_id,),
        ).fetchall()
        items = [
            {**dict(row), "sum_formatted": format_price(row["price"] * row["qty"])}
            for row in rows
        ]
        return render_template(
            "order.html",
            order=order,
            items=items,
            total_formatted=format_price(order["total"]),
        )

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    return app
