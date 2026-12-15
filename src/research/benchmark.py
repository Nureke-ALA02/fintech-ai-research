
import json
import math
import platform
import statistics
import time
import traceback

from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Any


def percentile(values: list[float], percent: float) -> float | None:
    """Линейная интерполяция перцентиля."""
    if not values:
        return None

    if not 0 <= percent <= 100:
        raise ValueError("percent must be between 0 and 100")

    ordered = sorted(values)
    position = (len(ordered) - 1) * percent / 100
    lower = math.floor(position)
    upper = math.ceil(position)

    if lower == upper:
        return ordered[lower]

    weight = position - lower
    return ordered[lower] * (1 - weight) + ordered[upper] * weight


def write_jsonl(path: Path, record: dict[str, Any]) -> None:
    """Добавляет одну JSON-запись в файл."""
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("a", encoding="utf-8") as file:
        file.write(
            json.dumps(record, ensure_ascii=False, default=str) + "\n"
        )


def run_benchmark(
    target: Callable[[], Any],
    *,
    name: str,
    warmup_runs: int,
    measured_runs: int,
    output_file: str,
    summary_file: str,
) -> dict[str, Any]:
    if warmup_runs < 0:
        raise ValueError("warmup_runs cannot be negative")

    if measured_runs < 1:
        raise ValueError("measured_runs must be at least 1")

    output_path = Path(output_file)
    summary_path = Path(summary_file)

    # Новый файл для каждого запуска benchmark.
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("", encoding="utf-8")

    errors = 0
    successful_times_ms: list[float] = []

    run_id = datetime.now(timezone.utc).strftime(
        "%Y%m%dT%H%M%S_%fZ"
    )

    # Warm-up: результаты не включаются в измерения.
    warmup_errors = 0

    for index in range(warmup_runs):
        try:
            target()
        except Exception:
            warmup_errors += 1

    # Основные измерения.
    for index in range(measured_runs):
        started_at = datetime.now(timezone.utc).isoformat()
        start = time.perf_counter_ns()

        try:
            result = target()
            elapsed_ms = (time.perf_counter_ns() - start) / 1_000_000

            successful_times_ms.append(elapsed_ms)

            record = {
                "run_id": run_id,
                "benchmark": name,
                "run_index": index + 1,
                "started_at": started_at,
                "status": "success",
                "elapsed_ms": elapsed_ms,
                "result": result,
            }

        except Exception as exc:
            elapsed_ms = (time.perf_counter_ns() - start) / 1_000_000
            errors += 1

            record = {
                "run_id": run_id,
                "benchmark": name,
                "run_index": index + 1,
                "started_at": started_at,
                "status": "error",
                "elapsed_ms": elapsed_ms,
                "error_type": type(exc).__name__,
                "error_message": str(exc),
                "traceback": traceback.format_exc(),
            }

        write_jsonl(output_path, record)

    times = successful_times_ms

    summary = {
        "run_id": run_id,
        "benchmark": name,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "environment": {
            "python_version": platform.python_version(),
            "platform": platform.platform(),
        },
        "warmup_runs": warmup_runs,
        "warmup_errors": warmup_errors,
        "measured_runs": measured_runs,
        "successful_runs": len(times),
        "failed_runs": errors,
        "success_rate_percent": round(
            len(times) / measured_runs * 100, 2
        ),
        "mean_ms": statistics.mean(times) if times else None,
        "median_ms": statistics.median(times) if times else None,
        "min_ms": min(times) if times else None,
        "max_ms": max(times) if times else None,
        "p95_ms": percentile(times, 95),
        "p99_ms": percentile(times, 99),
        "raw_results_file": str(output_path),
    }

    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    return summary
