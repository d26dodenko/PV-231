"""Модульные тесты для storage_pricing.py."""

from decimal import Decimal

import pytest

from storage_pricing import calculate_subscription, main


@pytest.mark.parametrize(
    ("plan", "expected"),
    [
        ("basic", "299.00"),
        ("team", "799.00"),
        ("business", "1990.00"),
    ],
)
def test_base_plans_without_extras(plan, expected):
    assert calculate_subscription(plan, 1, 1) == Decimal(expected)


@pytest.mark.parametrize(
    ("plan", "users", "storage", "expected"),
    [
        ("basic", 4, 100, "419.00"),
        ("basic", 3, 101, "302.00"),
        ("team", 12, 550, "1189.00"),
    ],
)
def test_extra_users_and_storage(plan, users, storage, expected):
    assert calculate_subscription(plan, users, storage) == Decimal(expected)


def test_included_limits_are_not_charged():
    assert calculate_subscription("basic", 3, 100) == Decimal("299.00")


def test_boundary_users_above_limit():
    assert calculate_subscription("basic", 4, 100) == Decimal("419.00")


def test_boundary_storage_above_limit():
    assert calculate_subscription("basic", 3, 101) == Decimal("302.00")


def test_annual_discount_applies_to_extras():
    # (799 + 2*120 + 50*3) * 0.85 = 1189 * 0.85 = 1010.65
    assert calculate_subscription("team", 12, 550, "annual") == Decimal("1010.65")


def test_annual_discount_with_extra_user():
    # (299 + 120) * 0.85 = 356.15
    assert calculate_subscription("basic", 4, 100, "annual") == Decimal("356.15")


def test_rounding_half_up():
    # 299 * 0.85 = 254.15; 254.15 * 0.90 = 228.735 -> 228.74
    assert calculate_subscription("basic", 1, 1, "annual", "START") == Decimal("228.74")


def test_promo_code_start_applies_to_monthly_total():
    assert calculate_subscription("basic", 4, 100, promo_code="START") == Decimal("377.10")


def test_annual_then_promo_discounts_are_sequential():
    # 1189 * 0.85 = 1010.65; 1010.65 * 0.90 = 909.585 -> 909.59
    assert calculate_subscription("team", 12, 550, "annual", "START") == Decimal("909.59")


def test_empty_promo_code_is_ignored():
    assert calculate_subscription("basic", 1, 1, promo_code="") == Decimal("299.00")


def test_none_promo_code_is_ignored():
    assert calculate_subscription("basic", 1, 1, promo_code=None) == Decimal("299.00")


@pytest.mark.parametrize("plan", ["free", "", "BASIC", None])
def test_unknown_plan_raises(plan):
    with pytest.raises(ValueError, match="Неизвестный тариф"):
        calculate_subscription(plan, 1, 1)


@pytest.mark.parametrize("users", [0, -1, 1.5, "2", True, None])
def test_invalid_users_raises(users):
    with pytest.raises(ValueError, match="users"):
        calculate_subscription("basic", users, 1)


@pytest.mark.parametrize("storage", [0, -5, 2.5, "10", True, None])
def test_invalid_storage_raises(storage):
    with pytest.raises(ValueError, match="storage_gb"):
        calculate_subscription("basic", 1, storage)


@pytest.mark.parametrize("billing", ["weekly", "", "ANNUAL", None])
def test_invalid_billing_raises(billing):
    with pytest.raises(ValueError, match="billing"):
        calculate_subscription("basic", 1, 1, billing)


def test_unknown_promo_code_raises():
    with pytest.raises(ValueError, match="промокод"):
        calculate_subscription("basic", 1, 1, promo_code="SALE50")


def test_main_prints_price(monkeypatch, capsys):
    answers = iter(["Team", "12", "550", "annual", "START"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    main()
    assert "Стоимость: 909.59 ₽" in capsys.readouterr().out


def test_main_prints_error_for_bad_number(monkeypatch, capsys):
    answers = iter(["basic", "abc"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    main()
    assert "Ошибка:" in capsys.readouterr().out
