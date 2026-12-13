"""Расчёт стоимости аренды автомобиля с доставкой."""

from decimal import Decimal


def calculate_rental_cost(
    days: int, daily_rate: int, age: int, is_premium: bool
) -> Decimal:
    """Вернуть итог в рублях. Суточный тариф задаётся в целых рублях."""
    for name, value in (("days", days), ("daily_rate", daily_rate), ("age", age)):
        if type(value) is not int:
            raise TypeError(f"{name} must be an integer")
    if type(is_premium) is not bool:
        raise TypeError("is_premium must be a boolean")

    if days < 1:
        raise ValueError("days must be positive")
    if daily_rate < 1:
        raise ValueError("daily_rate must be positive")
    if age < 21:
        raise ValueError("driver must be at least 21")

    base = days * daily_rate
    delivery = 0 if base >= 15_000 else 500

    discount = 0
    if days >= 7:
        discount += 10
    if is_premium:
        discount += 5

    # При целом тарифе в рублях каждый процент даёт целое число копеек.
    kopecks = base * (100 - discount) + delivery * 100
    rubles, remainder = divmod(kopecks, 100)
    return Decimal(f"{rubles}.{remainder:02d}")
