
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from research.benchmark import run_benchmark
from research.workload import analyze_productivity_data


def main() -> None:
    config_path = ROOT / "configs" / "benchmark.yaml"

    with config_path.open("r", encoding="utf-8") as file:
        config = yaml.safe_load(file)["benchmark"]

    input_size = int(config["input_size"])

    def target():
        return analyze_productivity_data(input_size)

    summary = run_benchmark(
        target,
        name=config["name"],
        warmup_runs=int(config["warmup_runs"]),
        measured_runs=int(config["measured_runs"]),
        output_file=str(ROOT / config["output_file"]),
        summary_file=str(ROOT / config["summary_file"]),
    )

    print("\n=== BENCHMARK SUMMARY ===")

    for key, value in summary.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()
