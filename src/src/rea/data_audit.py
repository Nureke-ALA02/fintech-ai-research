
from __future__ import annotations

import ast
import csv
import json
import math
import statistics

from collections import Counter
from pathlib import Path
from typing import Any


# Операции, которые могут указывать на файловый или сетевой I/O.
IO_CALLS = {
    "open",
    "read_text",
    "read_bytes",
    "write_text",
    "write_bytes",
    "read_csv",
    "read_json",
    "to_csv",
    "to_json",
    "urlopen",
    "get",
    "post",
    "request",
    "connect",
    "execute",
    "fetchone",
    "fetchall",
}

TIMER_CALLS = {
    "perf_counter",
    "perf_counter_ns",
    "monotonic",
    "monotonic_ns",
    "time",
}


def call_name(node: ast.AST) -> str:
    """Возвращает имя вызываемой функции из AST."""
    if isinstance(node, ast.Name):
        return node.id

    if isinstance(node, ast.Attribute):
        return node.attr

    return ""


def audit_python_file(path: str | Path) -> dict[str, Any]:
    """
    Выполняет статический аудит Python-файла.
    Код файла не запускается.
    """
    path = Path(path)

    result = {
        "file": str(path),
        "status": "ok",
        "issues": [],
        "io_calls": [],
        "timer_calls": [],
        "has_warmup_marker": False,
        "has_error_logging_marker": False,
    }

    if not path.exists():
        result["status"] = "error"
        result["issues"].append("Source file does not exist")
        return result

    try:
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(path))
    except (OSError, UnicodeError, SyntaxError) as exc:
        result["status"] = "error"
        result["issues"].append(
            f"Cannot read or parse Python file: {exc}"
        )
        return result

    result["has_warmup_marker"] = (
        "warmup" in source.lower()
        or "warm-up" in source.lower()
    )

    lowered = source.lower()
    result["has_error_logging_marker"] = any(
        marker in lowered
        for marker in (
            "traceback",
            "logger.exception",
            "logging.exception",
            "error_message",
            "error_type",
        )
    )

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue

        name = call_name(node.func)

        if name in IO_CALLS:
            result["io_calls"].append({
                "line": getattr(node, "lineno", None),
                "function": name,
            })

        if name in TIMER_CALLS:
            result["timer_calls"].append({
                "line": getattr(node, "lineno", None),
                "function": name,
            })

    if result["io_calls"]:
        result["issues"].append(
            "Potential I/O calls found. Review whether they occur "
            "inside the measured section."
        )

    if not result["has_warmup_marker"]:
        result["issues"].append(
            "No warm-up marker found. Confirm that warm-up is "
            "implemented before measured iterations."
        )

    if not result["has_error_logging_marker"]:
        result["issues"].append(
            "No recognizable error-logging marker found."
        )

    if not result["timer_calls"]:
        result["issues"].append(
            "No recognized high-resolution timer found."
        )

    return result


def audit_jsonl(path: str | Path) -> dict[str, Any]:
    """Проверяет целостность JSONL и записи benchmark."""
    path = Path(path)

    report: dict[str, Any] = {
        "file": str(path),
        "exists": path.exists(),
        "total_lines": 0,
        "valid_records": 0,
        "invalid_lines": [],
        "duplicate_run_indexes": [],
        "statuses": {},
        "elapsed_ms_missing_or_invalid": 0,
        "issues": [],
    }

    if not path.exists():
        report["issues"].append("JSONL file does not exist")
        return report

    indexes: list[tuple[int, Any]] = []
    statuses: Counter[str] = Counter()

    try:
        with path.open("r", encoding="utf-8") as file:
            for line_number, line in enumerate(file, start=1):
                if not line.strip():
                    report["issues"].append(
                        f"Blank line at line {line_number}"
                    )
                    continue

                report["total_lines"] += 1

                try:
                    record = json.loads(line)
                except json.JSONDecodeError as exc:
                    report["invalid_lines"].append({
                        "line": line_number,
                        "error": str(exc),
                    })
                    continue

                if not isinstance(record, dict):
                    report["invalid_lines"].append({
                        "line": line_number,
                        "error": "Record must be a JSON object",
                    })
                    continue

                report["valid_records"] += 1
                statuses[str(record.get("status", "missing"))] += 1

                index = record.get("run_index")
                if index is not None:
                    indexes.append((line_number, index))

                elapsed = record.get("elapsed_ms")
                if (
                    isinstance(elapsed, bool)
                    or not isinstance(elapsed, (int, float))
                    or not math.isfinite(elapsed)
                    or elapsed < 0
                ):
                    report["elapsed_ms_missing_or_invalid"] += 1

                if record.get("status") == "error":
                    if not record.get("error_type"):
                        report["issues"].append(
                            f"Error record at line {line_number} "
                            "has no error_type"
                        )

                    if not record.get("error_message"):
                        report["issues"].append(
                            f"Error record at line {line_number} "
                            "has no error_message"
                        )

    except (OSError, UnicodeError) as exc:
        report["issues"].append(f"Cannot read JSONL: {exc}")
        return report

    seen: set[Any] = set()

    for line_number, index in indexes:
        if index in seen:
            report["duplicate_run_indexes"].append(index)
        seen.add(index)

    report["statuses"] = dict(statuses)

    if report["invalid_lines"]:
        report["issues"].append("Malformed JSONL records detected")

    if report["duplicate_run_indexes"]:
        report["issues"].append(
            "Duplicate run indexes detected; check whether "
            "multiple benchmark sessions were mixed"
        )

    if report["elapsed_ms_missing_or_invalid"]:
        report["issues"].append(
            "Some records have invalid or missing elapsed_ms values"
        )

    return report


