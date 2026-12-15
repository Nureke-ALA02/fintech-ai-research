
# The Impact of AI Adoption on Employee Productivity and Work Efficiency

**Authors:** Nurkassym Nurdaulet and Tursyn Zhaniya

![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)
![Status: Research in Progress](https://img.shields.io/badge/Status-Research%20in%20Progress-orange.svg)
![Python](https://img.shields.io/badge/Python-3.11%2B-blue.svg)
![Research](https://img.shields.io/badge/Focus-Statistical%20Analysis-purple.svg)

## 1. Project Overview

Artificial intelligence (AI) tools are increasingly being incorporated into everyday work. They may help employees complete tasks, organize information, generate content, and support decision-making. However, the relationship between AI adoption and employee productivity or work efficiency should be evaluated using empirical evidence rather than assumed in advance.

This project investigates the relationship between the frequency of AI use and employees' perceived productivity and work efficiency. It follows a quantitative research approach based on a publicly available dataset, descriptive statistics, data visualization, and statistical hypothesis testing.

The project is designed to support transparent, reproducible analysis. The dataset source, data-processing procedures, statistical methods, and limitations should be documented before empirical conclusions are reported.

### Research Aim

The primary aim is to investigate whether employees who use AI more frequently report different levels of perceived productivity and work efficiency.

### Research Questions

- **RQ1:** How do employees integrate AI technologies into their daily work processes?
- **RQ2:** What relationship exists between the frequency of AI use and perceived employee productivity?
- **RQ3:** What relationship exists between the frequency of AI use and perceived work efficiency?

RQ1 can only be fully addressed if the selected dataset contains information about employees' AI-related tasks or use cases.

### Research Hypotheses

- **H1:** AI usage frequency is positively associated with perceived employee productivity.
- **H2:** AI usage frequency is positively associated with perceived work efficiency.

The hypotheses will be evaluated using the available data. Neither hypothesis is assumed to be supported in advance. A statistically significant association does not establish causation.

## 2. Research Methodology

The planned workflow consists of the following stages:

1. Identify and document a suitable public dataset.
2. Inspect the dataset schema, provenance, licensing conditions, and data quality.
3. Clean and validate the variables required for the research questions.
4. Calculate descriptive statistics and inspect distributions.
5. Visualize the relationships between AI usage frequency and the two outcome variables.
6. Test H1 and H2 using an appropriate statistical method.
7. Report effect estimates, sample sizes, p-values, and limitations.

Spearman's rank correlation may be appropriate when variables are measured using ordinal scales or when the assumptions of Pearson correlation are not suitable. The final method will depend on the dataset and its measurement scales.

The default significance level is planned to be **α = 0.05**. The analysis should also consider effect size, missing data, multiple testing where applicable, and the distinction between statistical and practical significance.

No empirical findings are reported in this README until the dataset has been identified, validated, and analyzed.

## 3. Repository Structure

The repository is organized to separate data, reusable source code, exploratory analysis, configuration, and generated results.

```text
fintech-ai-research/
├── .github/
│   └── workflows/
│       └── tests.yml
├── configs/
│   └── analysis.yaml
├── data/
│   ├── raw/
│   ├── interim/
│   ├── processed/
│   └── README.md
├── docs/
│   ├── data_dictionary.md
│   ├── data_sources.md
│   └── methodology.md
├── notebooks/
│   └── 01_exploratory_data_analysis.ipynb
├── outputs/
│   ├── figures/
│   └── tables/
├── reports/
├── scripts/
│   ├── run_analysis.py
│   └── validate_data.py
├── src/
│   └── research/
│       ├── __init__.py
│       ├── data_loader.py
│       ├── preprocessing.py
│       ├── descriptive_statistics.py
│       ├── hypothesis_testing.py
│       └── visualization.py
├── tests/
│   ├── test_data_loader.py
│   ├── test_preprocessing.py
│   └── test_hypothesis_testing.py
├── .dockerignore
├── .gitignore
├── LICENSE
├── README.md
├── pyproject.toml
└── requirements.txt
```

Some entries represent the planned structure and may not exist yet.

| Directory or file | Purpose |
|---|---|
| `data/raw/` | Original dataset files, kept unchanged where permitted. |
| `data/interim/` | Intermediate data produced during processing. |
| `data/processed/` | Validated data used for statistical analysis. |
| `src/research/` | Reusable data-processing, statistical, and visualization functions. |
| `notebooks/` | Exploratory analysis and documented research experiments. |
| `configs/` | Analysis parameters and configuration settings. |
| `scripts/` | Command-line entry points for validation and analysis. |
| `tests/` | Automated tests for data handling and statistical functions. |
| `outputs/figures/` | Generated research visualizations. |
| `outputs/tables/` | Descriptive statistics and hypothesis-testing results. |
| `docs/` | Methodology, data sources, and variable definitions. |
| `requirements.txt` | Python package dependencies. |
| `pyproject.toml` | Project metadata and tool configuration. |

## 4. System Requirements and Prerequisites

### Software

- **Operating systems:** Windows 10/11, Linux, or macOS.
- **Python:** 3.11 or later is recommended.
- **Package manager:** `pip` and Python's `venv` module.
- **Version control:** Git.
- **Repository hosting:** GitHub.
- **Core libraries:** pandas, NumPy, SciPy, Matplotlib, and pytest.
- **Optional environment:** Jupyter for exploratory analysis.

### Hardware

The project performs statistical analysis of tabular data and does not require dedicated AI hardware.

| Resource | Requirement |
|---|---|
| CPU | Any modern general-purpose processor |
| RAM | 4 GB minimum; 8 GB or more recommended |
| Storage | Sufficient space for the dataset, dependencies, and outputs |
| GPU | Not required |
| VRAM | Not applicable |

Actual memory and storage requirements depend on the size of the selected public dataset.

### Dataset Prerequisite

A suitable public dataset must be selected and documented before the full analysis can run. Its availability, license, schema, and variables must be checked.

The dataset should contain a measure of AI usage frequency and measures of perceived productivity and work efficiency. If these variables are unavailable, the research questions or dataset choice must be revised transparently.

## 5. Quickstart and Reproducibility Guide

The following three-command sequence assumes that the repository contains the implemented scripts, a configured environment, and the required dataset.

### Step 1 — Create and activate the environment

**Windows PowerShell:**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Linux/macOS:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Step 2 — Install dependencies

```bash
python -m pip install -r requirements.txt
```

### Step 3 — Validate the data and run the analysis

Once `scripts/validate_data.py` and `scripts/run_analysis.py` have been implemented and the documented dataset is available, run:

```bash
python scripts/validate_data.py && python scripts/run_analysis.py
```

**Important:** These commands describe the intended workflow. They will only work after the referenced scripts and their input-data configuration have been created. This README does not claim that the pipeline is already implemented or that any experiment has been executed.

### Reproducibility Checklist

For each reported analysis, document:

- Dataset title, source URL, version, access date, and license.
- Dataset checksum when practical.
- Python version and installed package versions.
- Data-cleaning and exclusion rules.
- Statistical tests, significance level, and any multiple-testing correction.
- Sample size used for each analysis.
- Commands used to generate tables and figures.
- Known limitations and deviations from the planned methodology.

Do not commit private credentials, restricted datasets, or confidential participant information. Follow the source dataset's license and redistribution terms.

## 6. Expected Results and Benchmark Table

This project evaluates statistical relationships rather than model inference or software-serving performance. Therefore, model accuracy, inference latency, GPU utilization, and VRAM consumption are not primary research metrics.

The following table is a reporting template. All values remain unreported until the analysis is executed on the documented dataset.

| Metric | H1: Productivity | H2: Work Efficiency |
|---|---:|---:|
| Number of valid observations (n) | Not yet measured | Not yet measured |
| Statistical method | To be specified | To be specified |
| Correlation coefficient | Not yet calculated | Not yet calculated |
| p-value | Not yet calculated | Not yet calculated |
| Significance level (α) | 0.05 | 0.05 |
| Confidence interval | Not yet calculated | Not yet calculated |
| Conclusion | Pending analysis | Pending analysis |

### Interpretation

- A positive coefficient indicates a positive association under the selected statistical method.
- A p-value below the pre-specified significance level provides evidence against the corresponding null hypothesis, subject to the test's assumptions.
- Statistical significance alone does not establish a strong, useful, or causal relationship.
- A non-significant result does not prove that no relationship exists.

If the dataset does not provide the required variables or sufficient valid observations, the relevant hypothesis must be reported as not testable with the available data.

### Performance Metrics

| Metric | Status | Reason |
|---|---|---|
| Accuracy | Not applicable | No predictive ML model is planned. |
| Inference latency | Not applicable | Model inference is not part of the methodology. |
| GPU / VRAM usage | Not applicable | Dedicated GPU computation is not required. |
| Runtime | To be measured if useful | May be recorded as an operational detail, not a research outcome. |

## 7. Limitations and Research Integrity

The findings will depend on the quality, representativeness, and measurement design of the selected public dataset.

Perceived productivity and perceived work efficiency are subjective outcomes and should not automatically be interpreted as objectively measured employee performance. Observational data may also contain confounding factors, selection bias, and measurement error.

The analysis will not claim that AI use causes changes in productivity or efficiency unless a suitable causal research design supports that conclusion.

No synthetic observations will be presented as real employee responses. Any synthetic fixtures used for software tests must be clearly identified as test data and excluded from empirical results.

## 8. Citation

Until the work has a publication venue, DOI, or finalized publication date, cite it as an unpublished research project.

### BibTeX

```bibtex
@misc{nurkassym_tursyn_ai_productivity,
  author       = {Nurkassym, Nurdaulet and Tursyn, Zhaniya},
  title        = {The Impact of AI Adoption on Employee Productivity and Work Efficiency},
  year         = {2026},
  howpublished = {Unpublished research project},
  note         = {Research repository; no DOI assigned}
}
```

Replace or extend this citation when a public repository URL, publication, or DOI becomes available. Cite the dataset separately using its own recommended citation.

## 9. License

The source code in this repository is intended to be distributed under the **MIT License**. See the [`LICENSE`](LICENSE) file for the complete terms.

The MIT License does not automatically apply to third-party datasets, external documentation, or other materials included or referenced by the project. Their original licensing terms must be respected.

## 10. Authors

- **Nurkassym Nurdaulet**
- **Tursyn Zhaniya**

The authors are responsible for documenting the research methodology, maintaining the analysis code, and reporting findings and limitations transparently.
