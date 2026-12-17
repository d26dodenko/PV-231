from decimal import Decimal
from types import SimpleNamespace

import pytest

from apps.accounts.models import PlayerProfile, User
from apps.bots.models import RoomSeat
from apps.casino_core.models import Game


@pytest.fixture
def player(db):
    user = User.objects.create_user(username="lab3_player", password="Lab3-local-472!")
    return PlayerProfile.objects.create(
        user=user, username=user.username, balance=Decimal("100.00")
    )


@pytest.fixture
def roulette_table(db, monkeypatch):
    from apps.games import views

    game = Game.objects.create(title="Roulette", game_type=Game.GameType.ROULETTE)
    seat = RoomSeat.objects.create(room=RoomSeat.Room.ROULETTE, seat_no=1)
    monkeypatch.setattr(views, "random", SimpleNamespace(randint=lambda start, end: 1))
    return game, seat
