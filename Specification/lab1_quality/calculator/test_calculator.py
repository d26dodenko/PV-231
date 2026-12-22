import pytest
from calculator import add, divide, calculate_discount

def test_add_positive():
    assert add(2, 3) == 5

def test_add_negative():
    assert add(-2, 3) == 1

def test_divide():
    assert divide(10, 2) == 5

def test_divide_by_zero():
    with pytest.raises(ValueError):
        divide(10, 0)

def test_discount_zero():
    assert calculate_discount(100, 0) == 100

def test_discount_fifty():
    assert calculate_discount(100, 50) == 50

def test_discount_hundred():
    assert calculate_discount(100, 100) == 0

@pytest.mark.parametrize("price,percent", [(-1, 10), (100, -1), (100, 101)])
def test_invalid_discount(price, percent):
    with pytest.raises(ValueError):
        calculate_discount(price, percent)
