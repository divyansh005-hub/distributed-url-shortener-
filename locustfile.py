"""
locustfile.py — Main entry point for Locust benchmarking.

This file defines the default mixed-traffic scenario that mirrors
real-world usage: predominantly redirects with a smaller proportion
of URL creation and analytics read operations.

USAGE:
    # Interactive UI mode (recommended for exploration)
    locust -f locustfile.py --host http://localhost:8000

    # Headless CI/automated mode
    locust -f locustfile.py \
        --host http://localhost:8000 \
        --headless \
        --users 500 \
        --spawn-rate 50 \
        --run-time 120s \
        --csv benchmarks/results/run_$(date +%Y%m%d_%H%M)

Scenario weights (mirroring real-world read/write ratio):
    - 85%: Redirect (cache-hit path — hottest code path)
    - 10%: URL creation (write path — exercises DB + cache SET)
    -  5%: Analytics read (exercises aggregated statistics endpoint)

See benchmarks/ directory for isolated single-scenario tests.
"""

import random
import string

from locust import HttpUser, between, task

# ── Shared pool of short codes ────────────────────────────────────────────────
# Pre-seeded short codes shared across users, simulating a warm cache.
# Workers populate this on startup; redirectors pull from it.
_WARM_SHORT_CODES: list[str] = []
_MAX_POOL_SIZE = 200


# ── Helper ────────────────────────────────────────────────────────────────────

def _random_url() -> str:
    slug = "".join(random.choices(string.ascii_lowercase + string.digits, k=10))
    return f"https://benchmark-target.example.com/path/{slug}"


# ── User class ────────────────────────────────────────────────────────────────

class MixedTrafficUser(HttpUser):
    """
    Simulates a realistic end-user of the URL shortener.

    Wait time: 100–300ms between requests, modelling think-time.
    This gives a per-user throughput of ~4–10 req/sec.
    At 500 concurrent users → estimated 2,000–5,000 req/sec aggregate.
    """

    wait_time = between(0.1, 0.3)

    def on_start(self) -> None:
        """Warm up by creating one URL to seed the redirect pool."""
        resp = self.client.post(
            "/api/v1/urls",
            json={"url": _random_url()},
            name="/api/v1/urls [WARM-UP]",
        )
        if resp.status_code == 201:
            code = resp.json().get("short_code")
            if code and len(_WARM_SHORT_CODES) < _MAX_POOL_SIZE:
                _WARM_SHORT_CODES.append(code)

    # ── Task: Redirect (cache-hit path) ──────────────────────────────────────

    @task(85)
    def redirect_cached(self) -> None:
        """
        GET /{short_code} — the critical hot path.

        On first hit: DB lookup + Redis SETEX (cache miss).
        On subsequent hits: Redis GET only (cache hit, ~1ms).

        allow_redirects=False: measures ONLY the FastAPI processing
        time, not the downstream server's response time.
        """
        if not _WARM_SHORT_CODES:
            return
        code = random.choice(_WARM_SHORT_CODES)
        self.client.get(
            f"/{code}",
            allow_redirects=False,
            name="GET /{short_code} [REDIRECT]",
        )

    # ── Task: URL Creation ────────────────────────────────────────────────────

    @task(10)
    def create_short_url(self) -> None:
        """
        POST /api/v1/urls — write path.

        Exercises: Pydantic validation → DB INSERT → Redis SETEX.
        Populates _WARM_SHORT_CODES to keep the redirect pool warm.
        """
        resp = self.client.post(
            "/api/v1/urls",
            json={"url": _random_url()},
            name="POST /api/v1/urls [CREATE]",
        )
        if resp.status_code == 201:
            code = resp.json().get("short_code")
            if code and len(_WARM_SHORT_CODES) < _MAX_POOL_SIZE:
                _WARM_SHORT_CODES.append(code)

    # ── Task: Analytics Read ──────────────────────────────────────────────────

    @task(5)
    def read_metrics(self) -> None:
        """
        GET /metrics — system metrics endpoint.

        Low-weight task exercising the metrics/stats read path.
        """
        self.client.get("/metrics", name="GET /metrics [ANALYTICS]")
