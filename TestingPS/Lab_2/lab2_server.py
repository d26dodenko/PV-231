import argparse
import os
import sys
from itertools import cycle
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace


def main():
    parser = argparse.ArgumentParser(description="Тестовый сервер Casino для лабораторной № 2")
    parser.add_argument("--casino-project", type=Path, required=True)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    project = args.casino_project.resolve()
    if not (project / "manage.py").is_file():
        parser.error("В папке Casino должен быть manage.py")

    sys.path.insert(0, str(project))
    os.environ["DJANGO_SETTINGS_MODULE"] = "casino.settings"

    import django
    from django.conf import settings
    from django.core.management import call_command

    with TemporaryDirectory(prefix="casino-lab2-") as directory:
        settings.DATABASES = {
            "default": {
                "ENGINE": "django.db.backends.sqlite3",
                "NAME": str(Path(directory) / "lab2.sqlite3"),
            }
        }
        settings.DEBUG = False
        django.setup()

        from django.db import connections
        from apps.accounts.models import PlayerProfile, User
        from apps.bots.models import RoomSeat
        from apps.casino_core.models import Game, Transaction, GameSession
        from apps.games import views

        call_command("migrate", run_syncdb=True, verbosity=0)
        for username, balance in (("lab2_player", "200000.00"), ("lab2_empty", "0.00")):
            user = User.objects.create_user(username=username, password="Lab2-demo-password")
            PlayerProfile.objects.create(user=user, username=username, balance=balance)
        Game.objects.create(title="Roulette", game_type=Game.GameType.ROULETTE)
        RoomSeat.objects.create(room=RoomSeat.Room.ROULETTE, seat_no=1)

        # Управляем только выпадением номера. HTTP, сессии, расчёт и SQLite работают штатно.
        numbers = cycle((1, 2, 0, 36))
        views.random = SimpleNamespace(randint=lambda minimum, maximum: next(numbers))
        try:
            print(f"Casino Lab 2: http://127.0.0.1:{args.port}", flush=True)
            call_command("runserver", f"127.0.0.1:{args.port}", use_reloader=False)
        finally:
            print("\nПроверка записей в тестовой базе")
            for player in PlayerProfile.objects.order_by("username"):
                print(f"{player.username}: баланс {player.balance}")
                for session in GameSession.objects.filter(player=player).order_by("pk"):
                    operations = Transaction.objects.filter(session=session).order_by("pk")
                    details = ", ".join(f"{row.transaction_type} {row.amount}" for row in operations)
                    print(f"  {session.start_balance} -> {session.end_balance}: {details or 'операций нет'}")
            connections.close_all()


if __name__ == "__main__":
    main()
