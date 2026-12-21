"""Расчёт стоимости доставки цветов «Бутон».

Лабораторная работа №1 по тестированию ПО.
"""

from decimal import Decimal, ROUND_HALF_UP


def _check_number(value: object, name: str) -> float:
    """Проверяет, что значение — конечное число (не bool)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} должно быть числом")
    number = float(value)
    if number != number or number in (float("inf"), float("-inf")):
        raise ValueError(f"{name} должно быть конечным числом")
    return number


def calculate_flower_delivery(
    order_amount: float,
    distance_km: float,
    is_premium: bool,
    is_urgent: bool = False,
) -> float:
    """Возвращает стоимость доставки букета.

    Бизнес-правила:
    1. Сумма заказа и расстояние — конечные числа не меньше 0,
       иначе ValueError; нечисловые значения и bool — TypeError.
    2. is_premium и is_urgent должны быть bool, иначе TypeError.
    3. При сумме заказа >= 3500 ₽ базовая доставка бесплатна (0 ₽).
    4. Иначе базовая стоимость зависит от расстояния:
       - до 3 км включительно — 250 ₽;
       - больше 3 и до 10 км включительно — 450 ₽;
       - больше 10 км — 450 ₽ + 40 ₽ за каждый км сверх 10.
    5. Premium-клиент получает скидку 50% на базовую стоимость доставки.
    6. Срочная доставка добавляет 150 ₽ после скидки (срочность
       оплачивается отдельно, даже если базовая доставка бесплатна).
    7. Результат округляется до копеек по правилу half-up.
    """
    amount = _check_number(order_amount, "order_amount")
    distance = _check_number(distance_km, "distance_km")
    if amount < 0:
        raise ValueError("order_amount должно быть >= 0")
    if distance < 0:
        raise ValueError("distance_km должно быть >= 0")
    if not isinstance(is_premium, bool):
        raise TypeError("is_premium должно быть bool")
    if not isinstance(is_urgent, bool):
        raise TypeError("is_urgent должно быть bool")

    if amount >= 3500:
        base = Decimal("0")
    elif distance <= 3:
        base = Decimal("250")
    elif distance <= 10:
        base = Decimal("450")
    else:
        base = Decimal("450") + (Decimal(str(distance)) - Decimal("10")) * Decimal("40")

    if is_premium:
        base *= Decimal("0.5")
    if is_urgent:
        base += Decimal("150")

    return float(base.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
