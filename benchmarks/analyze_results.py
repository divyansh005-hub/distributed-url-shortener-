"""
benchmarks/analyze_results.py
────────────────────────────────────────────────────────────────────────────────
Results Analyzer — parse Locust CSV output and produce a professional
benchmark summary with percentile latencies.

USAGE:
    python benchmarks/analyze_results.py benchmarks/results/run_stats.csv

    Or with an explicit output path:
    python benchmarks/analyze_results.py \
        benchmarks/results/run_stats.csv \
        --output benchmarks/results/summary.txt

The script reads the Locust `_stats.csv` file and prints:
  - Per-endpoint breakdown: p50, p75, p95, p99, p999 latencies
  - Throughput (req/sec) per endpoint
  - Error rate per endpoint
  - Overall system summary
  - Pass/Fail against SLA targets
"""

import argparse
import csv
import sys
from pathlib import Path
from typing import Optional


# ── SLA targets (edit these to match your goals) ─────────────────────────────
SLA = {
    "GET /{short_code} [HOT-CACHE]": {
        "p50_ms":  2,
        "p95_ms":  4,
        "p99_ms":  5,
        "error_pct": 0.1,
    },
    "GET /{short_code} [REDIRECT]": {
        "p50_ms":  5,
        "p95_ms":  15,
        "p99_ms":  25,
        "error_pct": 0.5,
    },
    "POST /api/v1/urls [CREATE]": {
        "p50_ms":  20,
        "p95_ms":  50,
        "p99_ms":  100,
        "error_pct": 1.0,
    },
    "Aggregated": {
        "p50_ms":  10,
        "p95_ms":  30,
        "p99_ms":  50,
        "error_pct": 0.5,
    },
}


# ── ANSI colours ──────────────────────────────────────────────────────────────
class C:
    RESET  = "\033[0m"
    BOLD   = "\033[1m"
    GREEN  = "\033[92m"
    RED    = "\033[91m"
    YELLOW = "\033[93m"
    CYAN   = "\033[96m"
    DIM    = "\033[2m"


def _pass(val: float, threshold: float) -> str:
    icon = "✅" if val <= threshold else "❌"
    colour = C.GREEN if val <= threshold else C.RED
    return f"{colour}{icon} {val:.1f}ms{C.RESET}"


def _pct_pass(val: float, threshold: float) -> str:
    icon = "✅" if val <= threshold else "❌"
    colour = C.GREEN if val <= threshold else C.RED
    return f"{colour}{icon} {val:.2f}%{C.RESET}"


def parse_stats_csv(path: Path) -> list[dict]:
    """Parse a Locust *_stats.csv file and return a list of row dicts."""
    rows = []
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)
    return rows


def print_report(rows: list[dict], output: Optional[Path] = None) -> None:
    """Print a formatted benchmark report to stdout (and optionally a file)."""

    lines: list[str] = []

    def p(text: str = "") -> None:
        print(text)
        lines.append(text)

    p(f"\n{C.BOLD}{C.CYAN}{'═' * 72}{C.RESET}")
    p(f"{C.BOLD}{C.CYAN}  ⚡ Shorten.io — Benchmark Report{C.RESET}")
    p(f"{C.BOLD}{C.CYAN}{'═' * 72}{C.RESET}\n")

    all_pass = True

    for row in rows:
        name        = row.get("Name", "Unknown")
        method      = row.get("Type", "")
        req_count   = int(row.get("Request Count", 0))
        fail_count  = int(row.get("Failure Count", 0))
        rps         = float(row.get("Requests/s", 0))
        p50         = float(row.get("50%", 0))
        p75         = float(row.get("75%", 0))
        p95         = float(row.get("95%", 0))
        p99         = float(row.get("99%", 0))
        p999        = float(row.get("99.9%", 0))
        avg         = float(row.get("Average (ms)", 0))
        error_pct   = (fail_count / req_count * 100) if req_count > 0 else 0

        sla = SLA.get(name, SLA.get("Aggregated", {}))

        p(f"{C.BOLD}  {'─' * 68}{C.RESET}")
        p(f"{C.BOLD}  {method} {name}{C.RESET}")
        p(f"{C.DIM}  {req_count:,} requests | {fail_count:,} failures | {rps:.1f} req/sec{C.RESET}")
        p()
        p(f"  {'Percentile':<12} {'Latency':>10}  {'SLA Target':>12}  {'Status':>8}")
        p(f"  {'─' * 48}")

        for pct_label, measured, sla_key in [
            ("p50",   p50,  "p50_ms"),
            ("p75",   p75,  None),
            ("p95",   p95,  "p95_ms"),
            ("p99",   p99,  "p99_ms"),
            ("p99.9", p999, None),
        ]:
            if sla_key and sla_key in sla:
                target = sla[sla_key]
                status = _pass(measured, target)
                if measured > target:
                    all_pass = False
                target_str = f"< {target}ms"
            else:
                status = f"{measured:.1f}ms"
                target_str = "—"
            p(f"  {pct_label:<12} {measured:>8.1f}ms  {target_str:>12}  {status}")

        p()

        # Error rate
        err_threshold = sla.get("error_pct", 0.5)
        err_status = _pct_pass(error_pct, err_threshold)
        if error_pct > err_threshold:
            all_pass = False
        p(f"  {'Error Rate':<12} {error_pct:>8.2f}%   < {err_threshold:.1f}%          {err_status}")
        p()

    p(f"\n{C.BOLD}{'═' * 72}{C.RESET}")
    if all_pass:
        p(f"{C.GREEN}{C.BOLD}  ✅ ALL SLA TARGETS MET — System is production ready!{C.RESET}")
    else:
        p(f"{C.RED}{C.BOLD}  ❌ SOME SLA TARGETS MISSED — Review highlighted metrics above.{C.RESET}")
    p(f"{C.BOLD}{'═' * 72}{C.RESET}\n")

    if output:
        # Write plain-text version (no ANSI codes) to file
        import re
        plain = re.compile(r"\033\[[0-9;]*m")
        output.write_text("\n".join(plain.sub("", l) for l in lines))
        print(f"\n📄 Report saved to: {output}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Analyze Locust CSV results and check against SLA targets."
    )
    parser.add_argument(
        "stats_csv",
        type=Path,
        help="Path to the Locust *_stats.csv file",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional path to save plain-text report",
    )
    args = parser.parse_args()

    if not args.stats_csv.exists():
        print(f"❌ File not found: {args.stats_csv}", file=sys.stderr)
        sys.exit(1)

    rows = parse_stats_csv(args.stats_csv)
    if not rows:
        print("❌ No data found in CSV file.", file=sys.stderr)
        sys.exit(1)

    print_report(rows, output=args.output)


if __name__ == "__main__":
    main()
