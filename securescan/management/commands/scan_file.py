"""
Comando de gestión: escanea un manifiesto desde la línea de comandos.

Útil para CI/CD o cron sin pasar por la API HTTP.

    python manage.py scan_file path/to/requirements.txt
    python manage.py scan_file package.json --save --fail-on HIGH
"""
import json
import sys
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from securescan.models import Scan
from securescan.parsers import ManifestParseError
from securescan.services import ScanService

_RISK_RANK = {"NONE": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}


class Command(BaseCommand):
    help = "Escanea un requirements.txt o package.json contra la NVD API."

    def add_arguments(self, parser):
        parser.add_argument("path", type=str, help="Ruta al manifiesto a escanear.")
        parser.add_argument(
            "--save",
            action="store_true",
            help="Guarda el resultado en el historial (base de datos).",
        )
        parser.add_argument(
            "--fail-on",
            choices=list(_RISK_RANK),
            default=None,
            help="Devuelve código de salida 1 si el riesgo general alcanza este nivel.",
        )

    def handle(self, *args, **options):
        path = Path(options["path"])
        if not path.is_file():
            raise CommandError(f"No existe el archivo: {path}")

        content = path.read_text(encoding="utf-8")
        try:
            result = ScanService().scan_file(path.name, content)
        except ManifestParseError as exc:
            raise CommandError(str(exc)) from exc

        if options["save"]:
            scan = Scan.from_result(result)
            result["scan_id"] = scan.id

        self.stdout.write(json.dumps(result, indent=2, ensure_ascii=False))

        fail_on = options.get("fail_on")
        if fail_on:
            overall = result["summary"]["overall_risk_level"]
            if _RISK_RANK.get(overall, 0) >= _RISK_RANK[fail_on]:
                self.stderr.write(
                    self.style.ERROR(
                        f"Riesgo general '{overall}' alcanza el umbral '{fail_on}'."
                    )
                )
                sys.exit(1)
