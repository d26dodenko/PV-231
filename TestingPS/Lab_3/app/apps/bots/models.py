from django.db import models


class RoomSeat(models.Model):
    class Room(models.TextChoices):
        ROULETTE = "ROULETTE", "Roulette"
        BLACKJACK = "BLACKJACK", "Blackjack"

    room = models.CharField(max_length=16, choices=Room.choices)
    seat_no = models.PositiveSmallIntegerField()
    player = models.ForeignKey(
        "accounts.PlayerProfile",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="room_seats",
    )
    is_bot = models.BooleanField(default=False)
    joined_at = models.DateTimeField(auto_now_add=True)
    last_action_at = models.DateTimeField(null=True, blank=True)
    bot_remaining = models.IntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["room", "seat_no"], name="uniq_room_seatno"),
        ]

    def __str__(self):
        return f"{self.room}:{self.seat_no}"


class BlackjackTable(models.Model):
    class Phase(models.TextChoices):
        IDLE = "IDLE", "Idle"
        PLAYER = "PLAYER", "Player turn"
        DEALER = "DEALER", "Dealer turn"
        PAYOUT = "PAYOUT", "Payout"

    phase = models.CharField(max_length=16, choices=Phase.choices, default=Phase.IDLE)
    round_no = models.IntegerField(default=0)

    deck = models.JSONField(default=list)
    dealer_hand = models.JSONField(default=list)

    current_seat_no = models.IntegerField(null=True, blank=True)
    action_deadline = models.DateTimeField(null=True, blank=True)

    seat_state = models.JSONField(default=dict)

    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"BlackjackTable#{self.id} {self.phase} round={self.round_no}"
