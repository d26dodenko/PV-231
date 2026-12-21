"""Бизнес-логика магазина «Буква»."""

from __future__ import annotations

MAX_QUANTITY = 10
PROMO_CODES = {"BOOK10": 10, "READ15": 15}


def format_price(kopecks: int) -> str:
    """Форматирует цену в копейках: 59000 -> «590 ₽»."""
    if isinstance(kopecks, bool) or not isinstance(kopecks, int) or kopecks < 0:
        raise ValueError("Цена должна быть целым неотрицательным числом копеек")
    rubles = kopecks // 100
    return f"{rubles:,}".replace(",", "\u00a0") + " ₽"


def validate_quantity(value: object) -> int:
    """Проверяет количество товара: целое число от 1 до 10."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 1 or value > MAX_QUANTITY:
        raise ValueError(f"Количество должно быть целым числом от 1 до {MAX_QUANTITY}")
    return value


def cart_total(cart: dict[int, int], price_by_id: dict[int, int]) -> int:
    """Считает стоимость корзины в копейках."""
    total = 0
    for product_id, quantity in cart.items():
        quantity = validate_quantity(quantity)
        if product_id not in price_by_id:
            raise KeyError(f"Товар {product_id} не найден")
        total += price_by_id[product_id] * quantity
    return total


def discount_for(total: int, code: str | None) -> int:
    """Возвращает размер скидки в копейках для промокода."""
    if isinstance(total, bool) or not isinstance(total, int) or total < 0:
        raise ValueError("Сумма должна быть целым неотрицательным числом копеек")
    if code is None or not code.strip():
        return 0
    normalized = code.strip().upper()
    if normalized not in PROMO_CODES:
        raise ValueError("Неизвестный промокод")
    return total * PROMO_CODES[normalized] // 100


def payable_total(total: int, code: str | None = None) -> int:
    """Возвращает сумму к оплате с учётом промокода."""
    return total - discount_for(total, code)


def search_products(products: list[dict], query: str | None) -> list[dict]:
    """Ищет товары по названию или автору без учёта регистра."""
    normalized = (query or "").strip().lower()
    if not normalized:
        return list(products)
    return [
        product
        for product in products
        if normalized in product["title"].lower() or normalized in product["author"].lower()
    ]
