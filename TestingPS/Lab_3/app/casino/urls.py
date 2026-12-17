from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include(("apps.accounts.urls", "accounts"), namespace="accounts")),
    path("games/", include(("apps.games.urls", "games"), namespace="games")),
    path("", include(("apps.casino_core.urls", "casino_core"), namespace="casino")),
]
