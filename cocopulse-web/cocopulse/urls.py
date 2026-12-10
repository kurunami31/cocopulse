from django.contrib import admin
from django.urls import include, path

from . import views

handler404 = "cocopulse.views.custom_404"

admin.site.site_header = "CocoPulse Analytics"
admin.site.site_title = "CocoPulse Admin"
admin.site.index_title = "Data management"

from accounts import views as accounts_views

urlpatterns = [
    # "/" is handled here first: landing for visitors, dashboard once signed in.
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    # The docs page lives above the API include so it wins the match on
    # /api/docs/ before the JSON catch-all sees it.
    path("api/docs/", views.api_docs, name="api_docs"),
    path("profile/", views.profile, name="profile"),
    # Legal & support pages
    path("privacy-policy/", views.privacy_policy, name="privacy_policy"),
    path("terms-of-use/", views.terms_of_use, name="terms_of_use"),
    path("data-privacy-notice/", views.data_privacy_notice, name="data_privacy_notice"),
    path("contact-support/", views.contact_support, name="contact_support"),
    # Account registration
    path("signup/", accounts_views.signup, name="signup"),
    # The explicit login route wins over the auth include so the combined
    # sign-in / sign-up page is the one that renders.
    path("accounts/login/", accounts_views.login_view, name="login"),
    path("admin/", admin.site.urls),
    path("accounts/", include("django.contrib.auth.urls")),
    path("api/", include("api.urls")),
    path("", include("analytics.urls")),
    path("collection/", include("collection.urls")),
    path("reports/", include("reports.urls")),
]
