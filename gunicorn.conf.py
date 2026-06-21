"""Configuración de Gunicorn para Essenz SecureScan."""
import multiprocessing
import os

bind = os.getenv("GUNICORN_BIND", "0.0.0.0:8000")
# Regla habitual: (2 x núcleos) + 1, configurable por entorno.
workers = int(os.getenv("GUNICORN_WORKERS", multiprocessing.cpu_count() * 2 + 1))
# Hilos por worker: el escaneo es I/O-bound (consultas a la NVD).
threads = int(os.getenv("GUNICORN_THREADS", 4))
timeout = int(os.getenv("GUNICORN_TIMEOUT", 120))
accesslog = "-"   # stdout
errorlog = "-"    # stderr
loglevel = os.getenv("GUNICORN_LOGLEVEL", "info")
