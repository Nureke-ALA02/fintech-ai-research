
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd


HTTP_ERROR_STATUSES = {429, 500, 504}


def load_jsonl(path: str | Path) -> tuple[pd.DataFrame, list[dict]]:
    """
    Загружает JSONL построчно.
    Некорректные записи сохраняются в отчёте об ошибках парсинга.
    """
    path = Path(path)

    if not path.exists():
        raise FileNotFoundError(f"Input log not found: {path}")

    records: list[dict[str, Any]] = []
    parse_errors: list[dict[str, Any]] = []

    with path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                parse_errors.append({
                    "line": line_number,
                    "error": "Blank line",
                })
                continue

            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                parse_errors.append({
                    "line": line_number,
                    "error": str(exc),
                })
                continue

            if not isinstance(record, dict):
                parse_errors.append({
                    "line": line_number,
                    "error": "JSON record must be an object",
                })
                continue

            record["_source_line"] = line_number
            records.append(record)

    return pd.DataFrame(records), parse_errors


def validate_schema(
    df: pd.DataFrame,
    required_fields: list[str],
) -> dict[str, Any]:
    """Проверяет наличие полей и сообщает о пропусках."""
    missing_columns = [
        field for field in required_fields
        if field not in df.columns
    ]

    missing_values: dict[str, int] = {}

    for field in required_fields:
        if field in df.columns:
            missing_values[field] = int(df[field].isna().sum())

    return {
        "schema_valid": not missing_columns,
        "missing_columns": missing_columns,
        "missing_values": missing_values,
        "columns_found": list(df.columns),
        "records_loaded": len(df),
    }


def detect_errors(
    df: pd.DataFrame,
    error_http_statuses: set[int] | None = None,
) -> pd.Series:
    """
    Возвращает булеву маску ошибок.

    Учитывает:
    - HTTP 429, 500, 504 и другие заданные коды;
    - status/error поля;
    - явные признаки исключения или сбоя программы.

    Отсутствие поля status само по себе не считается успехом
    или ошибкой: это фиксируется отдельно как неполная схема.
    """
    if error_http_statuses is None:
        error_http_statuses = HTTP_ERROR_STATUSES

    errors = pd.Series(False, index=df.index)

    if "http_status" in df.columns:
        http = pd.to_numeric(df["http_status"], errors="coerce")
        errors |= http.isin(error_http_statuses)
        errors |= http.ge(400) & http.notna()

    if "status_code" in df.columns:
        http = pd.to_numeric(df["status_code"], errors="coerce")
        errors |= http.isin(error_http_statuses)
        errors |= http.ge(400) & http.notna()

    if "status" in df.columns:
        status = df["status"].astype("string").str.lower().str.strip()
        errors |= status.isin({
            "error",
            "failed",
            "failure",
            "exception",
            "timeout",
        })

    if "error" in df.columns:
        error_values = df["error"]

        # Boolean False и пустое значение не означают ошибку.
        errors |= error_values.map(
            lambda value: (
                value is True
                or (
                    isinstance(value, str)
                    and value.strip().lower() not in {
                        "", "false", "none", "null", "0"
                    }
                )
            )
        )

    if "exception" in df.columns:
        errors |= df["exception"].notna() & (
            df["exception"].astype("string").str.strip() != ""
        )

    if "success" in df.columns:
        success = df["success"].astype("string").str.lower().str.strip()
        errors |= success.isin({"false", "0", "no"})

    return errors.fillna(False).astype(bool)


