from __future__ import annotations

from decimal import Decimal, ROUND_DOWN
from typing import Any

from django.db import transaction
from django.utils import timezone

from apps.accounts.models import PlayerProfile
from apps.casino_core.models import Transaction


def _q2(x: Decimal) -> Decimal:
    return Decimal(x).quantize(Decimal("0.01"), rounding=ROUND_DOWN)


def _json_safe(v: Any) -> Any:
    if isinstance(v, Decimal):
        return str(v)
    if isinstance(v, list):
        return [_json_safe(i) for i in v]
    if isinstance(v, dict):
        return {k: _json_safe(val) for k, val in v.items()}
    return v


def _add_totals_if_exist(player: PlayerProfile, deposit_add: Decimal = Decimal("0"), withdraw_add: Decimal = Decimal("0")) -> None:
    changed = []
    if deposit_add and hasattr(player, "total_deposit"):
        player.total_deposit = _q2(Decimal(player.total_deposit) + deposit_add)
        changed.append("total_deposit")
    if withdraw_add and hasattr(player, "total_withdraw"):
        player.total_withdraw = _q2(Decimal(player.total_withdraw) + withdraw_add)
        changed.append("total_withdraw")
    if changed:
        player.save(update_fields=changed)


def apply_deposit(*, player: PlayerProfile, amount: Decimal, meta: dict | None = None, game=None, session=None) -> Transaction:
    amount = _q2(amount)
    if amount <= 0:
        raise ValueError("Deposit amount must be > 0")

    meta = meta or {}
    meta = _json_safe(meta)

    with transaction.atomic():
        p = PlayerProfile.objects.select_for_update().get(pk=player.pk)
        p.balance = _q2(Decimal(p.balance) + amount)
        p.save(update_fields=["balance"])
        _add_totals_if_exist(p, deposit_add=amount)

        tx = Transaction.objects.create(
            player=p,
            transaction_type=Transaction.TxType.DEPOSIT,
            amount=amount,
            game=game,
            session=session,
            meta=meta,
        )
        return tx


def apply_withdraw(*, player: PlayerProfile, amount: Decimal, meta: dict | None = None, game=None, session=None) -> Transaction:
    amount = _q2(amount)
    if amount <= 0:
        raise ValueError("Withdraw amount must be > 0")

    meta = meta or {}
    meta = _json_safe(meta)

    with transaction.atomic():
        p = PlayerProfile.objects.select_for_update().get(pk=player.pk)
        if Decimal(p.balance) < amount:
            raise ValueError("Insufficient funds")

        p.balance = _q2(Decimal(p.balance) - amount)
        p.save(update_fields=["balance"])
        _add_totals_if_exist(p, withdraw_add=amount)

        tx = Transaction.objects.create(
            player=p,
            transaction_type=Transaction.TxType.WITHDRAW,
            amount=amount,
            game=game,
            session=session,
            meta=meta,
        )
        return tx


def apply_bet(*, player: PlayerProfile, game, amount: Decimal, meta: dict | None = None, session=None) -> Transaction:
    amount = _q2(amount)
    if amount < 0:
        raise ValueError("Bet amount must be >= 0")

    meta = meta or {}
    meta = _json_safe(meta)

    with transaction.atomic():
        p = PlayerProfile.objects.select_for_update().get(pk=player.pk)

        if amount > 0:
            if Decimal(p.balance) < amount:
                raise ValueError("Insufficient funds")
            p.balance = _q2(Decimal(p.balance) - amount)
            p.save(update_fields=["balance"])

        tx = Transaction.objects.create(
            player=p,
            transaction_type=Transaction.TxType.BET,
            amount=amount,
            game=game,
            session=session,
            meta=meta,
        )
        return tx


def apply_win(*, player: PlayerProfile, game, amount: Decimal, meta: dict | None = None, session=None) -> Transaction:
    amount = _q2(amount)
    if amount < 0:
        raise ValueError("Win amount must be >= 0")

    meta = meta or {}
    meta = _json_safe(meta)

    with transaction.atomic():
        p = PlayerProfile.objects.select_for_update().get(pk=player.pk)
        if amount > 0:
            p.balance = _q2(Decimal(p.balance) + amount)
            p.save(update_fields=["balance"])

        tx = Transaction.objects.create(
            player=p,
            transaction_type=Transaction.TxType.WIN,
            amount=amount,
            game=game,
            session=session,
            meta=meta,
        )
        return tx
