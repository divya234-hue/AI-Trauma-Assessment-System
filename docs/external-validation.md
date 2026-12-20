# External validation

How to test MuRIL on fictional sentences written and labelled by other people.

It is needed because one AI assistant wrote every sentence used so far, for training and for testing. Scores such as 0.907 in the [transformer experiment](ml-transformer-experiment.md) may therefore be too optimistic.

**No external sentences have been collected yet, so there are no results.** The tools are ready and tested with a few invented sentences.

This remains an experiment, separate from the app. The sentences are fictional, the labels are not diagnoses, and no result will show clinical or real-world accuracy. Predictions must never be used for severity, emergency decisions or any judgement about a real person.

## Overview

```text
raw/ ──> sheets ──> annotations/A01.csv, A02.csv ──> report ──> combine ──> processed/test.csv ──> MuRIL
         (no labels)   (people label alone)      (checks, kappa)    │
                                                                    └─> disagreements ─> adjudicator ─> combine again
```

Everything is in `ml/external_validation/`:

| Folder | Content |
|---|---|
| `guidelines/` | [Contributor guide](../ml/external_validation/guidelines/contributor-guide.md), [annotation guidelines](../ml/external_validation/guidelines/annotation-guidelines.md) and an empty CSV template |
| `raw/` | Collected sentences, without labels |
| `annotations/` | One file per annotator, and `adjudicated.csv` |
| `processed/` | Final labels and the frozen test set |
| `reports/` | Report template and generated reports |

Git ignores the sentences in `raw/`, `annotations/` and `processed/`, so personal information sent by mistake is not published. Keep your own backup. Reports name sentences by ID only.

## Data format

All CSV files have the same columns:

| Column | Values |
|---|---|
| `sample_id` | `EXT-` and at least four digits, such as `EXT-0001` |
| `text` | The sentence |
| `language` | `English`, `Hindi`, `Hinglish` |
| `label` | `distress`, `no_distress`, `ambiguous`. Always empty in `raw/` |
| `scenario_category` | `home_family`, `relationships`, `safety_conflict`, `health_body`, `food_housing`, `money_work`, `study`, `travel`, `other` |
| `negation_present` | `yes`, `no`. Filled in by annotators |
| `annotator_id` | `A` and at least two digits, such as `A01`. Never a name |
| `annotation_notes` | Free text. Required when rejecting a sentence |
| `review_status` | See below |

| Status | Meaning | Label |
|---|---|---|
| `pending` | Not labelled yet | Empty |
| `annotated` | Labelled by one annotator | Required |
| `rejected` | Not usable; the notes say why | Empty |
| `disputed` | Annotators disagree | Empty |
| `adjudicated` | A person settled the disagreement | Required |
| `agreed` | All annotators gave the same answers | Required |

Allowed values are in `ml/configs/external_validation.yaml`.

## Steps

Steps 1 to 5 work in either Python environment. Step 6 needs `.venv-ml`.

### 1. Collect fictional sentences

Give contributors the [contributor guide](../ml/external_validation/guidelines/contributor-guide.md). Aim for at least 100 sentences per language from several people, with every topic containing both difficult and ordinary situations. With 150 sentences in total, an accuracy near 0.9 is uncertain by about 5 points either way.

Read every sentence. Delete any that contains personal information or seems real; do not keep it as `rejected`.

Copy `guidelines/annotation_template.csv` to `raw/`, and fill in `sample_id`, `text`, `language`, `scenario_category` and the status `pending`. Several files are allowed. Save as **CSV UTF-8**.

### 2. Check the sentences

```powershell
.\.venv\Scripts\python.exe -m ml.evaluation.report_external
```

This writes three files to `reports/`: `report.md`, `issues.csv` and `disagreements.csv`. Fix every error in the source file and run it again. **Nothing is corrected or removed for you.**

| Errors, which stop the next steps | Warnings, for a person to judge |
|---|---|
| Missing values or columns | Text that may not match its language |
| Repeated sample IDs | Negation that may be marked wrongly |
| The same words twice, ignoring case and punctuation | Possible names or addresses |
| Unsupported language, label, topic or status | `ambiguous` without a note |
| Empty sentences | |
| Emails, payment IDs, links, phone, account or ID numbers, full dates | |
| A sentence changed since collection | |

The personal information check finds patterns only. It cannot recognise most names, places or numbers written as words, so it does not replace reading.

### 3. Label

```powershell
.\.venv\Scripts\python.exe -m ml.training.prepare_external sheets A01 A02
```

Each annotator gets a sheet with the sentences in a different order and no labels. An existing sheet is never overwritten. They follow the [annotation guidelines](../ml/external_validation/guidelines/annotation-guidelines.md), working alone and without AI help. At least two annotators must label every sentence.

Do not run MuRIL on the sentences before the labels are frozen, because knowing its answers could influence people.

### 4. Measure agreement

Run the report from step 2 again. It shows, overall and per language:

- **Cohen's kappa** for two annotators, or **Fleiss' kappa** for three or more, with Cohen's kappa for each pair;
- how many sentences got the same label from everyone;
- every disagreement, in `disagreements.csv`.

Kappa is agreement beyond chance. Only sentences labelled by every annotator count. A low value means that the guidelines or sentences are unclear, so scores based on these labels mean little.

### 5. Settle disagreements and freeze

```powershell
.\.venv\Scripts\python.exe -m ml.training.prepare_external combine
```

If annotators disagree, this writes `processed/to_adjudicate.csv` and stops:

1. Copy its rows to `annotations/adjudicated.csv`.
2. The adjudicator fills in `label`, `negation_present`, `annotator_id` and notes, and changes `disputed` to `adjudicated`, or to `rejected` with an empty label.
3. Run `combine` again.

When everything is settled, it writes `final.csv` with all labels, `test.csv` for the models and a manifest with a fingerprint. It refuses to:

- freeze while any sentence is unfinished or disputed, because leaving out the hard ones would raise the score;
- accept a sentence that copies or closely resembles existing project data;
- replace a frozen test set with a different one.

### 6. Evaluate MuRIL

```powershell
.\.venv-ml\Scripts\python.exe -m ml.evaluation.evaluate_external
```

Run this once. It compares MuRIL with the TF-IDF baseline on the same sentences and writes `evaluation.md` and `evaluation.json` to `reports/`: accuracy with its 95% range, F1, precision, recall, a confusion matrix, results per language and negation, and the IDs of the errors. Neither model is changed.

`distress` is compared with `distress_indicator`, and `no_distress` with `no_distress_indicator`. `ambiguous` sentences are counted but not scored, because the models have no such label.

After you have read the errors, the set is no longer independent. If they guide a change to the model, collect a new set for the next evaluation.

## Limitations

- **Invented sentences are not real speech.** Good results would show that the model copes with other authors, not that it works for real people.
- **Annotators are not clinical experts,** and agreement does not prove that labels are right.
- **Leaving out ambiguous and rejected sentences makes the set easier** than everyday language.
- **The 95% range treats sentences as independent,** but sentences by one contributor are alike. The real uncertainty is larger, especially with few contributors. The format does not record who wrote a sentence.
- **Copies are found by comparing words.** The same idea in other words, or a translation, is not detected.

## Tests

```powershell
.\.venv-ml\Scripts\python.exe -m unittest discover -s ml/tests
```

They need no internet connection or trained MuRIL weights.
