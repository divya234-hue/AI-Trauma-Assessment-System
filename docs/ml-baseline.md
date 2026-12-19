# ML baseline

A small text classifier that gives later models something to be compared with. It labels a sentence `distress_indicator` or `no_distress_indicator`.

**It is an experiment, not part of the app.** It is trained on 600 synthetic sentences written by an AI assistant and not reviewed by experts. The labels are not diagnoses. Its output must never be used for trauma severity, emergency decisions or any judgement about a real person.

## Set up

Install the backend first (see the [README](../README.md#getting-started)). Then, from the project folder:

```powershell
.\.venv\Scripts\python.exe -m pip install scikit-learn==1.10.0 joblib==1.6.0 PyYAML==6.0.5
```

`ml/requirements.txt` also lists large packages for later experiments. The baseline does not need them.

## Train

```powershell
.\.venv\Scripts\python.exe -m ml.training.train_baseline
```

This takes a few seconds on a CPU and writes two files to `ml/models/`:

| File | Content |
|---|---|
| `baseline-tfidf-logreg.joblib` | The complete fitted pipeline. Git ignores it; train again to rebuild it |
| `baseline-tfidf-logreg.json` | Model name, dataset version, seed, training settings, time of training, results and a checksum |

Settings are in `ml/configs/baseline.yaml`, including `max_features`, `class_weight` and the seed (42). To rebuild the splits first, run `python -m ml.training.prepare_data`.

## Use

```python
from ml.inference.predictor import load_model, predict_text

predict_text("I don't feel safe at home.")  # loads the default model once

model = load_model("ml/models/baseline-tfidf-logreg.joblib")
predict_text("मुझे घर में डर लगता है।", model)
```

`predict_text` returns a dictionary:

| Key | Value |
|---|---|
| `label` | The more probable label, or `None` |
| `probabilities` | One number per label, adding up to 1, or `None` |
| `model_name` | `baseline-tfidf-logreg` |
| `message` | Why there is no label, or `None` |

Empty text, and text with nothing the model saw in training, gets no label. Input that is not a string raises `TypeError`.

Only load model files you trained yourself. Opening a joblib file can run code, and the checksum does not protect against a malicious file.

## How it works

1. **Cleaning.** `clean_text` normalizes Unicode, apostrophes and spaces. It is saved inside the pipeline, so training and prediction always match. No words are removed.
2. **TF-IDF.** Each text becomes a list of numbers. A pattern scores higher if it is frequent in that text and rare in the others. There are two sets of patterns:
   - single words and word pairs, such as `not safe`;
   - pieces of 2 to 5 characters within a word, which help with the varied spelling of Hinglish.
3. **Logistic Regression.** Each pattern gets a weight for or against distress. The weights are added up and turned into a probability.

The word pattern is customized because scikit-learn's default breaks `नहीं` into `नह` and shortens `don't` to `don`.

## Results

The training split (420 rows) is used for fitting. The validation split (90 rows) chooses `C`, which controls how closely the model follows the training data.

| C | Validation accuracy | Validation macro F1 |
|---|---|---|
| **0.1 (chosen)** | **0.778** | **0.777** |
| 1 | 0.767 | 0.764 |
| 10 | 0.767 | 0.764 |
| 100 | 0.778 | 0.776 |

These differences amount to about one sentence, so the choice of `C` is not strongly supported.

The chosen model:

| Measure | Training | Validation |
|---|---|---|
| Accuracy | 0.974 | 0.778 |
| Macro F1 | 0.974 | 0.777 |
| Precision, distress | 0.959 | 0.745 |
| Recall, distress | 0.990 | 0.844 |

On validation, 7 of 45 distress sentences were missed and 13 of 45 others were wrongly marked as distress. Accuracy was 0.80 in English, 0.80 in Hindi and 0.73 in Hinglish, with only 30 sentences each. Always giving the same answer would score 0.50.

The test split has not been used. It is kept for one final comparison between finished models.

## Limitations

- **The scores do not show real-world accuracy.** They describe synthetic sentences only, and the validation score is slightly favourable because `C` was chosen with it.
- **It treats negation as distress.** In the data, 40% of distress sentences contain a negation word, against 6% of the others. The model labels "I am not hungry." (0.53) and "I do not like tea." (0.52) as distress. It also gets "I am not scared anymore." wrong (0.52).
- **The validation score hides this.** No validation sentence without distress contains a negation, so these false alarms are not counted. See the error analysis below. [Dataset version 2](ml-dataset-v2.md) was made to address this, and the [version 2 baseline](ml-baseline-v2.md) is trained on it.
- **It overfits.** Training accuracy is about 20 points above validation accuracy.
- **Its probabilities are not confidence.** Most are close to 0.5, even for clear sentences: "He hit me again last night." scores 0.52.
- **It counts patterns and does not understand meaning.** Nonsense such as "asdf qwer" still gets a label if a few letter groups are familiar.
- **The validation set is small.** Its 90 rows are 30 situations, each in three languages, so one situation can change accuracy by about 3 points.
- **The Hindi and Hinglish sentences have not been checked by a fluent speaker.**

## Error analysis

```powershell
.\.venv\Scripts\python.exe -m ml.evaluation.analyze_errors
```

This reads the saved model, predicts the synthetic validation sentences and writes to `ml/reports/error_analysis/`. It does not train, change the model or use the test split.

| File | Content |
|---|---|
| [`summary.md`](../ml/reports/error_analysis/summary.md) | All findings, and every error |
| `predictions.csv` | Each sentence with its labels, probability, language and error category |
| `confusion_matrix.csv`, `classification_report.csv` | Standard measures |
| `language_report.csv` | Results for each language |
| `word_effects.csv` | How much each word moves the prediction, with its training counts |
