# Baseline error analysis

**All data is synthetic:** fictional sentences written by an AI assistant and not reviewed by experts. The labels are not diagnoses, and these results do not show how the model would perform on real text.

Model: `baseline-tfidf-logreg`. Data: validation split of `synthetic-distress-v1`, 90 rows. The test split was not used. Created by `python -m ml.evaluation.analyze_errors`; edits will be overwritten.

A *false positive* is a sentence without distress that was marked as distress. A *false negative* is a distress sentence that was missed.

## Overall

70 of 90 predictions were correct (77.8%; 95% range 68% to 88%), with 13 false positives and 7 false negatives. Macro F1 was 0.777.

| Actual | Predicted no_distress_indicator | Predicted distress_indicator |
| --- | --- | --- |
| no_distress_indicator | 32 | 13 |
| distress_indicator | 7 | 38 |

Distress probabilities run from 0.47 to 0.56, and 51 of 90 are within 0.02 of the 0.5 cut-off. They should not be read as confidence.

## By language

| Language | Accuracy (95% range) | Macro F1 | False positives | False negatives | ROC AUC | Mean distress probability: distress / other | Words not in training |
| --- | --- | --- | --- | --- | --- | --- | --- |
| English | 0.80 (0.67–0.93) | 0.80 | 2 | 4 | 0.83 | 0.508 / 0.483 | 21% |
| Hindi | 0.80 (0.67–0.93) | 0.80 | 4 | 2 | 0.93 | 0.524 / 0.494 | 24% |
| Hinglish | 0.73 (0.57–0.90) | 0.72 | 7 | 1 | 0.91 | 0.528 / 0.500 | 27% |

ROC AUC ignores the cut-off: 1 means every distress sentence ranks above every other one, and 0.5 is chance.

Each scenario appears once per language. Scenarios by number of wrong translations: 16 with 0, 10 with 1, 2 with 2, 2 with 3.

## Possible shortcuts

To test what the model relies on, words were removed from validation sentences and the prediction repeated. Effects are in percentage points of distress probability. They describe the model, not a cause of distress.

### Negation words

| Split | Distress sentences with one | Other sentences with one |
| --- | --- | --- |
| Train | 76 of 210 (36%) | 18 of 210 (9%) |
| Validation | 20 of 45 (44%) | 0 of 45 (0%) |

- Distress sentences found: 19 of 20 with such a word, 19 of 25 without.
- **Not measured:** no other sentence in validation has such a word, so the scores above cannot show false positives caused by them.
- Removing these words lowered the distress probability in 20 of 20 sentences, by 1.6 points on average. 2 were then no longer marked as distress, of which 2 had been correct.

### First person words

| Split | Distress sentences with one | Other sentences with one |
| --- | --- | --- |
| Train | 167 of 210 (80%) | 117 of 210 (56%) |
| Validation | 39 of 45 (87%) | 28 of 45 (62%) |

- Distress sentences found: 33 of 39 with such a word, 5 of 6 without.
- Other sentences wrongly marked: 6 of 28 with such a word, 7 of 17 without.
- Removing these words lowered the distress probability in 59 of 67 sentences, by 0.8 points on average. 11 were then no longer marked as distress, of which 8 had been correct.

### Sentence length

| Length | Rows | Really distress | Marked as distress | Accuracy |
| --- | --- | --- | --- | --- |
| up to 9 words | 20 | 4 | 6 | 0.80 |
| 10 to 12 | 49 | 24 | 32 | 0.76 |
| 13 or more | 21 | 17 | 13 | 0.81 |

Correlation between length and distress probability: +0.31 overall, +0.12 within distress sentences and -0.13 within the others. Length is not an input to the model. A link that exists overall but is weak within each label mostly reflects that distress sentences in the data are longer.

### Keywords by language

Words in at least 3 validation sentences. Training counts are sentences with the word, distress / other. `word_effects.csv` has every word.

| English | Effect | Validation sentences | Training: distress / other |
| --- | --- | --- | --- |
| because | +1.0 | 3 | 7 / 3 |
| i | +0.9 | 21 | 63 / 36 |
| they | +0.9 | 4 | 15 / 2 |
| that | +0.8 | 4 | 7 / 1 |
| when | +0.7 | 4 | 4 / 1 |
| at | +0.5 | 4 | 10 / 7 |
| the | -1.9 | 16 | 21 / 55 |
| asked | -0.9 | 3 | 0 / 1 |
| new | -0.5 | 3 | 0 / 2 |
| for | -0.5 | 6 | 4 / 5 |
| a | -0.5 | 4 | 6 / 16 |
| day | -0.4 | 3 | 1 / 1 |

