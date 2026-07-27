"""
benchmarks/scenarios/write_load.py
────────────────────────────────────────────────────────────────────────────────
Scenario: Isolated Write Benchmark (URL Creation Path)

PURPOSE:
    Measures throughput and latency for the URL creation endpoint.
    This path exercises the full write stack:
        Pydantic validation → Collision-resistant short code generation
        → PostgreSQL INSERT → Redis SETEX

    This scenario also stress-tests the rate limiter (20 req/min/IP).
    In a real benchmark, you should either:
        a) Run with a lower concurrency and distribute across many IPs (via a proxy)
        b) Temporarily raise the rate limit window for benchmarking

TARGET:
    p50 < 20ms | p95 < 50ms | p99 < 100ms | Error rate < 1%

USAGE:
    locust -f benchmarks/scenarios/write_load.py \
        --host http://localhost:8000 \
        --headless \
        --users 50 \
        --spawn-rate 5 \
        --run-time 120s \
        --csv benchmarks/results/write_$(date +%Y%m%d_%H%M)

NOTE:
    Keep --users low (≤50) for write benchmarks to avoid triggering rate
    limiting. The write path is inherently slower than the read path due
    to the DB write — that is expected and by design.
"""

import random
import string

from locust import HttpUser, between, task


def _random_url() -> str:
    slug = "".join(random.choices(string.ascii_lowercase + string.digits, k=16))
    domain = random.choice(["example.com", "testsite.io", "benchmark.dev", "loadtest.net"])
    path = "/".join(random.choices(string.ascii_lowercase, k=random.randint(1, 4)))
    return f"https://{domain}/{path}/{slug}"


class WriteHeavyUser(HttpUser):
    """
    100% URL creation traffic.

    Models a bulk-import or link-management API client.
    Wait time introduces slight think-time to model realistic API consumers.
    """

    wait_time = between(0.5, 1.5)

    @task
    def create_url(self) -> None:
        """
        POST /api/v1/urls — full write path.

        Validates that:
        - Every created URL returns 201 with a short_code
        - No collision retries exhaust (503 is tracked as an error)
        - No validation failures (422 is tracked as an error)
        """
        with self.client.post(
            "/api/v1/urls",
            json={"url": _random_url()},
            name="POST /api/v1/urls [CREATE]",
            catch_response=True,
        ) as resp:
            if resp.status_code == 201:
                data = resp.json()
                if "short_code" not in data:
                    resp.failure("201 response missing short_code field")
                else:
                    resp.success()
            elif resp.status_code == 429:
                # Rate limited — expected under heavy single-IP load
                resp.failure("Rate limited (429) — reduce --users or spread across IPs")
            elif resp.status_code == 503:
                resp.failure("Short code collision exhausted — investigate retry logic")
            else:
                resp.failure(f"Unexpected status: {resp.status_code} — {resp.text[:200]}")

    @task(1)
    def create_url_with_expiry(self) -> None:
        """POST /api/v1/urls with a TTL — tests expires_at path."""
        with self.client.post(
            "/api/v1/urls",
            json={"url": _random_url(), "expires_in_seconds": 3600},
            name="POST /api/v1/urls [CREATE+TTL]",
            catch_response=True,
        ) as resp:
            if resp.status_code == 201:
                data = resp.json()
                if data.get("expires_at") is None:
                    resp.failure("expires_at missing from TTL response")
                else:
                    resp.success()
            else:
                resp.failure(f"Unexpected status: {resp.status_code}")
