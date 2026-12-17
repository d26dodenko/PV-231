from decimal import Decimal

import pytest
from django.urls import reverse

from apps.casino_core.models import GameSession, Transaction
from apps.casino_core.services import ledger


def test_login_logout_releases_seat(client, player, roulette_table):
    login = reverse("accounts:login")
    assert client.post(login, {"username": player.username, "password": "wrong"}).status_code == 200
    assert "_auth_user_id" not in client.session
    response = client.post(login, {"username": player.username, "password": "Lab3-local-472!"})
    assert response.url == reverse("casino:lobby")
    assert client.get(login).url == reverse("casino:lobby")
    assert client.get(reverse("games:roulette")).status_code == 200
    _, seat = roulette_table
    seat.refresh_from_db()
    assert seat.player == player
    assert client.get(reverse("accounts:logout")).url == login
    assert "_auth_user_id" not in client.session
    seat.refresh_from_db()
    assert seat.player is None


def test_spin_writes_debit_payout_and_updated_balance(client, player, roulette_table):
    client.force_login(player.user)
    client.post(reverse("games:roulette"), {"action": "save", "bet": "5.00", "bet_on": "RED"})
    response = client.post(reverse("games:roulette_spin"))
    assert response.status_code == 200
    assert response.json()["result"]["win_amount"] == "10.00"
    player.refresh_from_db()
    assert player.balance == Decimal("105.00")
    session = GameSession.objects.get(player=player)
    assert session.ended_at is not None
    assert list(Transaction.objects.filter(session=session).order_by("id").values_list(
        "transaction_type", "amount"
    )) == [(Transaction.TxType.BET, Decimal("5.00")), (Transaction.TxType.WIN, Decimal("10.00"))]


def test_deposit_and_withdraw_record_exact_amounts(player):
    deposit = ledger.apply_deposit(player=player, amount=Decimal("10.239"), meta={"rate": Decimal("1.2")})
    withdrawal = ledger.apply_withdraw(player=player, amount=Decimal("5.00"))
    player.refresh_from_db()
    assert player.balance == Decimal("105.23")
    assert (deposit.transaction_type, deposit.amount, deposit.meta) == (
        Transaction.TxType.DEPOSIT, Decimal("10.23"), {"rate": "1.2"}
    )
    assert (withdrawal.transaction_type, withdrawal.amount) == (Transaction.TxType.WITHDRAW, Decimal("5.00"))


@pytest.mark.parametrize("operation", [ledger.apply_deposit, ledger.apply_withdraw])
def test_wallet_rejects_zero_without_transaction(player, operation):
    with pytest.raises(ValueError, match="must be > 0"):
        operation(player=player, amount=Decimal("0"))
    assert not Transaction.objects.filter(player=player).exists()


@pytest.mark.parametrize("operation", [ledger.apply_bet, ledger.apply_win])
def test_game_rejects_negative_amount(player, roulette_table, operation):
    game, _ = roulette_table
    with pytest.raises(ValueError, match="must be >= 0"):
        operation(player=player, game=game, amount=Decimal("-1"))
    assert not Transaction.objects.filter(player=player).exists()


@pytest.mark.parametrize("operation", [ledger.apply_bet, ledger.apply_withdraw])
def test_insufficient_funds_do_not_touch_ledger(player, roulette_table, operation):
    game, _ = roulette_table
    with pytest.raises(ValueError, match="Insufficient funds"):
        operation(player=player, game=game, amount=Decimal("100.01"))
    player.refresh_from_db()
    assert player.balance == Decimal("100.00")
    assert not Transaction.objects.filter(player=player).exists()
