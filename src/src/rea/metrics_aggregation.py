
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd


RANDOM_SEED = 42
BOOTSTRAP_SAMPLES = 10_000
CONFIDENCE_LEVEL = 0.95


def load_benchmark_data(path: Path) -> pd.DataFrame:
    """Load JSONL records and keep benchmark-phase observations."""
    if not path.exists():
        raise FileNotFoundError(f"Input file not found: {path}")

    records = []

    with path.open("r", encoding="utf-8-sig") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue

            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Invalid JSON on line {line_number}: {exc}"
                ) from exc

            if not isinstance(record, dict):
                raise ValueError(
                    f"Line {line_number} must contain a JSON object."
                )

            records.append(record)

    if not records:
        raise ValueError("Input file contains no records.")

    df = pd.DataFrame(records)

    if "phase" not in df.columns:
        raise ValueError("Required field 'phase' is missing.")

    # Warm-up is excluded; errors within benchmark remain available
    # for guardrail reporting.
    return df.loc[df["phase"].eq("benchmark")].copy()


def bootstrap_ci(
    values: np.ndarray,
    statistic: str,
    *,
    samples: int = BOOTSTRAP_SAMPLES,
    seed: int = RANDOM_SEED,
) -> tuple[float, float]:
    """Percentile bootstrap confidence interval for a statistic."""
    values = np.asarray(values, dtype=float)
    values = values[np.isfinite(values)]

    if values.size < 2:
        return float("nan"), float("nan")

    if samples < 1:
        raise ValueError("Bootstrap samples must be positive.")

    rng = np.random.default_rng(seed)
    estimates = np.empty(samples, dtype=float)

    for i in range(samples):
        resample = rng.choice(values, size=values.size, replace=True)

        if statistic == "mean":
            estimates[i] = np.mean(resample)
        elif statistic == "median":
            estimates[i] = np.median(resample)
        else:
            raise ValueError(f"Unsupported statistic: {statistic}")

    alpha = 1.0 - CONFIDENCE_LEVEL

    lower, upper = np.quantile(
        estimates,
        [alpha / 2, 1 - alpha / 2],
    )

    return float(lower), float(upper)


def summarize_metric(
    df: pd.DataFrame,
    metric_name: str,
    values: pd.Series,
) -> dict:
    """Calculate descriptive statistics and bootstrap CIs."""
    numeric = pd.to_numeric(values, errors="coerce")
    array = numeric.to_numpy(dtype=float)
    valid = array[np.isfinite(array)]

    result = {
        "metric": metric_name,
        "n": int(valid.size),
        "missing_or_invalid": int(array.size - valid.size),
        "mean": float("nan"),
        "sd": float("nan"),
        "p50": float("nan"),
        "p95": float("nan"),
        "p99": float("nan"),
        "mean_ci95_lower": float("nan"),
        "mean_ci95_upper": float("nan"),
        "median_ci95_lower": float("nan"),
        "median_ci95_upper": float("nan"),
    }

    if valid.size == 0:
        return result

    result.update({
        "mean": float(np.mean(valid)),
        "p50": float(np.quantile(valid, 0.50)),
        "p95": float(np.quantile(valid, 0.95)),
        "p99": float(np.quantile(valid, 0.99)),
    })

    if valid.size >= 2:
        result["sd"] = float(np.std(valid, ddof=1))

        mean_low, mean_high = bootstrap_ci(valid, "mean", seed=RANDOM_SEED)
        median_low, median_high = bootstrap_ci(
            valid, "median", seed=RANDOM_SEED + 1
        )

        result.update({
            "mean_ci95_lower": mean_low,
            "mean_ci95_upper": mean_high,
            "median_ci95_lower": median_low,
            "median_ci95_upper": median_high,
        })

    return result


def build_metrics_summary(
    df: pd.DataFrame,
    latency_field: str = "elapsed_ms",
    throughput_field: str = "throughput_rps",
) -> pd.DataFrame:
    """Aggregate latency and throughput without silently dropping errors."""
    rows = []

    if latency_field in df.columns:
        latency = pd.to_numeric(df[latency_field], errors="coerce")
        # Latency must be finite and non-negative.
        latency = latency.where(np.isfinite(latency) & (latency >= 0))
        rows.append(summarize_metric(df, "latency_ms", latency))
    else:
        rows.append(summarize_metric(df, "latency_ms", pd.Series(dtype=float)))

    if throughput_field in df.columns:
        throughput = pd.to_numeric(df[throughput_field], errors="coerce")
        # Throughput must be finite and non-negative.
        throughput = throughput.where(
            np.isfinite(throughput) & (throughput >= 0)
        )
        rows.append(summarize_metric(df, "throughput_rps", throughput))
    else:
        rows.append(
            summarize_metric(df, "throughput_rps", pd.Series(dtype=float))
        )

    # Guardrail is calculated across all benchmark records, not just
    # successful records, to avoid hiding failures.
    error_mask = pd.Series(False, index=df.index)

    for field in ("http_status", "status_code"):
        if field in df.columns:
            status = pd.to_numeric(df[field], errors="coerce")
            error_mask |= status.ge(400)

    for field in ("status", "error", "exception", "error_message"):
        if field not in df.columns:
            continue

        values = df[field].fillna("").astype(str).str.strip().str.lower()

        if field == "status":
            error_mask |= values.isin(
                {"error", "failed", "failure", "exception", "timeout"}
            )
        else:
            error_mask |= values.ne("") & ~values.isin(
                {"none", "nan", "null", "false", "0"}
            )

    if "success" in df.columns:
        success = df["success"].astype(str).str.strip().str.lower()
        error_mask |= success.isin({"false", "0", "no"})

    total = len(df)
    errors = int(error_mask.sum())

    rows.append({
        "metric": "guardrail_error_rate_percent",
        "n": total,
        "missing_or_invalid": 0,
        "mean": (errors / total * 100) if total else float("nan"),
        "sd": float("nan"),
        "p50": float("nan"),
        "p95": float("nan"),
        "p99": float("nan"),
        "mean_ci95_lower": float("nan"),
        "mean_ci95_upper": float("nan"),
        "median_ci95_lower": float("nan"),
        "median_ci95_upper": float("nan"),
    })

    rows.append({
        "metric": "benchmark_error_count",
        "n": total,
        "missing_or_invalid": 0,
        "mean": float(errors),
        "sd": float("nan"),
        "p50": float("nan"),
        "p95": float("nan"),
        "p99": float("nan"),
        "mean_ci95_lower": float("nan"),
        "mean_ci95_upper": float("nan"),
        "median_ci95_lower": float("nan"),
        "median_ci95_upper": float("nan"),
    })

    return pd.DataFrame(rows)


def main() -> None:
    root = Path(__file__).resolve().parents[2]

    input_path = root / "data" / "processed" / "benchmark_cleaned.jsonl"
    output_path = root / "data" / "processed" / "metrics_summary.csv"

    df = load_benchmark_data(input_path)

    if df.empty:
        raise ValueError("No benchmark records found after excluding warm-up.")

    summary = build_metrics_summary(df)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    summary.to_csv(output_path, index=False, float_format="%.8f")

    print(f"Benchmark records: {len(df)}")
    print(f"Summary saved to: {output_path}")
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
