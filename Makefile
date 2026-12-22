.PHONY: help lint test build up down logs validate

help:
	@echo "Cloud-Native GitOps Platform — Common Commands"
	@echo "  make lint      Run ruff lint checks"
	@echo "  make test      Run pytest unit tests"
	@echo "  make validate  Validate YAML/JSON & Kubernetes manifests"
	@echo "  make build     Build hardened multi-stage Docker image"
	@echo "  make up        Start full local observability + API stack"
	@echo "  make down      Stop local stack and remove containers"
	@echo "  make logs      Follow platform-api structured JSON logs"

lint:
	cd services/api && ruff check app tests

test:
	cd services/api && pytest -v

validate:
	python3 scripts/validate_manifests.py
	docker compose config -q

build:
	docker build -t platform-api:local ./services/api

up:
	docker compose up -d --build
	@echo "API:        http://localhost:8080/docs"
	@echo "Prometheus: http://localhost:9090"
	@echo "Grafana:    http://localhost:3000 (admin / changeme-local)"

down:
	docker compose down

logs:
	docker compose logs -f api
