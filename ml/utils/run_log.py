"""A small local record of experiment runs: one JSON line per run.

Chosen over MLflow because there are few runs on one computer. It needs no server
and no package, and an experiment never fails because its record could not be
written.
"""

import hashlib
import json
import logging
import platform
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from ml.utils.dataset_loader import PROJECT_ROOT


RUN_LOG = PROJECT_ROOT / "ml" / "experiments" / "runs.jsonl"
_PACKAGES = ("scikit-learn", "torch", "transformers", "numpy")
logger = logging.getLogger(__name__)


def _versions() -> dict[str, str]:
    found = {"python": platform.python_version()}
    for name in _PACKAGES:
        try:
            found[name] = version(name)
        except PackageNotFoundError:
            continue
    return found


def _describe(path: Path) -> dict:
    with path.open("rb") as file:
        digest = hashlib.file_digest(file, "sha256").hexdigest()
    inside = path.is_relative_to(PROJECT_ROOT)
    return {
        "path": path.relative_to(PROJECT_ROOT).as_posix() if inside else path.name,
        "sha256": digest,
    }


def log_run(
    name: str, config: dict, results: dict, outputs: list[Path], log: Path = RUN_LOG
) -> bool:
    """Append a run. Returns False, with a warning, if it could not be recorded."""
    try:
        entry = {
            "run": name,
            "finished_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "seed": config.get("seed"),
            "config": config,
            "versions": _versions(),
            "results": results,
            "outputs": [_describe(path) for path in outputs],
        }
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a", encoding="utf-8", newline="\n") as file:
            file.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except (OSError, TypeError, ValueError) as error:
        logger.warning("The run was not recorded: %s", error)
        return False
    return True


def read_runs(log: Path = RUN_LOG) -> list[dict]:
    if not log.is_file():
        return []
    return [
        json.loads(line) for line in log.read_text(encoding="utf-8").splitlines() if line
    ]
