# AI methodology

## Summary

Text analysis is a set of hand-written rules named `sahaara-rules`. Two trained models can comment on single sentences when someone asks, but have no influence on the rules or on a review; see [Calibration and model comparison](ml-calibration.md). Speech-to-text uses the existing open-source Whisper `large-v3-turbo` model without changes. Nothing here has been clinically validated.

## Text pipeline

```mermaid
flowchart LR
    T[Text] --> C[Cleanup] --> L[Language]
    C --> S[Spelling] --> I[Indicators:<br/>phrase, negation,<br/>everyday meaning]
    C --> E[Emotion-related words]
    L & I & E --> X[Explanation:<br/>evidence, set aside,<br/>uncertainty]
    X --> H([Human reviewer])
```

1. **Cleanup** (`nlp/text_preprocessing.py`): Unicode normalization, lowercase, straight apostrophes, word splitting that keeps Hindi vowel signs.
2. **Language** (`nlp/language_detection.py`): mostly Devanagari words means Hindi. Mixed scripts, or enough common romanized Hindi words, means Hinglish. Other Latin-script text is labelled English, so French or German would be mislabelled.
3. **Spelling** (`nlp/spelling.py`): common variants such as *nahin*, *nhi* and *nahi* count as one word. Variants are listed by hand. Guessing by similarity was rejected, because “shared” is one letter from “scared”.
4. **Indicators** (`nlp/indicator_detection.py`): phrases for fear, distress, threat, isolation, helplessness and urgent request. Each match keeps its exact position in the original text.
5. **Negation** (`nlp/negation.py`): looks only inside the same clause, before the phrase in English and mostly after it in Hindi. Phrases such as “not only scared” do not count as negated.
6. **Emotion-related words** (`nlp/emotion_analysis.py`): a separate list of distress-related and supportive words. Negated words are skipped.
7. **Explanation** (`assessment/explanation.py`): links each match to its sentence and lists reasons for uncertainty.

### A listed phrase is not yet evidence

Every match gets a status:

| Status | Meaning | Counted? |
|---|---|---|
| `evidence` | The phrase stands as written | Yes |
| `negated` | A negation in the same clause probably reverses it | No |
| `everyday_meaning` | The words around it suggest an ordinary use, such as “the following day” | No |

Matches that are not counted are still shown, with the reason, so a reviewer can disagree.

### Example

For the fictional sentence *“Koi mera peecha karta hai, lekin mujhe darr nahi lagta”* (“someone follows me, but I do not feel afraid”), the engine returns:

| Indicator | Phrase | Status |
|---|---|---|
| threat | peecha karta | `evidence` |
| fear | darr | `negated`, because of *nahi* |

Both are shown to the reviewer, because the negation rule can be wrong too.

The result includes a count of indicator types with evidence. It is **not** a severity or risk score.

### Why there is no confidence percentage

Rules either match or do not. A percentage would look like a measured probability that does not exist, so `numeric_confidence` is always `null` and the uncertainty is explained in words.

### Versions

`ENGINE_VERSION` is stored with every saved analysis. Raise it whenever keywords or rules change. Version 2.0.0 added spelling variants, clause-based negation, everyday meanings and exact positions. Results saved by version 1 still open.

## Evaluation

`scripts/evaluate_indicators.py` compares the rules with the 12 bundled cases. Result for version 2.0.0:

| Indicator | Correct | False alarms | Missed |
|---|---|---|---|
| Each of the six indicators | 3 | 0 | 0 |

Language was identified correctly in 12 of 12 cases.

The script also runs 42 short challenge cases for spelling, negation and context (`data/synthetic/indicator_challenge_cases.json`). Version 2.0.0 passes 42; version 1.0.0 passed 12.

**These are not accuracy figures.** The rules were written alongside these same examples, so a perfect result is expected. They only show that a change has not broken known examples. Measuring accuracy would need separate examples labelled by qualified people.

## Speech

### Pipeline

