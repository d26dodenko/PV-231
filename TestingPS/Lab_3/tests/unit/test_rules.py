from decimal import Decimal

import pytest

from apps.casino_core.services.ledger import _json_safe, _q2
from apps.games.forms import RouletteBetForm, SlotBetForm
from apps.games.views import _roulette_color


@pytest.mark.parametrize("bet,color", [("2.00", "RED"), ("100000.00", "ZERO"), ("10.25", "BLACK")])
def test_roulette_accepts_allowed_stakes(bet, color):
    form = RouletteBetForm({"bet": bet, "bet_on": color})
    assert form.is_valid()
    assert form.cleaned_data == {"bet": Decimal(bet), "bet_on": color}


@pytest.mark.parametrize(
    "bet,color,field,code",
    [
        ("1.99", "RED", "bet", "min_value"),
        ("100000.01", "RED", "bet", "max_value"),
        ("10.251", "RED", "bet", "max_decimal_places"),
        ("", "RED", "bet", "required"),
        ("abc", "RED", "bet", "invalid"),
        ("2.00", "BLUE", "bet_on", "invalid_choice"),
    ],
)
def test_roulette_rejects_bad_stakes(bet, color, field, code):
    form = RouletteBetForm({"bet": bet, "bet_on": color})
    assert not form.is_valid()
    assert form.errors.as_data()[field][0].code == code


@pytest.mark.parametrize("bet,valid", [("2.00", True), ("1.99", False)])
def test_slot_bet_lower_limit(bet, valid):
    assert SlotBetForm({"bet": bet}).is_valid() is valid


@pytest.mark.parametrize("number,color", [(0, "GREEN"), (1, "RED"), (2, "BLACK"), (36, "RED")])
def test_roulette_colors(number, color):
    assert _roulette_color(number) == color


@pytest.mark.parametrize("amount,expected", [("12.349", "12.34"), ("-1.239", "-1.23"), ("0", "0.00")])
def test_money_rounding(amount, expected):
    assert _q2(Decimal(amount)) == Decimal(expected)


def test_decimal_metadata_is_json_serializable():
    assert _json_safe({"bets": [Decimal("5.20"), "RED", 1]}) == {"bets": ["5.20", "RED", 1]}
