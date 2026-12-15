from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from scipy.stats import spearmanr, pearsonr
from statsmodels.stats.proportion import proportion_confint


def find_project_root():
    """Find the repository root without relying on the script's nesting depth."""
    current = Path(__file__).resolve()

    for parent in current.parents:
        if (parent / "requirements.txt").exists() or (
            (parent / "data").exists() and (parent / "src").exists()
        ):
            return parent

    return Path.cwd()


ROOT = find_project_root()
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
FIGURES_DIR = ROOT / "outputs" / "figures"
TABLES_DIR = ROOT / "outputs" / "tables"

DATA_FILE = RAW_DIR / "employee_ai_survey.csv"

# Scores use a 1-5 scale. This is an illustrative dataset, NOT real survey evidence.
DEMO_ROWS = 120
SEED = 42


def create_demo_dataset():
    """Create clearly labeled demo data only if no survey CSV exists."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    if DATA_FILE.exists():
        print(f"Using existing dataset: {DATA_FILE}")
        print("The existing CSV will not be overwritten.")
        return

    rng = np.random.default_rng(SEED)

    # 1 = Never, 2 = Rarely, 3 = Sometimes, 4 = Often, 5 = Very often
    ai_frequency = rng.choice(
        [1, 2, 3, 4, 5],
        size=DEMO_ROWS,
        p=[0.08, 0.16, 0.28, 0.30, 0.18],
    )

    # Illustrative relationships for testing the analysis pipeline only.
    productivity_latent = (
        2.7 + 0.27 * (ai_frequency - 3) + rng.normal(0, 0.9, DEMO_ROWS)
    )
    efficiency_latent = (
        2.8 + 0.23 * (ai_frequency - 3) + rng.normal(0, 0.95, DEMO_ROWS)
    )

    productivity = np.clip(np.rint(productivity_latent), 1, 5).astype(int)
    efficiency = np.clip(np.rint(efficiency_latent), 1, 5).astype(int)

    tasks = rng.choice(
        [
            "Writing and communication",
            "Data analysis",
            "Programming",
            "Research",
            "Administrative tasks",
        ],
        size=DEMO_ROWS,
    )

    df = pd.DataFrame(
        {
            "respondent_id": [f"DEMO_{i:03d}" for i in range(1, DEMO_ROWS + 1)],
            "ai_use_frequency": ai_frequency,
            "productivity_score": productivity,
            "work_efficiency_score": efficiency,
            "main_work_task": tasks,
            "data_type": "SYNTHETIC_DEMO_NOT_REAL_RESPONSES",
        }
    )

    df.to_csv(DATA_FILE, index=False, encoding="utf-8-sig")
    print(f"Created illustrative dataset: {DATA_FILE}")
    print("WARNING: these rows are synthetic and must not be reported as real survey results.")


def load_and_validate_data():
    """Load the survey CSV and validate its required fields."""
    df = pd.read_csv(DATA_FILE)

    required = [
        "ai_use_frequency",
        "productivity_score",
        "work_efficiency_score",
    ]
    missing = [column for column in required if column not in df.columns]

    if missing:
        raise ValueError(
            f"Missing required columns: {missing}\n"
            f"Required columns: {required}\n"
            f"Edit {DATA_FILE} to match this schema."
        )

    for column in required:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    initial_count = len(df)
    df = df.dropna(subset=required).copy()

    for column in required:
        df = df[df[column].between(1, 5)]

    if len(df) < 3:
        raise ValueError("At least 3 valid survey responses are required.")

    if len(df) < initial_count:
        print(f"Excluded {initial_count - len(df)} invalid or incomplete rows.")

    return df


def save_descriptive_statistics(df):
    """Save descriptive statistics and the AI-use frequency distribution."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)

    variables = [
        "ai_use_frequency",
        "productivity_score",
        "work_efficiency_score",
    ]

    summary = df[variables].describe().T
    summary = summary.rename(
        columns={
            "count": "n",
            "mean": "mean",
            "std": "sd",
            "min": "min",
            "25%": "q25",
            "50%": "median",
            "75%": "q75",
            "max": "max",
        }
    )

    summary.to_csv(TABLES_DIR / "descriptive_statistics.csv", encoding="utf-8-sig")

    frequency = (
        df["ai_use_frequency"]
        .value_counts()
        .reindex([1, 2, 3, 4, 5], fill_value=0)
        .rename_axis("ai_use_frequency")
        .reset_index(name="respondent_count")
    )
    frequency["percentage"] = (
        frequency["respondent_count"] / len(df) * 100
    ).round(2)
    frequency.to_csv(
        TABLES_DIR / "ai_use_frequency_distribution.csv",
        index=False,
        encoding="utf-8-sig",
    )

    return summary, frequency


