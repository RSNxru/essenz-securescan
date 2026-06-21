"""Serializers de Essenz SecureScan (entrada, salida y modelos del historial)."""
from rest_framework import serializers

from .models import Scan, ScannedDependency, VulnerabilityRecord

MAX_FILE_SIZE = 1 * 1024 * 1024  # 1 MB es más que suficiente para un manifiesto


# ---------------------------------------------------------------------------
# Entrada
# ---------------------------------------------------------------------------
class ScanRequestSerializer(serializers.Serializer):
    """Valida el archivo subido (multipart/form-data)."""

    file = serializers.FileField(
        help_text="Archivo `requirements.txt` (Python) o `package.json` (Node).",
    )
    persist = serializers.BooleanField(
        required=False,
        default=True,
        help_text="Si es true (por defecto), guarda el resultado en el historial.",
    )

    def validate_file(self, value):
        name = value.name.lower()
        if not (name.endswith("package.json") or name.endswith(".txt")):
            raise serializers.ValidationError(
                "Solo se aceptan archivos 'requirements.txt' o 'package.json'."
            )
        if value.size > MAX_FILE_SIZE:
            raise serializers.ValidationError("El archivo supera el límite de 1 MB.")
        return value


# ---------------------------------------------------------------------------
# Salida del escaneo en vivo (documenta el esquema de respuesta del POST)
# ---------------------------------------------------------------------------
class VulnerabilitySerializer(serializers.Serializer):
    cve_id = serializers.CharField()
    severity = serializers.ChoiceField(
        choices=["CRITICAL", "HIGH", "MEDIUM", "LOW", "NONE"]
    )
    cvss_score = serializers.FloatField(allow_null=True)
    description = serializers.CharField()
    references = serializers.ListField(child=serializers.URLField())


class DependencyReportSerializer(serializers.Serializer):
    name = serializers.CharField()
    version = serializers.CharField(allow_null=True)
    ecosystem = serializers.CharField()
    risk_level = serializers.CharField()
    vulnerability_count = serializers.IntegerField()
    vulnerabilities = VulnerabilitySerializer(many=True)
    error = serializers.CharField(allow_null=True)


class ScanSummarySerializer(serializers.Serializer):
    total_dependencies = serializers.IntegerField()
    total_vulnerabilities = serializers.IntegerField()
    overall_risk_level = serializers.CharField()
    severity_breakdown = serializers.DictField(child=serializers.IntegerField())


class ScanResponseSerializer(serializers.Serializer):
    scan_id = serializers.IntegerField(allow_null=True, required=False)
    filename = serializers.CharField()
    ecosystem = serializers.CharField(allow_null=True)
    summary = ScanSummarySerializer()
    dependencies = DependencyReportSerializer(many=True)


# ---------------------------------------------------------------------------
# Historial (modelos persistidos)
# ---------------------------------------------------------------------------
class VulnerabilityRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = VulnerabilityRecord
        fields = ("cve_id", "severity", "cvss_score", "description", "references")


class ScannedDependencySerializer(serializers.ModelSerializer):
    vulnerabilities = VulnerabilityRecordSerializer(many=True, read_only=True)

    class Meta:
        model = ScannedDependency
        fields = ("name", "version", "ecosystem", "risk_level", "error", "vulnerabilities")


class ScanListSerializer(serializers.ModelSerializer):
    """Versión ligera para el listado de historial."""

    class Meta:
        model = Scan
        fields = (
            "id",
            "filename",
            "ecosystem",
            "overall_risk_level",
            "total_dependencies",
            "total_vulnerabilities",
            "created_at",
        )


class ScanDetailSerializer(serializers.ModelSerializer):
    """Detalle completo de un escaneo persistido."""

    dependencies = ScannedDependencySerializer(many=True, read_only=True)

    class Meta:
        model = Scan
        fields = (
            "id",
            "filename",
            "ecosystem",
            "overall_risk_level",
            "total_dependencies",
            "total_vulnerabilities",
            "severity_breakdown",
            "created_at",
            "dependencies",
        )