def detect_outliers_iqr(
    df: pd.DataFrame,
    latency_field: str = "elapsed_ms",
    multiplier: float = 1.5,
) -> tuple[pd.Series, dict[str, Any]]:
    """
    Неразрушающая детекция выбросов по IQR.
    Возвращает маску и границы; строки не удаляются.
    """
    mask = pd.Series(False, index=df.index)

    if latency_field not in df.columns:
        return mask, {
            "field": latency_field,
            "status": "missing_field",
            "outlier_count": 0,
        }

    values = pd.to_numeric(df[latency_field], errors="coerce")
    valid = values.dropna()

    valid = valid[valid.map(lambda x: x != float("inf") and x != float("-inf"))]

    if len(valid) < 4:
        return mask, {
            "field": latency_field,
            "status": "insufficient_data",
            "valid_values": len(valid),
            "outlier_count": 0,
        }

    q1 = float(valid.quantile(0.25))
    q3 = float(valid.quantile(0.75))
    iqr = q3 - q1

    lower = q1 - multiplier * iqr
    upper = q3 + multiplier * iqr

    mask = values.notna() & ((values < lower) | (values > upper))

    return mask, {
        "field": latency_field,
        "status": "ok",
        "method": "IQR",
        "multiplier": multiplier,
        "q1": q1,
        "q3": q3,
        "iqr": iqr,
        "lower_bound": lower,
        "upper_bound": upper,
        "valid_values": len(valid),
        "outlier_count": int(mask.sum()),
    }


def process_logs(config: dict[str, Any], root: str | Path) -> dict:
    root = Path(root)

    input_path = root / config["input_file"]
    output_path = root / config["output_file"]
    summary_path = root / config["summary_file"]
    outliers_path = root / config["outliers_file"]

    df, parse_errors = load_jsonl(input_path)

    schema_report = validate_schema(
        df,
        config.get("required_fields", ["phase"]),
    )

    if "phase" not in df.columns:
        raise ValueError(
            "Required field 'phase' is missing; cannot safely "
            "separate warm-up from benchmark records."
        )

    # Считаем warm-up и неизвестные фазы, прежде чем фильтровать.
    phase = df["phase"].astype("string").str.lower().str.strip()
    warmup_mask = phase.eq(config.get("warmup_phase", "warmup"))
    benchmark_mask = phase.eq(config.get("benchmark_phase", "benchmark"))

    warmup_count = int(warmup_mask.sum())
    benchmark = df.loc[benchmark_mask].copy()
    unknown_phase_count = int((~(warmup_mask | benchmark_mask)).sum())

    # Ошибки оцениваются на всех benchmark-записях,
    # а не только на успешных или имеющих latency.
    error_statuses = set(
        int(code) for code in config.get(
            "error_http_statuses", [429, 500, 504]
        )
    )
    benchmark["is_error"] = detect_errors(benchmark, error_statuses)

    total_benchmark = len(benchmark)
    error_count = int(benchmark["is_error"].sum())

    error_rate = (
        error_count / total_benchmark * 100
        if total_benchmark
        else None
    )

    # Выбросы помечаются среди рабочих измерений.
    outlier_mask, outlier_report = detect_outliers_iqr(
        benchmark,
        latency_field=config.get("latency_field", "elapsed_ms"),
        multiplier=float(config.get("iqr_multiplier", 1.5)),
    )

    benchmark["is_outlier"] = outlier_mask

    # Не удаляем ни ошибки, ни выбросы из processed.
    output_path.parent.mkdir(parents=True, exist_ok=True)
    benchmark.to_json(
        output_path,
        orient="records",
        lines=True,
        force_ascii=False,
    )

    outliers_path.parent.mkdir(parents=True, exist_ok=True)
    benchmark.loc[benchmark["is_outlier"]].to_json(
        outliers_path,
        orient="records",
        lines=True,
        force_ascii=False,
    )

    max_error_rate = float(config.get("max_error_rate_percent", 5.0))

    report = {
        "input_file": str(input_path),
        "records_loaded": len(df),
        "parse_error_count": len(parse_errors),
        "parse_errors": parse_errors,
        "schema": schema_report,
        "warmup_records_excluded": warmup_count,
        "benchmark_records": total_benchmark,
        "unknown_phase_records_excluded": unknown_phase_count,
        "error_guardrail": {
            "error_count": error_count,
            "denominator": total_benchmark,
            "error_rate_percent": error_rate,
            "threshold_percent": max_error_rate,
            "threshold_exceeded": (
                error_rate is not None and error_rate > max_error_rate
            ),
        },
        "outliers": outlier_report,
        "outlier_records_preserved": int(outlier_mask.sum()),
        "output_file": str(output_path),
        "outliers_file": str(outliers_path),
    }

    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )

    return report
