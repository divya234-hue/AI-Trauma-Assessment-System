# Calibration experiment: final evaluation

**All data is synthetic:** fictional sentences written by an AI assistant and not reviewed by experts. The labels are not diagnoses, and these results do not show clinical or real-world accuracy.

120 sentences from `synthetic-test-v4`, frozen before any calibration was fitted. Created by `python -m ml.evaluation.evaluate_calibration`. This set is now used up.

## Scores on identical rows

| Measure | TF-IDF + logistic regression | MuRIL |
| --- | --- | --- |
| Accuracy | 0.792 | 0.883 |
| Accuracy before calibration | 0.808 | 0.883 |
| Accuracy, 95% range | 0.69–0.89 | 0.81–0.95 |
| Macro precision | 0.802 | 0.887 |
| Macro recall | 0.792 | 0.883 |
| Macro F1 | 0.790 | 0.883 |
| Contrast pairs with both right | 15 of 30 | 23 of 30 |

MuRIL's accuracy differs by +9.2 points (95% range +0.0 to +19.5).

## By language

| Language | TF-IDF + logistic regression: accuracy / macro F1 | MuRIL: accuracy / macro F1 |
| --- | --- | --- |
| English | 0.825 / 0.822 | 0.875 / 0.874 |
| Hindi | 0.825 / 0.822 | 0.925 / 0.925 |
| Hinglish | 0.725 / 0.725 | 0.850 / 0.850 |

## Confusion matrices

**TF-IDF + logistic regression**

| Actual | Predicted `no_distress_indicator` | Predicted `distress_indicator` |
| --- | --- | --- |
| `no_distress_indicator` | 53 | 7 |
| `distress_indicator` | 18 | 42 |

**MuRIL**

| Actual | Predicted `no_distress_indicator` | Predicted `distress_indicator` |
| --- | --- | --- |
| `no_distress_indicator` | 56 | 4 |
| `distress_indicator` | 10 | 50 |

## Calibration

Lower is better. ECE is the average gap between confidence and accuracy.

| Model | Method | Log loss | Brier score | ECE |
| --- | --- | --- | --- | --- |
| TF-IDF + logistic regression | platt | 0.403 → 0.426 | 0.132 → 0.135 | 0.051 → 0.075 |
| MuRIL | temperature | 0.351 → 0.359 | 0.100 → 0.102 | 0.079 → 0.058 |

## Abstention

Below its threshold a model says “uncertain” instead of giving a label.

| Model | Language | Threshold | Rows kept | Accuracy when kept | Accuracy when uncertain |
| --- | --- | --- | --- | --- | --- |
| TF-IDF + logistic regression | All | 0.80 | 83 (69%) | 0.916 | 0.514 |
| TF-IDF + logistic regression | English | 0.80 | 27 (68%) | 0.889 | 0.692 |
| TF-IDF + logistic regression | Hindi | 0.80 | 28 (70%) | 0.929 | 0.583 |
| TF-IDF + logistic regression | Hinglish | 0.80 | 28 (70%) | 0.929 | 0.250 |
| MuRIL | All | 0.90 | 115 (96%) | 0.904 | 0.400 |
| MuRIL | English | 0.90 | 37 (92%) | 0.919 | 0.333 |
| MuRIL | Hindi | 0.90 | 40 (100%) | 0.925 | — |
| MuRIL | Hinglish | 0.90 | 38 (95%) | 0.868 | 0.500 |
