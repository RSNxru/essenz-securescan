"""
Capa de servicio de Essenz SecureScan.

Contiene:
  * `NVDClient`   — cliente sobre la NVD API (NIST), con consulta por CPE,
                    fallback a keyword y caché de resultados.
  * `ScanService` — orquesta el escaneo: parsea, consulta en paralelo y agrega
                    el riesgo general.

La lógica de negocio vive aquí (no en las vistas) para mantener las vistas
delgadas y permitir pruebas unitarias sin pasar por HTTP/DRF.
"""
from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

import requests
from django.conf import settings
from django.core.cache import cache

from .cpe import build_virtual_match_string
from .parsers import Dependency, parse_manifest

logger = logging.getLogger(__name__)

# Orden de severidad para poder calcular el riesgo "general" (el mayor gana).
_SEVERITY_RANK = {
    "NONE": 0,
    "LOW": 1,
    "MEDIUM": 2,
    "HIGH": 3,
    "CRITICAL": 4,
}

_CACHE_VERSION = "v1"


# ---------------------------------------------------------------------------
# Modelos de resultado
# ---------------------------------------------------------------------------
@dataclass
class Vulnerability:
    cve_id: str
    severity: str           # CRITICAL | HIGH | MEDIUM | LOW | NONE
    cvss_score: float | None
    description: str
    references: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {
            "cve_id": self.cve_id,
            "severity": self.severity,
            "cvss_score": self.cvss_score,
            "description": self.description,
            "references": self.references,
        }


@dataclass
class DependencyReport:
    dependency: Dependency
    vulnerabilities: list[Vulnerability] = field(default_factory=list)
    error: str | None = None  # p. ej. timeout consultando la NVD

    @property
    def risk_level(self) -> str:
        if not self.vulnerabilities:
            return "NONE"
        worst = max(self.vulnerabilities, key=lambda v: _SEVERITY_RANK.get(v.severity, 0))
        return worst.severity

    def as_dict(self) -> dict:
        return {
            **self.dependency.as_dict(),
            "risk_level": self.risk_level,
            "vulnerability_count": len(self.vulnerabilities),
            "vulnerabilities": [v.as_dict() for v in self.vulnerabilities],
            "error": self.error,
        }


class NVDClientError(RuntimeError):
    """Error al comunicarse con la NVD API."""


