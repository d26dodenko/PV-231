from decimal import Decimal
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.accounts.models import User, PlayerProfile, AdminProfile
from apps.casino_core.models import Provider, Game, Slot
from apps.bots.models import RoomSeat


def _has_field(model, field_name: str) -> bool:
    return any(getattr(f, "name", None) == field_name for f in model._meta.get_fields())


def _pick_choice_value(model, field_name: str, prefer_substrings: tuple[str, ...], fallback=None):
    try:
        field = model._meta.get_field(field_name)
    except Exception:
        return fallback

    choices = [c[0] for c in (field.choices or [])]
    if not choices:
        return fallback

    for p in prefer_substrings:
        pl = p.lower()
        for v in choices:
            if pl in str(v).lower():
                return v
    return choices[0]


class Command(BaseCommand):
    help = "Seed demo users and base casino entities"

    @transaction.atomic
    def handle(self, *args, **options):
        Provider.objects.get_or_create(name="DemoProvider A")
        Provider.objects.get_or_create(name="DemoProvider B")
        Provider.objects.get_or_create(name="DemoProvider C")

        admin_user, _ = User.objects.get_or_create(
            username="admin",
            defaults={"role": User.Role.ADMIN},
        )
        admin_user.set_password("admin")
        admin_user.role = User.Role.ADMIN
        admin_user.save(update_fields=["password", "role"])
        AdminProfile.objects.get_or_create(user=admin_user, defaults={"access_level": "full"})

        for i in range(1, 16):
            uname = f"player{i}"
            u, _ = User.objects.get_or_create(username=uname, defaults={"role": User.Role.PLAYER})
            u.set_password(f"pl{i}")
            u.role = User.Role.PLAYER
            u.save(update_fields=["password", "role"])

            PlayerProfile.objects.get_or_create(
                user=u,
                defaults={
                    "username": uname,
                    "country": "RU",
                    "verification_status": "verified",
                    "balance": Decimal("1000.00"),
                    "free_spins_fruits": 0,
                    "free_spins_bonus": 0,
                },
            )

        status_default = None
        if _has_field(Game, "status"):
            if hasattr(Game, "Status") and hasattr(Game.Status, "AVAILABLE"):
                status_default = Game.Status.AVAILABLE
            else:
                status_default = _pick_choice_value(Game, "status", ("avail", "active", "enabled"), None)

        slot_type_default = None
        if _has_field(Game, "game_type"):
            if hasattr(Game, "GameType") and hasattr(Game.GameType, "SLOT"):
                slot_type_default = Game.GameType.SLOT
            else:
                slot_type_default = _pick_choice_value(Game, "game_type", ("slot",), None)

        roulette_type_default = None
        if _has_field(Game, "game_type"):
            roulette_type_default = _pick_choice_value(Game, "game_type", ("roul", "roulette"), slot_type_default)

        blackjack_type_default = None
        if _has_field(Game, "game_type"):
            blackjack_type_default = _pick_choice_value(Game, "game_type", ("blackjack", "bj"), slot_type_default)

        fruits_kwargs = {"title": "Fruits Classic"}
        if slot_type_default is not None:
            fruits_kwargs["game_type"] = slot_type_default
        fruits_defaults = {}
        if status_default is not None:
            fruits_defaults["status"] = status_default
        fruits_game, _ = Game.objects.get_or_create(**fruits_kwargs, defaults=fruits_defaults)

        bonus_kwargs = {"title": "Bonus Storm"}
        if slot_type_default is not None:
            bonus_kwargs["game_type"] = slot_type_default
        bonus_defaults = {}
        if status_default is not None:
            bonus_defaults["status"] = status_default
        bonus_game, _ = Game.objects.get_or_create(**bonus_kwargs, defaults=bonus_defaults)

        roulette_kwargs = {"title": "Roulette"}
        if roulette_type_default is not None:
            roulette_kwargs["game_type"] = roulette_type_default
        roulette_defaults = {}
        if status_default is not None:
            roulette_defaults["status"] = status_default
        Game.objects.get_or_create(**roulette_kwargs, defaults=roulette_defaults)

        blackjack_kwargs = {"title": "Blackjack"}
        if blackjack_type_default is not None:
            blackjack_kwargs["game_type"] = blackjack_type_default
        blackjack_defaults = {}
        if status_default is not None:
            blackjack_defaults["status"] = status_default
        Game.objects.get_or_create(**blackjack_kwargs, defaults=blackjack_defaults)

        Slot.objects.get_or_create(
            game=fruits_game,
            defaults={"volatility": Slot.Volatility.LOW, "rtp": Decimal("96.00")},
        )
        Slot.objects.get_or_create(
            game=bonus_game,
            defaults={"volatility": Slot.Volatility.HIGH, "rtp": Decimal("96.00")},
        )

        for seat in range(1, 6):
            RoomSeat.objects.get_or_create(room=RoomSeat.Room.ROULETTE, seat_no=seat)
        for seat in range(1, 4):
            RoomSeat.objects.get_or_create(room=RoomSeat.Room.BLACKJACK, seat_no=seat)

        self.stdout.write(self.style.SUCCESS("Seed completed. admin/admin, player1..player15 / pl1..pl15"))
