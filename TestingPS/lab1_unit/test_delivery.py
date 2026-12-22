import pytest
from delivery import calculate_delivery_cost

@pytest.mark.parametrize("amount,distance,premium,expected", [
    (5000, 10, False, 0.0),
    (4999.99, 10, False, 500.0),
    (1000, 0, False, 200.0),
    (1000, 5, False, 200.0),
    (1000, 5.01, False, 500.0),
    (1000, 20, False, 500.0),
    (1000, 20.1, False, 503.0),
    (1000, 30, False, 800.0),
    (1000, 10, True, 250.0),
    (5000, 10, True, 0.0),
    (1000, 10, False, 500.0),
])
def test_delivery_cost(amount, distance, premium, expected):
    assert calculate_delivery_cost(amount, distance, premium) == pytest.approx(expected)

@pytest.mark.parametrize("amount,distance", [(-1, 1), (1, -0.1)])
def test_negative_values_raise(amount, distance):
    with pytest.raises(ValueError):
        calculate_delivery_cost(amount, distance, False)
