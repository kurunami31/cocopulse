from django.urls import path, re_path

from . import key_views, views

app_name = "api"

urlpatterns = [
    # Key management lives above the public API. It is staff-only and uses a
    # normal signed-in session, not an API key.
    path("keys/", key_views.keys, name="keys"),
    path("keys/new/", key_views.key_new, name="key_new"),
    path("keys/<int:pk>/rotate/", key_views.key_rotate, name="key_rotate"),
    path("keys/<int:pk>/revoke/", key_views.key_revoke, name="key_revoke"),
    path("v1/", views.index, name="index"),
    path("v1/kpis/", views.kpis, name="kpis"),
    path("v1/market/", views.market, name="market"),
    path("v1/prices/", views.prices, name="prices"),
    path("v1/yield/", views.yield_per_farm, name="yield"),
    path("v1/harvests/", views.harvests, name="harvests"),
    path("v1/advisories/", views.advisories, name="advisories"),
    path("v1/cooperatives/", views.cooperatives, name="cooperatives"),
    re_path(r"^.*$", views.not_found, name="not_found"),
]
