# ---- Essenz SecureScan · atajos de desarrollo ----
# Uso: make <target>
.DEFAULT_GOAL := help
.PHONY: help build up down logs shell migrate makemigrations test lint format superuser scan

help: ## Muestra esta ayuda
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}'

build: ## Construye las imágenes
	docker compose build

up: ## Levanta el entorno (web + db + redis)
	docker compose up

down: ## Detiene y elimina los contenedores
	docker compose down

logs: ## Sigue los logs de la web
	docker compose logs -f web

shell: ## Abre una shell en el contenedor web
	docker compose exec web sh

migrate: ## Aplica migraciones
	docker compose exec web python manage.py migrate

makemigrations: ## Genera migraciones
	docker compose exec web python manage.py makemigrations

test: ## Ejecuta la batería de pruebas
	docker compose exec web python manage.py test

lint: ## Linting con ruff
	docker compose exec web ruff check .

format: ## Formatea con black + ruff
	docker compose exec web black .
	docker compose exec web ruff check --fix .

superuser: ## Crea un superusuario para el admin
	docker compose exec web python manage.py createsuperuser

scan: ## Escanea un manifiesto de ejemplo (FILE=samples/python-deps.sample.txt)
	docker compose exec web python manage.py scan_file $(or $(FILE),samples/python-deps.sample.txt)
