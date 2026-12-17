from django.urls import path
from . import views
from . import admin_views

app_name = "casino"

urlpatterns = [
    path("", views.lobby, name="lobby"),
    path("wallet/deposit/", views.wallet_deposit, name="wallet_deposit"),
    path("wallet/withdraw/", views.wallet_withdraw, name="wallet_withdraw"),

    path("admin-panel/", admin_views.admin_dashboard, name="admin_dashboard"),
    path("admin-panel/export/<str:kind>.<str:fmt>/", admin_views.admin_export, name="admin_export"),
]
