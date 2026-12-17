import random
from decimal import Decimal, ROUND_DOWN

from django.db import transaction
from django.utils import timezone

from apps.bots.models import RoomSeat, BlackjackTable
from apps.casino_core.models import Game, GameSession
from apps.casino_core.services.ledger import apply_bet, apply_win


def _quant_bet(x: Decimal) -> Decimal:
    v = x.quantize(Decimal("0.01"), rounding=ROUND_DOWN)
    if v < Decimal("2.00"):
        v = Decimal("2.00")
    return v


def _bj_new_deck():
    ranks = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]
    suits = ["S", "H", "D", "C"]
    deck = [f"{r}{s}" for r in ranks for s in suits]
    random.shuffle(deck)
    return deck


def _bj_rank(card: str):
    return card[:-1]


def _bj_value(hand):
    total = 0
    aces = 0
    for c in hand:
        r = _bj_rank(c)
        if r in ("J", "Q", "K"):
            total += 10
        elif r == "A":
            aces += 1
            total += 11
        else:
            total += int(r)
    while total > 21 and aces > 0:
        total -= 10
        aces -= 1
    return total


def _bj_is_blackjack(hand):
    return len(hand) == 2 and _bj_value(hand) == 21


def _bj_deal(deck, hand, n=1):
    for _ in range(n):
        if not deck:
            return
        hand.append(deck.pop())


def _occupied_seats():
    return list(
        RoomSeat.objects.filter(room=RoomSeat.Room.BLACKJACK)
        .select_related("player", "player__user")
        .order_by("seat_no")
    )


def _ensure_singleton_table():
    t = BlackjackTable.objects.order_by("id").first()
    if not t:
        t = BlackjackTable.objects.create()
    return t


def _seat_ids_in_order(seats):
    return [s.seat_no for s in seats if s.player_id is not None]


def _init_round(table: BlackjackTable, seats):
    game = Game.objects.get(title="Blackjack")
    deck = _bj_new_deck()
    dealer_hand = []

    seat_state = {}
    for s in seats:
        if not s.player_id:
            continue
        p = s.player
        bet = _quant_bet(p.balance / Decimal("50"))
        _ensure_funds(p, bet)

        session = GameSession.objects.create(player=p, game=game, start_balance=p.balance)
        apply_bet(player=p, game=game, amount=bet, meta={"seat": s.seat_no, "round_no": table.round_no + 1}, session=session)

        hand = []
        _bj_deal(deck, hand, 2)
        seat_state[str(s.seat_no)] = {
            "player_id": p.id,
            "username": p.username,
            "hand": hand,
            "bet": str(bet),
            "session_id": session.id,
            "status": "PLAYING",
            "done": False,
        }

    _bj_deal(deck, dealer_hand, 2)

    order = _seat_ids_in_order(seats)
    current = order[0] if order else None

    table.round_no += 1
    table.phase = BlackjackTable.Phase.PLAYER if current else BlackjackTable.Phase.IDLE
    table.deck = deck
    table.dealer_hand = dealer_hand
    table.seat_state = seat_state
    table.current_seat_no = current
    table.action_deadline = timezone.now() + timezone.timedelta(seconds=10) if current else None
    table.started_at = timezone.now()
    table.finished_at = None
    table.save()


def _ensure_funds(player_profile, needed: Decimal):
    if player_profile.balance >= needed:
        return
    add = Decimal(str(random.randint(100, 10000))).quantize(Decimal("0.01"))
    player_profile.balance = (player_profile.balance + add).quantize(Decimal("0.01"))
    player_profile.save(update_fields=["balance"])


def _next_seat(table: BlackjackTable, seats):
    order = _seat_ids_in_order(seats)
    if not order:
        return None
    if table.current_seat_no not in order:
        return order[0]
    idx = order.index(table.current_seat_no)
    for j in range(idx + 1, len(order)):
        return order[j]
    return None


def _seat_dict(table: BlackjackTable, seat_no: int):
    return table.seat_state.get(str(seat_no))


