import pytest
from delivery import calculate_delivery_cost


@pytest.mark.parametrize(
    ("order_amount", "distance_km", "is_premium", "expected"),
    [
        # Позитивные и классы эквивалентности
        (1000, 3, False, 200.0),
        (1000, 10, False, 500.0),
        (1000, 30, False, 800.0),
        # Граничные значения и бесплатная доставка
        (0, 0, False, 200.0),
        (4999.99, 10, False, 500.0),
        (5000, 10, False, 0.0),
        (1000, 5, False, 200.0),
        (1000, 20, False, 500.0),
        (1000, 20.5, False, 515.0),
        # Скидка для premium-пользователей
        (1000, 10, True, 250.0),
        (1000, 5, True, 100.0),
        (6000, 25, True, 0.0),
    ],
)
def test_calculate_delivery_cost_valid(order_amount, distance_km, is_premium, expected):
    assert calculate_delivery_cost(order_amount, distance_km, is_premium) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("order_amount", "distance_km", "is_premium"),
    [
        (-1, 10, False),
        (-0.01, 5, True),
        (1000, -1, False),
        (1000, -0.01, True),
    ],
)
def test_calculate_delivery_cost_negative_raises(order_amount, distance_km, is_premium):
    with pytest.raises(ValueError):
        calculate_delivery_cost(order_amount, distance_km, is_premium)