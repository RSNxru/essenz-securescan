"""Rutas de la app securescan."""
from django.urls import path

from .views import (
    HealthView,
    ScanHistoryDetailView,
    ScanHistoryListView,
    ScanView,
)

app_name = "securescan"

urlpatterns = [
    path("scan/", ScanView.as_view(), name="scan"),
    path("scans/", ScanHistoryListView.as_view(), name="scan-list"),
    path("scans/<int:pk>/", ScanHistoryDetailView.as_view(), name="scan-detail"),
    path("health/", HealthView.as_view(), name="health"),
]
