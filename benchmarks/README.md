# Benchmarking Guide — Shorten.io

A complete guide to running performance benchmarks against the Distributed URL Shortener.

## Prerequisites

```bash
# Activate your virtual environment
source .venv/bin/activate  # or .venv\Scripts\activate on Windows

# Locust is included in requirements.txt
# If using requirements-ci.txt, install locust separately:
pip install locust==2.45.0

# Start the full stack
docker-compose up -d
uvicorn app.main:app --host 0.0.0.0 --port 8000 &
python -m app.workers.analytics_worker &
python -m app.workers.flush_worker &
```

---

## Test Scenarios

### 1. Redirect Benchmark (Hot Path — Most Important)

```bash
locust -f benchmarks/scenarios/redirect_load.py \
    --host http://localhost:8000 \
    --headless \
    --users 500 \
    --spawn-rate 50 \
    --run-time 120s \
    --csv benchmarks/results/redirect
```

**Measures:** Redis GET → HTTP response. The single fastest code path.  
**Expected:** p99 < 5ms at 500 concurrent users.

---

### 2. Write Benchmark (Creation Path)

```bash
locust -f benchmarks/scenarios/write_load.py \
    --host http://localhost:8000 \
    --headless \
    --users 50 \
    --spawn-rate 5 \
    --run-time 120s \
    --csv benchmarks/results/write
```

**Measures:** Pydantic validation → DB INSERT → Redis SETEX.  
**Expected:** p99 < 100ms at 50 concurrent users.  
**⚠️ Note:** Keep users ≤ 50 to avoid triggering the rate limiter (20 req/min/IP).

---

### 3. Mixed Traffic (Production Simulation)

```bash
locust -f locustfile.py \
    --host http://localhost:8000 \
    --headless \
    --users 200 \
    --spawn-rate 20 \
    --run-time 180s \
    --csv benchmarks/results/mixed
```

**Measures:** Realistic 85% redirect / 10% create / 5% analytics ratio.  
**Expected:** Overall p99 < 25ms.

---

### 4. Spike Load (Viral Traffic Simulation)

```bash
locust -f benchmarks/scenarios/spike_load.py \
    --host http://localhost:8000 \
    --headless \
    --run-time 300s \
    --csv benchmarks/results/spike
```

**Measures:** System behaviour during a sudden traffic surge (100 → 1000 users).  
**Do NOT pass `--users` or `--spawn-rate`** — the `SpikeLoadShape` controls them.

---

### 5. Interactive UI Mode (Exploration)

```bash
locust -f locustfile.py --host http://localhost:8000
# Open http://localhost:8089 in your browser
```

---

## Analyzing Results

After any headless run, analyze the CSV output:

```bash
# Analyze redirect benchmark
python benchmarks/analyze_results.py benchmarks/results/redirect_stats.csv

# Save report to file
python benchmarks/analyze_results.py benchmarks/results/redirect_stats.csv \
    --output benchmarks/results/redirect_report.txt
```

The analyzer compares results against SLA targets defined at the top of `analyze_results.py` and prints a colour-coded pass/fail table.

---

## SLA Targets

| Endpoint | p50 | p95 | p99 | Error Rate |
|---|---|---|---|---|
| Redirect (cache hit) | < 2ms | < 4ms | < **5ms** | < 0.1% |
| URL Creation | < 20ms | < 50ms | < 100ms | < 1.0% |
| Overall (mixed) | < 10ms | < 30ms | < 50ms | < 0.5% |

---

## Tips for Accurate Benchmarks

1. **Warm the cache first:** Run for at least 30 seconds before drawing conclusions. The first 5–10s includes cache-miss overhead.
2. **Isolate the API process:** Close other applications consuming CPU/memory.
3. **Run on a separate machine or in Docker:** Testing from the same machine introduces host OS scheduling noise.
4. **Disable verbose logging:** Set `LOG_LEVEL=WARNING` in your env for benchmark runs.
5. **Run multiple times and average:** Locust results vary ±10% between runs on shared hardware.

---

## Results Directory

Results CSV files are stored in `benchmarks/results/` (gitignored).  
Commit only the analyzed text reports and the `BENCHMARK_REPORT.md`.
