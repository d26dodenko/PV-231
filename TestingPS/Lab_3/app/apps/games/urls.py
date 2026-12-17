from django.urls import path
from . import views

app_name = "games"

urlpatterns = [
    path("slot/fruits/", views.slot_fruits, name="slot_fruits"),
    path("slot/bonus/", views.slot_bonus, name="slot_bonus"),

    path("roulette/", views.roulette, name="roulette"),
    path("roulette/spin/", views.roulette_spin, name="roulette_spin"),

    path("blackjack/", views.blackjack, name="blackjack"),
    path("blackjack/state/", views.blackjack_state, name="blackjack_state"),
    path("blackjack/action/", views.blackjack_action, name="blackjack_action"),
]
