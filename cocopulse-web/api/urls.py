from django.urls import path, re_path

from . import views

app_name = "api"

urlpatterns = [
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
