from django.urls import path
from . import views

app_name = "analytics"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("yield/", views.yield_analysis, name="yield"),
    path("price-trends/", views.price_trends, name="prices"),
    path("benchmarking/", views.benchmarking, name="benchmarking"),
    path("market/live/", views.market_live, name="market_live"),
]
