
import json
import sys

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from research.data_audit import (
    audit_python_file,
    audit_jsonl,
    audit_summary,
    audit_timing,
)


def main() -> int:
    config_path = ROOT / "configs" / "audit.yaml"

    with config_path.open("r", encoding="utf-8") as file:
        config = yaml.safe_load(file)["audit"]

    source_reports = [
        audit_python_file(ROOT / name)
        for name in config["source_files"]
    ]

    jsonl_report = audit_jsonl(ROOT / config["jsonl_file"])
    summary_report = audit_summary(ROOT / config["summary_file"])

    times = []
    jsonl_path = ROOT / config["jsonl_file"]

    if jsonl_path.exists():
        with jsonl_path.open("r", encoding="utf-8") as file:
            for line in file:
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue

                if record.get("status") == "success":
                    value = record.get("elapsed_ms")
                    if (
                        isinstance(value, (int, float))
                        and not isinstance(value, bool)
                    ):
                        times.append(value)

    timing_report = audit_timing(
        times,
        max_coefficient_of_variation=float(
            config["timing"]["max_coefficient_of_variation"]
        ),
    )

    issues = []

    for report in source_reports:
        issues.extend(
            f'{report["file"]}: {issue}'
            for issue in report["issues"]
        )

    for report in (jsonl_report, summary_report, timing_report):
        issues.extend(
            f'{report.get("file", "timing")}: {issue}'
            for issue in report["issues"]
        )

    if jsonl_report["valid_records"] < int(
        config["minimum_measured_runs"]
    ):
        issues.append("Fewer valid JSONL records than configured minimum")

    report = {
        "source_audits": source_reports,
        "jsonl_audit": jsonl_report,
        "summary_audit": summary_report,
        "timing_audit": timing_report,
        "issue_count": len(issues),
        "issues": issues,
        "status": "issues_found" if issues else "passed",
    }

    output = ROOT / config["report_file"]
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"\nAudit report saved to: {output}")

    return 1 if issues else 0


if __name__ == "__main__":
    raise SystemExit(main())
