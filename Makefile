.PHONY: up down logs test lint codex-login codex-status bootstrap

bootstrap:
	test -f .env || cp .env.example .env
	docker compose build

up:
	docker compose up -d

down:
	docker compose down

logs:
	docker compose logs -f api worker web

test:
	docker compose run --rm api pytest -q

lint:
	docker compose run --rm api ruff check app tests

codex-login:
	docker compose run --rm -it api codex login --device-auth

codex-status:
	docker compose run --rm api codex login status
