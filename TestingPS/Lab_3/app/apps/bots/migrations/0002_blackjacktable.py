from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("bots", "0001_roomseat"),
    ]

    operations = [
        migrations.CreateModel(
            name="BlackjackTable",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("phase", models.CharField(choices=[("IDLE", "Idle"), ("PLAYER", "Player turn"), ("DEALER", "Dealer turn"), ("PAYOUT", "Payout")], default="IDLE", max_length=16)),
                ("round_no", models.IntegerField(default=0)),
                ("deck", models.JSONField(default=list)),
                ("dealer_hand", models.JSONField(default=list)),
                ("current_seat_no", models.IntegerField(blank=True, null=True)),
                ("action_deadline", models.DateTimeField(blank=True, null=True)),
                ("seat_state", models.JSONField(default=dict)),
                ("started_at", models.DateTimeField(blank=True, null=True)),
                ("finished_at", models.DateTimeField(blank=True, null=True)),
            ],
        ),
    ]
