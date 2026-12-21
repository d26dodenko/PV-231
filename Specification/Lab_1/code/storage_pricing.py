"""Расчёт стоимости подписки на облачное хранилище «Облако+».

Модуль используется в лабораторной работе по оценке качества ПО.
"""

from decimal import Decimal, ROUND_HALF_UP

PLANS = {
    "basic": {"price": Decimal("299"), "users": 3, "storage": 100},
    "team": {"price": Decimal("799"), "users": 10, "storage": 500},
    "business": {"price": Decimal("1990"), "users": 30, "storage": 2000},
}
EXTRA_USER_PRICE = Decimal("120")
EXTRA_GB_PRICE = Decimal("3")
ANNUAL_DISCOUNT = Decimal("0.15")
PROMO_CODES = {"START": Decimal("0.10")}


def _validate_positive_int(value: object, field: str) -> int:
    """Проверяет, что значение — целое положительное число (не bool)."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{field} должно быть целым числом больше нуля")
    return value


def _round_money(value: Decimal) -> Decimal:
    """Округляет денежную сумму до копеек по правилу half-up."""
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def calculate_subscription(
    plan: str,
    users: int,
    storage_gb: int,
    billing: str = "monthly",
    promo_code: str | None = None,
) -> Decimal:
    """Возвращает стоимость подписки за выбранный период оплаты.

    Бизнес-правила:
    1. Тарифы basic/team/business включают 3/10/30 пользователей
       и 100/500/2000 ГБ хранилища соответственно.
    2. Дополнительный пользователь стоит 120 ₽, дополнительный ГБ — 3 ₽.
    3. При годовой оплате (billing="annual") даётся скидка 15% на всю сумму.
    4. Промокод START даёт дополнительную скидку 10% на остаток после
       годовой скидки. Пустая строка или None означают отсутствие промокода.
    5. Цена возвращается с точностью до копеек, округление half-up.
    """
    if plan not in PLANS:
        raise ValueError("Неизвестный тариф")
    _validate_positive_int(users, "users")
    _validate_positive_int(storage_gb, "storage_gb")
    if billing not in ("monthly", "annual"):
        raise ValueError("billing должно быть 'monthly' или 'annual'")
    if promo_code is not None and promo_code != "" and promo_code not in PROMO_CODES:
        raise ValueError("Неизвестный промокод")

    tariff = PLANS[plan]
    extra_users = max(0, users - tariff["users"])
    extra_gb = max(0, storage_gb - tariff["storage"])

    total = tariff["price"]
    total += EXTRA_USER_PRICE * extra_users
    total += EXTRA_GB_PRICE * extra_gb

    if billing == "annual":
        total *= Decimal("1") - ANNUAL_DISCOUNT
    if promo_code:
        total *= Decimal("1") - PROMO_CODES[promo_code]

    return _round_money(total)


def main() -> None:
    """Запускает интерактивный расчёт стоимости подписки."""
    print("Доступные тарифы: basic, team, business")
    try:
        plan = input("Тариф: ").strip().lower()
        users = int(input("Количество пользователей: "))
        storage = int(input("Объём хранилища, ГБ: "))
        billing = input("Оплата (monthly/annual): ").strip().lower()
        promo = input("Промокод (Enter — без промокода): ").strip() or None
        price = calculate_subscription(plan, users, storage, billing, promo)
    except ValueError as error:
        print(f"Ошибка: {error}")
        return
    print(f"Стоимость: {price} ₽")


if __name__ == "__main__":  # pragma: no cover
    main()
