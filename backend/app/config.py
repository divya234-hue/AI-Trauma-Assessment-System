"""Local paths and environment-based prototype configuration."""

import os
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
SYNTHETIC_CASES_PATH = (
    PROJECT_ROOT / "data" / "synthetic" / "sample_cases.json"
)
MIGRATIONS_PATH = PROJECT_ROOT / "backend" / "migrations"

APP_VERSION = "0.2.0"

DATABASE_PATH = Path(
    os.environ.get("SAHAARA_DATABASE_PATH")
    or PROJECT_ROOT / "data" / "processed" / "assessment.sqlite3"
).resolve()

LOG_LEVEL = os.environ.get("SAHAARA_LOG_LEVEL", "INFO").upper()

# Vite development (5173) and preview (4173) servers.
_DEFAULT_ORIGINS = (
    "http://localhost:5173,http://127.0.0.1:5173,"
    "http://localhost:4173,http://127.0.0.1:4173"
)
FRONTEND_ORIGINS = [
    origin.strip().rstrip("/")
    for origin in os.environ.get(
        "SAHAARA_FRONTEND_ORIGINS", _DEFAULT_ORIGINS
    ).split(",")
    if origin.strip()
]
if "*" in FRONTEND_ORIGINS:
    raise ValueError("SAHAARA_FRONTEND_ORIGINS must list exact origins, not '*'")

# The API has no login, so it answers only requests addressed to this machine.
ALLOWED_HOSTS = ["localhost", "127.0.0.1"]
