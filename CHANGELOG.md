# Changelog

Todas las novedades relevantes de Essenz SecureScan.
El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.0.0/)
y el versionado [SemVer](https://semver.org/lang/es/).

## [Unreleased]

### Changed
- Publicación automática de la imagen en GHCR (workflow `Docker`) y badges en el README.
- Actualización de dependencias y actions: `djangorestframework` 3.17.1,
  `ruff` 0.15.18, `pytest-django` 4.12.0, `pytest-cov` 7.1.0,
  `actions/checkout` v7, `actions/setup-python` v6.
- Dependabot ignora saltos de major de la imagen base Python (Django 5.0 soporta 3.10–3.12).
- Se retira el fixture pip vulnerable del repo (Dependabot escanea cualquier
  `.txt`); el demo Python se documenta con un heredoc y se conserva
  `samples/package.json` como sample en disco.

## [0.1.0] - 2026-06-21

### Added
- Endpoint `POST /api/securescan/scan/`: sube `requirements.txt` o `package.json`
  y obtén vulnerabilidades (CVEs), severidad y riesgo general.
- Integración con la NVD API (NIST): consulta por CPE (`virtualMatchString`) con
  fallback a búsqueda por palabra clave.
- Caché de resultados de la NVD (Redis / LocMem) para respetar límites de tasa.
- Consultas en paralelo (ThreadPoolExecutor) para acelerar escaneos grandes.
- Persistencia del historial de escaneos (modelos `Scan`, `ScannedDependency`,
  `VulnerabilityRecord`) + endpoints `GET /scans/` y `GET /scans/{id}/`.
- Panel de administración para inspeccionar escaneos.
- Comando de gestión `scan_file` para CI/CD (con `--fail-on`).
- Endpoint de salud `GET /api/securescan/health/`.
- Documentación viva con drf-spectacular (Swagger / Redoc).
- Contenedorización: Dockerfile optimizado + docker-compose (web + PostgreSQL + Redis).
- Throttling, paginación, logging y endurecimiento de seguridad en producción.
- Autorización opcional por API key (`X-API-Key`) para consumo entre servicios.
- Manejo de errores uniforme (`{"error": {...}}`) vía exception handler de DRF.
- Override de producción `docker-compose.prod.yml` (Gunicorn + DEBUG off).
- Tooling: ruff, black, pytest, pre-commit, Makefile y CI con GitHub Actions.
- Comunidad: Dependabot, SECURITY.md, CONTRIBUTING.md, plantillas de PR/issue.

[Unreleased]: https://github.com/RSNxru/essenz-securescan/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/RSNxru/essenz-securescan/releases/tag/v0.1.0
