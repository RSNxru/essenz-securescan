# Changelog

Todas las novedades relevantes de Essenz SecureScan.
El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.0.0/)
y el versionado [SemVer](https://semver.org/lang/es/).

## [Unreleased]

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

[Unreleased]: https://example.com/essenz/securescan
