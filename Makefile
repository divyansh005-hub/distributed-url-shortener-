# ================================================================
# Makefile — Shorten.io Developer Commands
#
# Usage: make <target>
# Requires: GNU Make (Linux/macOS) or `winget install GnuWin32.Make` on Windows
# ================================================================

.PHONY: help install dev test lint format migrate seed clean docker-up docker-down \
        bench-redirect bench-write bench-mixed bench-spike bench-all

# ── Default ──────────────────────────────────────────────────
help: ## Show this help menu
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'

# ── Setup ────────────────────────────────────────────────────
install: ## Install all project dependencies
	pip install -r requirements-ci.txt

dev: ## Start the development server (hot-reload)
	uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload --log-level info

workers: ## Start analytics + flush workers in the background
	python -m app.workers.analytics_worker & python -m app.workers.flush_worker &

frontend: ## Start the Vite frontend dev server
	cd frontend && npm run dev

# ── Docker ───────────────────────────────────────────────────
docker-up: ## Start all infrastructure (Postgres, Redis x3)
	docker-compose up -d

docker-down: ## Stop all infrastructure containers
	docker-compose down

docker-prod: ## Start the full production stack (Nginx, API, workers)
	docker-compose -f docker-compose.prod.yml up -d

docker-prod-down: ## Stop the production stack
	docker-compose -f docker-compose.prod.yml down

# ── Database ─────────────────────────────────────────────────
migrate: ## Run all pending Alembic migrations
	alembic upgrade head

migrate-new: ## Create a new Alembic migration (usage: make migrate-new MSG="add index")
	alembic revision --autogenerate -m "$(MSG)"

migrate-down: ## Roll back the last migration
	alembic downgrade -1

seed: ## Seed the database with realistic demo data
	python scripts/seed_demo.py

# ── Quality ──────────────────────────────────────────────────
test: ## Run the full test suite
	pytest tests/ -v

test-cov: ## Run tests with coverage report
	pytest tests/ -v --cov=app --cov-report=term-missing --cov-report=html:reports/coverage

lint: ## Lint with Ruff
	ruff check app/ tests/ benchmarks/

format: ## Auto-format with Ruff
	ruff format app/ tests/ benchmarks/

check: lint test ## Run lint + tests (pre-push gate)

# ── Benchmarking ─────────────────────────────────────────────
bench-redirect: ## Run redirect (hot cache) benchmark — 500 users, 90s
	locust -f benchmarks/scenarios/redirect_load.py \
		--host http://localhost:8000 --headless \
		--users 500 --spawn-rate 50 --run-time 90s \
		--csv benchmarks/results/redirect --only-summary

bench-write: ## Run URL creation benchmark — 50 users, 60s
	locust -f benchmarks/scenarios/write_load.py \
		--host http://localhost:8000 --headless \
		--users 50 --spawn-rate 5 --run-time 60s \
		--csv benchmarks/results/write --only-summary

bench-mixed: ## Run mixed production traffic benchmark — 200 users, 180s
	locust -f locustfile.py \
		--host http://localhost:8000 --headless \
		--users 200 --spawn-rate 20 --run-time 180s \
		--csv benchmarks/results/mixed --only-summary

bench-spike: ## Run spike (viral burst) benchmark — auto shape, 240s
	locust -f benchmarks/scenarios/spike_load.py \
		--host http://localhost:8000 --headless \
		--run-time 240s \
		--csv benchmarks/results/spike --only-summary

bench-all: ## Run all benchmark scenarios sequentially
	bash benchmarks/run_all.sh

bench-ui: ## Open Locust Web UI (interactive mode)
	locust -f locustfile.py --host http://localhost:8000

bench-analyze: ## Analyze the last redirect benchmark CSV
	python benchmarks/analyze_results.py benchmarks/results/redirect_stats.csv

# ── Cleanup ──────────────────────────────────────────────────
clean: ## Remove Python cache files and build artifacts
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	rm -rf .pytest_cache/ reports/ dist/ build/

.DEFAULT_GOAL := help
