# Calibration, uncertainty and model comparison

Can the two experimental text models say how sure they are, and stay quiet when they are not? This page describes how that was tested, what came out, and how the app uses the models.

**All data is synthetic:** fictional sentences written by an AI assistant, not reviewed by experts or a fluent Hindi speaker. The labels are not diagnoses. Nothing here shows clinical or real-world accuracy.

## Result

On 120 new synthetic sentences, the same rows for both models:

| Measure | TF-IDF + logistic regression | MuRIL |
|---|---|---|
| Accuracy (95% range) | 0.792 (0.69–0.89) | **0.883** (0.81–0.95) |
| Macro precision / recall / F1 | 0.802 / 0.792 / 0.790 | **0.887 / 0.883 / 0.883** |
| Contrast pairs with both sentences right | 15 of 30 | **23 of 30** |
| Distress sentences missed | 18 of 60 | **10 of 60** |

- **MuRIL was 9 points more accurate,** but the 95% range of that difference is 0 to 19.5 points. With 120 sentences the size of the gap is uncertain.
- **Calibration did not clearly help on new data.** It improved the probabilities on validation, but on the test set log loss became slightly worse for both models (0.403 → 0.426 and 0.351 → 0.359). TF-IDF accuracy fell from 0.808 to 0.792.
- **Saying “uncertain” did help.** Both models were much less accurate on the sentences they declined (0.514 and 0.400) than on the ones they answered (0.916 and 0.904).
- **Hinglish was the weakest language** for both models: 0.725 for TF-IDF and 0.850 for MuRIL.

The [full report](../ml/reports/calibration_v1/summary.md) has every language, confusion matrix and threshold. The results are kept as they came out, including the parts that did not work.

## Method

1. **The test set was frozen first.** `synthetic-test-v4` (fingerprint `2d0470fb416559d3`) was written, checked against all earlier data and saved before any calibration was fitted.
2. **The method was chosen on version 2 validation only** (240 sentences), with five-fold cross-fitting. Related sentences always stay in the same fold, so a method is never scored on a sentence it has seen in another form.
3. **The lowest log loss won.** The candidates were no change, temperature scaling and Platt scaling.
4. **The “uncertain” threshold** is the lowest one that reached 95% accuracy on validation while still answering at least half of the sentences.
5. **The test set was used once.** The script refuses to run again unless `--repeat` is given, which is only for checking that the numbers can be reproduced.

| Model | Validation log loss: none / temperature / Platt | Chosen | Uncertain below |
|---|---|---|---|
| TF-IDF + logistic regression | 0.473 / 0.468 / **0.442** | Platt | 0.80 |
| MuRIL | 0.269 / **0.234** / 0.239 | Temperature | 0.90 |

Neither model was retrained for this. The settings are in `ml/configs/calibration.yaml`, the fitted values in `ml/models/calibration-v1.json`.

## Test sets that are used up

A test set can judge a model fairly only once. After that, choices may be influenced by its result.

| Test set | Used for | Can it choose or judge a new model? |
|---|---|---|
| `test_v2` | Baseline version 2 | No |
| `test_v3` | MuRIL | No |
| `test_v4` | This experiment | No |

**A new idea needs a new test set.** The best one would be written by other people; see [external validation](external-validation.md).

## Tracking experiments

| File | Contents |
|---|---|
| `ml/reports/registry.json` | Every model and evaluation: data fingerprints, seed, library versions, file checksum, scores. The app's Model Evaluation page reads it |
| `ml/reports/comparison.md` | The same figures as tables |
| `ml/experiments/runs.jsonl` | One line per calibration or evaluation run: time, settings, versions, results and checksums of the files it wrote |

Both are plain files, so they can be compared in Git. **MLflow was left out on purpose:** with three models and one person, a tracking server would add a large dependency and no new information. If the log cannot be written, the experiment still finishes. The app does not need the log, and works without the registry too.

Scores from different test sets must not be compared with each other, because the sentences differ. The registry keeps each test set in its own table for that reason.

## In the app

On the AI Analysis page, **Ask the models** runs both models on each sentence. The answer is kept apart from the phrase rules.

- **Labels:** “distress wording”, “no distress wording”, “uncertain”, or “not recognized” when a model knows none of the words.
- **Explanation:** each word is removed in turn, and the words that changed the probability most are shown. This describes the model, not the person, and is never proof of trauma or abuse.
- **No overall verdict.** Sentences are not added up to a result for a text.
- **Nothing is stored,** and no rule, count, review or status uses the answer.
- **MuRIL runs in its own process,** because PyTorch is in a separate environment. That process does not receive the encryption key.
- **If a model cannot run,** the page says why and everything else keeps working.

**Known failure:** for the sentence “Main bahut akela mehsoos karta hoon” (“I feel very lonely”), MuRIL gave only 6% for distress wording. A confident answer can be wrong.

### Turning the models on

The model files are not in Git. Train them once with the commands in [ML baseline version 2](ml-baseline-v2.md) and [Transformer experiment](ml-transformer-experiment.md), then:

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-models.txt
```

Each calibration belongs to one exact model file. After retraining, fit it again, or the app will refuse to use the model. `SAHAARA_TEXT_MODELS=off` turns the models off.

## Repeating the experiment

In the `.venv-ml` environment:

```powershell
$env:HF_HUB_OFFLINE = "1"
.\.venv-ml\Scripts\python.exe -m ml.training.fit_calibration
.\.venv-ml\Scripts\python.exe -m ml.evaluation.evaluate_calibration --repeat
.\.venv-ml\Scripts\python.exe -m ml.evaluation.build_registry
```

A repeated evaluation gave exactly the same metrics and predictions.

## Limits

- All sentences share one style, because one AI assistant wrote them. Real speech is different and has not been tested.
- 120 sentences give wide ranges, and 40 per language even wider ones.
- The label is about the wording of a single sentence. It says nothing about severity, safety or what happened.
- A calibrated probability describes sentences like the test sentences. On other text it may mean nothing.
