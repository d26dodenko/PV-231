from decimal import Decimal

from django.contrib.auth.decorators import login_required
from django.http import HttpResponseBadRequest, HttpResponseForbidden

from apps.accounts.models import PlayerProfile
from apps.casino_core.models import Game, Transaction

from .admin_stats import make_pdf_response, make_json_response, fmt_money, _sum


def _is_admin(user) -> bool:
    if getattr(user, "is_superuser", False) or getattr(user, "is_staff", False):
        return True
    role = getattr(user, "role", "")
    return str(role).upper() == "ADMIN"


@login_required
def admin_dashboard(request):
    if not _is_admin(request.user):
        return HttpResponseForbidden("Admins only")
    from django.shortcuts import render
    return render(request, "casino_core/admin_dashboard.html", {})


def _players_report():
    columns = ["Player", "Balance", "Deposits", "Withdrawals", "Dep-Withdraw", "Bets", "Wins", "Game Net"]
    rows = []
    for p in PlayerProfile.objects.order_by("id"):
        deposits = _sum(Transaction.objects.filter(player=p, transaction_type=Transaction.TxType.DEPOSIT))
        withdrawals = _sum(Transaction.objects.filter(player=p, transaction_type=Transaction.TxType.WITHDRAW))
        dep_net = (deposits - withdrawals).quantize(Decimal("0.01"))

        bets = _sum(Transaction.objects.filter(player=p, transaction_type=Transaction.TxType.BET))
        wins = _sum(Transaction.objects.filter(player=p, transaction_type=Transaction.TxType.WIN))
        game_net = (wins - bets).quantize(Decimal("0.01"))

        rows.append([
            p.username,
            fmt_money(p.balance),
            fmt_money(deposits),
            fmt_money(withdrawals),
            fmt_money(dep_net),
            fmt_money(bets),
            fmt_money(wins),
            fmt_money(game_net),
        ])
    return "Players statistics", columns, rows


def _games_report():
    columns = ["Game", "Bets", "Wins", "Net (Wins-Bets)"]
    rows = []

    games_qs = Game.objects.exclude(title__iexact="European Roulette").order_by("id")

    for g in games_qs:
        bets = _sum(Transaction.objects.filter(game=g, transaction_type=Transaction.TxType.BET))
        wins = _sum(Transaction.objects.filter(game=g, transaction_type=Transaction.TxType.WIN))
        net = (wins - bets).quantize(Decimal("0.01"))
        rows.append([g.title, fmt_money(bets), fmt_money(wins), fmt_money(net)])

    return "Games statistics", columns, rows


def _transactions_report():
    columns = ["ID", "Player", "Type", "Amount", "Game", "Session"]
    rows = []
    qs = Transaction.objects.select_related("player", "game").order_by("-id")[:500]
    for tx in qs:
        rows.append([
            str(tx.id),
            getattr(tx.player, "username", "-") if tx.player_id else "-",
            str(tx.transaction_type),
            fmt_money(tx.amount),
            getattr(tx.game, "title", "-") if tx.game_id else "-",
            str(tx.session_id) if tx.session_id else "-",
        ])
    return "Last 500 transactions", columns, rows


@login_required
def admin_export(request, kind: str, fmt: str):
    if not _is_admin(request.user):
        return HttpResponseForbidden("Admins only")

    kind = (kind or "").lower()
    fmt = (fmt or "").lower()

    if kind == "players":
        title, columns, rows = _players_report()
        base = "players_report"
    elif kind == "games":
        title, columns, rows = _games_report()
        base = "games_report"
    elif kind == "transactions":
        title, columns, rows = _transactions_report()
        base = "transactions_report"
    else:
        return HttpResponseBadRequest("Unknown report kind")

    if fmt == "pdf":
        return make_pdf_response(f"{base}.pdf", title, columns, rows)
    if fmt == "json":
        return make_json_response(f"{base}.json", title, columns, rows)

    return HttpResponseBadRequest("Unknown format")
