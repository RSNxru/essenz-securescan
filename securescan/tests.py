"""Pruebas de parsers, servicio NVD (mockeado), persistencia y endpoints."""
from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework.test import APIClient

from securescan.cpe import build_virtual_match_string, normalize_product
from securescan.models import Scan
from securescan.parsers import parse_package_json, parse_requirements_txt
from securescan.services import ScanService, Vulnerability


# ---------------------------------------------------------------------------
# Parsers
# ---------------------------------------------------------------------------
class ParserTests(TestCase):
    def test_requirements_txt_extrae_versiones_fijas(self):
        content = "Django==5.0.6\nrequests>=2.0  # comentario\n-r base.txt\n\n"
        deps = parse_requirements_txt(content)
        names = {d.name: d.version for d in deps}
        self.assertEqual(names["Django"], "5.0.6")
        self.assertIsNone(names["requests"])  # rango, no versión fija
        self.assertEqual(len(deps), 2)

    def test_requirements_txt_ignora_urls_y_vcs(self):
        content = "git+https://github.com/foo/bar.git\nDjango==5.0.6"
        deps = parse_requirements_txt(content)
        self.assertEqual([d.name for d in deps], ["Django"])

    def test_package_json_extrae_dependencias(self):
        content = '{"dependencies": {"react": "^18.2.0"}, "devDependencies": {"jest": "29.7.0"}}'
        deps = parse_package_json(content)
        by_name = {d.name: d.version for d in deps}
        self.assertEqual(by_name["react"], "18.2.0")
        self.assertEqual(by_name["jest"], "29.7.0")


# ---------------------------------------------------------------------------
# CPE
# ---------------------------------------------------------------------------
class CpeTests(TestCase):
    def test_normaliza_scope_npm(self):
        self.assertEqual(normalize_product("@babel/core", "npm"), "core")

    def test_match_string(self):
        self.assertEqual(
            build_virtual_match_string("Django", "5.0.6", "pypi"),
            "cpe:2.3:a:*:django:5.0.6:*:*:*:*:*:*:*",
        )


# ---------------------------------------------------------------------------
# Servicio (cliente NVD falso, sin red)
# ---------------------------------------------------------------------------
class _FakeClient:
    def search_for_dependency(self, dependency):
        if dependency.name == "Django":
            return [
                Vulnerability("CVE-2024-0001", "HIGH", 7.5, "demo", []),
                Vulnerability("CVE-2024-0002", "LOW", 2.1, "demo", []),
            ]
        return []


class ScanServiceTests(TestCase):
    def test_resumen_calcula_riesgo_general(self):
        service = ScanService(client=_FakeClient())
        result = service.scan_file("requirements.txt", "Django==5.0.6\nrequests==2.32.3")
        self.assertEqual(result["summary"]["overall_risk_level"], "HIGH")
        self.assertEqual(result["summary"]["total_vulnerabilities"], 2)


# ---------------------------------------------------------------------------
# Persistencia
# ---------------------------------------------------------------------------
class PersistenceTests(TestCase):
    def test_from_result_guarda_jerarquia(self):
        service = ScanService(client=_FakeClient())
        result = service.scan_file("requirements.txt", "Django==5.0.6")
        scan = Scan.from_result(result)
        self.assertEqual(scan.overall_risk_level, "HIGH")
        self.assertEqual(scan.dependencies.count(), 1)
        self.assertEqual(scan.dependencies.first().vulnerabilities.count(), 2)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------
class EndpointTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_health(self):
        response = self.client.get(reverse("securescan:health"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")

    def test_scan_rechaza_extension_invalida(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        bad = SimpleUploadedFile("foo.csv", b"data", content_type="text/csv")
        response = self.client.post(
            reverse("securescan:scan"), {"file": bad}, format="multipart"
        )
        self.assertEqual(response.status_code, 400)

    @override_settings(REQUIRE_API_KEY=True, API_KEYS=["secreta-123"])
    def test_historial_exige_api_key_cuando_esta_activa(self):
        sin_clave = self.client.get(reverse("securescan:scan-list"))
        self.assertEqual(sin_clave.status_code, 403)

        con_clave = self.client.get(
            reverse("securescan:scan-list"), HTTP_X_API_KEY="secreta-123"
        )
        self.assertEqual(con_clave.status_code, 200)
