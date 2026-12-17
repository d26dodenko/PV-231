import json
import random
from decimal import Decimal

from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import JsonResponse, HttpResponseBadRequest
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from apps.bots.models import RoomSeat
from apps.casino_core.models import Game, GameSession, Transaction
from apps.casino_core.services.ledger import apply_bet, apply_win

from .forms import SlotBetForm, RouletteBetForm
from .slot_bonus_config import (
    PAYLINES_20,
    SYMBOL_LABELS,
    PAYTABLE,
    BASE_SYMBOL_WEIGHTS,
    FREE_SPINS_SYMBOL_WEIGHTS,
    FREE_SPINS_AWARD,
    SCATTER_REELS,
)
from .services.blackjack_room import advance_blackjack, player_action, snapshot_for_ui


FRUITS_SYMBOLS = [
    ("CHERRY", Decimal("30.0")),
    ("LEMON", Decimal("30.0")),
    ("ORANGE", Decimal("12.5")),
    ("PLUM", Decimal("12.5")),
    ("WATERMELON", Decimal("8.0")),
    ("BAR", Decimal("5.0")),
    ("SEVEN", Decimal("2.0")),
]

FRUITS_PAYOUTS = {
    "CHERRY": Decimal("2"),
    "LEMON": Decimal("2"),
    "ORANGE": Decimal("3"),
    "PLUM": Decimal("3"),
    "WATERMELON": Decimal("5"),
    "SEVEN": Decimal("1000"),
}

FRUITS_LABELS = {
    "CHERRY": "Вишня",
    "LEMON": "Лимон",
    "ORANGE": "Апельсин",
    "PLUM": "Слива",
    "WATERMELON": "Арбуз",
    "BAR": "BAR",
    "SEVEN": "7",
}

ROULETTE_RED = {
    1, 3, 5, 7, 9, 12, 14, 16, 18,
    19, 21, 23, 25, 27, 30, 32, 34, 36
}


def _json_safe(value):
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, list):
        return [_json_safe(v) for v in value]
    if isinstance(value, dict):
        return {k: _json_safe(v) for k, v in value.items()}
    return value


def _room_seats(room):
    return list(
        RoomSeat.objects.filter(room=room).select_related("player", "player__user").order_by("seat_no")
    )


def _claim_seat(room, player_profile):
    now = timezone.now()
    with transaction.atomic():
        RoomSeat.objects.select_for_update().filter(player=player_profile).update(
            player=None, is_bot=False, bot_remaining=0, last_action_at=now
        )

        existing = RoomSeat.objects.select_for_update().filter(room=room, player=player_profile).first()
        if existing:
            existing.is_bot = False
            existing.bot_remaining = 0
            existing.last_action_at = now
            existing.save(update_fields=["is_bot", "bot_remaining", "last_action_at"])
            return existing

        empty = RoomSeat.objects.select_for_update().filter(room=room, player=None).order_by("seat_no").first()
        if empty:
            empty.player = player_profile
            empty.is_bot = False
            empty.bot_remaining = 0
            empty.last_action_at = now
            empty.save(update_fields=["player", "is_bot", "bot_remaining", "last_action_at"])
            return empty

        bot = RoomSeat.objects.select_for_update().filter(room=room, is_bot=True).exclude(player=None).order_by("joined_at").first()
        if bot:
            bot.player = player_profile
            bot.is_bot = False
            bot.bot_remaining = 0
            bot.last_action_at = now
            bot.save(update_fields=["player", "is_bot", "bot_remaining", "last_action_at"])
            return bot

        return None


def _leave_seat(room, player_profile):
    now = timezone.now()
    RoomSeat.objects.filter(room=room, player=player_profile).update(
        player=None, is_bot=False, bot_remaining=0, last_action_at=now
    )


def _spin_fruits_3():
    choices = [s for s, _ in FRUITS_SYMBOLS]
    weights = [float(w) for _, w in FRUITS_SYMBOLS]
    return random.choices(choices, weights=weights, k=3)


