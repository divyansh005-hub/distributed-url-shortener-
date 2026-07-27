# Changelog

All notable changes to this project will be documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

---

## [Unreleased]

### Coming Soon
- Phase 6: Locust load testing & benchmark reports
- Phase 7: Kubernetes Helm charts & geo-routing

---

## [0.5.0] — Phase 5: Documentation & CI/CD

### Added
- Comprehensive `README.md` rewrite with Mermaid architecture diagrams, engineering decisions, API docs, and resume highlights
- `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `LICENSE`, `CHANGELOG.md`
- `.github/workflows/ci.yml`: Ruff lint + Pytest (with real Postgres 17 & Redis 7 service containers) + Docker build validation
- `.github/workflows/cd.yml`: Multi-platform Docker build (`amd64`+`arm64`) pushed to GHCR on main branch merges
- `Dockerfile`: Production multi-stage build with non-root user
- `docker-compose.prod.yml`: Production compose with Nginx, resource limits, internal network isolation
- `nginx/nginx.conf`: Reverse proxy with HTTPS, WebSocket upgrade, security headers, gzip
- `.env.example`: Documented environment variable template
- `requirements-ci.txt`: Minimal, project-specific pinned dependencies for CI
- Comprehensive `.gitignore`

---

## [0.4.0] — Phase 4: SaaS Frontend

### Added
- Vite + React + TypeScript frontend application
- TailwindCSS v3 with "Kinetic Obsidian" dark mode design system
- Landing page, Login, Register, and Dashboard pages
- Vite proxy configuration for seamless dev API access
- React Router for client-side navigation

---

## [0.3.2] — Phase 3.2: Security & Production Hardening

### Added
- `User` model with bcrypt password hashing
- JWT authentication (`/api/v1/auth/register`, `/api/v1/auth/login`)
- URL ownership via `owner_id` foreign key
- Sliding window rate limiter using Redis Sorted Sets (ZSET)
- Input validation blocking `javascript:`, `data:`, `file:` URL schemes
- `StructuredLoggingMiddleware` emitting JSON logs with `request_id` and `latency_ms`
- `/ready` endpoint verifying DB + Redis connectivity
- Graceful shutdown (`SIGINT`, `stop_grace_period: 30s`)

---

## [0.3.0] — Phase 3: Event-Driven Analytics

### Added
- `click_events` and `url_statistics` PostgreSQL models
- Redis Streams producer in the redirect endpoint (`XADD`)
- `analytics_worker`: consumes Redis Streams, inserts `click_events`, increments Redis counters
- `flush_worker`: batches Redis counters into PostgreSQL `url_statistics` every 5 seconds
- WebSocket analytics endpoint broadcasting real-time click updates
- `/api/v1/analytics/{short_code}` REST endpoint

---

## [0.2.0] — Phase 2: Caching & Distributed Architecture

### Added
- Redis Cache-Aside pattern for redirect lookups
- Structured Redis cache entries (JSON with `short_code`, `original_url`, `created_at`, `expires_at`)
- Consistent hashing implementation for distributing keys across Redis nodes
- FastAPI lifespan for Redis connection lifecycle management
- TTL support on cached entries

---

## [0.1.0] — Phase 1: Core URL Shortener

### Added
- FastAPI application with async SQLAlchemy 2.x + asyncpg
- `URL` model (`short_code`, `original_url`, `created_at`, `expires_at`)
- Alembic migration support configured for async engine
- `POST /api/v1/urls` — shorten a URL with collision retry logic
- `GET /{short_code}` — redirect with 307, 404 (not found), 410 (expired)
- Docker Compose infrastructure (PostgreSQL 17, Redis 7 x3)
- Initial pytest suite with async fixtures

