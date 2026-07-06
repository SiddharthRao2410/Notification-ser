# ==============================================================
# Makefile — TestMate Notification Service
# ==============================================================
# Common development commands for the service.
# ==============================================================

.PHONY: help install dev test lint format type-check docker-build docker-up docker-down clean

# Default target
help: ## Show this help message
	@echo "TestMate Notification Service — Development Commands"
	@echo "===================================================="
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'

# ── Setup ────────────────────────────────────────────────────────

install: ## Install all dependencies
	pip install -r requirements.txt

setup: install ## Full project setup (install + env file)
	@if [ ! -f .env ]; then cp .env.example .env; echo "Created .env from .env.example"; fi
	@mkdir -p logs

# ── Development ──────────────────────────────────────────────────

dev: ## Start the development server with auto-reload
	uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# ── Testing ──────────────────────────────────────────────────────

test: ## Run all tests
	pytest

test-unit: ## Run unit tests only
	pytest tests/unit/ -v

test-integration: ## Run integration tests only
	pytest tests/integration/ -v

test-cov: ## Run tests with coverage report
	pytest --cov=app --cov-report=html --cov-report=term-missing

# ── Code Quality ─────────────────────────────────────────────────

lint: ## Run linter (ruff)
	ruff check app/ tests/

format: ## Auto-format code (ruff)
	ruff format app/ tests/
	ruff check --fix app/ tests/

type-check: ## Run type checker (mypy)
	mypy app/

quality: lint type-check ## Run all code quality checks

# ── Docker ───────────────────────────────────────────────────────

docker-build: ## Build Docker image
	docker build -t testmate-notification-service .

docker-up: ## Start services with Docker Compose
	docker-compose up -d

docker-down: ## Stop Docker Compose services
	docker-compose down

docker-logs: ## Follow Docker Compose logs
	docker-compose logs -f notification-service

# ── Cleanup ──────────────────────────────────────────────────────

clean: ## Remove build artifacts and caches
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .mypy_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .ruff_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name htmlcov -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name .coverage -delete 2>/dev/null || true
	rm -rf dist/ build/ *.egg-info/