def _seat_value(sd):
    return _bj_value(sd["hand"])


def _mark_done(sd, status: str):
    sd["done"] = True
    sd["status"] = status


def _bot_should_hit(sd):
    return _seat_value(sd) < 17


def _all_players_done(table: BlackjackTable):
    for k, sd in table.seat_state.items():
        if not sd.get("done"):
            return False
    return True


def _dealer_stop_condition(table: BlackjackTable):
    dv = _bj_value(table.dealer_hand)
    vals = []
    for sd in table.seat_state.values():
        pv = _bj_value(sd["hand"])
        if pv <= 21:
            vals.append(pv)
    if not vals:
        return True
    return dv > min(vals)


def _settle(table: BlackjackTable):
    game = Game.objects.get(title="Blackjack")
    dv = _bj_value(table.dealer_hand)
    dealer_bust = dv > 21
    dealer_bj = _bj_is_blackjack(table.dealer_hand)

    for seat_key, sd in table.seat_state.items():
        bet = Decimal(sd["bet"])
        pv = _bj_value(sd["hand"])
        player_bj = _bj_is_blackjack(sd["hand"])

        payout = Decimal("0")
        outcome = "LOSE"

        if pv > 21:
            outcome = "BUST"
            payout = Decimal("0")
        else:
            if player_bj and not dealer_bj:
                outcome = "BLACKJACK"
                payout = (bet * Decimal("2.5")).quantize(Decimal("0.01"))
            else:
                if dealer_bust:
                    outcome = "WIN"
                    payout = (bet * Decimal("2")).quantize(Decimal("0.01"))
                else:
                    if dealer_bj and not player_bj:
                        outcome = "LOSE"
                        payout = Decimal("0")
                    else:
                        if pv > dv:
                            outcome = "WIN"
                            payout = (bet * Decimal("2")).quantize(Decimal("0.01"))
                        elif pv < dv:
                            outcome = "LOSE"
                            payout = Decimal("0")
                        else:
                            outcome = "PUSH"
                            payout = bet.quantize(Decimal("0.01"))

        sd["result"] = {"outcome": outcome, "payout": str(payout), "player_value": pv, "dealer_value": dv}

        if payout > 0:
            pp = RoomSeat.objects.filter(room=RoomSeat.Room.BLACKJACK, seat_no=int(seat_key)).select_related("player").first()
            if pp and pp.player:
                sess = GameSession.objects.filter(id=sd.get("session_id")).first()
                apply_win(
                    player=pp.player,
                    game=game,
                    amount=payout,
                    meta={"seat": int(seat_key), "round_no": table.round_no, "outcome": outcome},
                    session=sess,
                )
                if sess:
                    sess.end_balance = pp.player.balance
                    sess.ended_at = timezone.now()
                    sess.duration_seconds = 0
                    sess.save(update_fields=["end_balance", "ended_at", "duration_seconds"])

        else:
            pp = RoomSeat.objects.filter(room=RoomSeat.Room.BLACKJACK, seat_no=int(seat_key)).select_related("player").first()
            if pp and pp.player:
                sess = GameSession.objects.filter(id=sd.get("session_id")).first()
                if sess:
                    sess.end_balance = pp.player.balance
                    sess.ended_at = timezone.now()
                    sess.duration_seconds = 0
                    sess.save(update_fields=["end_balance", "ended_at", "duration_seconds"])


    table.seat_state = table.seat_state
    table.finished_at = timezone.now()
    table.save(update_fields=["seat_state", "finished_at"])


def _decrement_bot_remaining_and_free_if_needed():
    seats = RoomSeat.objects.select_for_update().filter(room=RoomSeat.Room.BLACKJACK, is_bot=True).exclude(player=None)
    for s in seats:
        s.bot_remaining -= 1
        s.last_action_at = timezone.now()
        if s.bot_remaining <= 0:
            s.player = None
            s.is_bot = False
            s.bot_remaining = 0
        s.save(update_fields=["player", "is_bot", "bot_remaining", "last_action_at"])