@login_required
@require_http_methods(["GET", "POST"])
def slot_fruits(request):
    player = getattr(request.user, "player_profile", None)
    if player is None:
        return render(request, "games/slot_fruits.html", {"error": "Вы вошли не как игрок."})

    game = Game.objects.get(title="Fruits Classic")

    result = None
    form = SlotBetForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        bet = form.cleaned_data["bet"]
        is_free = getattr(player, "free_spins_fruits", 0) > 0

        session = GameSession.objects.create(player=player, game=game, start_balance=player.balance)

        symbols = _spin_fruits_3()
        win_amount = Decimal("0")
        free_spins_awarded = 0

        if symbols[0] == symbols[1] == symbols[2]:
            if symbols[0] == "BAR":
                free_spins_awarded = 10
            elif symbols[0] in FRUITS_PAYOUTS:
                win_amount = (bet * FRUITS_PAYOUTS[symbols[0]]).quantize(Decimal("0.01"))

        if is_free:
            player.free_spins_fruits -= 1
            player.save(update_fields=["free_spins_fruits"])
            Transaction.objects.create(
                player=player,
                transaction_type=Transaction.TxType.BET,
                amount=Decimal("0"),
                game=game,
                session=session,
                meta={"free_spin": True, "nominal_bet": str(bet)},
            )
        else:
            apply_bet(player=player, game=game, amount=bet, meta={"free_spin": False}, session=session)

        if free_spins_awarded:
            player.free_spins_fruits += free_spins_awarded
            player.save(update_fields=["free_spins_fruits"])

        if win_amount > 0:
            apply_win(player=player, game=game, amount=win_amount, meta={"symbol": symbols[0]}, session=session)

        session.end_balance = player.balance
        session.ended_at = timezone.now()
        session.duration_seconds = 0
        session.save(update_fields=["end_balance", "ended_at", "duration_seconds"])

        multiplier = None
        if symbols[0] == symbols[1] == symbols[2] and symbols[0] in FRUITS_PAYOUTS:
            multiplier = str(FRUITS_PAYOUTS[symbols[0]])

        result = {
            "symbols": [FRUITS_LABELS[s] for s in symbols],
            "win_amount": win_amount.quantize(Decimal("0.01")),
            "multiplier": multiplier,
            "free_spins_awarded": free_spins_awarded,
            "is_free": is_free,
            "free_spins_left": player.free_spins_fruits,
        }

    return render(request, "games/slot_fruits.html", {"player": player, "form": form, "result": result})


def _choices_from_weights(weights):
    symbols = list(weights.keys())
    w = [float(weights[s]) for s in symbols]
    return symbols, w


def _spin_grid(is_free):
    grid = [[None, None, None] for _ in range(5)]
    if is_free:
        symbols, w = _choices_from_weights(FREE_SPINS_SYMBOL_WEIGHTS)
        for r in range(5):
            for row in range(3):
                grid[r][row] = random.choices(symbols, weights=w, k=1)[0]
        return grid

    base_symbols, base_w = _choices_from_weights(BASE_SYMBOL_WEIGHTS)
    for r in range(5):
        for row in range(3):
            s = random.choices(base_symbols, weights=base_w, k=1)[0]
            if s == "SCATTER" and r not in SCATTER_REELS:
                non_scatter = [x for x in base_symbols if x != "SCATTER"]
                non_scatter_w = [float(BASE_SYMBOL_WEIGHTS[x]) for x in non_scatter]
                s = random.choices(non_scatter, weights=non_scatter_w, k=1)[0]
            grid[r][row] = s
    return grid


def _scatter_triggered(grid):
    for r in SCATTER_REELS:
        if "SCATTER" not in grid[r]:
            return False
    return True


def _line_payout(line_symbols, bet):
    if any(s == "SCATTER" for s in line_symbols[:3]):
        return Decimal("0"), None, 0

    base = None
    for s in line_symbols:
        if s != "WILD":
            base = s
            break
    if base is None:
        base = "WILD"

    count = 0
    for s in line_symbols:
        if s == base or s == "WILD":
            count += 1
        else:
            break

    if count < 3:
        return Decimal("0"), None, 0

    mult = PAYTABLE.get(base, {}).get(count, Decimal("0"))
    if mult <= 0:
        return Decimal("0"), None, 0

    win = (bet * mult).quantize(Decimal("0.01"))
    return win, base, count


