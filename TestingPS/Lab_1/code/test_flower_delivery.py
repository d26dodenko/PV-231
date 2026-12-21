"""Модульные тесты для flower_delivery.py."""

import pytest

from flower_delivery import calculate_flower_delivery


def test_short_distance_paid_delivery():
    assert calculate_flower_delivery(1000, 2, False) == 250.0


def test_distance_boundary_3_km():
    assert calculate_flower_delivery(1000, 3, False) == 250.0


def test_distance_boundary_just_above_3_km():
    assert calculate_flower_delivery(1000, 3.01, False) == 450.0


def test_middle_distance():
    assert calculate_flower_delivery(1000, 10, False) == 450.0


def test_long_distance():
    # 450 + (15 - 10) * 40 = 650
    assert calculate_flower_delivery(1000, 15, False) == 650.0


def test_long_distance_fractional_rounding():
    # 450 + (10.05 - 10) * 40 = 452.0
    assert calculate_flower_delivery(1000, 10.05, False) == 452.0


def test_free_delivery_from_3500_boundary():
    assert calculate_flower_delivery(3500, 25, False) == 0.0


def test_paid_delivery_just_below_3500():
    assert calculate_flower_delivery(3499.99, 5, False) == 450.0


def test_premium_discount_paid_delivery():
    assert calculate_flower_delivery(1000, 2, True) == 125.0


def test_premium_discount_long_distance():
    assert calculate_flower_delivery(1000, 15, True) == 325.0


def test_premium_and_free_delivery():
    assert calculate_flower_delivery(5000, 15, True) == 0.0


def test_urgent_delivery_adds_150():
    assert calculate_flower_delivery(1000, 2, False, True) == 400.0


def test_premium_urgent_delivery_surcharge_not_discounted():
    assert calculate_flower_delivery(1000, 10, True, True) == 375.0


def test_urgent_delivery_remains_paid_when_base_is_free():
    assert calculate_flower_delivery(3500, 10, False, True) == 150.0


def test_premium_urgent_when_base_is_free():
    assert calculate_flower_delivery(3500, 10, True, True) == 150.0


def test_zero_amount_and_zero_distance():
    assert calculate_flower_delivery(0, 0, False) == 250.0


def test_rounding_half_up_for_premium():
    # 250 * 0.5 = 125; проверим дробное расстояние: 450 + 0.01*40 = 450.4
    # 450.4 * 0.5 = 225.2; затем +150 = 375.2
    assert calculate_flower_delivery(100, 10.01, True, True) == 375.2


@pytest.mark.parametrize("amount", [-0.01, -1000])
def test_negative_amount_raises(amount):
    with pytest.raises(ValueError, match="order_amount"):
        calculate_flower_delivery(amount, 5, False)


@pytest.mark.parametrize("distance", [-0.01, -10])
def test_negative_distance_raises(distance):
    with pytest.raises(ValueError, match="distance_km"):
        calculate_flower_delivery(1000, distance, False)


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_non_finite_amount_raises(value):
    with pytest.raises(ValueError, match="order_amount"):
        calculate_flower_delivery(value, 5, False)


@pytest.mark.parametrize("value", [float("nan"), float("inf")])
def test_non_finite_distance_raises(value):
    with pytest.raises(ValueError, match="distance_km"):
        calculate_flower_delivery(1000, value, False)


@pytest.mark.parametrize("value", ["1000", None, True])
def test_invalid_amount_type_raises(value):
    with pytest.raises(TypeError, match="order_amount"):
        calculate_flower_delivery(value, 5, False)


@pytest.mark.parametrize("value", ["5", None, False])
def test_invalid_distance_type_raises(value):
    with pytest.raises(TypeError, match="distance_km"):
        calculate_flower_delivery(1000, value, False)


@pytest.mark.parametrize("value", [1, 0, "yes", None])
def test_invalid_premium_type_raises(value):
    with pytest.raises(TypeError, match="is_premium"):
        calculate_flower_delivery(1000, 5, value)


@pytest.mark.parametrize("value", [1, 0, "yes", None])
def test_invalid_urgent_type_raises(value):
    with pytest.raises(TypeError, match="is_urgent"):
        calculate_flower_delivery(1000, 5, False, value)
