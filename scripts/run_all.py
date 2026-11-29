"""Run everything: prepare the data, run the model, draw the figures."""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STEPS = ["02_prepare_data.py", "03_run_analysis.py", "04_make_figures.py"]


def main() -> None:
    for step in STEPS:
        print(f"\n{'=' * 70}\n{step}\n{'=' * 70}")
        if subprocess.run([sys.executable, str(HERE / step)], cwd=HERE).returncode:
            sys.exit(f"{step} failed")
    print("\ndone")


if __name__ == "__main__":
    main()
