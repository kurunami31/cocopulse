from django.urls import path
from . import views

app_name = "reports"

urlpatterns = [
    path("", views.report_list, name="list"),
    path("export/yield.xlsx", views.export_yield_excel, name="export_yield"),
    path("export/price.xlsx", views.export_price_excel, name="export_price"),
    path("export/yield.pdf", views.export_yield_pdf, name="export_yield_pdf"),
    path("export/price.pdf", views.export_price_pdf, name="export_price_pdf"),
]
