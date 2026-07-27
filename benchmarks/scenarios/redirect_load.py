"""
benchmarks/scenarios/redirect_load.py
────────────────────────────────────────────────────────────────────────────────
Scenario: Isolated Redirect Benchmark (Cache-Hit Path)

PURPOSE:
    Measures the maximum throughput and latency of the single most critical
    endpoint: GET /{short_code}.

    This scenario pre-warms the Redis cache during on_start, then sends
    100% redirect requests to measure the hot-cache code path in isolation.

    This is the benchmark that should demonstrate <5ms p99 latency.

TARGET:
    p50 < 2ms | p95 < 4ms | p99 < 5ms | Throughput > 5,000 req/sec

USAGE:
    # Ramp to 1,000 users over 60 seconds, run for 3 minutes
    locust -f benchmarks/scenarios/redirect_load.py \
        --host http://localhost:8000 \
        --headless \
        --users 1000 \
        --spawn-rate 100 \
        --run-time 180s \
        --csv benchmarks/results/redirect_$(date +%Y%m%d_%H%M)
"""

import random
import string

from locust import HttpUser, constant_pacing, task

# Shared pool — populated by the first user on_start to ensure all
# subsequent users redirect to the same warm URLs (maximises cache hits).
_WARM_CODES: list[str] = []
_POOL_SIZE = 50  # Small pool → high cache hit ratio


def _random_url() -> str:
    suffix = "".join(random.choices(string.ascii_lowercase, k=12))
    return f"https://redirect-bench.example.com/{suffix}"


class RedirectOnlyUser(HttpUser):
    """
    100% redirect traffic. No creates, no analytics.

    constant_pacing(0): send requests as fast as possible (no think time).
    This stress-tests the actual server capacity rather than simulated think time.
    """

    # constant_pacing(N) = maintain exactly 1 request per N seconds per user.
    # Set to 0.05 (20 req/sec/user) to approach server limits at 500 users.
    wait_time = constant_pacing(0.05)

    def on_start(self) -> None:
        """Seed the warm code pool (only first few users do meaningful work)."""
        if len(_WARM_CODES) >= _POOL_SIZE:
            return
        resp = self.client.post(
            "/api/v1/urls",
            json={"url": _random_url()},
            name="/api/v1/urls [SEED]",
        )
        if resp.status_code == 201:
            code = resp.json().get("short_code")
            if code:
                _WARM_CODES.append(code)

    @task
    def redirect(self) -> None:
        """
        The hot path. Should be served entirely from Redis cache after warm-up.

        Measures: network I/O + Redis GET + HTTP response serialization.
        """
        if not _WARM_CODES:
            return
        code = random.choice(_WARM_CODES)
        with self.client.get(
            f"/{code}",
            allow_redirects=False,
            name="GET /{short_code} [HOT-CACHE]",
            catch_response=True,
        ) as resp:
            if resp.status_code == 307:
                resp.success()
            elif resp.status_code == 404:
                resp.failure("Short code not found — cache may have expired")
            else:
                resp.failure(f"Unexpected status: {resp.status_code}")