1. **Decoding** (`speech/audio_decoding.py`): checks the file's content and length, then converts it in memory to 16 kHz mono, which Whisper expects.
2. **Silence removal:** a voice detector skips silent parts, where Whisper can invent words.
3. **Transcription** (`speech/speech_to_text.py`): runs on an NVIDIA GPU when its libraries are installed, otherwise on the CPU.
4. **Operator correction:** the machine transcript is never changed. The correction is stored next to it.
5. **Sound measurements** (`speech/audio_features.py`): duration, pauses, pitch and words per minute, based on the uncorrected transcript. None of these indicate stress, trauma or truthfulness.

No loudness change or noise filter is applied. Whisper already adjusts for loudness, and no filter was tested.

### Quality checks

`speech/transcript_quality.py` warns when a transcript deserves extra doubt: very quiet, noisy, distorted or very short recordings; no speech; passages that Whisper itself was unsure about, repeated or may have invented; an uncertain language; or a Hindi choice that gave no Devanagari. Doubtful passages are marked in the transcript.

The limits come from Whisper's own defaults and a few test recordings. “No warnings” does not mean that the transcript is right, and no warning says anything about the speaker. An unreadable or empty recording gives a clear message, and the transcript can be typed by hand.

Text evidence, transcript quality and sound measurements are always shown separately.

### Languages

| Choice | What happens |
|---|---|
| English, Hindi | Passed to Whisper |
| Hinglish | Whisper has no such setting. It runs in Hindi with a short mixed-script hint, so English words are more often kept as English |
| Detect automatically | Whisper decides and never reports Hinglish. Speech detected as Urdu is written again as Hindi, because the two sound alike |

### Measured error rates

WER is the share of words that were wrong, missing or added. CER is the same for characters. Lower is better.

**Test set:** 20 fictional sentences (10 Hindi, 10 Hinglish), each spoken by three text-to-speech voices, clean and with added noise (10 dB): 120 recordings. Measured on 18 December 2026 with the language selected.

| Model | Hindi clean | Hindi noisy | Hinglish clean | Hinglish noisy |
|---|---|---|---|---|
| **Before:** `small`, Hindi setting | 22.9% | 31.4% | 43.0% | 46.4% |
| `small`, new pipeline | 22.9% | 31.4% | 36.3% | 43.9% |
| `medium`, new pipeline | 12.7% | 15.6% | 12.2% | 11.4% |
| **Now:** `large-v3-turbo`, new pipeline | **3.8%** | **7.3%** | **3.4%** | **6.8%** |

The table shows WER. CER for the current model is 1.0%, 2.5%, 1.4% and 3.4%.

With automatic detection, the current model's WER is 3.8%, 7.3%, 8.9% and 12.7%. Before the Urdu fix, Hindi was 20.3% clean and 36.8% noisy, because 14 of 60 Hindi recordings were written in Urdu script.

Speed on the development laptop: about 1 second per recording on an RTX 4050 and 16 seconds on the CPU, where the error rates were similar (3.8%, 6.0%, 4.2% and 5.9%). The recordings are a few seconds long.

### What these numbers do not show

- **They do not predict accuracy for real callers.** Text-to-speech is clear, evenly paced and has no strong accent, emotion, interruption or phone-line distortion. Expect noticeably more errors.
- The set is small: 552 words in each sound condition. Small differences between models mean little.
- The sentences were not checked by a fluent speaker, and a voice may have mispronounced some words.
- The model was chosen using this same set, which favours it slightly.
- Spelling differences such as पुलीस for पुलिस count as errors. The nukta dot, and the choice between ँ and ं, do not. English words may be in either script.
- English was not measured. Only the bundled sample was checked by hand.

Errors can reverse a meaning: one clean recording turned डर (fear) into दर (rate). Always compare the transcript with the recording.

### Repeating the test

`scripts/evaluate_transcription.py` explains how to create the recordings and run it. Recordings are not stored in Git, partly because two of the three voices were built from data licensed for non-commercial use only.

## Known weaknesses

- Only a few everyday meanings are recognized. “I was dead scared of the exam” still counts as fear.
- Sarcasm, idiom, quotation and who is speaking are not understood.
- Long or unusual sentences can hide a negation, or make one apply to the wrong phrase.
- Romanized Hindi has many spellings, and only common ones are listed.
- The list has no rules for self-harm or for judging how urgent something is.
- No match never means that someone is well or safe.
