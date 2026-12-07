from django.urls import path
from . import views

app_name = "collection"

urlpatterns = [
    path("harvest/new/", views.harvest_create, name="harvest_new"),
    path("price/new/", views.price_create, name="price_new"),
    path("tree/new/", views.tree_create, name="tree_new"),
    path("import/", views.import_data, name="import"),
    path("import/template/", views.import_template, name="import_template"),
    path("queue/", views.queue, name="queue"),
    path("queue/<str:kind>/<int:pk>/<str:status>/", views.set_status, name="set_status"),
    path("advisories/", views.advisories, name="advisories"),
    path("advisories/new/", views.advisory_create, name="advisory_new"),
    path("advisories/<int:pk>/send/", views.advisory_send, name="advisory_send"),
]
