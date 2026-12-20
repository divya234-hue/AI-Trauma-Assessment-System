# Model comparison

**Synthetic demonstration data: fictional sentences written by an AI assistant, not reviewed by experts. Not clinical accuracy.** Created by `python -m ml.evaluation.build_registry` from saved reports.

Scores from different test sets cannot be compared with each other: the sentences differ. Compare models inside one table.

## Test set for the version 2 baseline (150 sentences)

`synthetic-test-v2`, fingerprint `4b9ea6debeff5091`. Source: `ml/reports/baseline_v2/metrics.json`. Used up.

| Model | Accuracy (95% range) | Macro precision | Macro recall | Macro F1 | English F1 | Hindi F1 | Hinglish F1 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| TF-IDF + logistic regression, version 1 | 0.600 (0.51–0.69) | 0.600 | 0.600 | 0.600 | 0.690 | 0.538 | 0.557 |
| TF-IDF + logistic regression | 0.800 (0.73–0.87) | 0.805 | 0.800 | 0.799 | 0.840 | 0.756 | 0.799 |

## Test set for MuRIL (150 sentences)

`synthetic-test-v3`, fingerprint `e83674b1de382045`. Source: `ml/reports/transformer_v1/metrics.json`. Used up.

| Model | Accuracy (95% range) | Macro precision | Macro recall | Macro F1 | English F1 | Hindi F1 | Hinglish F1 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| TF-IDF + logistic regression | 0.713 (0.63–0.80) | 0.713 | 0.713 | 0.713 | 0.760 | 0.680 | 0.700 |
| MuRIL | 0.907 (0.84–0.96) | 0.909 | 0.907 | 0.906 | 0.940 | 0.900 | 0.880 |

## Test set for the calibration experiment (120 sentences)

`synthetic-test-v4`, fingerprint `2d0470fb416559d3`. Source: `ml/reports/calibration_v1/metrics.json`. Used up.

| Model | Accuracy (95% range) | Macro precision | Macro recall | Macro F1 | English F1 | Hindi F1 | Hinglish F1 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| TF-IDF + logistic regression | 0.792 (0.69–0.89) | 0.802 | 0.792 | 0.790 | 0.822 | 0.822 | 0.725 |
| MuRIL | 0.883 (0.81–0.95) | 0.887 | 0.883 | 0.883 | 0.874 | 0.925 | 0.850 |

## Models

| Model | Training data | Seed | Trained | Checksum |
| --- | --- | --- | --- | --- |
| TF-IDF + logistic regression, version 1 | `synthetic-distress-v1` `f0a4157181ac333b` | 42 | 2026-12-19 | `f5c99bebbff1` |
| TF-IDF + logistic regression | `synthetic-distress-v2` `b5218d85d661fc45` | 42 | 2026-12-19 | `4d53ca8ddfce` |
| MuRIL | `synthetic-distress-v2` `b5218d85d661fc45` | 42 | 2026-12-19 | `d294ea8639c6` |
