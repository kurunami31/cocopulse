from django.contrib import admin
from django.urls import include, path

from . import views

handler404 = "cocopulse.views.custom_404"

admin.site.site_header = "CocoPulse Analytics"
admin.site.site_title = "CocoPulse Admin"
admin.site.index_title = "Data management"

urlpatterns = [
    # "/" is handled here first: landing for visitors, dashboard once signed in.
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("profile/", views.profile, name="profile"),
    path("admin/", admin.site.urls),
    path("accounts/", include("django.contrib.auth.urls")),
    path("", include("analytics.urls")),
    path("collection/", include("collection.urls")),
    path("reports/", include("reports.urls")),
]
