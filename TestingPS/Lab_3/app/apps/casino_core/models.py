from django.db import models

class Provider(models.Model):
    name = models.CharField(max_length=128, unique=True)
    country = models.CharField(max_length=64, blank=True, null=True)

    def __str__(self) -> str:
        return self.name

class Game(models.Model):
    class GameType(models.TextChoices):
        SLOT = "slot", "slot"
        ROULETTE = "roulette", "roulette"
        BLACKJACK = "blackjack", "blackjack"

    class Status(models.TextChoices):
        AVAILABLE = "available", "available"
        DISABLED = "disabled", "disabled"

    title = models.CharField(max_length=128)
    game_type = models.CharField(max_length=16, choices=GameType.choices)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.AVAILABLE)
    added_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.title} ({self.game_type})"

class Slot(models.Model):
    class Volatility(models.TextChoices):
        LOW = "low", "low"
        HIGH = "high", "high"

    game = models.OneToOneField(Game, on_delete=models.CASCADE, related_name="slot")
    provider = models.ForeignKey(Provider, on_delete=models.PROTECT, related_name="slots")
    volatility = models.CharField(max_length=16, choices=Volatility.choices)
    rtp = models.DecimalField(max_digits=5, decimal_places=2, default=96.00)
    release_date = models.DateField(blank=True, null=True)

    def __str__(self) -> str:
        return f"slot:{self.game.title}"

class PaymentMethod(models.Model):
    class Status(models.TextChoices):
        AVAILABLE = "available", "available"
        DISABLED = "disabled", "disabled"

    crypto_name = models.CharField(max_length=64, blank=True, null=True)
    wallet_or_network = models.CharField(max_length=128, blank=True, null=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.AVAILABLE)

    def __str__(self) -> str:
        return self.crypto_name or "payment"

class GameSession(models.Model):
    player = models.ForeignKey("accounts.PlayerProfile", on_delete=models.CASCADE, related_name="sessions")
    game = models.ForeignKey(Game, on_delete=models.PROTECT, related_name="sessions")
    started_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(blank=True, null=True)
    duration_seconds = models.IntegerField(blank=True, null=True)
    start_balance = models.DecimalField(max_digits=14, decimal_places=2)
    end_balance = models.DecimalField(max_digits=14, decimal_places=2, blank=True, null=True)

class Transaction(models.Model):
    class TxType(models.TextChoices):
        DEPOSIT = "DEPOSIT"
        WITHDRAW = "WITHDRAW"
        BET = "BET"
        WIN = "WIN"

    class Status(models.TextChoices):
        COMPLETED = "completed", "completed"
        FAILED = "failed", "failed"
        PENDING = "pending", "pending"

    player = models.ForeignKey("accounts.PlayerProfile", on_delete=models.CASCADE, related_name="transactions")
    transaction_type = models.CharField(max_length=16, choices=TxType.choices)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=8, default="USD")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.COMPLETED)
    occurred_at = models.DateTimeField(auto_now_add=True)
    payment_method = models.ForeignKey(PaymentMethod, on_delete=models.SET_NULL, blank=True, null=True)
    game = models.ForeignKey(Game, on_delete=models.SET_NULL, blank=True, null=True)
    session = models.ForeignKey(GameSession, on_delete=models.SET_NULL, blank=True, null=True)
    meta = models.JSONField(default=dict)

class Bonus(models.Model):
    class BonusType(models.TextChoices):
        WELCOME = "welcome", "welcome"
        FREESPINS = "freespins", "freespins"
        CASHBACK = "cashback", "cashback"

    name = models.CharField(max_length=128)
    bonus_type = models.CharField(max_length=16, choices=BonusType.choices)
    bonus_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    wager_multiplier = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    terms_valid_days = models.IntegerField(default=30)
    created_by_admin = models.ForeignKey("accounts.AdminProfile", on_delete=models.SET_NULL, blank=True, null=True)

class UserBonus(models.Model):
    class Status(models.TextChoices):
        AVAILABLE = "available", "available"
        ACTIVATED = "activated", "activated"
        EXPIRED = "expired", "expired"
        USED = "used", "used"

    player = models.ForeignKey("accounts.PlayerProfile", on_delete=models.CASCADE, related_name="user_bonuses")
    bonus = models.ForeignKey(Bonus, on_delete=models.PROTECT, related_name="user_bonuses")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.AVAILABLE)
    activated_at = models.DateTimeField(blank=True, null=True)
    expires_at = models.DateTimeField(blank=True, null=True)
    wager_progress = models.DecimalField(max_digits=14, decimal_places=2, default=0)

    class Meta:
        unique_together = ("player", "bonus")

class PlayerCryptoWallet(models.Model):
    player = models.ForeignKey("accounts.PlayerProfile", on_delete=models.CASCADE, related_name="crypto_wallets")
    crypto_type = models.CharField(max_length=16)
    wallet_address = models.CharField(max_length=256)
    linked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("player", "wallet_address")

class PlayerStatistics(models.Model):
    player = models.OneToOneField("accounts.PlayerProfile", on_delete=models.CASCADE, related_name="statistics")
    total_deposit = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    total_withdraw = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    total_bets = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    total_wins = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    game_preferences = models.JSONField(default=list)
    last_activity_at = models.DateTimeField(blank=True, null=True)
