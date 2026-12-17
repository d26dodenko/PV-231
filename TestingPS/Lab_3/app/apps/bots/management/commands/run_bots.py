import random
import time
from decimal import Decimal, ROUND_DOWN

from django.core.management.base import BaseCommand
from django.contrib.sessions.models import Session
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User, PlayerProfile
from apps.bots.models import RoomSeat
from apps.casino_core.models import Game, GameSession, Transaction
from apps.casino_core.services.ledger import apply_bet, apply_win, apply_withdraw, apply_deposit
from apps.games.slot_bonus_config import (
    PAYLINES_20,
    PAYTABLE,
    BASE_SYMBOL_WEIGHTS,
    FREE_SPINS_SYMBOL_WEIGHTS,
    FREE_SPINS_AWARD,
    SCATTER_REELS,
)
from apps.games.services.blackjack_room import advance_blackjack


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
    "SEVEN": Decimal("100"),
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


def _quant_bet(x: Decimal) -> Decimal:
    v = x.quantize(Decimal("0.01"), rounding=ROUND_DOWN)
    if v < Decimal("0.01"):
        v = Decimal("0.01")
    return v


def _is_user_online(user_id: int) -> bool:
    now = timezone.now()
    qs = Session.objects.filter(expire_date__gt=now)
    for s in qs:
        try:
            data = s.get_decoded()
        except Exception:
            continue
        if str(data.get("_auth_user_id")) == str(user_id):
            return True
    return False


def _spin_fruits():
    choices = [s for s, _ in FRUITS_SYMBOLS]
    weights = [float(w) for _, w in FRUITS_SYMBOLS]
    return random.choices(choices, weights=weights, k=3)


def _choices_from_weights(weights):
    symbols = list(weights.keys())
    w = [float(weights[s]) for s in symbols]
    return symbols, w


def _spin_bonus_grid(is_free):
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


def _bonus_scatter_triggered(grid):
    for r in SCATTER_REELS:
        if "SCATTER" not in grid[r]:
            return False
    return True


def _bonus_line_payout(line_symbols, bet):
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


def _roulette_color(n: int):
    if n == 0:
        return "GREEN"
    return "RED" if n in ROULETTE_RED else "BLACK"


def _ensure_funds(player: PlayerProfile, needed: Decimal):
    if player.balance >= needed:
        return
    add = Decimal(str(random.randint(100, 10000))).quantize(Decimal("0.01"))
    try:
        apply_deposit(player=player, amount=add, meta={"source": "bot_auto_topup"})
    except Exception:
        player.balance = (player.balance + add).quantize(Decimal("0.01"))
        player.save(update_fields=["balance"])