@transaction.atomic
def advance_blackjack():
    table = _ensure_singleton_table()
    table = BlackjackTable.objects.select_for_update().get(id=table.id)

    # ВАЖНО: никаких select_related здесь, иначе будет LEFT JOIN -> Postgres запретит FOR UPDATE
    seats = list(
        RoomSeat.objects.select_for_update()
        .filter(room=RoomSeat.Room.BLACKJACK)
        .order_by("seat_no")
    )

    if table.phase == BlackjackTable.Phase.IDLE:
        if any(s.player_id for s in seats):
            _init_round(table, seats)
        return

    if table.phase == BlackjackTable.Phase.PLAYER:
        current = table.current_seat_no
        if current is None:
            table.phase = BlackjackTable.Phase.DEALER
            table.save(update_fields=["phase"])
            return

        sd = _seat_dict(table, current)
        if not sd:
            table.current_seat_no = _next_seat(table, seats)
            table.action_deadline = timezone.now() + timezone.timedelta(seconds=10) if table.current_seat_no else None
            if table.current_seat_no is None:
                table.phase = BlackjackTable.Phase.DEALER
            table.save(update_fields=["current_seat_no", "action_deadline", "phase"])
            return

        seat_obj = next((x for x in seats if x.seat_no == current), None)
        if not seat_obj or not seat_obj.player_id:
            _mark_done(sd, "LEFT")
        else:
            # бот/человек определяем по флагу в seat, без join
            if seat_obj.is_bot:
                if _bot_should_hit(sd):
                    _bj_deal(table.deck, sd["hand"], 1)
                    if _seat_value(sd) > 21:
                        _mark_done(sd, "BUST")
                else:
                    _mark_done(sd, "STAND")
            else:
                if table.action_deadline and timezone.now() >= table.action_deadline:
                    _mark_done(sd, "TIMEOUT_STAND")

        if sd.get("done"):
            nxt = _next_seat(table, seats)
            table.current_seat_no = nxt
            table.action_deadline = timezone.now() + timezone.timedelta(seconds=10) if nxt else None
            if nxt is None:
                table.phase = BlackjackTable.Phase.DEALER

        table.seat_state = table.seat_state
        table.save(update_fields=["seat_state", "deck", "current_seat_no", "action_deadline", "phase"])

        if table.phase == BlackjackTable.Phase.PLAYER:
            return

    if table.phase == BlackjackTable.Phase.DEALER:
        while True:
            if _dealer_stop_condition(table):
                break
            _bj_deal(table.deck, table.dealer_hand, 1)
            if _bj_value(table.dealer_hand) > 21:
                break
        table.phase = BlackjackTable.Phase.PAYOUT
        table.save(update_fields=["dealer_hand", "deck", "phase"])
        return

    if table.phase == BlackjackTable.Phase.PAYOUT:
        _settle(table)
        _decrement_bot_remaining_and_free_if_needed()
        table.phase = BlackjackTable.Phase.IDLE
        table.current_seat_no = None
        table.action_deadline = None
        table.save(update_fields=["phase", "current_seat_no", "action_deadline"])
        return


def snapshot_for_ui(player_profile):
    table = _ensure_singleton_table()

    # UI можно читать без lock; здесь разрешён select_related
    seats = _occupied_seats()

    my_seat = None
    for s in seats:
        if s.player_id == getattr(player_profile, "id", None) and not s.is_bot:
            my_seat = s.seat_no

    dealer_hand = table.dealer_hand or []
    dealer_shown = dealer_hand[:] if table.phase != BlackjackTable.Phase.PLAYER else (dealer_hand[:1] + (["??"] if len(dealer_hand) > 1 else []))

    now = timezone.now()
    deadline_left = None
    if table.action_deadline:
        deadline_left = max(0, int((table.action_deadline - now).total_seconds()))

    seat_state_ui = []
    for s in seats:
        entry = {
            "seat_no": s.seat_no,
            "occupied": bool(s.player_id),
            "username": s.player.username if s.player_id else None,
            "is_bot": bool(s.is_bot),
            "hand": None,
            "value": None,
            "status": None,
            "result": None,
        }
        sd = table.seat_state.get(str(s.seat_no))
        if sd:
            entry["hand"] = sd.get("hand")
            entry["value"] = _bj_value(sd.get("hand") or [])
            entry["status"] = sd.get("status")
            entry["result"] = sd.get("result")
        seat_state_ui.append(entry)

    return {
        "phase": table.phase,
        "round_no": table.round_no,
        "dealer_hand": dealer_shown,
        "dealer_value": _bj_value(dealer_hand) if table.phase in (BlackjackTable.Phase.DEALER, BlackjackTable.Phase.PAYOUT, BlackjackTable.Phase.IDLE) else None,
        "current_seat_no": table.current_seat_no,
        "deadline_left": deadline_left,
        "my_seat_no": my_seat,
        "seats": seat_state_ui,
    }


