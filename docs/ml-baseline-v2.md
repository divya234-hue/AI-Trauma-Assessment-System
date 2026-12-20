# ML baseline, version 2

The [first baseline](ml-baseline.md) with the same method and settings, trained on [dataset version 2](ml-dataset-v2.md). Only the training data differs.

**This is an experiment.** The app can show its answer for single sentences [on request](ml-calibration.md#in-the-app), but no indicator, review or decision uses it. All data is synthetic: fictional sentences written by an AI assistant, not reviewed by experts. The labels are not diagnoses. The results do not show clinical or real-world accuracy, and the output must never be used for trauma severity, emergency decisions or any judgement about a real person.

## Commands

```powershell
.\.venv\Scripts\python.exe -m ml.training.prepare_test_v2
.\.venv\Scripts\python.exe -m ml.training.train_baseline_v2
.\.venv\Scripts\python.exe -m ml.evaluation.evaluate_baseline_v2
```

The evaluation also needs the version 1 model (`python -m ml.training.train_baseline`). The new model is saved in `ml/models/baseline_v2/`, and version 1 stays in `ml/models/`.

```python
from ml.inference.predictor import load_model, predict_text
from ml.training.train_baseline_v2 import model_path

predict_text("I am not hungry.", load_model(model_path()))
```

Without a model argument, `predict_text` still uses version 1.

## The independent test set

`ml/data/test_v2/test.csv` has 150 new sentences: 25 for each label in each language. Nine of every 25 contain a negation, for both labels. It covers everyday sentences, distress with and without negation, and contrast pairs.

- It was written and frozen **before** the version 2 model was trained, and was not changed afterwards.
- It shares no scenario with any other data, and the preparation script refuses sentences that are too similar to existing ones.
- It is not used for training or for choosing settings.
- "Independent" means separate from the training data. It has the same author and style, so it is easier than sentences from other people would be.
- The original version 1 test split is still unused and unchanged.

This set has now been used once. If its errors guide further changes, the next final evaluation needs a new set.

## Results

Compare models within a row group only. The two sets contain different sentences.

| Set | Measure | Version 1 | Version 2 |
|---|---|---|---|
| Version 2 validation (240 rows) | Accuracy | 0.592 | **0.787** |
| | Macro F1 | 0.584 | **0.785** |
| Independent test (150 rows) | Accuracy | 0.600 | **0.800** |
| | Macro F1 | 0.599 | **0.799** |

Version 2 is better by 20 points on both sets. The 95% ranges for the difference are +12 to +28 and +10 to +30. The [evaluation summary](../ml/reports/baseline_v2/summary.md) has all measures, languages, groups and errors.

**Choice of C.** C=100 was best on validation (macro F1 0.785), but 1 and 10 came within 0.01. It is also the largest value tried, so a better one may lie beyond it.

A [transformer](ml-transformer-experiment.md) was later compared with this model on a newer test set.

## What improved

- **Negation.** On the test set, the share of everyday sentences with negation that were labelled correctly rose from 11 of 27 to 24 of 27. Removing negation words now has almost no average effect.
- **First-person words** still push towards distress, but about half as strongly relative to each model's probability range.

## What is still wrong

- **It often ignores context.** Of 36 contrast pairs in the test set, it got both sentences right in 15. In the other 21 it gave both the same label.
- **It misses distress.** On the test set it missed 20 of 75 distress sentences, including "The guards chased us with dogs and we ran for our lives."
- **"We" and "our" now act as a shortcut** for no distress, because they are more common in everyday training sentences (71 against 32). On the test set it found 9 of 18 distress sentences with these words, and 46 of 57 without. This was noticed by looking at the test errors, so it needs confirming on other data.
- **Other topic words** have a strong pull, such as "night" towards distress and आज/aaj ("today") away from it.
- **It memorizes.** Training accuracy is 100%.
- **Its probabilities are not confidence.** They now use the whole range, and some errors are made with a probability above 0.9.
- **The sets are small.** The test has 38 scenarios, so differences between languages are not reliable.
