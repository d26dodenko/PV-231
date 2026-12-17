from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseBadRequest
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from apps.casino_core.models import Transaction
from apps.casino_core.services.ledger import apply_deposit, apply_withdraw


def _is_admin(user) -> bool:
    if getattr(user, "is_superuser", False) or getattr(user, "is_staff", False):
        return True
    role = getattr(user, "role", "")
    return str(role).upper() == "ADMIN"


def _parse_amount(s: str):
    try:
        x = Decimal(str(s).replace(",", "."))
    except (InvalidOperation, TypeError):
        return None
    return x


@login_required
def lobby(request):
    player = getattr(request.user, "player_profile", None)
    is_admin = _is_admin(request.user)
    return render(request, "casino_core/lobby.html", {"player": player, "is_admin": is_admin})


@login_required
@require_POST
def wallet_deposit(request):
    player = getattr(request.user, "player_profile", None)
    if not player:
        return HttpResponseBadRequest("player only")

    amount = _parse_amount(request.POST.get("amount"))
    promo = (request.POST.get("promo") or "").strip()
    method = (request.POST.get("method") or "").strip().lower()

    if amount is None or amount <= 0:
        messages.error(request, "Некорректная сумма депозита")
        return redirect("casino:lobby")

    if method not in {"sber", "usdt", "eth"}:
        messages.error(request, "Выберите способ оплаты")
        return redirect("casino:lobby")

    credited = amount.quantize(Decimal("0.01"))
    bonus = Decimal("0.00")
    promo_applied = False

    if promo and promo.upper() == "LUDOMAN":
        has_prev_deposit = Transaction.objects.filter(
            player=player,
            transaction_type=Transaction.TxType.DEPOSIT,
        ).exists()

        if not has_prev_deposit:
            bonus = (credited * Decimal("0.25")).quantize(Decimal("0.01"))
            credited = (credited + bonus).quantize(Decimal("0.01"))
            promo_applied = True
        else:
            messages.info(request, "Промокод LUDOMAN действует только на первый депозит")

    apply_deposit(
        player=player,
        amount=credited,
        meta={
            "method": method,
            "promo": promo,
            "promo_applied": promo_applied,
            "original_amount": str(amount),
            "bonus_amount": str(bonus),
        },
    )

    if promo_applied:
        messages.success(request, f"Депозит выполнен: +{credited} (бонус {bonus} по промокоду LUDOMAN)")
    else:
        messages.success(request, f"Депозит выполнен: +{credited}")

    return redirect("casino:lobby")


@login_required
@require_POST
def wallet_withdraw(request):
    player = getattr(request.user, "player_profile", None)
    if not player:
        return HttpResponseBadRequest("player only")

    amount = _parse_amount(request.POST.get("amount"))
    if amount is None or amount <= 0:
        messages.error(request, "Некорректная сумма вывода")
        return redirect("casino:lobby")

    try:
        apply_withdraw(player=player, amount=amount, meta={"source": "player"})
    except ValueError:
        messages.error(request, "Сумма вывода должна быть <= балансу")
        return redirect("casino:lobby")

    messages.success(request, f"Вывод выполнен: -{amount}")
    return redirect("casino:lobby")
