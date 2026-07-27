"""
benchmarks/scenarios/mixed_load.py
────────────────────────────────────────────────────────────────────────────────
Scenario: Realistic Mixed Traffic

PURPOSE:
    Simulates real-world production traffic with multiple concurrent
    user archetypes operating simultaneously:

        - LinkReader   (80%): regular users following short links (cache hit path)
        - LinkCreator  (15%): app/API clients creating new URLs
        - AnalyticsUser( 5%): dashboard consumers polling analytics

    This is the most representative benchmark for overall system health.

TARGET:
    Aggregated p99 < 25ms | Throughput > 2,000 req/sec | Error rate < 0.5%

USAGE:
    locust -f benchmarks/scenarios/mixed_load.py \
        --host http://localhost:8000 \
        --headless \
        --users 300 \
        --spawn-rate 30 \
        --run-time 180s \
        --csv benchmarks/results/mixed_$(date +%Y%m%d_%H%M)
"""

import random
import string

from locust import HttpUser, between, task

_WARM_CODES: list[str] = []
_POOL_SIZE = 150


def _random_url() -> str:
    slug = "".join(random.choices(string.ascii_lowercase + string.digits, k=12))
    return f"https://mixed-bench.example.com/{slug}"


class LinkReader(HttpUser):
    """80% of traffic — users following short links."""

    weight = 80
    wait_time = between(0.1, 0.5)

    def on_start(self) -> None:
        if len(_WARM_CODES) < _POOL_SIZE:
            resp = self.client.post("/api/v1/urls", json={"url": _random_url()}, name="/api/v1/urls [SEED]")
            if resp.status_code == 201:
                code = resp.json().get("short_code")
                if code:
                    _WARM_CODES.append(code)

    @task
    def follow_link(self) -> None:
        if not _WARM_CODES:
            return
        code = random.choice(_WARM_CODES)
        self.client.get(f"/{code}", allow_redirects=False, name="GET /{short_code} [READ]")


class LinkCreator(HttpUser):
    """15% of traffic — API clients creating URLs."""

    weight = 15
    wait_time = between(0.5, 2.0)

    @task
    def shorten(self) -> None:
        resp = self.client.post(
            "/api/v1/urls",
            json={"url": _random_url()},
            name="POST /api/v1/urls [WRITE]",
        )
        if resp.status_code == 201:
            code = resp.json().get("short_code")
            if code and len(_WARM_CODES) < _POOL_SIZE:
                _WARM_CODES.append(code)


class AnalyticsUser(HttpUser):
    """5% of traffic — dashboard users polling metrics."""

    weight = 5
    wait_time = between(5.0, 15.0)  # Metrics consumers poll infrequently

    @task
    def check_metrics(self) -> None:
        self.client.get("/metrics", name="GET /metrics [DASHBOARD]")

    @task
    def health_check(self) -> None:
        self.client.get("/health", name="GET /health [MONITOR]")
