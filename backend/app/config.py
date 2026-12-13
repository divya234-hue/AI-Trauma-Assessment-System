"""Local paths and fixed prototype configuration."""

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
SYNTHETIC_CASES_PATH = (
    PROJECT_ROOT / "data" / "synthetic" / "sample_cases.json"
)
