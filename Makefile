.PHONY: up down logs test lint format train

up:
	docker compose --env-file .env -f infra/docker-compose.yml up --build -d

down:
	docker compose --env-file .env -f infra/docker-compose.yml down

logs:
	docker compose --env-file .env -f infra/docker-compose.yml logs -f

test:
	python -m pytest

lint:
	ruff check .

format:
	ruff format .

train:
	python -m ml.train
