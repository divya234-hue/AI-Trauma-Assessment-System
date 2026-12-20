# External validation: annotation report

$note These figures describe the annotation work. They do not show clinical or real-world accuracy.

Dataset: `$dataset_version`. Created by `python -m ml.evaluation.report_external`; edits will be overwritten. Sentences are named by ID only, in case one contains personal information.

## Dataset size

$dataset_size

## Language distribution

$language_distribution

## Label distribution

Counts per annotator, and the final labels once disagreements are settled.

$label_distribution

### Final labels by topic

A topic with only one label lets a model succeed by recognising the topic alone.

$topic_distribution

## Annotation agreement

$agreement

Kappa is agreement beyond chance: 1 is full agreement and 0 is no better than chance. It is uncertain when there are few sentences, and "–" means it cannot be calculated.

Every disagreement is in `disagreements.csv`.

## Missing data

$missing_data

## Duplicate analysis

$duplicates

## Validation problems

Every problem, with its file and line, is in `issues.csv`. Nothing was removed or corrected.

$problems

## Known limitations

- The sentences are fictional. Real people describe distress differently.
- Annotators are not clinical experts. Their labels say how a sentence reads and are not diagnoses.
- Agreement shows that annotators apply the guidelines alike, not that they are right.
- The check for personal information finds patterns such as phone numbers. It cannot recognise every name or place, so a person must read each sentence.
- Copies are found by comparing words. The same idea in other words is not detected.
$limitations