@login_required
@require_http_methods(["GET", "POST"])
def slot_bonus(request):
    player = getattr(request.user, "player_profile", None)
    if player is None:
        return render(request, "games/slot_bonus.html", {"error": "Вы вошли не как игрок."})

    game = Game.objects.get(title="Bonus Storm")

    form = SlotBetForm(request.POST or None)
    result = None

    if request.method == "POST" and form.is_valid():
        bet = form.cleaned_data["bet"]
        is_free = getattr(player, "free_spins_bonus", 0) > 0

        session = GameSession.objects.create(player=player, game=game, start_balance=player.balance)

        grid = _spin_grid(is_free=is_free)

        if is_free:
            player.free_spins_bonus -= 1
            player.save(update_fields=["free_spins_bonus"])
            Transaction.objects.create(
                player=player,
                transaction_type=Transaction.TxType.BET,
                amount=Decimal("0"),
                game=game,
                session=session,
                meta={"free_spin": True, "nominal_bet": str(bet)},
            )
        else:
            apply_bet(player=player, game=game, amount=bet, meta={"free_spin": False}, session=session)

        fs_awarded = 0
        if (not is_free) and _scatter_triggered(grid):
            fs_awarded = FREE_SPINS_AWARD
            player.free_spins_bonus += fs_awarded
            player.save(update_fields=["free_spins_bonus"])

        total_win = Decimal("0")
        line_wins = []

        for idx, payline in enumerate(PAYLINES_20, start=1):
            symbols_on_line = [grid[reel][row] for reel, row in enumerate(payline)]
            win, base, count = _line_payout(symbols_on_line, bet)
            if win > 0:
                total_win += win
                line_wins.append({"line": idx, "symbol": base, "count": count, "win": win})

        total_win = total_win.quantize(Decimal("0.01"))
        if total_win > 0:
            apply_win(
                player=player,
                game=game,
                amount=total_win,
                meta=_json_safe({"lines": line_wins}),
                session=session,
            )

        session.end_balance = player.balance
        session.ended_at = timezone.now()
        session.duration_seconds = 0
        session.save(update_fields=["end_balance", "ended_at", "duration_seconds"])

        result = {
            "grid_labels": [[SYMBOL_LABELS[s] for s in col] for col in grid],
            "is_free": is_free,
            "free_spins_left": player.free_spins_bonus,
            "fs_awarded": fs_awarded,
            "total_win": total_win,
            "line_wins": [
                {"line": w["line"], "symbol": w["symbol"], "count": w["count"], "win": str(w["win"])}
                for w in line_wins
            ],
        }

    return render(request, "games/slot_bonus.html", {
        "player": player,
        "form": form,
        "result": result,
        "paylines": PAYLINES_20,
        "symbol_labels": SYMBOL_LABELS,
    })


def _roulette_color(n: int):
    if n == 0:
        return "GREEN"
    return "RED" if n in ROULETTE_RED else "BLACK"


@login_required
@require_http_methods(["GET", "POST"])
def roulette(request):
    player = getattr(request.user, "player_profile", None)
    if player is None:
        return render(request, "games/roulette.html", {"error": "Вы вошли не как игрок."})

    seat = _claim_seat(RoomSeat.Room.ROULETTE, player)
    if seat is None:
        return render(request, "games/roulette.html", {"error": "Рулетка занята: нет свободных мест и нет ботов для вытеснения."})

    if request.method == "POST":
        action = (request.POST.get("action") or "").strip()
        if action == "leave":
            _leave_seat(RoomSeat.Room.ROULETTE, player)
            return render(request, "games/roulette.html", {"player": player, "left": True})

        if action == "save":
            form = RouletteBetForm(request.POST)
            if form.is_valid():
                request.session["roulette_bet"] = str(form.cleaned_data["bet"])
                request.session["roulette_bet_on"] = form.cleaned_data["bet_on"]
                request.session.modified = True

    bet = request.session.get("roulette_bet") or "2.00"
    bet_on = request.session.get("roulette_bet_on") or "RED"
    form = RouletteBetForm(initial={"bet": bet, "bet_on": bet_on})

    return render(request, "games/roulette.html", {
        "player": player,
        "seat_no": seat.seat_no,
        "seats": _room_seats(RoomSeat.Room.ROULETTE),
        "form": form,
    })


