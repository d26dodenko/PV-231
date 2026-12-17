from django.contrib.auth.signals import user_logged_out
from django.dispatch import receiver

from apps.bots.models import RoomSeat


@receiver(user_logged_out)
def clear_room_seats_on_logout(sender, request, user, **kwargs):
    try:
        pp = user.player_profile
    except Exception:
        return
    RoomSeat.objects.filter(player=pp, is_bot=False).update(player=None, is_bot=False, bot_remaining=0)
