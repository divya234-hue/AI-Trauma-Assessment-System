"""Local paths and environment-based prototype configuration."""

import os
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = PROJECT_ROOT / ".env"
# Real environment variables win over the file.
load_dotenv(ENV_FILE)

SYNTHETIC_CASES_PATH = (
    PROJECT_ROOT / "data" / "synthetic" / "sample_cases.json"
)
MIGRATIONS_PATH = PROJECT_ROOT / "backend" / "migrations"

APP_VERSION = "0.3.0"

DATABASE_PATH = Path(
    os.environ.get("SAHAARA_DATABASE_PATH")
    or PROJECT_ROOT / "data" / "processed" / "assessment.sqlite3"
).resolve()
BACKUP_DIR = DATABASE_PATH.parent / "backups"


def _read_days(variable: str) -> int:
    value = os.environ.get(variable, "").strip() or "0"
    if not value.isdecimal() or int(value) > 36_500:
        raise ValueError(f"{variable} must be a whole number of days, or 0 for off")
    return int(value)


# Deletes user records at startup after this many unchanged days; 0 keeps them.
RETENTION_DAYS = _read_days("SAHAARA_RETENTION_DAYS")


def _read_session_hours() -> int:
    value = os.environ.get("SAHAARA_SESSION_HOURS", "").strip() or "8"
    if not value.isdecimal() or not 1 <= int(value) <= 168:
        raise ValueError("SAHAARA_SESSION_HOURS must be between 1 and 168")
    return int(value)


SESSION_HOURS = _read_session_hours()
# Needs HTTPS. The default is off because the app runs on http://localhost.
COOKIE_SECURE = os.environ.get("SAHAARA_COOKIE_SECURE", "").strip() == "1"

# Experimental models, shown apart from the phrase rules. "off" hides both.
TEXT_MODELS = {
    name.strip()
    for name in (
        os.environ.get("SAHAARA_TEXT_MODELS", "").strip() or "baseline_v2,transformer"
    ).split(",")
}
if TEXT_MODELS != {"off"} and not TEXT_MODELS <= {"baseline_v2", "transformer"}:
    raise ValueError("SAHAARA_TEXT_MODELS takes baseline_v2, transformer or off")
# PyTorch lives in its own environment; see docs/ml-transformer-experiment.md.
TRANSFORMER_PYTHON = Path(
    os.environ.get("SAHAARA_TRANSFORMER_PYTHON")
    or PROJECT_ROOT / ".venv-ml" / (
        "Scripts/python.exe" if os.name == "nt" else "bin/python"
    )
)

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

# The API is meant for this computer only, so it refuses other host names.
ALLOWED_HOSTS = ["localhost", "127.0.0.1"]
