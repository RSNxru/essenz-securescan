<img src=".github/banner.png" alt="Essenz SecureScan: encuentra dependencias con vulnerabilidades conocidas" width="100%">

# Essenz SecureScan

[![CI](https://github.com/RSNxru/essenz-securescan/actions/workflows/ci.yml/badge.svg)](https://github.com/RSNxru/essenz-securescan/actions/workflows/ci.yml)
[![Docker](https://github.com/RSNxru/essenz-securescan/actions/workflows/docker-publish.yml/badge.svg)](https://github.com/RSNxru/essenz-securescan/actions/workflows/docker-publish.yml)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

Microservicio del **Nivel 2 (Seguridad)** del ecosistema **Essenz** · *Proyecto 4*.

Escáner de dependencias vulnerables: recibe un `requirements.txt` (Python) o un
`package.json` (Node), extrae las dependencias y consulta la **NVD API** (NIST)
para reportar **CVEs**, **severidad** y el **nivel de riesgo general**. Además
persiste cada escaneo para historial y auditoría.

## Stack

- Python 3.12 · Django 5 · Django REST Framework
- `requests` para consumir la NVD API (por CPE, con fallback a keyword)
- `drf-spectacular` para documentación viva (Swagger / Redoc)
- PostgreSQL (historial) · Redis (caché de NVD + throttling)
- Docker + Docker Compose · Gunicorn + WhiteNoise
- Calidad: ruff · black · pytest · pre-commit · GitHub Actions

## Características

- ✅ Subida de manifiestos (`multipart/form-data`).
- ✅ Parseo de `requirements.txt` y `package.json` (incl. extras, scopes npm, semver).
- ✅ Consulta a la NVD por **CPE** (`virtualMatchString`) cuando hay versión exacta.
- ✅ **Caché** de respuestas de la NVD para respetar límites de tasa.
- ✅ Consultas **en paralelo** (I/O-bound) para escaneos rápidos.
- ✅ **Historial** persistido con endpoints de listado y detalle.
- ✅ **Riesgo general** agregado + desglose por severidad.
- ✅ Throttling, paginación, logging y endurecimiento en producción.
- ✅ Comando CLI `scan_file` (con `--fail-on` para CI/CD).
- ✅ Panel de administración.

## Estructura

```
essenz-securescan/
├── Dockerfile · docker-compose.yml · entrypoint.sh · gunicorn.conf.py
├── requirements.txt · requirements-dev.txt
├── pyproject.toml · Makefile · .pre-commit-config.yaml · .editorconfig
├── .github/workflows/ci.yml
├── samples/                 # manifiestos de ejemplo para probar
├── manage.py
├── config/                  # Proyecto Django
│   ├── settings.py · urls.py · wsgi.py · asgi.py
└── securescan/              # App del escáner
    ├── parsers.py           # Lee requirements.txt / package.json
    ├── cpe.py               # Construcción de CPE para la NVD
    ├── services.py          # NVDClient + ScanService (lógica de negocio)
    ├── models.py            # Scan / ScannedDependency / VulnerabilityRecord
    ├── serializers.py       # Entrada + salida + historial
    ├── views.py             # Endpoints (scan, historial, health)
    ├── admin.py
    ├── urls.py
    ├── migrations/
    ├── management/commands/scan_file.py
    └── tests.py
```

## Puesta en marcha (Docker)

```bash
cp .env.example .env          # ajusta NVD_API_KEY si la tienes
docker compose up --build     # levanta web + PostgreSQL + Redis
```

La API queda disponible en `http://localhost:8000`. Las migraciones se aplican
solas en el arranque (vía `entrypoint.sh`).

| Recurso              | URL                                               |
|----------------------|---------------------------------------------------|
| Escaneo              | `POST http://localhost:8000/api/securescan/scan/` |
| Historial (lista)    | `GET  http://localhost:8000/api/securescan/scans/` |
| Historial (detalle)  | `GET  http://localhost:8000/api/securescan/scans/{id}/` |
| Salud                | `GET  http://localhost:8000/api/securescan/health/` |
| Swagger UI           | `http://localhost:8000/api/docs/`                 |
| Redoc                | `http://localhost:8000/api/redoc/`                |
| Esquema OpenAPI      | `http://localhost:8000/api/schema/`               |
| Admin                | `http://localhost:8000/admin/`                    |

> Atajos: `make up`, `make test`, `make logs`, `make scan FILE=samples/package.json`.

## Uso del endpoint

`multipart/form-data` con un campo `file` (y `persist` opcional):

```bash
# Con el sample de Node incluido en el repo:
curl -X POST http://localhost:8000/api/securescan/scan/ \
  -F "file=@samples/package.json"
```

Para probar con **dependencias Python vulnerables**, crea un manifiesto al vuelo
(no incluimos un `requirements.txt` vulnerable en el repo para que Dependabot no
intente "arreglarlo"):

```bash
cat > /tmp/requirements.txt <<'EOF'
Django==3.2.0
requests==2.19.1
Flask==0.12.2
EOF
curl -X POST http://localhost:8000/api/securescan/scan/ -F "file=@/tmp/requirements.txt"
```

### Respuesta (ejemplo abreviado)

```json
{
  "scan_id": 12,
  "filename": "requirements.txt",
  "ecosystem": "pypi",
  "summary": {
    "total_dependencies": 5,
    "total_vulnerabilities": 9,
    "overall_risk_level": "HIGH",
    "severity_breakdown": {"CRITICAL": 0, "HIGH": 3, "MEDIUM": 4, "LOW": 2, "NONE": 0}
  },
  "dependencies": [
    {
      "name": "Django",
      "version": "3.2.0",
      "ecosystem": "pypi",
      "risk_level": "HIGH",
      "vulnerability_count": 3,
      "vulnerabilities": [
        {"cve_id": "CVE-2022-XXXX", "severity": "HIGH", "cvss_score": 7.5, "description": "...", "references": ["..."]}
      ],
      "error": null
    }
  ]
}
```

## Uso desde CLI (sin HTTP)

```bash
docker compose exec web python manage.py scan_file samples/package.json --save
# Útil en pipelines: falla si el riesgo alcanza HIGH o más.
docker compose exec web python manage.py scan_file samples/package.json --fail-on HIGH
```

## Desarrollo local (sin Docker)

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python manage.py migrate
python manage.py runserver
pre-commit install   # activa los hooks de calidad
```

Sin `DATABASE_URL` ni `REDIS_URL` definidos, el servicio usa **SQLite** y caché
**en memoria** para arrancar al instante.

## Pruebas y calidad

```bash
pytest                 # tests + cobertura
ruff check .           # linting
black .                # formateo
# Dentro de Docker: make test / make lint / make format
```

## Configuración

Todas las opciones se controlan por variables de entorno (ver `.env.example`).
Destacan:

| Variable             | Por defecto                | Descripción                                   |
|----------------------|----------------------------|-----------------------------------------------|
| `DATABASE_URL`       | *(SQLite)*                 | URL de PostgreSQL en producción.              |
| `REDIS_URL`          | *(LocMem)*                 | Backend de caché/throttling.                  |
| `NVD_API_KEY`        | *(vacío)*                  | Clave de la NVD (más límite de tasa).         |
| `NVD_CACHE_TTL`      | `21600` (6 h)              | TTL de la caché de resultados NVD.            |
| `NVD_MAX_WORKERS`    | `4`                        | Hilos para consultas paralelas a la NVD.      |
| `SCAN_THROTTLE_RATE` | `30/min`                   | Límite del endpoint de escaneo.               |

## Autorización por API key

Para consumo entre servicios del ecosistema, activa la autorización:

```env
REQUIRE_API_KEY=true
API_KEYS=clave-servicio-a,clave-servicio-b
```

Con ello, los endpoints de escaneo e historial exigen la cabecera `X-API-Key`:

```bash
curl -X POST http://localhost:8000/api/securescan/scan/ \
  -H "X-API-Key: clave-servicio-a" \
  -F "file=@samples/package.json"
```

En desarrollo (`REQUIRE_API_KEY=false`, por defecto) el acceso es abierto. El
endpoint de salud nunca exige clave. Swagger muestra el botón **Authorize**.

## Despliegue en producción

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
```

El override de producción usa Gunicorn (sin autoreload), desactiva `DEBUG`
(activando cabeceras de seguridad y `collectstatic`) y reinicia siempre.
Recuerda definir `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, `DATABASE_URL`,
`REDIS_URL` y, si procede, `REQUIRE_API_KEY`/`API_KEYS`.

### Imagen publicada (GHCR)

Cada push a `main` (y cada tag `v*`) publica la imagen en GitHub Container
Registry mediante el workflow `Docker`:

```bash
docker pull ghcr.io/rsnxru/essenz-securescan:latest
docker run --rm -p 8000:8000 --env-file .env ghcr.io/rsnxru/essenz-securescan:latest
```

Etiquetas disponibles: `latest`, el nombre de la rama, `sha-<corto>` y la
versión semántica del tag (p. ej. `1.2.0`).

## Notas sobre la NVD API

- La API funciona **sin clave**, pero con `NVD_API_KEY` los límites de tasa son
  mucho mayores. Solicítala en
  <https://nvd.nist.gov/developers/request-an-api-key>.
- La correlación versión↔CVE usa un `virtualMatchString` con comodín en el
  *vendor*. Para precisión total, el siguiente paso es resolver el **CPE exacto**
  de cada paquete vía la *Products API* de la NVD (ver `securescan/cpe.py`).

## Licencia

[MIT](LICENSE).

## El ecosistema Essenz

| Repositorio | Qué hace |
| --- | --- |
| [essenz-master-orchestrator](https://github.com/RSNxru/essenz-master-orchestrator) | Gateway y Docker Compose que levantan los tres servicios |
| [essenz-auth](https://github.com/RSNxru/essenz-auth) | Usuarios, roles y tokens JWT |
| [essenz-notifications](https://github.com/RSNxru/essenz-notifications) | Envío por Email, Telegram, Discord y WhatsApp |
| [essenz-events](https://github.com/RSNxru/essenz-events) | Registro y procesamiento asíncrono de eventos |
| **essenz-securescan** (este repositorio) | Escáner de dependencias vulnerables |
| [essenz-portal](https://github.com/RSNxru/essenz-portal) | Landing y acceso a los proyectos |

---

Hecho por [Jesús Ríos Valdivia](https://github.com/RSNxru). Más proyectos en [nxru.me](https://www.nxru.me).
