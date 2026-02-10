.PHONY: help build up down logs shell-backend shell-frontend migrate test clean dev-backend dev-frontend install-backend install-frontend

help:
	@echo "AI Business Automation Agent - Makefile Commands"
	@echo ""
	@echo "  make build           - Build all Docker images"
	@echo "  make up              - Start all services"
	@echo "  make down            - Stop all services"
	@echo "  make logs            - View logs from all services"
	@echo "  make shell-backend   - Open shell in backend container"
	@echo "  make shell-frontend  - Open shell in frontend container"
	@echo "  make migrate         - Run database migrations"
	@echo "  make test            - Run tests"
	@echo "  make clean           - Remove all containers and volumes"
	@echo "  make dev-backend     - Run backend in development mode"
	@echo "  make dev-frontend    - Run frontend in development mode"
	@echo "  make install-backend - Install backend dependencies"
	@echo "  make install-frontend- Install frontend dependencies"
	@echo ""
	@echo "Ports:"
	@echo "  Frontend:   http://localhost:3000"
	@echo "  Backend:    http://localhost:8000"
	@echo "  API Docs:   http://localhost:8000/docs"
	@echo "  PostgreSQL: localhost:5433"
	@echo "  Redis:      localhost:6380"

build:
	docker compose -f docker/docker-compose.yml build

up:
	docker compose -f docker/docker-compose.yml up -d

down:
	docker compose -f docker/docker-compose.yml down

logs:
	docker compose -f docker/docker-compose.yml logs -f

shell-backend:
	docker exec -it ai-automation-backend bash

shell-frontend:
	docker exec -it ai-automation-frontend sh

migrate:
	docker exec ai-automation-backend alembic upgrade head

test:
	cd backend && python -m pytest

clean:
	docker compose -f docker/docker-compose.yml down -v

dev-backend:
	cd backend && uvicorn app.main:app --reload --port 8000

dev-frontend:
	cd frontend && npm run dev

install-backend:
	cd backend && pip install -r requirements.txt

install-frontend:
	cd frontend && npm install
