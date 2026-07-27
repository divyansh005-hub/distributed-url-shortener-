#!/usr/bin/env bash
# benchmarks/run_all.sh
#
# Runs the full benchmark suite sequentially and produces a summary.
# Run from the project root: bash benchmarks/run_all.sh
#
# Prerequisites:
#   - Backend is running on http://localhost:8000
#   - locust is installed (pip install locust)

set -e

HOST="http://localhost:8000"
TIMESTAMP=$(date +%Y%m%d_%H%M)
RESULTS_DIR="benchmarks/results/${TIMESTAMP}"
mkdir -p "$RESULTS_DIR"

echo ""
echo "⚡ Shorten.io — Full Benchmark Suite"
echo "══════════════════════════════════════"
echo "  Target: $HOST"
echo "  Results: $RESULTS_DIR"
echo ""

# ── Scenario 1: Redirect (Hot Cache) ─────────────────────────
echo "▶  [1/4] Redirect — Hot Cache (500 users, 90s)"
locust \
  -f benchmarks/scenarios/redirect_load.py \
  --host "$HOST" \
  --headless \
  --users 500 \
  --spawn-rate 50 \
  --run-time 90s \
  --csv "$RESULTS_DIR/redirect" \
  --only-summary \
  --loglevel WARNING
echo "   ✅ Redirect complete"

# ── Scenario 2: Write ─────────────────────────────────────────
echo "▶  [2/4] Write — URL Creation (50 users, 60s)"
locust \
  -f benchmarks/scenarios/write_load.py \
  --host "$HOST" \
  --headless \
  --users 50 \
  --spawn-rate 5 \
  --run-time 60s \
  --csv "$RESULTS_DIR/write" \
  --only-summary \
  --loglevel WARNING
echo "   ✅ Write complete"

# ── Scenario 3: Mixed ─────────────────────────────────────────
echo "▶  [3/4] Mixed — Production Simulation (200 users, 120s)"
locust \
  -f locustfile.py \
  --host "$HOST" \
  --headless \
  --users 200 \
  --spawn-rate 20 \
  --run-time 120s \
  --csv "$RESULTS_DIR/mixed" \
  --only-summary \
  --loglevel WARNING
echo "   ✅ Mixed complete"

# ── Scenario 4: Spike ─────────────────────────────────────────
echo "▶  [4/4] Spike — Viral Burst (auto shape, 240s)"
locust \
  -f benchmarks/scenarios/spike_load.py \
  --host "$HOST" \
  --headless \
  --run-time 240s \
  --csv "$RESULTS_DIR/spike" \
  --only-summary \
  --loglevel WARNING
echo "   ✅ Spike complete"

# ── Analysis ─────────────────────────────────────────────────
echo ""
echo "══════════════════════════════════════"
echo "📊 Analyzing results..."
echo ""

for scenario in redirect write mixed spike; do
  CSV="$RESULTS_DIR/${scenario}_stats.csv"
  if [ -f "$CSV" ]; then
    echo "── ${scenario} ──"
    python benchmarks/analyze_results.py "$CSV" \
      --output "$RESULTS_DIR/${scenario}_report.txt"
    echo ""
  fi
done

echo ""
echo "══════════════════════════════════════"
echo "✅ All benchmarks complete!"
echo "   Results saved to: $RESULTS_DIR"
echo "   Open the HTML report: open $RESULTS_DIR/redirect.html"
echo ""
