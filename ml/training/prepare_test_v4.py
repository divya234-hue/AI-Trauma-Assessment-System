"""Validate and freeze the synthetic test set for the calibration experiment.

    python -m ml.training.prepare_test_v4

For final evaluation only. Version 2 and version 3 could not be reused, because
their errors have been read. This set was frozen before any calibration was fitted.
"""

from ml.training.prepare_test_v2 import TEST_DIR as TEST_V2_DIR
from ml.training.prepare_test_v2 import build
from ml.training.prepare_test_v3 import TEST_DIR as TEST_V3_DIR
from ml.utils.dataset_loader import PROJECT_ROOT, describe, load_config
from ml.utils.splitting import load_split, save_splits


TEST_DIR = PROJECT_ROOT / "ml" / "data" / "test_v4"
TEST_PREFIX = "T4-"


def build_v4():
    return build(
        load_config("calibration")["final_test"], TEST_PREFIX,
        load_split("test", TEST_V2_DIR) + load_split("test", TEST_V3_DIR),
    )


def main() -> None:
    rows, details = build_v4()
    save_splits({"test": rows}, details, TEST_DIR)
    print(f"{details['dataset_version']}: {len(rows)} rows  {describe(rows)['labels']}")
    print(details["note"])
    print(f"Saved: {TEST_DIR.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
