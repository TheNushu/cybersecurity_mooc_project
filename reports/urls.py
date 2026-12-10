from django.urls import path

from . import views


urlpatterns = [
    path("", views.report_list, name="report-list"),
    path("reports/new/", views.report_create, name="report-create"),
    path("reports/<int:pk>/", views.report_detail, name="report-detail"),
    path("reports/<int:pk>/edit/", views.report_update, name="report-update"),
    path("reports/<int:pk>/delete/", views.report_delete, name="report-delete"),
]
