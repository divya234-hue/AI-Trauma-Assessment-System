# Transformer experiment

A multilingual transformer fine-tuned for the same task as the [TF-IDF baseline](ml-baseline-v2.md), to see whether understanding word order and context helps.

**This is an experiment.** The app can show its answer for single sentences [on request](ml-calibration.md#in-the-app), but no indicator, review or decision uses it. All data is synthetic: fictional sentences written by an AI assistant, not reviewed by experts or a fluent Hindi speaker. The labels are not diagnoses. The results do not show clinical or real-world accuracy, and the output must never be used for trauma severity, emergency decisions or any judgement about a real person.

## Result

On 150 new synthetic test sentences, the same rows for both models:

| Measure | TF-IDF baseline | Transformer |
|---|---|---|
| Accuracy (95% range) | 0.713 (0.63–0.80) | **0.907** (0.84–0.96) |
| Macro F1 | 0.713 | **0.907** |
| Distress recall | 0.720 | **0.947** |
| Distress precision | 0.711 | **0.877** |
| Contrast pairs with both sentences right | 11 of 36 | **23 of 36** |
| Size on disk | 0.4 MB | 912 MB |
| Time for one text, CPU | 2 ms | 87 ms |

The accuracy difference is 19 points, with a 95% range of 11 to 28. The [evaluation summary](../ml/reports/transformer_v1/summary.md) has every measure, language, group and error.

## Choosing a model

Sizes were checked before any weights were downloaded. None of the candidates was on this computer already.

| Model | Download | Parameters | Decision |
|---|---|---|---|
| `google/muril-base-cased` | 954 MB | 238 million | **Trained.** Made for Indian languages, including Hindi written in Latin letters, which suits Hinglish |
| `distilbert/distilbert-base-multilingual-cased` | 542 MB | 135 million | **Trained.** Lighter and faster |
| `microsoft/Multilingual-MiniLM-L12-H384` | 471 MB | Not listed | Not tried: no `safetensors` file, and not made for Hinglish |
| `google-bert/bert-base-multilingual-cased` | 714 MB | 179 million | Not tried: the larger original of DistilmBERT |
| `FacebookAI/xlm-roberta-base` | 1,116 MB | 279 million | Not tried: largest, and tight in 6 GB of GPU memory |

Both trained models use the Apache 2.0 licence, run on a CPU and are fixed to an exact revision. MuRIL's tokenizer also splits Hindi less: 1.23 pieces per word against 2.03.

Validation macro F1 decided the winner:

| Model | Learning rate | Best epoch | Macro F1 | Time | Peak GPU memory |
|---|---|---|---|---|---|
| **MuRIL** | **0.00002** | 10 of 14 | **0.933** | 328 s | 4.4 GB |
| MuRIL | 0.00005 | 8 of 12 | 0.929 | 126 s | 4.4 GB |
| DistilmBERT | 0.00002 | 6 of 10 | 0.795 | 63 s | 2.5 GB |
| DistilmBERT | 0.00005 | 9 of 13 | 0.795 | 80 s | 2.5 GB |

The winning setup with two other seeds reached 0.933 and 0.942. Those runs only show how much chance matters. The saved model is the one with seed 42, chosen in advance.

## Architecture and training

```text
text -> clean_text -> MuRIL tokenizer -> MuRIL (12 layers) -> classification head -> 2 labels
```

All layers are trained. Settings are in `ml/configs/transformer.yaml`:

| Setting | Value |
|---|---|
| Batch size and accumulation | 16 sentences, 2 batches per weight update |
| Epochs | At most 20; stops after 4 without a better validation macro F1 |
| Maximum length | 64 tokens (the longest training or validation text has 28) |
| Optimizer | AdamW, weight decay 0.01, 10% warm-up, gradient norm at most 1 |
| Precision | bfloat16 mixed precision on the GPU |
| Seed | 42, with repeatable GPU operations |

**Data use.** Version 2 train (870 rows) is for fitting. Version 2 validation (240 rows) decides when to stop and which candidate wins. No test set is read by the training code.

**Checkpoints.** The best epoch is saved in `ml/models/transformer_v1/`, with `experiment.json` describing it. Git ignores the weights. Other models are not touched.

## The final test set

`ml/data/test_v3/test.csv` has 150 sentences: 25 per label in each language, 8 of them with negation. It includes 12 contrast pairs per language and forms that earlier sets lack, such as questions, commands, quotations and fragments.

It was written and frozen **before** training, and used for no choice. It shares no scenario with other data, and the script that prepares it refuses sentences too similar to existing ones. It was needed because the errors on the earlier test set had already been read.

It is synthetic and by the same author as the training data, so it is easier than other people's sentences would be. It has now been used; if its errors guide changes, the next evaluation needs a new set.

## What still goes wrong

- **Context is still missed.** In 13 of 36 contrast pairs both sentences got the same label. "Hurry, the men are cutting our wheat with sickles and need water!" was marked as distress in Hindi and Hinglish.
- **Four distress sentences were missed,** including the Hindi and Hinglish versions of "Do not come home, beta, your uncles are waiting with guns."
- **Probabilities are not confidence.** Nearly all are about 0.15 or 0.86, and wrong answers look the same as right ones.
- **Differences between languages are not reliable,** with 50 sentences each.

## Hardware and speed

Measured on an NVIDIA RTX 4050 Laptop GPU (6 GB) and an 8-core CPU with 16 GB RAM, using the 150 test sentences. Numbers vary between runs.

| | Baseline, CPU | Transformer, CPU | Transformer, GPU |
|---|---|---|---|
| One text, median | 2.0 ms | 87 ms | 16 ms |
| Per text, in batches of 32 | 0.2 ms | 24 ms | 1.3 ms |
| Loading | – | 2.1 s | 2.6 s |
| Peak GPU memory | – | – | 963 MB |

- **Training** needs about 5 GB of free GPU memory. All six runs took about 15 minutes. Training without a GPU was not tried.
- **Use** works without a GPU.
- **Disk:** about 4 GB for the environment, 1.5 GB for downloads and 0.9 GB for the trained model.

## Set up and run

Use a **separate environment**. PyTorch installs NVIDIA libraries that can overwrite the ones the app's speech recognition uses.

```powershell
py -3.12 -m venv .venv-ml
.\.venv-ml\Scripts\python.exe -m pip install torch==2.16.0 --index-url https://download.pytorch.org/whl/cu132
.\.venv-ml\Scripts\python.exe -m pip install -r ml/requirements.txt

.\.venv-ml\Scripts\python.exe -m ml.training.train_transformer
.\.venv-ml\Scripts\python.exe -m ml.training.train_baseline_v2
.\.venv-ml\Scripts\python.exe -m ml.evaluation.evaluate_transformer
```

The weights are downloaded once, free and without an account. After that, set `HF_HUB_OFFLINE=1` to work without a connection.

```python
from ml.inference.transformer_predictor import load_transformer, predict_text

model = load_transformer()          # add device="cpu" to avoid the GPU
predict_text("I am not hungry.", model)
```

The result has the same fields as the baseline's. Empty text gets no label.

`ml/utils/transformer_setup.py` switches off a feature of Transformers that fetches compiled code from other repositories.

## Tests

```powershell
.\.venv-ml\Scripts\python.exe -m unittest discover -s ml/tests
```

The transformer tests use a tiny model with random weights and download nothing. In the app's own environment they are skipped, because PyTorch is not installed there.
