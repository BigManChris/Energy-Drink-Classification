"""Run the analysis end to end (steps 02-09)."""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STEPS = [
    "02_build_panel.py",
    "03_layer1_lift.py",
    "04_layer2_profiles.py",
    "05_layer2_harmonics.py",
    "06_entity_check.py",
    "07_brand_robustness.py",
    "08_rolling.py",
    "09_figures.py",
]


def main() -> None:
    for step in STEPS:
        print(f"\n{'=' * 70}\n{step}\n{'=' * 70}")
        r = subprocess.run([sys.executable, str(HERE / step)], cwd=HERE)
        if r.returncode != 0:
            sys.exit(f"{step} failed with code {r.returncode}")
    print("\nall steps complete")


if __name__ == "__main__":
    main()
