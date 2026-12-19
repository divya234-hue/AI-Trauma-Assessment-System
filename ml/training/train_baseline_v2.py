"""Train the same baseline on dataset version 2.

    python -m ml.training.train_baseline_v2

Fits on version 2 train and chooses C on version 2 validation. The independent
test set is not read. The version 1 model is in another folder and stays as it is.
"""

from pathlib import Path

from ml.training.prepare_data_v2 import SPLITS_DIR
from ml.training.train_baseline import (
    MODELS_DIR,
    describe_training,
    print_training,
    save_model,
    train,
)
from ml.utils.dataset_loader import load_config
from ml.utils.splitting import load_manifest, load_split


MODEL_DIR = MODELS_DIR / "baseline_v2"


def model_path() -> Path:
    return MODEL_DIR / f"{load_config('baseline_v2')['model_name']}.joblib"


def main(directory: Path = MODEL_DIR) -> None:
    config = load_config("baseline_v2")
    data = load_config("data_v2")
    pipeline, results = train(
        config, load_split("train", SPLITS_DIR), load_split("validation", SPLITS_DIR),
        data["labels"], data["positive_label"],
    )
    metadata = describe_training(config, data, load_manifest(SPLITS_DIR), results)
    print_training(metadata, save_model(pipeline, metadata, directory))


if __name__ == "__main__":
    main()
