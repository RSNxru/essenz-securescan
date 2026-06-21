"""Registro en el admin de Django para inspeccionar el historial de escaneos."""
from django.contrib import admin

from .models import Scan, ScannedDependency, VulnerabilityRecord


class VulnerabilityRecordInline(admin.TabularInline):
    model = VulnerabilityRecord
    extra = 0
    readonly_fields = ("cve_id", "severity", "cvss_score", "description")
    can_delete = False


class ScannedDependencyInline(admin.TabularInline):
    model = ScannedDependency
    extra = 0
    readonly_fields = ("name", "version", "ecosystem", "risk_level")
    can_delete = False
    show_change_link = True


@admin.register(Scan)
class ScanAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "filename",
        "ecosystem",
        "overall_risk_level",
        "total_dependencies",
        "total_vulnerabilities",
        "created_at",
    )
    list_filter = ("overall_risk_level", "ecosystem", "created_at")
    search_fields = ("filename",)
    readonly_fields = ("created_at",)
    inlines = [ScannedDependencyInline]


@admin.register(ScannedDependency)
class ScannedDependencyAdmin(admin.ModelAdmin):
    list_display = ("name", "version", "ecosystem", "risk_level", "scan")
    list_filter = ("ecosystem", "risk_level")
    search_fields = ("name",)
    inlines = [VulnerabilityRecordInline]


@admin.register(VulnerabilityRecord)
class VulnerabilityRecordAdmin(admin.ModelAdmin):
    list_display = ("cve_id", "severity", "cvss_score", "dependency")
    list_filter = ("severity",)
    search_fields = ("cve_id",)
