# Dataset version 2

Version 2 adds 600 sentences to reduce the language shortcuts found by the [error analysis](../ml/reports/error_analysis/summary.md) of the [baseline](ml-baseline.md).

**Every sentence is synthetic and fictional.** They were written by an AI assistant. No real accounts or personal information were used. Neither an expert nor a fluent Hindi speaker has reviewed them, and the labels are not diagnoses. The [version 2 baseline](ml-baseline-v2.md) is trained on this data.

## Content

| Part of version 2 | Rows |
|---|---|
| Version 1 train and validation rows, unchanged | 510 |
| New rows | 600 |
| **Total** | **1,110** |

Each label has 185 sentences in each language. New rows have scenario IDs that start with `V2-`, followed by a category letter:

| Category | Label | Scenarios | Rows | Example |
|---|---|---|---|---|
| A: negation without distress | No distress | 30 | 90 | I am not hungry. |
| B: distress without negation | Distress | 47 | 141 | Someone is threatening me. |
| C: everyday | No distress | 25 | 75 | I am going to college. |
| E: distress with negation | Distress | 8 | 24 | He won't let me keep my own salary. |
| X: contrast pairs | One of each | 45 | 270 | "I am shaking because he shouted at me again." / "…because this water is so cold." |

A scenario is one sentence in English, Hindi and Hinglish. A contrast scenario is a pair of similar sentences with different labels, so it has six rows.

## Effect on the shortcuts

Sentences containing each cue, as distress / no distress:

| Cue | Language | Version 1 (of 85 each) | Version 2 (of 185 each) |
|---|---|---|---|
| Negation | English | 26 / 6 | 45 / 46 |
| Negation | Hindi | 37 / 6 | 56 / 46 |
| Negation | Hinglish | 33 / 6 | 52 / 46 |
| First person | English | 84 / 61 | 150 / 134 |
| First person | Hindi | 65 / 47 | 130 / 117 |
| First person | Hinglish | 40 / 32 | 105 / 102 |
| "the" | English | 27 / 65 | 89 / 98 |
| "is", "am" | English | 26 / 16 | 50 / 66 |
| है, हूँ | Hindi | 64 / 30 | 114 / 96 |
| hai, hoon | Hinglish | 63 / 30 | 113 / 95 |

"Version 1" here means its train and validation rows. Word lists are in `ml/training/prepare_data_v2.py`; negation uses the app's own list. The counts were not forced to be equal, to keep the sentences natural.

## Splits

| Split | From version 1 | New | Total |
|---|---|---|---|
| Train | 420 | 450 | 870 |
| Validation | 90 | 150 | 240 |

They are in `ml/data/splits_v2/`. How they were made:

1. Version 1 train rows stay in train, and version 1 validation rows stay in validation. The existing baseline can therefore be scored on version 2 validation without having trained on any of it.
2. Rows are grouped if they share a scenario, have the same words, or are at least 0.85 similar by character patterns. A group is never divided.
3. New groups are shuffled with seed 42, and 25% of each category goes to validation. Dividing each category separately ensures that validation has examples of every kind.

### The reserved test split

`ml/data/splits/test.csv` (90 rows from version 1) is unchanged. Version 2 contains none of its rows and has no `test.csv` of its own. The preparation script reads the test rows only to compare them, and stops if a new sentence repeats one or is too similar. The manifest records the fingerprint of the test file.

A separate [independent test set](ml-baseline-v2.md#the-independent-test-set) was written later for evaluating version 2 models.

## Rebuild the splits

```powershell
.\.venv\Scripts\python.exe -m ml.training.prepare_data_v2
```

This writes the splits, their manifest and `ml/reports/dataset_statistics_v2.json`. It only reads version 1.

## Limitations

- **The reserved test split has the old imbalance.** It cannot show well whether a model has stopped using negation as a shortcut. The [independent test set](ml-baseline-v2.md#the-independent-test-set) was made for that.
- **Validation scores for versions 1 and 2 are not comparable.** The new sentences were written to expose the first model's weaknesses, so version 2 is harder on purpose.
- **Some cues are still uneven,** such as है and hai. Other shortcuts may exist that nobody has looked for.
- **All sentences have one author,** so they share a style and leave out most real ways of speaking. Hindi and Hinglish versions are translations, not independent examples.
- **Some labels are a judgement.** "She is afraid of lizards." is labelled as no distress, although it mentions fear.