# ---------------------------------------------------------------------------
# Cliente NVD
# ---------------------------------------------------------------------------
class NVDClient:
    """
    Cliente para la NVD API 2.0.

    Docs: https://nvd.nist.gov/developers/vulnerabilities

    Estrategia de consulta:
      1. Si conocemos la versión exacta → `virtualMatchString` (CPE) para acotar.
      2. Si no → `keywordSearch` (aproximación por nombre).

    Los resultados se cachean (Django cache) para respetar los límites de tasa
    de la NVD y acelerar re-escaneos. Se puede usar sin API key, pero con clave
    los límites son mucho más generosos (var. de entorno `NVD_API_KEY`).
    """

    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        timeout: int | None = None,
        cache_ttl: int | None = None,
        session: requests.Session | None = None,
    ) -> None:
        self.base_url = base_url or settings.NVD_API_BASE_URL
        self.api_key = api_key if api_key is not None else settings.NVD_API_KEY
        self.timeout = timeout or settings.NVD_REQUEST_TIMEOUT
        self.cache_ttl = cache_ttl if cache_ttl is not None else settings.NVD_CACHE_TTL
        self.session = session or requests.Session()

    def _headers(self) -> dict:
        headers = {"User-Agent": "Essenz-SecureScan/0.1"}
        if self.api_key:
            headers["apiKey"] = self.api_key
        return headers

    def _cache_key(self, dependency: Dependency) -> str:
        return (
            f"nvd:{_CACHE_VERSION}:{dependency.ecosystem}:"
            f"{dependency.name.lower()}:{dependency.version or '*'}"
        )

    def search_for_dependency(self, dependency: Dependency) -> list[Vulnerability]:
        """Busca CVEs de una dependencia, usando caché cuando es posible."""
        key = self._cache_key(dependency)
        cached = cache.get(key)
        if cached is not None:
            logger.debug("Cache hit NVD para %s", key)
            return cached

        if dependency.version:
            params = {
                "virtualMatchString": build_virtual_match_string(
                    dependency.name, dependency.version, dependency.ecosystem
                ),
                "resultsPerPage": 50,
            }
        else:
            params = {"keywordSearch": dependency.name, "resultsPerPage": 20}

        vulns = self._request(params)
        cache.set(key, vulns, self.cache_ttl)
        return vulns

    def _request(self, params: dict) -> list[Vulnerability]:
        try:
            response = self.session.get(
                self.base_url,
                params=params,
                headers=self._headers(),
                timeout=self.timeout,
            )
            response.raise_for_status()
        except requests.RequestException as exc:
            logger.warning("Fallo consultando la NVD con %s: %s", params, exc)
            raise NVDClientError(str(exc)) from exc

        return self._parse_cve_payload(response.json())

    @staticmethod
    def _parse_cve_payload(payload: dict) -> list[Vulnerability]:
        vulns: list[Vulnerability] = []
        for item in payload.get("vulnerabilities", []):
            cve = item.get("cve", {})
            cve_id = cve.get("id", "UNKNOWN")

            descriptions = cve.get("descriptions", [])
            description = next(
                (d["value"] for d in descriptions if d.get("lang") == "en"),
                descriptions[0]["value"] if descriptions else "",
            )

            severity, score = NVDClient._extract_severity(cve.get("metrics", {}))
            references = [r["url"] for r in cve.get("references", []) if r.get("url")]

            vulns.append(
                Vulnerability(
                    cve_id=cve_id,
                    severity=severity,
                    cvss_score=score,
                    description=description,
                    references=references[:5],
                )
            )
        return vulns

    @staticmethod
    def _extract_severity(metrics: dict) -> tuple[str, float | None]:
        """Lee la severidad/score priorizando CVSS v3.1 > v3.0 > v2."""
        for key in ("cvssMetricV31", "cvssMetricV30"):
            entries = metrics.get(key)
            if entries:
                data = entries[0].get("cvssData", {})
                return data.get("baseSeverity", "NONE").upper(), data.get("baseScore")
        v2 = metrics.get("cvssMetricV2")
        if v2:
            entry = v2[0]
            return (
                entry.get("baseSeverity", "NONE").upper(),
                entry.get("cvssData", {}).get("baseScore"),
            )
        return "NONE", None


# ---------------------------------------------------------------------------
# Orquestador del escaneo
# ---------------------------------------------------------------------------
class ScanService:
    """Coordina el flujo completo: parseo → consulta NVD → agregación de riesgo."""

    def __init__(self, client: NVDClient | None = None, max_workers: int | None = None) -> None:
        self.client = client or NVDClient()
        self.max_workers = max_workers or settings.NVD_MAX_WORKERS

    def scan_file(self, filename: str, content: str) -> dict:
        dependencies = parse_manifest(filename, content)
        reports = self._scan_dependencies(dependencies)

        summary = self._summarize(reports)
        return {
            "filename": filename,
            "ecosystem": dependencies[0].ecosystem if dependencies else None,
            "summary": summary,
            "dependencies": [r.as_dict() for r in reports],
        }

    def _scan_dependencies(self, dependencies: list[Dependency]) -> list[DependencyReport]:
        if not dependencies:
            return []
        # Consultas a la NVD en paralelo (I/O-bound). La caché reduce la presión
        # sobre los límites de tasa en re-escaneos.
        workers = max(1, min(self.max_workers, len(dependencies)))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            return list(pool.map(self._scan_dependency, dependencies))

    def _scan_dependency(self, dependency: Dependency) -> DependencyReport:
        try:
            vulns = self.client.search_for_dependency(dependency)
            return DependencyReport(dependency=dependency, vulnerabilities=vulns)
        except NVDClientError as exc:
            return DependencyReport(dependency=dependency, error=str(exc))

    @staticmethod
    def _summarize(reports: list[DependencyReport]) -> dict:
        counts = {sev: 0 for sev in _SEVERITY_RANK}
        total_vulns = 0
        for report in reports:
            for vuln in report.vulnerabilities:
                counts[vuln.severity] = counts.get(vuln.severity, 0) + 1
                total_vulns += 1

        overall = "NONE"
        for sev in ("CRITICAL", "HIGH", "MEDIUM", "LOW"):
            if counts.get(sev):
                overall = sev
                break

        return {
            "total_dependencies": len(reports),
            "total_vulnerabilities": total_vulns,
            "overall_risk_level": overall,
            "severity_breakdown": counts,
        }
