from django.urls import path
from . import views
from .views import (
    send_reports_email,
)
urlpatterns = [
    path("", views.index, name="index"),
    path("api/pics/", views.pics, name="pics"),
    path("api/pics/<int:pk>/", views.pic_detail, name="pic_detail"),
    path("api/reports/", views.reports, name="reports"),
    path("api/reports/<int:pk>/", views.report_detail, name="report_detail"),
    path("reports/<int:pk>/pdf/", views.report_pdf, name="report_pdf"),
    path("reports/zip/", views.reports_zip, name="reports_zip"),
path(
    "api/parties/",
    views.parties,
    name="parties",
),

path(
    "api/parties/<int:pk>/",
    views.party_detail,
    name="party-detail",
),

path(
    "api/transporters/",
    views.transporters,
    name="transporters",
),

path(
    "api/transporters/<int:pk>/",
    views.transporter_detail,
    name="transporter-detail",
),
# path(
#     "api/reports/send-email/",
#     views.send_reports_email,
#     name="send-reports-email",
# ),
]
