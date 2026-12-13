from decimal import Decimal

import pytest

from .rental import calculate_rental_cost


@pytest.mark.parametrize(
    "days, rate, age, premium, expected",
    [
        pytest.param(3, 2000, 30, False, "6500.00", id="TC-01"),
        pytest.param(1, 2000, 21, False, "2500.00", id="TC-02"),
        pytest.param(6, 2000, 30, False, "12500.00", id="TC-03"),
        pytest.param(7, 2000, 30, False, "13100.00", id="TC-04"),
        pytest.param(8, 2000, 30, False, "14400.00", id="TC-05"),
        pytest.param(3, 2000, 30, True, "6200.00", id="TC-06"),
        pytest.param(7, 2000, 30, True, "12400.00", id="TC-07"),
        pytest.param(1, 14999, 30, False, "15499.00", id="TC-08"),
        pytest.param(1, 15000, 30, False, "15000.00", id="TC-09"),
        pytest.param(1, 15001, 30, False, "15001.00", id="TC-10"),
        pytest.param(10, 1500, 30, True, "12750.00", id="TC-11"),
        pytest.param(1, 1, 30, True, "500.95", id="TC-12"),
    ],
)
def test_cost(days, rate, age, premium, expected):
    result = calculate_rental_cost(days, rate, age, premium)
    assert result == Decimal(expected)


@pytest.mark.parametrize(
    "days, rate, age, premium, error, message",
    [
        pytest.param(0, 2000, 30, False, ValueError, "days", id="TC-13"),
        pytest.param(-1, 2000, 30, False, ValueError, "days", id="TC-14"),
        pytest.param(3, 0, 30, False, ValueError, "daily_rate", id="TC-15"),
        pytest.param(3, 2000, 20, False, ValueError, "driver", id="TC-16"),
        pytest.param(1.5, 2000, 30, False, TypeError, "days", id="TC-17"),
        pytest.param(3, 2000, 30, "False", TypeError, "is_premium", id="TC-18"),
    ],
)
def test_invalid_input(days, rate, age, premium, error, message):
    with pytest.raises(error, match=message):
        calculate_rental_cost(days, rate, age, premium)


def test_large_rate():
    result = calculate_rental_cost(1, 10**26, 21, False)
    assert result == Decimal("100000000000000000000000000.00")
    assert result.as_tuple().exponent == -2
