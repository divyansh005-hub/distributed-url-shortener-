# Performance Benchmark Report — Shorten.io

> **Environment:** Local development (Docker Compose) — `docker-compose up -d`
> **Date:** _(fill in when run)_
> **Git SHA:** _(fill in: `git rev-parse --short HEAD`)_
> **Host CPU:** _(fill in)_
> **Host RAM:** _(fill in)_
> **FastAPI workers:** 1 (single process — `uvicorn --workers 1`)

---

> [!IMPORTANT]
> This is a **template**. Results below are placeholders. Fill them in after running the benchmark suite.
> Instructions: see [benchmarks/README.md](../benchmarks/README.md)

---

## 🎯 Benchmark Targets

| Scenario | Metric | Target | Status |
|---|---|---|---|
| Redirect (cache hit) | p99 latency | **< 5 ms** | _(fill in)_ |
| Redirect (cache hit) | Throughput | **> 5,000 req/sec** | _(fill in)_ |
| URL Creation | p99 latency | **< 100 ms** | _(fill in)_ |
| Mixed traffic | p99 latency | **< 25 ms** | _(fill in)_ |
| Overall error rate | Error % | **< 0.5%** | _(fill in)_ |

---

## Scenario 1: Redirect — Hot Cache Path

```bash
locust -f benchmarks/scenarios/redirect_load.py \
    --host http://localhost:8000 --headless \
    --users 500 --spawn-rate 50 --run-time 120s \
    --csv benchmarks/results/redirect
```

### Results

| Percentile | Latency | SLA Target | Status |
|---|---|---|---|
| p50 | _(ms)_ | < 2 ms | — |
| p75 | _(ms)_ | — | — |
| p95 | _(ms)_ | < 4 ms | — |
| p99 | _(ms)_ | **< 5 ms** | — |
| p99.9 | _(ms)_ | — | — |

| Metric | Value |
|---|---|
| Total Requests | — |
| Throughput | — req/sec |
| Error Rate | —% |
| Peak Concurrent Users | 500 |

---

## Scenario 2: URL Creation — Write Path

```bash
locust -f benchmarks/scenarios/write_load.py \
    --host http://localhost:8000 --headless \
    --users 50 --spawn-rate 5 --run-time 120s \
    --csv benchmarks/results/write
```

### Results

| Percentile | Latency | SLA Target | Status |
|---|---|---|---|
| p50 | _(ms)_ | < 20 ms | — |
| p95 | _(ms)_ | < 50 ms | — |
| p99 | _(ms)_ | < 100 ms | — |

| Metric | Value |
|---|---|
| Total Requests | — |
| Throughput | — req/sec |
| Error Rate | —% |

---

## Scenario 3: Mixed Traffic (Production Simulation)

```bash
locust -f locustfile.py \
    --host http://localhost:8000 --headless \
    --users 200 --spawn-rate 20 --run-time 180s \
    --csv benchmarks/results/mixed
```

Traffic distribution: **85% redirect / 10% create / 5% metrics**

### Results

| Endpoint | p50 | p95 | p99 | RPS | Error % |
|---|---|---|---|---|---|
| GET /{short_code} | — | — | — | — | — |
| POST /api/v1/urls | — | — | — | — | — |
| GET /metrics | — | — | — | — | — |
| **Aggregated** | — | — | — | — | — |

---

## Scenario 4: Spike Load — Viral Traffic Burst

```bash
locust -f benchmarks/scenarios/spike_load.py \
    --host http://localhost:8000 --headless \
    --run-time 300s \
    --csv benchmarks/results/spike
```

Stages: 100 → 500 → 1,000 → 1,000 (sustained) → 500 → 100 users

### Results

| Phase | Users | p99 | Error % | Notes |
|---|---|---|---|---|
| Baseline | 100 | — | — | — |
| Spike onset | 500 | — | — | — |
| Peak | 1,000 | — | — | — |
| Sustained peak | 1,000 | — | — | — |
| Recovery | 500 | — | — | — |
| Return to baseline | 100 | — | — | — |

---

## Key Observations

_(Fill in after running benchmarks)_

- **Cache hit ratio:** At 500 concurrent users with a 50-code warm pool, the cache hit ratio should approach ~95%+ due to the small key space.
- **Bottleneck observed:** _(DB connections / Redis I/O / CPU / network?)_
- **Behavior under spike:** _(Graceful degradation? Hard failures? Auto-recovery?)_

---

## Architecture Performance Rationale

### Why cache hits are so fast

The redirect endpoint on a cache hit executes:
1. Consistent hash ring lookup (O(log n) — in-memory, ~0.001ms)
2. Redis GET (single round trip — ~0.5–1.5ms on localhost, ~1–3ms on LAN)
3. FastAPI response serialization (307 redirect, minimal body — ~0.1ms)

Total theoretical minimum: **~2ms on localhost**, **~5ms on network**.

### Why writes are slower (and that's acceptable)

The create endpoint executes:
1. Pydantic validation (~0.1ms)
2. Random short code generation (~0.1ms)
3. PostgreSQL INSERT with conflict detection (~5–15ms)
4. Redis SETEX (cache population, ~1ms)

Writes are ~10–50× slower than reads. This is expected and acceptable — the read:write ratio in production URL shorteners is typically **100:1 to 1000:1**.

### Consistent Hashing Impact

With 3 Redis nodes and 150 virtual nodes per physical node, key distribution is:
- Node 1: ~33.3% of keys
- Node 2: ~33.3% of keys
- Node 3: ~33.3% of keys

Adding a 4th node would require re-mapping only ~25% of keys, not a full cache invalidation. This is the core value proposition of consistent hashing for horizontal scaling.

---

## How to Run and Record Your Own Results

```bash
# 1. Start the full stack
docker-compose up -d
uvicorn app.main:app --host 0.0.0.0 --port 8000 &
python -m app.workers.analytics_worker &
python -m app.workers.flush_worker &

# 2. Run all scenarios
bash benchmarks/run_all.sh   # (or run each manually — see benchmarks/README.md)

# 3. Analyze
python benchmarks/analyze_results.py benchmarks/results/redirect_stats.csv

# 4. Fill in this document with your actual numbers
```
