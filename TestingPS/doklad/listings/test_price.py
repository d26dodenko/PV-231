import pytest


def calculate_price(price, discount):
    return price * (100 - discount) / 100


@pytest.mark.parametrize(
    "price, discount, expected",
    [
        (1000, 0, 1000),
        (1000, 10, 900),
        (1000, 100, 0)
    ]
)
def test_calculate_price(price, discount, expected):
    assert calculate_price(price, discount) == expected
