
import argparse
import json
import platform
import statistics
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
from scipy import stats


ROOT = Path(__file__).resolve().parent


def target_function():
    """
    Тестируемая функция.
    Сейчас это пример статистического анализа.
    Позже можно заменить на реальную функцию проекта.
    """
    values = np.arange(1, 10_001, dtype=np.float64)

    return {
        "n": int(len(values)),
        "mean": float(np.mean(values)),
        "median": float(np.median(values)),
        "std": float(np.std(values, ddof=1)),
        "spearman_rho": float(
            stats.spearmanr(values, values).statistic
        ),
    }


def run_benchmark(target, warmup, runs, output_path):
    if warmup < 0 or runs < 1:
        raise ValueError("warmup must be >= 0 and runs must be >= 1")

    output_path.parent.mkdir(parents=True, exist_ok=True)

    run_id = datetime.now(timezone.utc).isoformat()
    records = []
    durations = []
    warmup_errors = 0
    measurement_errors = 0

    # 1. Warm-up: прогрев функции без учета времени в итоговой статистике
    for i in range(1, warmup + 1):
        start = time.perf_counter_ns()

        try:
            target()
            status = "success"
            error = None
        except Exception as exc:
            status = "error"
            error = f"{type(exc).__name__}: {exc}"
            warmup_errors += 1

        elapsed_ms = (time.perf_counter_ns() - start) / 1_000_000

        records.append({
            "run_id": run_id,
            "phase": "warmup",
            "iteration": i,
            "status": status,
            "duration_ms": elapsed_ms,
            "error": error,
        })

    # 2. Основные измерения
    for i in range(1, runs + 1):
        start = time.perf_counter_ns()

        try:
            result = target()
            elapsed_ms = (time.perf_counter_ns() - start) / 1_000_000
            durations.append(elapsed_ms)

            records.append({
                "run_id": run_id,
                "phase": "measurement",
                "iteration": i,
                "status": "success",
                "duration_ms": elapsed_ms,
                "result": result,
                "error": None,
            })

        except Exception as exc:
            elapsed_ms = (time.perf_counter_ns() - start) / 1_000_000
            measurement_errors += 1

            records.append({
                "run_id": run_id,
                "phase": "measurement",
                "iteration": i,
                "status": "error",
                "duration_ms": elapsed_ms,
                "error": f"{type(exc).__name__}: {exc}",
                "traceback": traceback.format_exc(limit=5),
            })

    # 3. Запись каждого запуска в JSONL
    with output_path.open("w", encoding="utf-8") as file:
        for record in records:
            file.write(
                json.dumps(
                    record,
                    ensure_ascii=False,
                    default=str,
                    allow_nan=False,
                ) + "\n"
            )

    # 4. Расчет итоговой статистики только по успешным измерениям
    def percentile(p):
        if not durations:
            return None
        return float(np.percentile(durations, p))

    summary = {
        "run_id": run_id,
        "target_function": target.__name__,
        "environment": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "scipy": scipy.__version__,
        },
        "warmup_requested": warmup,
        "warmup_errors": warmup_errors,
        "runs_requested": runs,
        "successful_runs": len(durations),
        "failed_runs": measurement_errors,
        "latency_ms": {
            "min": min(durations) if durations else None,
            "mean": statistics.fmean(durations) if durations else None,
            "median": statistics.median(durations) if durations else None,
            "p95": percentile(95),
            "p99": percentile(99),
            "max": max(durations) if durations else None,
        },
        "note": (
            "Technical benchmark only. "
            "Percentiles use successful measured runs."
        ),
    }

    summary_path = output_path.with_name("benchmark_summary.json")
    summary_path.write_text(
        json.dumps(
            summary,
            indent=2,
            ensure_ascii=False,
            allow_nan=False,
        ),
        encoding="utf-8",
    )

    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=100)
    parser.add_argument("--warmup", type=int, default=10)
    args = parser.parse_args()

    output_path = ROOT / "outputs" / "tables" / "benchmark_run.jsonl"

    try:
        summary = run_benchmark(
            target=target_function,
            warmup=args.warmup,
            runs=args.runs,
            output_path=output_path,
        )
    except (ValueError, OSError) as exc:
        print(f"Benchmark error: {exc}", file=sys.stderr)
        return 2

    print("\n=== BENCHMARK RESULTS ===")
    print(f"Successful runs: {summary['successful_runs']}")
    print(f"Failed runs: {summary['failed_runs']}")
    print(f"p95: {summary['latency_ms']['p95']} ms")
    print(f"p99: {summary['latency_ms']['p99']} ms")
    print(f"JSONL: {output_path}")
    print(f"Summary: {output_path.with_name('benchmark_summary.json')}")

    return 0 if summary["successful_runs"] > 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
