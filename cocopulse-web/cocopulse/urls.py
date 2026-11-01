from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("django.contrib.auth.urls")),
    path("", include("analytics.urls")),
    path("collection/", include("collection.urls")),
    path("reports/", include("reports.urls")),
]