class Command(BaseCommand):
    help = "Run casino bots (continuous simulation)"

    def add_arguments(self, parser):
        parser.add_argument("--tick", type=float, default=0.25)

    def handle(self, *args, **options):
        tick = float(options["tick"])

        games = {
            "slot_fruits": Game.objects.get(title="Fruits Classic"),
            "slot_bonus": Game.objects.get(title="Bonus Storm"),
            "roulette": Game.objects.get(title="Roulette"),
        }

        slot_targets = {"slot_fruits": 3, "slot_bonus": 3}

        state = {}
        next_withdraw_at = {}

        def all_players():
            qs = User.objects.filter(role=User.Role.PLAYER).order_by("id")
            res = []
            for u in qs:
                try:
                    res.append(u.player_profile)
                except Exception:
                    continue
            return res

        def is_assigned(pid: int) -> bool:
            st = state.get(pid)
            return bool(st and st.get("game") and st.get("remaining", 0) > 0)

        def current_slot_counts():
            c = {"slot_fruits": 0, "slot_bonus": 0}
            for pid, st in state.items():
                g = st.get("game")
                if g in c and st.get("remaining", 0) > 0:
                    c[g] += 1
            return c

        def bot_bet_for(p: PlayerProfile) -> Decimal:
            v = _quant_bet(p.balance / Decimal("50"))
            if v < Decimal("2.00"):
                v = Decimal("2.00")
            return v

        def assign_slot_bot(p: PlayerProfile, game_key: str):
            state[p.id] = {"game": game_key, "remaining": 100}

        def clear_assignment(pid: int):
            state[pid] = {"game": None, "remaining": 0}

        def free_bot_seats_if_player_online():
            now = timezone.now()
            online_ids = set()
            for p in all_players():
                if _is_user_online(p.user_id):
                    online_ids.add(p.id)

            RoomSeat.objects.filter(player_id__in=online_ids, is_bot=True).update(
                player=None, is_bot=False, bot_remaining=0, last_action_at=now
            )
            for pid in online_ids:
                if pid in state:
                    clear_assignment(pid)

        def ensure_room_seats_filled():
            players = [p for p in all_players() if not _is_user_online(p.user_id)]

            seated_ids = set(RoomSeat.objects.exclude(player=None).values_list("player_id", flat=True))
            available = [p for p in players if (p.id not in seated_ids) and (not is_assigned(p.id))]

            random.shuffle(available)

            for seat in RoomSeat.objects.filter(room=RoomSeat.Room.ROULETTE, player=None).order_by("seat_no"):
                if not available:
                    break
                p = available.pop()
                seat.player = p
                seat.is_bot = True
                seat.bot_remaining = 5
                seat.last_action_at = timezone.now()
                seat.save(update_fields=["player", "is_bot", "bot_remaining", "last_action_at"])
                state[p.id] = {"game": "roulette", "remaining": 5}

            for seat in RoomSeat.objects.filter(room=RoomSeat.Room.BLACKJACK, player=None).order_by("seat_no"):
                if not available:
                    break
                p = available.pop()
                seat.player = p
                seat.is_bot = True
                seat.bot_remaining = 10
                seat.last_action_at = timezone.now()
                seat.save(update_fields=["player", "is_bot", "bot_remaining", "last_action_at"])
                state[p.id] = {"game": "blackjack", "remaining": 10}

        def ensure_slot_bots_filled():
            counts = current_slot_counts()
            need_fruits = max(0, slot_targets["slot_fruits"] - counts["slot_fruits"])
            need_bonus = max(0, slot_targets["slot_bonus"] - counts["slot_bonus"])

            players = [p for p in all_players() if not _is_user_online(p.user_id)]
            seated_ids = set(RoomSeat.objects.exclude(player=None).values_list("player_id", flat=True))
            free = [p for p in players if (p.id not in seated_ids) and (not is_assigned(p.id))]

            random.shuffle(free)

            for _ in range(need_fruits):
                if not free:
                    break
                assign_slot_bot(free.pop(), "slot_fruits")

            for _ in range(need_bonus):
                if not free:
                    break
                assign_slot_bot(free.pop(), "slot_bonus")

        def step_slot_fruits(p: PlayerProfile, bet: Decimal):
            game = games["slot_fruits"]
            session = GameSession.objects.create(player=p, game=game, start_balance=p.balance)

            symbols = _spin_fruits()
            win_amount = Decimal("0")
            free_spins_awarded = 0
            is_free = getattr(p, "free_spins_fruits", 0) > 0

            if symbols[0] == symbols[1] == symbols[2]:
                if symbols[0] == "BAR":
                    free_spins_awarded = 10
                elif symbols[0] in FRUITS_PAYOUTS:
                    win_amount = (bet * FRUITS_PAYOUTS[symbols[0]]).quantize(Decimal("0.01"))

            if is_free:
                p.free_spins_fruits -= 1
                p.save(update_fields=["free_spins_fruits"])
                Transaction.objects.create(
                    player=p,
                    transaction_type=Transaction.TxType.BET,
                    amount=Decimal("0"),
                    game=game,
                    session=session,
                    meta={"bot": True, "free_spin": True, "nominal_bet": str(bet)},
                )
            else:
                apply_bet(player=p, game=game, amount=bet, meta={"bot": True, "free_spin": False}, session=session)

            if free_spins_awarded:
                p.free_spins_fruits += free_spins_awarded
                p.save(update_fields=["free_spins_fruits"])

            if win_amount > 0:
                apply_win(player=p, game=game, amount=win_amount, meta={"bot": True, "symbol": symbols[0]}, session=session)

            session.end_balance = p.balance
            session.ended_at = timezone.now()
            session.duration_seconds = 0
            session.save(update_fields=["end_balance", "ended_at", "duration_seconds"])

        def step_slot_bonus(p: PlayerProfile, bet: Decimal):
            game = games["slot_bonus"]
            session = GameSession.objects.create(player=p, game=game, start_balance=p.balance)

            is_free = getattr(p, "free_spins_bonus", 0) > 0
            grid = _spin_bonus_grid(is_free=is_free)

            if is_free:
                p.free_spins_bonus -= 1
                p.save(update_fields=["free_spins_bonus"])
                Transaction.objects.create(
                    player=p,
                    transaction_type=Transaction.TxType.BET,
                    amount=Decimal("0"),
                    game=game,
                    session=session,
                    meta={"bot": True, "free_spin": True, "nominal_bet": str(bet)},
                )
            else:
                apply_bet(player=p, game=game, amount=bet, meta={"bot": True, "free_spin": False}, session=session)

            if (not is_free) and _bonus_scatter_triggered(grid):
                p.free_spins_bonus += FREE_SPINS_AWARD
                p.save(update_fields=["free_spins_bonus"])

            total_win = Decimal("0")
            for payline in PAYLINES_20:
                symbols_on_line = [grid[reel][row] for reel, row in enumerate(payline)]
                win, base, count = _bonus_line_payout(symbols_on_line, bet)
                if win > 0:
                    total_win += win

            total_win = total_win.quantize(Decimal("0.01"))
            if total_win > 0:
                apply_win(player=p, game=game, amount=total_win, meta=_json_safe({"bot": True}), session=session)

            session.end_balance = p.balance
            session.ended_at = timezone.now()
            session.duration_seconds = 0
            session.save(update_fields=["end_balance", "ended_at", "duration_seconds"])

        def step_slots_for_simulation():
            players = [p for p in all_players() if not _is_user_online(p.user_id)]
            if not players:
                return
            random.shuffle(players)

            fruits_quota = 6
            bonus_quota = 6
            fruits_done = 0
            bonus_done = 0

            for p in players:
                if fruits_done >= fruits_quota and bonus_done >= bonus_quota:
                    break
                if is_assigned(p.id) and state.get(p.id, {}).get("game") in ("slot_fruits", "slot_bonus"):
                    continue
                with transaction.atomic():
                    pp = PlayerProfile.objects.select_for_update().get(id=p.id)
                    if _is_user_online(pp.user_id):
                        continue
                    bet = bot_bet_for(pp)
                    _ensure_funds(pp, bet)
                    if fruits_done < fruits_quota:
                        step_slot_fruits(pp, bet)
                        fruits_done += 1
                        continue
                    if bonus_done < bonus_quota:
                        step_slot_bonus(pp, bet)
                        bonus_done += 1

        def step_roulette_bot(seat: RoomSeat):
            p = seat.player
            if p is None:
                return
            game = games["roulette"]
            p = PlayerProfile.objects.select_for_update().get(id=p.id)

            bet = bot_bet_for(p)
            _ensure_funds(p, bet)

            bet_on = random.choice(["RED", "BLACK", "ZERO"])

            session = GameSession.objects.create(player=p, game=game, start_balance=p.balance)
            apply_bet(player=p, game=game, amount=bet, meta={"bot": True, "seat": seat.seat_no, "bet_on": bet_on}, session=session)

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
            else:
                if number != 0 and color == "BLACK":
                    multiplier = Decimal("2")
                    win_amount = (bet * multiplier).quantize(Decimal("0.01"))
                    is_win = True

            if is_win and win_amount > 0:
                apply_win(
                    player=p,
                    game=game,
                    amount=win_amount,
                    meta=_json_safe({"bot": True, "seat": seat.seat_no, "bet_on": bet_on, "outcome_number": number, "outcome_color": color, "multiplier": multiplier}),
                    session=session,
                )

            session.end_balance = p.balance
            session.ended_at = timezone.now()
            session.duration_seconds = 0
            session.save(update_fields=["end_balance", "ended_at", "duration_seconds"])

            seat.bot_remaining -= 1
            seat.last_action_at = timezone.now()
            if seat.bot_remaining <= 0:
                clear_assignment(p.id)
                seat.player = None
                seat.is_bot = False
                seat.bot_remaining = 0
                seat.save(update_fields=["player", "is_bot", "bot_remaining", "last_action_at"])
            else:
                seat.save(update_fields=["bot_remaining", "last_action_at"])

        def maybe_withdraw_for_bot(p: PlayerProfile):
            if _is_user_online(p.user_id):
                next_withdraw_at.pop(p.id, None)
                return

            now = timezone.now()
            due = next_withdraw_at.get(p.id)
            if due is None:
                next_withdraw_at[p.id] = now + timezone.timedelta(minutes=3, seconds=random.randint(0, 20))
                return

            if now < due:
                return

            try:
                pp = PlayerProfile.objects.get(id=p.id)
            except Exception:
                next_withdraw_at.pop(p.id, None)
                return

            bal = Decimal(str(pp.balance)).quantize(Decimal("0.01"))
            if bal >= Decimal("1.00"):
                amt = (bal * Decimal("0.50")).quantize(Decimal("0.01"), rounding=ROUND_DOWN)
                if amt > 0:
                    try:
                        apply_withdraw(player=pp, amount=amt, meta={"source": "bot"})
                    except Exception:
                        pass

            next_withdraw_at[p.id] = now + timezone.timedelta(minutes=3, seconds=random.randint(0, 20))

        self.stdout.write(self.style.SUCCESS("Bots started. Stop with CTRL+C."))

        while True:
            players_snapshot = all_players()

            for p in players_snapshot:
                maybe_withdraw_for_bot(p)

            free_bot_seats_if_player_online()
            ensure_room_seats_filled()
            ensure_slot_bots_filled()
            step_slots_for_simulation()

            for pid, st in list(state.items()):
                g = st.get("game")
                if g not in ("slot_fruits", "slot_bonus"):
                    continue
                if st.get("remaining", 0) <= 0:
                    clear_assignment(pid)
                    continue

                try:
                    pp = PlayerProfile.objects.select_for_update().get(id=pid)
                except Exception:
                    clear_assignment(pid)
                    continue

                if _is_user_online(pp.user_id):
                    clear_assignment(pid)
                    continue

                with transaction.atomic():
                    pp = PlayerProfile.objects.select_for_update().get(id=pid)
                    bet = bot_bet_for(pp)
                    _ensure_funds(pp, bet)

                    if g == "slot_fruits":
                        step_slot_fruits(pp, bet)
                    else:
                        step_slot_bonus(pp, bet)

                    st["remaining"] -= 1
                    if st["remaining"] <= 0:
                        clear_assignment(pid)

            with transaction.atomic():
                for seat in RoomSeat.objects.select_for_update().filter(room=RoomSeat.Room.ROULETTE, is_bot=True).exclude(player=None):
                    p = seat.player
                    if p and _is_user_online(p.user_id):
                        seat.player = None
                        seat.is_bot = False
                        seat.bot_remaining = 0
                        seat.last_action_at = timezone.now()
                        seat.save(update_fields=["player", "is_bot", "bot_remaining", "last_action_at"])
                        clear_assignment(p.id)
                        continue
                    step_roulette_bot(seat)

            advance_blackjack()

            time.sleep(tick)
