# Guía de contribución

¡Gracias por contribuir a Essenz SecureScan!

## Flujo de trabajo

1. Crea una rama desde `main`: `git checkout -b feat/mi-cambio`.
2. Instala el entorno de desarrollo:
   ```bash
   pip install -r requirements-dev.txt
   pre-commit install
   ```
3. Realiza tus cambios con tests.
4. Asegúrate de que pasa todo:
   ```bash
   ruff check .
   black --check .
   pytest
   ```
5. Si tocaste modelos, genera migraciones: `python manage.py makemigrations`.
6. Abre un Pull Request describiendo el cambio.

## Estilo

- **ruff** + **black** (línea de 100). Los hooks de pre-commit lo aplican.
- Imports ordenados (ruff isort).
- Mensajes de commit en estilo [Conventional Commits](https://www.conventionalcommits.org/es/)
  (`feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`).

## Convenciones del proyecto

- La lógica de negocio vive en `services.py`, no en las vistas.
- Toda nueva configuración se lee por variable de entorno (ver `.env.example`).
- Documenta los endpoints con `@extend_schema` (drf-spectacular).