@transaction.atomic
def player_action(player_profile, action: str):
    table = _ensure_singleton_table()
    table = BlackjackTable.objects.select_for_update().get(id=table.id)
    if table.phase != BlackjackTable.Phase.PLAYER:
        return
    seat = RoomSeat.objects.select_for_update().filter(room=RoomSeat.Room.BLACKJACK, player=player_profile, is_bot=False).first()
    if not seat:
        return
    if table.current_seat_no != seat.seat_no:
        return
    sd = _seat_dict(table, seat.seat_no)
    if not sd or sd.get("done"):
        return

    if action == "HIT":
        _bj_deal(table.deck, sd["hand"], 1)
        if _seat_value(sd) > 21:
            _mark_done(sd, "BUST")
    elif action == "STAND":
        _mark_done(sd, "STAND")

    seats = list(RoomSeat.objects.select_for_update().filter(room=RoomSeat.Room.BLACKJACK).order_by("seat_no"))
    if sd.get("done"):
        nxt = _next_seat(table, seats)
        table.current_seat_no = nxt
        table.action_deadline = timezone.now() + timezone.timedelta(seconds=10) if nxt else None
        if nxt is None:
            table.phase = BlackjackTable.Phase.DEALER

    table.seat_state = table.seat_state
    table.save(update_fields=["seat_state", "deck", "current_seat_no", "action_deadline", "phase"])


def snapshot_for_ui(player_profile):
    table = _ensure_singleton_table()
    seats = _occupied_seats()

    my_seat = None
    for s in seats:
        if s.player_id == getattr(player_profile, "id", None) and not s.is_bot:
            my_seat = s.seat_no

    dealer_hand = table.dealer_hand or []
    dealer_shown = dealer_hand[:] if table.phase != BlackjackTable.Phase.PLAYER else (dealer_hand[:1] + (["??"] if len(dealer_hand) > 1 else []))

    now = timezone.now()
    deadline_left = None
    if table.action_deadline:
        deadline_left = max(0, int((table.action_deadline - now).total_seconds()))

    seat_state_ui = []
    for s in seats:
        entry = {
            "seat_no": s.seat_no,
            "occupied": bool(s.player_id),
            "username": s.player.username if s.player_id else None,
            "is_bot": bool(s.is_bot),
            "hand": None,
            "value": None,
            "status": None,
            "result": None,
        }
        sd = table.seat_state.get(str(s.seat_no))
        if sd:
            entry["hand"] = sd.get("hand")
            entry["value"] = _bj_value(sd.get("hand") or [])
            entry["status"] = sd.get("status")
            entry["result"] = sd.get("result")
        seat_state_ui.append(entry)

    return {
        "phase": table.phase,
        "round_no": table.round_no,
        "dealer_hand": dealer_shown,
        "dealer_value": _bj_value(dealer_hand) if table.phase in (BlackjackTable.Phase.DEALER, BlackjackTable.Phase.PAYOUT, BlackjackTable.Phase.IDLE) else None,
        "current_seat_no": table.current_seat_no,
        "deadline_left": deadline_left,
        "my_seat_no": my_seat,
        "seats": seat_state_ui,
    }
