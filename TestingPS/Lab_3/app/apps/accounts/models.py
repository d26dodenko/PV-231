from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    class Role(models.TextChoices):
        PLAYER = "player", "player"
        ADMIN = "admin", "admin"

    role = models.CharField(max_length=16, choices=Role.choices, default=Role.PLAYER)

class PlayerProfile(models.Model):
    user = models.OneToOneField("accounts.User", on_delete=models.CASCADE, related_name="player_profile")
    username = models.CharField(max_length=64)
    country = models.CharField(max_length=64, blank=True, null=True)
    verification_status = models.CharField(max_length=16, default="unverified")
    balance = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    free_spins_fruits = models.IntegerField(default=0)
    free_spins_bonus = models.IntegerField(default=0)

    def __str__(self) -> str:
        return f"{self.username} ({self.user.username})"

class AdminProfile(models.Model):
    user = models.OneToOneField("accounts.User", on_delete=models.CASCADE, related_name="admin_profile")
    privilege_level = models.IntegerField(default=1)

    def __str__(self) -> str:
        return f"admin:{self.user.username}"