def calculate_correlations(df):
    """Test H1 and H2 using Spearman correlations for ordinal 1-5 scores."""
    hypotheses = [
        (
            "H1",
            "AI-use frequency and perceived productivity",
            "ai_use_frequency",
            "productivity_score",
        ),
        (
            "H2",
            "AI-use frequency and perceived work efficiency",
            "ai_use_frequency",
            "work_efficiency_score",
        ),
    ]

    results = []

    for hypothesis, description, x_col, y_col in hypotheses:
        rho, p_value = spearmanr(df[x_col], df[y_col])

        results.append(
            {
                "hypothesis": hypothesis,
                "relationship": description,
                "n": len(df),
                "spearman_rho": rho,
                "p_value_two_sided": p_value,
                "significance_level": 0.05,
                "statistically_significant_at_0_05": bool(p_value < 0.05),
                "direction": (
                    "positive" if rho > 0 else
                    "negative" if rho < 0 else
                    "no monotonic association"
                ),
            }
        )

    results_df = pd.DataFrame(results)
    results_df.to_csv(
        TABLES_DIR / "hypothesis_tests.csv",
        index=False,
        encoding="utf-8-sig",
    )

    return results_df


def create_figures(df, frequency):
    """Create plots aligned with the research questions."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    plt.rcParams.update(
        {
            "figure.figsize": (9, 6),
            "axes.titlesize": 14,
            "axes.labelsize": 11,
            "font.size": 10,
            "figure.dpi": 120,
        }
    )

    # Figure 1: RQ1 - How often do employees use AI?
    labels = {
        1: "Never",
        2: "Rarely",
        3: "Sometimes",
        4: "Often",
        5: "Very often",
    }

    fig, ax = plt.subplots()
    ax.bar(
        [labels[v] for v in frequency["ai_use_frequency"]],
        frequency["respondent_count"],
    )
    ax.set_title("AI Adoption: Frequency of Use")
    ax.set_xlabel("Self-reported AI-use frequency")
    ax.set_ylabel("Number of respondents")
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "01_ai_use_frequency.png")
    plt.close(fig)

    # Figure 2: RQ2 / H1 - AI use vs perceived productivity
    fig, ax = plt.subplots()
    grouped = df.groupby("ai_use_frequency")["productivity_score"]
    means = grouped.mean()
    stds = grouped.std().fillna(0)
    counts = grouped.count()
    errors = 1.96 * stds / np.sqrt(counts)

    ax.errorbar(
        means.index,
        means.values,
        yerr=errors,
        fmt="o-",
        capsize=4,
    )
    ax.set_xticks([1, 2, 3, 4, 5])
    ax.set_ylim(0.8, 5.2)
    ax.set_title("AI Use Frequency and Perceived Productivity")
    ax.set_xlabel("AI-use frequency (1 = Never, 5 = Very often)")
    ax.set_ylabel("Mean productivity score (1-5)")
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "02_ai_use_vs_productivity.png")
    plt.close(fig)

    # Figure 3: RQ3 / H2 - AI use vs perceived work efficiency
    fig, ax = plt.subplots()
    grouped = df.groupby("ai_use_frequency")["work_efficiency_score"]
    means = grouped.mean()
    stds = grouped.std().fillna(0)
    counts = grouped.count()
    errors = 1.96 * stds / np.sqrt(counts)

    ax.errorbar(
        means.index,
        means.values,
        yerr=errors,
        fmt="o-",
        capsize=4,
    )
    ax.set_xticks([1, 2, 3, 4, 5])
    ax.set_ylim(0.8, 5.2)
    ax.set_title("AI Use Frequency and Perceived Work Efficiency")
    ax.set_xlabel("AI-use frequency (1 = Never, 5 = Very often)")
    ax.set_ylabel("Mean work efficiency score (1-5)")
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "03_ai_use_vs_efficiency.png")
    plt.close(fig)

    # Figure 4: Compare score distributions.
    fig, ax = plt.subplots()
    ax.boxplot(
        [
            df["productivity_score"],
            df["work_efficiency_score"],
        ],
        tick_labels=["Productivity", "Work efficiency"],
    )
    ax.set_ylim(0.8, 5.2)
    ax.set_title("Distribution of Self-Reported Scores")
    ax.set_ylabel("Score (1-5)")
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "04_score_distributions.png")
    plt.close(fig)


def main():
    create_demo_dataset()
    df = load_and_validate_data()

    _, frequency = save_descriptive_statistics(df)
    results = calculate_correlations(df)
    create_figures(df, frequency)

    print("\n" + "=" * 65)
    print("AI ADOPTION, PRODUCTIVITY AND WORK EFFICIENCY")
    print("=" * 65)
    print(f"Valid responses: {len(df)}")
    print(f"Dataset: {DATA_FILE}")
    print("\nDescriptive statistics:")
    print(df[
        ["ai_use_frequency", "productivity_score", "work_efficiency_score"]
    ].describe().round(3).to_string())

    print("\nHypothesis tests (Spearman correlation):")
    print(results.round(4).to_string(index=False))

    print("\nInterpretation:")
    for _, row in results.iterrows():
        if row["p_value_two_sided"] < 0.05:
            significance = "statistically significant"
        else:
            significance = "not statistically significant"

        print(
            f"{row['hypothesis']}: rho={row['spearman_rho']:.3f}, "
            f"p={row['p_value_two_sided']:.4f}; {significance}."
        )

    print("\nFiles saved:")
    print(f"Figures: {FIGURES_DIR}")
    print(f"Tables:  {TABLES_DIR}")
    print("\nIMPORTANT: synthetic demo results are for testing code only.")
    print("Do not use them as evidence for your research hypotheses.")


if __name__ == "__main__":
    main()