@login_required
@require_http_methods(["POST"])
def roulette_spin(request):
    player = getattr(request.user, "player_profile", None)
    if player is None:
        return HttpResponseBadRequest("not player")

    seat = _claim_seat(RoomSeat.Room.ROULETTE, player)
    if seat is None:
        return JsonResponse({"ok": False, "error": "no_seat"})

    bet_str = request.session.get("roulette_bet") or "2.00"
    bet_on = request.session.get("roulette_bet_on") or "RED"

    try:
        bet = Decimal(bet_str).quantize(Decimal("0.01"))
        if bet < Decimal("2"):
            raise ValueError()
    except Exception:
        return JsonResponse({"ok": False, "error": "bad_bet"})

    game = Game.objects.get(title="Roulette")
    session = GameSession.objects.create(player=player, game=game, start_balance=player.balance)

    apply_bet(player=player, game=game, amount=bet, meta={"bet_on": bet_on, "seat": seat.seat_no}, session=session)

    number = random.randint(0, 36)
    color = _roulette_color(number)

    win_amount = Decimal("0")
    multiplier = Decimal("0")
    is_win = False

    if bet_on == "ZERO":
        if number == 0:
            multiplier = Decimal("36")
            win_amount = (bet * multiplier).quantize(Decimal("0.01"))
            is_win = True
    elif bet_on == "RED":
        if number != 0 and color == "RED":
            multiplier = Decimal("2")
            win_amount = (bet * multiplier).quantize(Decimal("0.01"))
            is_win = True
    elif bet_on == "BLACK":
        if number != 0 and color == "BLACK":
            multiplier = Decimal("2")
            win_amount = (bet * multiplier).quantize(Decimal("0.01"))
            is_win = True

    if is_win and win_amount > 0:
        apply_win(
            player=player,
            game=game,
            amount=win_amount,
            meta=_json_safe({"bet_on": bet_on, "outcome_number": number, "outcome_color": color, "multiplier": multiplier, "seat": seat.seat_no}),
            session=session,
        )

    session.end_balance = player.balance
    session.ended_at = timezone.now()
    session.duration_seconds = 0
    session.save(update_fields=["end_balance", "ended_at", "duration_seconds"])

    return JsonResponse({
        "ok": True,
        "result": {
            "bet": str(bet),
            "bet_on": bet_on,
            "number": number,
            "color": color,
            "is_win": is_win,
            "multiplier": str(multiplier) if is_win else None,
            "win_amount": str(win_amount.quantize(Decimal("0.01"))),
            "balance": str(player.balance),
        }
    })


@login_required
@require_http_methods(["GET"])
def blackjack(request):
    player = getattr(request.user, "player_profile", None)
    if player is None:
        return render(request, "games/blackjack.html", {"error": "Вы вошли не как игрок."})

    seat = _claim_seat(RoomSeat.Room.BLACKJACK, player)
    if seat is None:
        return render(request, "games/blackjack.html", {"error": "Blackjack занят: нет свободных мест и нет ботов для вытеснения."})

    return render(request, "games/blackjack.html", {"player": player, "seat_no": seat.seat_no})


@login_required
@require_http_methods(["GET"])
def blackjack_state(request):
    player = getattr(request.user, "player_profile", None)
    if player is None:
        return JsonResponse({"ok": False, "error": "not_player"})

    _claim_seat(RoomSeat.Room.BLACKJACK, player)

    advance_blackjack()
    snap = snapshot_for_ui(player)

    return JsonResponse({"ok": True, "state": snap})


@login_required
@require_http_methods(["POST"])
def blackjack_action(request):
    player = getattr(request.user, "player_profile", None)
    if player is None:
        return JsonResponse({"ok": False, "error": "not_player"})

    try:
        payload = json.loads(request.body.decode("utf-8"))
    except Exception:
        payload = {}

    action = (payload.get("action") or "").strip().upper()
    if action not in ("HIT", "STAND"):
        return JsonResponse({"ok": False, "error": "bad_action"})

    player_action(player, action)
    advance_blackjack()
    snap = snapshot_for_ui(player)
    return JsonResponse({"ok": True, "state": snap})
