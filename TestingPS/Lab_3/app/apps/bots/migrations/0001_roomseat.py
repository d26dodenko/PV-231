from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("accounts", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="RoomSeat",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("room", models.CharField(choices=[("ROULETTE", "Roulette"), ("BLACKJACK", "Blackjack")], max_length=16)),
                ("seat_no", models.PositiveSmallIntegerField()),
                ("is_bot", models.BooleanField(default=False)),
                ("joined_at", models.DateTimeField(auto_now_add=True)),
                ("last_action_at", models.DateTimeField(blank=True, null=True)),
                ("bot_remaining", models.IntegerField(default=0)),
                ("player", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="room_seats", to="accounts.playerprofile")),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(fields=("room", "seat_no"), name="uniq_room_seatno"),
                ],
            },
        ),
    ]