# AI methodology

## Summary

Text analysis is a set of hand-written keyword rules named `sahaara-rules`. No text model has been trained. Speech-to-text uses the existing open-source Whisper `small` model without changes. Nothing here has been clinically validated.

## Text pipeline

1. **Cleanup** (`nlp/text_preprocessing.py`): Unicode normalization, lowercase, straight apostrophes, word splitting that keeps Hindi vowel signs.
2. **Language** (`nlp/language_detection.py`): mostly Devanagari words means Hindi. Mixed scripts, or enough common romanized Hindi words, means Hinglish. Other Latin-script text is labelled English, so French or German would be mislabelled.
3. **Indicators** (`nlp/indicator_detection.py`): exact phrase matches for fear, distress, threat, isolation, helplessness and urgent request.
4. **Emotion-related words** (`nlp/emotion_analysis.py`): a separate list of distress-related and supportive words. Words near a negation are skipped.
5. **Explanation** (`assessment/explanation.py`): links each match to its sentence, marks matches that may be negated, and lists reasons for uncertainty.

The result includes a count of matched indicator types. It is **not** a severity or risk score.

### Why there is no confidence percentage

Rules either match or do not. A percentage would look like a measured probability that does not exist, so `numeric_confidence` is always `null` and the uncertainty is explained in words.

### Versions

`ENGINE_VERSION` is stored with every saved analysis. Raise it whenever keywords or rules change.

## Evaluation

`scripts/evaluate_indicators.py` compares the rules with the 12 bundled cases. Result for version 1.0.0:

| Indicator | Correct | False alarms | Missed |
|---|---|---|---|
| Each of the six indicators | 3 | 0 | 0 |

Language was identified correctly in 12 of 12 cases.

**This is not an accuracy figure.** The keywords were written alongside these same 12 examples, so a perfect result is expected. It only shows that a change has not broken known examples. Measuring accuracy would need separate examples labelled by qualified people.

## Speech

- **Decoding** (`speech/audio_decoding.py`): checks the file's content and length, then converts it to 16 kHz mono in memory.
- **Transcription** (`speech/speech_to_text.py`): Whisper `small` on the CPU. Word error rate has not been measured. In a manual check, the bundled English sample was transcribed correctly and the short Hindi sample had several wrong words.
- **Sound measurements** (`speech/audio_features.py`): duration, pauses, pitch and words per minute. Words per minute uses the uncorrected transcript. None of these values indicate stress, trauma or truthfulness.

## Known weaknesses

- Single words such as "following" match harmless sentences like "the following day".
- Sarcasm, idiom, quotation and who is speaking are not understood.
- Romanized Hindi has many spellings, and only common ones are listed.
- No match never means that someone is well or safe.
