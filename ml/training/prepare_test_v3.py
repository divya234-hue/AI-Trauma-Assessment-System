"""Validate and freeze the synthetic test set for the transformer experiment.

    python -m ml.training.prepare_test_v3

For final evaluation only: never train on it or use it to choose a model. The
version 2 test set could not be reused alone, because its errors have been read.
"""

from ml.training.prepare_test_v2 import TEST_DIR as TEST_V2_DIR
from ml.training.prepare_test_v2 import build
from ml.utils.dataset_loader import PROJECT_ROOT, describe, load_config
from ml.utils.splitting import load_split, save_splits


TEST_DIR = PROJECT_ROOT / "ml" / "data" / "test_v3"
TEST_PREFIX = "T3-"


def build_v3():
    return build(
        load_config("transformer")["final_test"], TEST_PREFIX,
        load_split("test", TEST_V2_DIR),
    )


def main() -> None:
    rows, details = build_v3()
    save_splits({"test": rows}, details, TEST_DIR)
    print(f"{details['dataset_version']}: {len(rows)} rows  {describe(rows)['labels']}")
    print(details["note"])
    print(f"Saved: {TEST_DIR.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