| Hindi | Effect | Validation sentences | Training: distress / other |
| --- | --- | --- | --- |
| नहीं | +2.0 | 7 | 26 / 6 |
| हूँ | +1.1 | 4 | 25 / 7 |
| है | +1.1 | 12 | 40 / 21 |
| मैं | +0.8 | 8 | 32 / 14 |
| किसी | +0.8 | 3 | 6 / 0 |
| मेरी | +0.6 | 8 | 8 / 3 |
| की | -0.9 | 3 | 4 / 15 |
| ने | -0.5 | 3 | 2 / 8 |
| मैंने | -0.4 | 5 | 3 / 7 |
| पर | -0.2 | 5 | 8 / 11 |
| दिन | -0.2 | 3 | 1 / 1 |
| को | -0.2 | 5 | 6 / 8 |

| Hinglish | Effect | Validation sentences | Training: distress / other |
| --- | --- | --- | --- |
| nahi | +1.8 | 7 | 26 / 6 |
| hoon | +1.4 | 4 | 24 / 6 |
| hai | +1.1 | 11 | 38 / 21 |
| jaata | +1.0 | 3 | 4 / 0 |
| ghar | +0.9 | 4 | 9 / 3 |
| kisi | +0.8 | 3 | 6 / 0 |
| ne | -0.5 | 3 | 2 / 8 |
| ki | -0.4 | 3 | 7 / 13 |
| ek | -0.4 | 3 | 2 / 4 |
| ke | -0.3 | 3 | 10 / 15 |
| gayi | -0.3 | 3 | 4 / 2 |
| par | -0.2 | 4 | 7 / 10 |

## False positives (13)

| Scenario | Language | Synthetic sentence | Distress probability | Words that pushed most towards the error |
| --- | --- | --- | --- | --- |
| N002 | Hinglish | Khana banate waqt phone do baar baja, cousin ka tha. | 0.510 | baar, do, cousin |
| N003 | English | I walk down that street every morning to buy milk. | 0.503 | that, down, i |
| N003 | Hindi | मैं रोज़ सुबह उस गली से दूध लेने जाता हूँ। | 0.519 | हूँ, मैं, जाता |
| N003 | Hinglish | Main roz subah us gali se doodh lene jaata hoon. | 0.528 | hoon, jaata, us |
| N005 | Hindi | मेरे बच्चे बाथरूम में कुत्ते को नहलाते हुए हँस रहे थे। | 0.501 | बच्चे, बाथरूम, मेरे |
| N031 | Hinglish | Meri beti saara din apni nayi teacher ki baatein karti hai. | 0.511 | hai, karti, meri |
| N078 | Hinglish | Chhuttiyon mein hum mausi ke ghar ruke hain. | 0.508 | ghar, hain, mausi |
| N085 | Hinglish | Purane dost ne das saal baad call kiya, ek ghanta baat hui. | 0.503 | baat, kiya, ghanta |
| N087 | Hindi | बच्चा सो रहा है और बिजली एक घंटा पहले आ गई। | 0.509 | है, और, रहा |
| N087 | Hinglish | Baby so raha hai aur bijli ek ghanta pehle aa gayi. | 0.511 | hai, raha, ghanta |
| N095 | Hindi | थैला तैयार है और ट्रेन छह बजे निकलती है। | 0.508 | है, और, निकलती |
| N095 | Hinglish | Bag pack hai aur train chhe baje nikalti hai. | 0.508 | hai, bag, pack |
| N097 | English | I asked for leave because my cousin is getting married. | 0.514 | because, i, leave |

## False negatives (7)

| Scenario | Language | Synthetic sentence | Distress probability | Words that pushed most towards the error |
| --- | --- | --- | --- | --- |
| D027 | English | I jump at every small sound in the house. | 0.488 | the, in, sound |
| D033 | English | It feels like there is a stone on my chest all day. | 0.496 | day, a, on |
| D081 | English | The wedding is in a week and they are forcing me, please help. | 0.466 | the, wedding, a |
| D081 | Hindi | शादी एक हफ़्ते में है और मुझ पर दबाव डाला जा रहा है, मेरी मदद कीजिए। | 0.496 | शादी, एक, हफ़्ते |
| D081 | Hinglish | Shaadi ek hafte mein hai aur zabardasti kar rahe hain, please help karo. | 0.479 | rahe, shaadi, please |
| D084 | Hindi | मैंने इंसाफ़ माँगा तो वे हँस पड़े, मैं अंदर तक टूट गया। | 0.499 | गया, मैंने, तक |
| D093 | English | I cannot forget the look on his face when he raised the stick. | 0.480 | the, forget, on |
