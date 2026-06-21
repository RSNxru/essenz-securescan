"""Migración inicial del historial de escaneos de Essenz SecureScan."""
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Scan",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("filename", models.CharField(max_length=255)),
                ("ecosystem", models.CharField(blank=True, max_length=20, null=True)),
                (
                    "overall_risk_level",
                    models.CharField(
                        choices=[
                            ("CRITICAL", "Critical"),
                            ("HIGH", "High"),
                            ("MEDIUM", "Medium"),
                            ("LOW", "Low"),
                            ("NONE", "None"),
                        ],
                        db_index=True,
                        default="NONE",
                        max_length=20,
                    ),
                ),
                ("total_dependencies", models.PositiveIntegerField(default=0)),
                ("total_vulnerabilities", models.PositiveIntegerField(default=0)),
                ("severity_breakdown", models.JSONField(default=dict)),
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
            ],
            options={
                "ordering": ["-created_at"],
            },
        ),
        migrations.CreateModel(
            name="ScannedDependency",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(db_index=True, max_length=255)),
                ("version", models.CharField(blank=True, max_length=100, null=True)),
                ("ecosystem", models.CharField(max_length=20)),
                (
                    "risk_level",
                    models.CharField(
                        choices=[
                            ("CRITICAL", "Critical"),
                            ("HIGH", "High"),
                            ("MEDIUM", "Medium"),
                            ("LOW", "Low"),
                            ("NONE", "None"),
                        ],
                        default="NONE",
                        max_length=20,
                    ),
                ),
                ("error", models.TextField(blank=True, null=True)),
                (
                    "scan",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="dependencies",
                        to="securescan.scan",
                    ),
                ),
            ],
            options={
                "ordering": ["name"],
            },
        ),
        migrations.CreateModel(
            name="VulnerabilityRecord",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("cve_id", models.CharField(db_index=True, max_length=50)),
                (
                    "severity",
                    models.CharField(
                        choices=[
                            ("CRITICAL", "Critical"),
                            ("HIGH", "High"),
                            ("MEDIUM", "Medium"),
                            ("LOW", "Low"),
                            ("NONE", "None"),
                        ],
                        default="NONE",
                        max_length=20,
                    ),
                ),
                ("cvss_score", models.FloatField(blank=True, null=True)),
                ("description", models.TextField(blank=True)),
                ("references", models.JSONField(default=list)),
                (
                    "dependency",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="vulnerabilities",
                        to="securescan.scanneddependency",
                    ),
                ),
            ],
            options={
                "ordering": ["-cvss_score"],
            },
        ),
    ]
