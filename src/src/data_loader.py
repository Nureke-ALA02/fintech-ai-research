
from pathlib import Path

import pandas as pd


# Project root: fintech-ai-research/
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = PROJECT_ROOT / "data" / "polling_on_ai_usage.csv"
OUTPUT_DIR = PROJECT_ROOT / "outputs" / "tables"


def load_real_data() -> pd.DataFrame:
    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"Real survey CSV was not found:\n{DATA_PATH}\n"
            "Place the CSV in the project's data/ directory."
        )

    df = pd.read_csv(DATA_PATH, low_memory=False)

    if df.empty:
        raise ValueError("The survey CSV contains no observations.")

    if df.columns.duplicated().any():
        duplicates = df.columns[df.columns.duplicated()].tolist()
        raise ValueError(f"Duplicate column names found: {duplicates}")

    print("=" * 60)
    print("REAL SURVEY DATA LOADED")
    print("=" * 60)
    print(f"File: {DATA_PATH.name}")
    print(f"Rows: {len(df)}")
    print(f"Columns: {len(df.columns)}")
    print(f"Duplicate rows: {df.duplicated().sum()}")
    print("\nFirst 10 column names:")
    print(df.columns[:10].tolist())

    return df


def create_data_quality_report(df: pd.DataFrame) -> None:
    """Export column names, data types, missingness and example values."""

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    report = pd.DataFrame({
        "column": df.columns,
        "dtype": [str(df[col].dtype) for col in df.columns],
        "non_missing": [int(df[col].notna().sum()) for col in df.columns],
        "missing": [int(df[col].isna().sum()) for col in df.columns],
        "missing_percent": [
            round(df[col].isna().mean() * 100, 2)
            for col in df.columns
        ],
        "unique_values": [int(df[col].nunique(dropna=True)) for col in df.columns],
        "examples": [
            " | ".join(df[col].dropna().astype(str).unique()[:5])
            for col in df.columns
        ],
    })

    report.to_csv(
        OUTPUT_DIR / "real_data_quality_report.csv",
        index=False,
        encoding="utf-8-sig",
    )

    # Inspect question columns without assuming their meanings.
    question_columns = [
        col for col in df.columns
        if col.startswith(("Q", "E"))
    ]

    question_report = []

    for col in question_columns:
        counts = df[col].value_counts(dropna=False)

        question_report.append({
            "column": col,
            "unique_values": int(df[col].nunique(dropna=True)),
            "top_values": " | ".join(
                f"{value}: {count}"
                for value, count in counts.head(10).items()
            ),
        })

    pd.DataFrame(question_report).to_csv(
        OUTPUT_DIR / "question_value_report.csv",
        index=False,
        encoding="utf-8-sig",
    )

    print("\nReports saved:")
    print(OUTPUT_DIR / "real_data_quality_report.csv")
    print(OUTPUT_DIR / "question_value_report.csv")


if __name__ == "__main__":
    data = load_real_data()
    create_data_quality_report(data)
