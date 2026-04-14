.PHONY: up down db-up db-down backend frontend dev

# 指定虚拟环境路径
VENV = .venv
BIN = $(VENV)/bin

up: db-up
	@echo "Database and Redis are running in Docker."
	@echo "Start backend locally with: make backend"
	@echo "Start frontend locally with: make frontend"

dev: db-up
	@echo "Starting backend and frontend locally..."
	make -j 2 backend frontend

down:
	docker compose down

db-down:
	docker compose stop db redis

db-up:
	docker compose up -d db redis
	@echo "Waiting for DB and Redis..."
	sleep 5

backend:
	cd backend && export DB_PORT=5434 && ../$(BIN)/uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

frontend:
	cd frontend && npm run dev
