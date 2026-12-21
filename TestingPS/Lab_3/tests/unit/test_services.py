"""Модульные тесты бизнес-логики shop/services.py."""

import pytest

from shop.services import (
    cart_total,
    discount_for,
    format_price,
    payable_total,
    search_products,
    validate_quantity,
)


@pytest.mark.parametrize(
    ("kopecks", "expected"),
    [(0, "0 ₽"), (59000, "590 ₽"), (123456700, "1\u00a0234\u00a0567 ₽")],
)
def test_format_price(kopecks, expected):
    assert format_price(kopecks) == expected


@pytest.mark.parametrize("value", [-1, True, "100", 10.5, None])
def test_format_price_invalid(value):
    with pytest.raises(ValueError):
        format_price(value)


@pytest.mark.parametrize("value", [1, 5, 10])
def test_validate_quantity_valid(value):
    assert validate_quantity(value) == value


@pytest.mark.parametrize("value", [0, -1, 11, True, "2", 1.5, None])
def test_validate_quantity_invalid(value):
    with pytest.raises(ValueError):
        validate_quantity(value)


def test_cart_total_empty():
    assert cart_total({}, {1: 59000}) == 0


def test_cart_total_multiple_items():
    assert cart_total({1: 2, 4: 1}, {1: 59000, 4: 89000}) == 207000


def test_cart_total_unknown_product():
    with pytest.raises(KeyError, match="99"):
        cart_total({99: 1}, {1: 59000})


def test_cart_total_invalid_quantity():
    with pytest.raises(ValueError):
        cart_total({1: 11}, {1: 59000})


def test_discount_without_code():
    assert discount_for(89000, None) == 0
    assert discount_for(89000, "") == 0
    assert discount_for(89000, "   ") == 0


def test_discount_book10():
    assert discount_for(89000, "BOOK10") == 8900


def test_discount_is_case_insensitive_and_stripped():
    assert discount_for(89000, " book10 ") == 8900


def test_discount_read15():
    assert discount_for(100000, "READ15") == 15000


def test_discount_unknown_code():
    with pytest.raises(ValueError, match="промокод"):
        discount_for(89000, "SALE50")


@pytest.mark.parametrize("total", [-1, True, 10.5, "100"])
def test_discount_invalid_total(total):
    with pytest.raises(ValueError):
        discount_for(total, "BOOK10")


def test_payable_total_with_promo():
    assert payable_total(89000, "BOOK10") == 80100


def test_payable_total_without_promo():
    assert payable_total(89000) == 89000


PRODUCTS = [
    {"id": 1, "title": "1984", "author": "Джордж Оруэлл", "price": 59000},
    {"id": 2, "title": "Мастер и Маргарита", "author": "Михаил Булгаков", "price": 74000},
    {"id": 4, "title": "Дюна", "author": "Фрэнк Герберт", "price": 89000},
]


@pytest.mark.parametrize("query", [None, "", "   "])
def test_search_empty_query_returns_all(query):
    result = search_products(PRODUCTS, query)
    assert result == PRODUCTS
    assert result is not PRODUCTS


def test_search_by_title_case_insensitive():
    assert [p["id"] for p in search_products(PRODUCTS, "дюна")] == [4]


def test_search_by_author():
    assert [p["id"] for p in search_products(PRODUCTS, "ОРУЭЛЛ")] == [1]


def test_search_no_match():
    assert search_products(PRODUCTS, "нет такой книги") == []
