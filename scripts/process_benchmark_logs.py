
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from research.log_processing import process_logs


def main() -> int:
    config_path = ROOT / "configs" / "data_processing.yaml"

    with config_path.open("r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    report = process_logs(config, ROOT)

    print(json.dumps(report, ensure_ascii=False, indent=2, default=str))

    guardrail = report["error_guardrail"]
    if guardrail["threshold_exceeded"]:
        print(
            "\nWARNING: error rate exceeded the configured threshold."
        )
        return 1

    if report["parse_error_count"] > 0:
        print("\nWARNING: some JSONL records could not be parsed.")
        return 1

    if not report["schema"]["schema_valid"]:
        print("\nWARNING: schema validation failed.")
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
