#!/bin/sh
# ---- Essenz SecureScan · entrypoint -------------------------------------
# Prepara la aplicación antes de ceder el control al CMD (gunicorn/runserver).
set -e

echo "[entrypoint] Aplicando migraciones..."
python manage.py migrate --noinput

# collectstatic solo es relevante en producción (DEBUG=False).
if [ "${DJANGO_DEBUG}" != "true" ] && [ "${DJANGO_DEBUG}" != "True" ]; then
    echo "[entrypoint] Recolectando estáticos..."
    python manage.py collectstatic --noinput
fi

echo "[entrypoint] Arrancando: $*"
exec "$@"