def audit_summary(path: str | Path) -> dict[str, Any]:
    """Проверяет наличие ключевых метрик в summary JSON."""
    path = Path(path)

    report = {
        "file": str(path),
        "exists": path.exists(),
        "issues": [],
    }

    if not path.exists():
        report["issues"].append("Summary JSON does not exist")
        return report

    try:
        summary = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        report["issues"].append(f"Cannot parse summary JSON: {exc}")
        return report

    required = [
        "warmup_runs",
        "measured_runs",
        "successful_runs",
        "failed_runs",
        "p95_ms",
        "p99_ms",
    ]

    for key in required:
        if key not in summary:
            report["issues"].append(f"Missing summary field: {key}")

    for key in ("p95_ms", "p99_ms"):
        value = summary.get(key)

        if value is not None and (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or value < 0
        ):
            report["issues"].append(
                f"Invalid percentile value: {key}"
            )

    warmups = summary.get("warmup_runs")
    if isinstance(warmups, int) and warmups < 0:
        report["issues"].append("warmup_runs cannot be negative")

    measured = summary.get("measured_runs")
    successful = summary.get("successful_runs")
    failed = summary.get("failed_runs")

    if all(isinstance(x, int) and x >= 0
           for x in (measured, successful, failed)):
        if successful + failed != measured:
            report["issues"].append(
                "successful_runs + failed_runs does not equal "
                "measured_runs"
            )

    return report


def audit_csv(path: str | Path) -> dict[str, Any]:
    """Проверяет CSV на пустоту, пропуски и дубликаты строк."""
    path = Path(path)

    report: dict[str, Any] = {
        "file": str(path),
        "exists": path.exists(),
        "rows": 0,
        "columns": [],
        "missing_values_by_column": {},
        "duplicate_rows": 0,
        "issues": [],
    }

    if not path.exists():
        report["issues"].append("CSV file does not exist")
        return report

    try:
        with path.open(
            "r", encoding="utf-8-sig", newline=""
        ) as file:
            reader = csv.DictReader(file)

            if not reader.fieldnames:
                report["issues"].append(
                    "CSV has no header or is empty"
                )
                return report

            report["columns"] = reader.fieldnames
            missing = Counter()
            seen_rows: set[tuple] = set()

            for row in reader:
                report["rows"] += 1

                for column in reader.fieldnames:
                    value = row.get(column)
                    if value is None or not value.strip():
                        missing[column] += 1

                key = tuple(row.get(col) for col in reader.fieldnames)
                if key in seen_rows:
                    report["duplicate_rows"] += 1
                seen_rows.add(key)

            report["missing_values_by_column"] = dict(missing)

    except (OSError, UnicodeError, csv.Error) as exc:
        report["issues"].append(f"Cannot read CSV: {exc}")
        return report

    if report["rows"] == 0:
        report["issues"].append("CSV contains no data rows")

    if report["duplicate_rows"] > 0:
        report["issues"].append(
            "Duplicate rows found; verify whether they are legitimate"
        )

    if report["missing_values_by_column"]:
        report["issues"].append(
            "Missing values found; review before statistical analysis"
        )

    return report


def audit_timing(
    times_ms: list[float],
    *,
    max_coefficient_of_variation: float = 0.20,
) -> dict[str, Any]:
    """Оценивает стабильность успешных измерений."""
    valid = [
        value for value in times_ms
        if isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
        and value >= 0
    ]

    report: dict[str, Any] = {
        "valid_measurements": len(valid),
        "invalid_measurements": len(times_ms) - len(valid),
        "mean_ms": None,
        "median_ms": None,
        "coefficient_of_variation": None,
        "issues": [],
    }

    if not valid:
        report["issues"].append("No valid timing measurements")
        return report

    mean = statistics.mean(valid)
    median = statistics.median(valid)

    report["mean_ms"] = mean
    report["median_ms"] = median

    if len(valid) >= 2 and mean != 0:
        cv = statistics.stdev(valid) / abs(mean)
        report["coefficient_of_variation"] = cv

        if cv > max_coefficient_of_variation:
            report["issues"].append(
                "Timing variability exceeds configured threshold. "
                "Investigate background processes, CPU throttling, "
                "input variation, and I/O."
            )
    else:
        report["issues"].append(
            "Too few measurements to estimate timing variability"
        )

    if report["invalid_measurements"]:
        report["issues"].append(
            "Invalid timing values were excluded"
        )

    return report
