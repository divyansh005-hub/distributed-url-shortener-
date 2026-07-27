"""
benchmarks/scenarios/spike_load.py
────────────────────────────────────────────────────────────────────────────────
Scenario: Spike / Burst Load Test (StepLoadShape)

PURPOSE:
    Models a viral event where a shortened link gets shared widely and
    traffic spikes suddenly from baseline to peak in a short window.

    This tests:
    - System behaviour under sudden load increase
    - Redis cache effectiveness during a burst (cold vs warm)
    - Whether the system degrades gracefully or fails hard
    - Recovery time after the spike subsides

SHAPE:
    ╔══════════════════════════════════════════════════════════╗
    ║  Users                                                   ║
    ║   1000 ├───────────────────────┐                         ║
    ║    750 │                       │                         ║
    ║    500 │                ┌──────┘                         ║
    ║    250 ├──────────┐     │                                ║
    ║    100 │          └─────┘           (recovery)           ║
    ║      0 ├──────────────────────────────────────────▶ time  ║
    ╚══════════════════════════════════════════════════════════╝

USAGE:
    locust -f benchmarks/scenarios/spike_load.py \
        --host http://localhost:8000 \
        --headless \
        --run-time 300s \
        --csv benchmarks/results/spike_$(date +%Y%m%d_%H%M)

    NOTE: Do NOT pass --users or --spawn-rate — the LoadShape controls them.
"""

import random
import string
import time

from locust import HttpUser, LoadTestShape, constant, task

# ── Warm code pool ────────────────────────────────────────────────────────────
_WARM_CODES: list[str] = []
_POOL_SIZE = 100


def _random_url() -> str:
    slug = "".join(random.choices(string.ascii_lowercase + string.digits, k=12))
    return f"https://viral-link.example.com/post/{slug}"


# ── Spike shape definition ────────────────────────────────────────────────────

class SpikeLoadShape(LoadTestShape):
    """
    Stepwise load shape simulating a viral traffic spike.

    Each tuple: (elapsed_seconds, target_user_count, spawn_rate)
    """

    stages = [
        # (time_elapsed, users, spawn_rate)
        (30,  100, 10),    # Baseline: warm-up period
        (60,  500, 100),   # Spike begins: rapid ramp
        (90,  1000, 150),  # Peak: full viral spike
        (150, 1000, 0),    # Sustain: hold at peak for 60s
        (180, 500,  50),   # Recovery: ramp back down
        (210, 100,  25),   # Return to baseline
        (240, 0,    25),   # Cool-down
    ]

    def tick(self):
        run_time = self.get_run_time()
        for elapsed, users, spawn_rate in self.stages:
            if run_time < elapsed:
                return users, spawn_rate
        return None  # Stop the test


# ── User behaviour ────────────────────────────────────────────────────────────

class SpikeUser(HttpUser):
    """
    Burst user: redirects only. Models someone following a viral link.
    No think time — panic-click behaviour during a spike.
    """

    wait_time = constant(0)  # Fire as fast as the server allows

    def on_start(self) -> None:
        """Seed the warm code pool."""
        if len(_WARM_CODES) < _POOL_SIZE:
            resp = self.client.post(
                "/api/v1/urls",
                json={"url": _random_url()},
                name="/api/v1/urls [SEED]",
            )
            if resp.status_code == 201:
                code = resp.json().get("short_code")
                if code:
                    _WARM_CODES.append(code)

    @task(90)
    def redirect(self) -> None:
        """Hot redirect — should be served from cache under spike."""
        if not _WARM_CODES:
            return
        code = random.choice(_WARM_CODES)
        with self.client.get(
            f"/{code}",
            allow_redirects=False,
            name="GET /{short_code} [SPIKE-REDIRECT]",
            catch_response=True,
        ) as resp:
            if resp.status_code in (307, 308):
                resp.success()
            elif resp.status_code == 404:
                resp.failure("Not found — cold cache or expired entry")
            elif resp.status_code == 503:
                # Service unavailable — system saturated
                resp.failure("Service unavailable under spike")
            else:
                resp.failure(f"Unexpected: {resp.status_code}")

    @task(10)
    def health_check(self) -> None:
        """Verify health endpoint remains responsive under spike."""
        with self.client.get(
            "/health",
            name="GET /health [SPIKE-HEALTH]",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"Health check failed under spike: {resp.status_code}")
