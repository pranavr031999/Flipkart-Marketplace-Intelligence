"""Master CLI for the phase-by-phase Flipkart project."""
import argparse
from importlib import import_module
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
STEPS = {
    "inspect": ("inspect_data", "main", "Profile both original CSVs"),
    "clean": ("clean_data", "main", "Build cleaned CSVs and the staging database"),
    "analyze": ("analyze_data", "main", "Generate EDA charts and tables"),
    "database": ("database", "build", "Build the analytical database and run 16 SQL queries"),
    "train": ("phase11_sentiment", "train", "Train and compare two review classifiers"),
    "score": ("phase8_intelligence", "main", "Generate listing scores and review summaries"),
    "dashboard": ("phase9_dashboard", "build", "Regenerate the Power BI project definition"),
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, (_, _, description) in STEPS.items():
        commands.add_parser(name, help=description)
    commands.add_parser("all", help="Rebuild every generated analytical output in dependency order")
    commands.add_parser("test", help="Run the nine Phase 10 checks, including the local PBIX check")
    predict = commands.add_parser("predict", help="Predict the sentiment of one review after training")
    predict.add_argument("review", help="Review text in quotes")
    args = parser.parse_args()
    if args.command == "test":
        result = subprocess.run([sys.executable, "-m", "pytest", "tests/test_phase10.py", "-q"], cwd=ROOT)
        sys.exit(result.returncode)
    if args.command == "predict":
        from src.phase11_sentiment import predict
        print(predict(args.review))
        return
    steps = list(STEPS) if args.command == "all" else [args.command]
    for name in steps:
        module, function, _ = STEPS[name]
        print(f"Running {name}", flush=True)
        getattr(import_module(f"src.{module}"), function)()
    print("Completed:", ", ".join(steps))


if __name__ == "__main__":
    main()
