"""Keep MuRIL loaded for the app, which runs in an environment without PyTorch.

    .venv-ml/Scripts/python.exe -m ml.inference.worker

Started by the backend. One JSON object per line: {"texts": [...]} comes in on
standard input and {"probabilities": [...]} goes out. Nothing is stored or logged,
and the process ends when its input closes.
"""

import json
import sys


def main() -> None:
    answers = sys.stdout
    # Anything a library prints must not mix with the answers.
    sys.stdout = sys.stderr
    sys.stdin.reconfigure(encoding="utf-8")
    answers.reconfigure(encoding="utf-8", newline="\n")

    def answer(value: dict) -> None:
        answers.write(json.dumps(value) + "\n")
        answers.flush()

    from ml.utils.models import load_transformer

    model = load_transformer()
    answer({"ready": True, "sha256": model.metadata["sha256"]})
    for line in sys.stdin:
        answer({"probabilities": model.predict_known(json.loads(line)["texts"])})


if __name__ == "__main__":
    main()
