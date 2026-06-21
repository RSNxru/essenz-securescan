"""
Modelos de persistencia de Essenz SecureScan.

El núcleo del escaneo es stateless, pero guardamos cada análisis para tener
historial, auditoría y métricas a futuro (tendencias de riesgo, comparativas
entre escaneos, dashboards del ecosistema Essenz).

Jerarquía:
    Scan 1───* ScannedDependency 1───* VulnerabilityRecord
"""
from __future__ import annotations

from django.db import models

RISK_CHOICES = [
    ("CRITICAL", "Critical"),
    ("HIGH", "High"),
    ("MEDIUM", "Medium"),
    ("LOW", "Low"),
    ("NONE", "None"),
]


class Scan(models.Model):
    """Un escaneo completo de un manifiesto de dependencias."""

    filename = models.CharField(max_length=255)
    ecosystem = models.CharField(max_length=20, null=True, blank=True)
    overall_risk_level = models.CharField(
        max_length=20, choices=RISK_CHOICES, default="NONE", db_index=True
    )
    total_dependencies = models.PositiveIntegerField(default=0)
    total_vulnerabilities = models.PositiveIntegerField(default=0)
    severity_breakdown = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Scan #{self.pk} · {self.filename} · {self.overall_risk_level}"

    @classmethod
    def from_result(cls, result: dict) -> "Scan":
        """Persiste el dict devuelto por `ScanService.scan_file`."""
        summary = result.get("summary", {})
        scan = cls.objects.create(
            filename=result.get("filename", ""),
            ecosystem=result.get("ecosystem"),
            overall_risk_level=summary.get("overall_risk_level", "NONE"),
            total_dependencies=summary.get("total_dependencies", 0),
            total_vulnerabilities=summary.get("total_vulnerabilities", 0),
            severity_breakdown=summary.get("severity_breakdown", {}),
        )

        for dep in result.get("dependencies", []):
            scanned = ScannedDependency.objects.create(
                scan=scan,
                name=dep.get("name", ""),
                version=dep.get("version"),
                ecosystem=dep.get("ecosystem", ""),
                risk_level=dep.get("risk_level", "NONE"),
                error=dep.get("error"),
            )
            VulnerabilityRecord.objects.bulk_create(
                [
                    VulnerabilityRecord(
                        dependency=scanned,
                        cve_id=v.get("cve_id", ""),
                        severity=v.get("severity", "NONE"),
                        cvss_score=v.get("cvss_score"),
                        description=v.get("description", ""),
                        references=v.get("references", []),
                    )
                    for v in dep.get("vulnerabilities", [])
                ]
            )
        return scan


class ScannedDependency(models.Model):
    """Una dependencia individual evaluada dentro de un escaneo."""

    scan = models.ForeignKey(
        Scan, related_name="dependencies", on_delete=models.CASCADE
    )
    name = models.CharField(max_length=255, db_index=True)
    version = models.CharField(max_length=100, null=True, blank=True)
    ecosystem = models.CharField(max_length=20)
    risk_level = models.CharField(
        max_length=20, choices=RISK_CHOICES, default="NONE"
    )
    error = models.TextField(null=True, blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name}=={self.version or '*'} ({self.risk_level})"


class VulnerabilityRecord(models.Model):
    """Una vulnerabilidad (CVE) asociada a una dependencia escaneada."""

    dependency = models.ForeignKey(
        ScannedDependency, related_name="vulnerabilities", on_delete=models.CASCADE
    )
    cve_id = models.CharField(max_length=50, db_index=True)
    severity = models.CharField(
        max_length=20, choices=RISK_CHOICES, default="NONE"
    )
    cvss_score = models.FloatField(null=True, blank=True)
    description = models.TextField(blank=True)
    references = models.JSONField(default=list)

    class Meta:
        ordering = ["-cvss_score"]

    def __str__(self) -> str:
        return f"{self.cve_id} ({self.severity})"
