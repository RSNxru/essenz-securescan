# ---- Essenz SecureScan · imagen optimizada -------------------------------
FROM python:3.14-slim AS base

# Evita .pyc y fuerza salida sin buffer (logs en tiempo real).
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Dependencias del sistema mínimas (curl para healthcheck; libpq para psycopg).
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl libpq5 \
    && rm -rf /var/lib/apt/lists/*

# Instala dependencias primero para aprovechar la caché de capas.
COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

# Copia el código del proyecto.
COPY . .

# Entrypoint ejecutable.
RUN chmod +x /app/entrypoint.sh

# Usuario no-root por seguridad.
RUN adduser --disabled-password --gecos "" appuser \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

ENTRYPOINT ["/app/entrypoint.sh"]

# Arranque por defecto en producción con Gunicorn.
CMD ["gunicorn", "config.wsgi:application", "-c", "gunicorn.conf.py"]
