from django.contrib import admin
from django.urls import include, path

from . import views

handler404 = "cocopulse.views.custom_404"

urlpatterns = [
    path("about/", views.about, name="about"),
    path("admin/", admin.site.urls),
    path("accounts/", include("django.contrib.auth.urls")),
    path("", include("analytics.urls")),
    path("collection/", include("collection.urls")),
    path("reports/", include("reports.urls")),
]
