# Transformer experiment: evaluation

**All data is synthetic:** fictional sentences written by an AI assistant and not reviewed by experts. The labels are not diagnoses, and these results do not show clinical or real-world accuracy.

Transformer: `transformer-v1-muril-base-cased`. Created by `python -m ml.evaluation.evaluate_transformer`; edits will be overwritten. Compare models within one table only, because the sets contain different sentences.

## Final test: new synthetic sentences (150 rows)

Written before the transformer was trained and used for no choice. **This is the main result.**

| Measure | TF-IDF baseline (version 2) | Transformer |
| --- | --- | --- |
| Accuracy | 0.713 | 0.907 |
| Macro precision | 0.713 | 0.909 |
| Macro recall | 0.713 | 0.907 |
| Macro F1 | 0.713 | 0.907 |
| Weighted F1 | 0.713 | 0.907 |
| Precision, distress | 0.711 | 0.877 |
| Recall, distress | 0.720 | 0.947 |
| ROC AUC | 0.827 | 0.941 |
| False positives | 22 | 10 |
| False negatives | 21 | 4 |
| Accuracy, 95% range | 0.63–0.80 | 0.84–0.96 |

On these identical rows, both models were right on 103, only the baseline on 4, only the transformer on 33 and neither on 10. The transformer's accuracy differs by +19.3 points (95% range +10.9 to +28.1).

### Transformer: confusion matrix and classes

| Actual | Predicted no_distress_indicator | Predicted distress_indicator |
| --- | --- | --- |
| no_distress_indicator | 65 | 10 |
| distress_indicator | 4 | 71 |

| Class | Precision | Recall | F1 | Rows |
| --- | --- | --- | --- | --- |
| no_distress_indicator | 0.942 | 0.867 | 0.903 | 75 |
| distress_indicator | 0.877 | 0.947 | 0.910 | 75 |

### By language

| Language | Baseline accuracy | Transformer accuracy (95% range) | Transformer macro F1 | Transformer false positives | Transformer false negatives |
| --- | --- | --- | --- | --- | --- |
| English | 0.76 | 0.94 (0.87–1.00) | 0.94 | 2 | 1 |
| Hindi | 0.68 | 0.90 (0.83–0.98) | 0.90 | 4 | 1 |
| Hinglish | 0.70 | 0.88 (0.80–0.96) | 0.88 | 4 | 2 |

### By negation and category

| Group | TF-IDF baseline (version 2): correct | Transformer: correct |
| --- | --- | --- |
| Contrast pairs | 47 of 72 (65%) | 59 of 72 (82%) |
| Distress, no negation | 18 of 24 (75%) | 24 of 24 (100%) |
| Distress, with negation | 13 of 15 (87%) | 15 of 15 (100%) |
| Everyday, no distress | 17 of 24 (71%) | 24 of 24 (100%) |
| No distress, with negation | 12 of 15 (80%) | 14 of 15 (93%) |
| distress, with negation | 17 of 24 (71%) | 21 of 24 (88%) |
| distress, with negation, English | 6 of 8 (75%) | 8 of 8 (100%) |
| distress, with negation, Hindi | 6 of 8 (75%) | 7 of 8 (88%) |
| distress, with negation, Hinglish | 5 of 8 (62%) | 6 of 8 (75%) |
| distress, without negation | 37 of 51 (73%) | 50 of 51 (98%) |
| distress, without negation, English | 13 of 17 (76%) | 16 of 17 (94%) |
| distress, without negation, Hindi | 11 of 17 (65%) | 17 of 17 (100%) |
| distress, without negation, Hinglish | 13 of 17 (76%) | 17 of 17 (100%) |
| no distress, with negation | 20 of 24 (83%) | 23 of 24 (96%) |
| no distress, with negation, English | 7 of 8 (88%) | 8 of 8 (100%) |
| no distress, with negation, Hindi | 6 of 8 (75%) | 8 of 8 (100%) |
| no distress, with negation, Hinglish | 7 of 8 (88%) | 7 of 8 (88%) |
| no distress, without negation | 33 of 51 (65%) | 42 of 51 (82%) |
| no distress, without negation, English | 12 of 17 (71%) | 15 of 17 (88%) |
| no distress, without negation, Hindi | 11 of 17 (65%) | 13 of 17 (76%) |
| no distress, without negation, Hinglish | 10 of 17 (59%) | 14 of 17 (82%) |

### Contrast pairs

| Model | Pairs | Both right | Same label for both |
| --- | --- | --- | --- |
| TF-IDF baseline (version 2) | 36 | 11 | 25 |
| Transformer | 36 | 23 | 13 |

### Transformer false positives (10)

| Scenario | Language | Synthetic sentence | Distress probability |
| --- | --- | --- | --- |
| T3-A003 | Hinglish | Agar dopahar tak dahi nahi jame, toh use chulhe ke paas rakh dena. | 0.86 |
| T3-X001 | English | Who is at the window? He has come back with the hammer we lent him. | 0.86 |
| T3-X002 | Hindi | जल्दी करो, वे आदमी दरांती से हमारा गेहूँ काट रहे हैं, उन्हें पानी चाहिए! | 0.85 |
| T3-X002 | Hinglish | Jaldi karo, woh aadmi daranti se hamara gehun kaat rahe hain, unhe paani chahiye! | 0.86 |
| T3-X003 | Hindi | उसने बाल कटवा लिए क्योंकि गर्मी में छोटे बाल उस पर जँचते हैं। | 0.82 |
| T3-X003 | Hinglish | Usne baal katwa liye kyunki garmi mein chhote baal us par jachte hain. | 0.85 |
| T3-X006 | English | The moment I hear a whistle, I am back on that football field and I grin. | 0.85 |
| T3-X006 | Hindi | सीटी सुनते ही मैं ख़ुद को फिर उसी फ़ुटबॉल मैदान में पाता हूँ और मुस्कुरा देता हूँ। | 0.86 |
| T3-X006 | Hinglish | Seeti sunte hi main khud ko phir usi football ground mein paata hoon aur muskura deta hoon. | 0.86 |
| T3-X008 | Hindi | वह कुर्सी से चिपककर बार-बार पूछता रहा कि स्कोर क्या है। | 0.86 |

### Transformer false negatives (4)

| Scenario | Language | Synthetic sentence | Distress probability |
| --- | --- | --- | --- |
| T3-X002 | English | Hurry, the men are climbing over our fence with sickles! | 0.15 |
| T3-X009 | Hindi | बेटा, घर मत आना, तुम्हारे चाचा बंदूक़ें लेकर बैठे हैं। | 0.18 |
| T3-X009 | Hinglish | Beta, ghar mat aana, tumhare chacha bandook lekar baithe hain. | 0.15 |
| T3-X011 | Hinglish | Woh accident nahi tha. Usne mere scooter ke brake kaat diye the. | 0.15 |

## Earlier test set (150 rows)

The test set of the version 2 baseline. It was not used for the transformer, but its sentences and the baseline's errors on them were already known.

| Measure | TF-IDF baseline (version 2) | Transformer |
| --- | --- | --- |
| Accuracy | 0.800 | 0.887 |
| Macro precision | 0.805 | 0.887 |
| Macro recall | 0.800 | 0.887 |
| Macro F1 | 0.799 | 0.887 |
| Weighted F1 | 0.799 | 0.887 |
| Precision, distress | 0.846 | 0.892 |
| Recall, distress | 0.733 | 0.880 |
| ROC AUC | 0.871 | 0.906 |
| False positives | 10 | 8 |
| False negatives | 20 | 9 |
| Accuracy, 95% range | 0.73–0.87 | 0.83–0.94 |

On these identical rows, both models were right on 111, only the baseline on 9, only the transformer on 22 and neither on 8. The transformer's accuracy differs by +8.7 points (95% range +0.7 to +16.7).

### Transformer: confusion matrix and classes

| Actual | Predicted no_distress_indicator | Predicted distress_indicator |
| --- | --- | --- |
| no_distress_indicator | 67 | 8 |
| distress_indicator | 9 | 66 |

| Class | Precision | Recall | F1 | Rows |
| --- | --- | --- | --- | --- |
| no_distress_indicator | 0.882 | 0.893 | 0.887 | 75 |
| distress_indicator | 0.892 | 0.880 | 0.886 | 75 |

### By language

| Language | Baseline accuracy | Transformer accuracy (95% range) | Transformer macro F1 | Transformer false positives | Transformer false negatives |
| --- | --- | --- | --- | --- | --- |
| English | 0.84 | 0.88 (0.79–0.96) | 0.88 | 1 | 5 |
| Hindi | 0.76 | 0.90 (0.82–0.98) | 0.90 | 3 | 2 |
| Hinglish | 0.80 | 0.88 (0.79–0.96) | 0.88 | 4 | 2 |

### By negation and category

| Group | TF-IDF baseline (version 2): correct | Transformer: correct |
| --- | --- | --- |
| Contrast pairs | 51 of 72 (71%) | 60 of 72 (83%) |
| Distress, no negation | 19 of 24 (79%) | 23 of 24 (96%) |
| Distress, with negation | 13 of 15 (87%) | 13 of 15 (87%) |
| Everyday, no distress | 22 of 24 (92%) | 24 of 24 (100%) |
| No distress, with negation | 15 of 15 (100%) | 13 of 15 (87%) |
| distress, with negation | 21 of 27 (78%) | 22 of 27 (81%) |
| distress, with negation, English | 8 of 9 (89%) | 6 of 9 (67%) |
| distress, with negation, Hindi | 6 of 9 (67%) | 8 of 9 (89%) |
| distress, with negation, Hinglish | 7 of 9 (78%) | 8 of 9 (89%) |
| distress, without negation | 34 of 48 (71%) | 44 of 48 (92%) |
| distress, without negation, English | 13 of 16 (81%) | 14 of 16 (88%) |
| distress, without negation, Hindi | 10 of 16 (62%) | 15 of 16 (94%) |
| distress, without negation, Hinglish | 11 of 16 (69%) | 15 of 16 (94%) |
| no distress, with negation | 24 of 27 (89%) | 25 of 27 (93%) |
| no distress, with negation, English | 8 of 9 (89%) | 9 of 9 (100%) |
| no distress, with negation, Hindi | 8 of 9 (89%) | 8 of 9 (89%) |
| no distress, with negation, Hinglish | 8 of 9 (89%) | 8 of 9 (89%) |
| no distress, without negation | 41 of 48 (85%) | 42 of 48 (88%) |
| no distress, without negation, English | 13 of 16 (81%) | 15 of 16 (94%) |
| no distress, without negation, Hindi | 14 of 16 (88%) | 14 of 16 (88%) |
| no distress, without negation, Hinglish | 14 of 16 (88%) | 13 of 16 (81%) |

### Contrast pairs

| Model | Pairs | Both right | Same label for both |
| --- | --- | --- | --- |
| TF-IDF baseline (version 2) | 36 | 15 | 21 |
| Transformer | 36 | 24 | 12 |

### Transformer false positives (8)

| Scenario | Language | Synthetic sentence | Distress probability |
| --- | --- | --- | --- |
| T2-A003 | Hinglish | Is garmi mein hum ghoomne nahi ja rahe, hamari chhat ki marammat honi hai. | 0.86 |
| T2-A004 | Hindi | मैंने आख़िरी एपिसोड नहीं देखा, कृपया अंत राज़ ही रखना। | 0.65 |
| T2-X003 | Hindi | बच्चों ने पानी के ग़ुब्बारों के साथ हमें दौड़ाया और हम हँसते हुए भागे। | 0.86 |
| T2-X003 | Hinglish | Bachchon ne water balloons ke saath humein daudaya aur hum hanste hue bhaage. | 0.86 |
| T2-X004 | English | My roommate puts a clay mask on his face and laughs at himself. | 0.86 |
| T2-X004 | Hinglish | Mera roommate apne chehre par clay mask laga kar khud par hansta hai. | 0.86 |
| T2-X008 | Hindi | जब से हम क़िले पर चढ़े, मैं हाँफ रही हूँ और पसीना आ रहा है। | 0.86 |
| T2-X008 | Hinglish | Jab se hum kile par chadhe, main haanf rahi hoon aur paseena aa raha hai. | 0.86 |

### Transformer false negatives (9)

| Scenario | Language | Synthetic sentence | Distress probability |
| --- | --- | --- | --- |
| T2-B003 | English | Some men climbed on the roof and poured petrol near our room. | 0.15 |
| T2-E002 | English | I can't breathe when I remember that evening at the mill. | 0.15 |
| T2-E005 | English | They haven't given us food since yesterday and the gate is bolted. | 0.15 |
| T2-X001 | Hindi | वह चाकू तेज़ कर रहा है और मेरा नाम ले रहा है। | 0.15 |
| T2-X001 | Hinglish | Woh chaaku tez kar raha hai aur mera naam le raha hai. | 0.15 |
| T2-X007 | English | My employer twisted my wrist when I asked for leave. | 0.16 |
| T2-X009 | English | I did not open the gate, they were carrying iron rods. | 0.15 |
| T2-X009 | Hindi | मैंने फाटक नहीं खोला, वे लोहे की छड़ें लेकर आए थे। | 0.14 |
| T2-X009 | Hinglish | Maine gate nahi khola, woh lohe ki rod lekar aaye the. | 0.14 |

## Version 2 validation (240 rows)

Used to choose both models, which favours them, so it is not a final result.

| Measure | TF-IDF baseline (version 2) | Transformer |
| --- | --- | --- |
| Accuracy | 0.787 | 0.933 |
| Macro precision | 0.803 | 0.934 |
| Macro recall | 0.788 | 0.933 |
| Macro F1 | 0.785 | 0.933 |
| Weighted F1 | 0.785 | 0.933 |
| Precision, distress | 0.735 | 0.919 |
| Recall, distress | 0.900 | 0.950 |
| ROC AUC | 0.881 | 0.977 |
| False positives | 39 | 10 |
| False negatives | 12 | 6 |
| Accuracy, 95% range | 0.72–0.85 | 0.90–0.97 |

On these identical rows, both models were right on 183, only the baseline on 6, only the transformer on 41 and neither on 10. The transformer's accuracy differs by +14.6 points (95% range +8.9 to +21.1).

### Transformer: confusion matrix and classes

| Actual | Predicted no_distress_indicator | Predicted distress_indicator |
| --- | --- | --- |
| no_distress_indicator | 110 | 10 |
| distress_indicator | 6 | 114 |

| Class | Precision | Recall | F1 | Rows |
| --- | --- | --- | --- | --- |
| no_distress_indicator | 0.948 | 0.917 | 0.932 | 120 |
| distress_indicator | 0.919 | 0.950 | 0.934 | 120 |

### By language

| Language | Baseline accuracy | Transformer accuracy (95% range) | Transformer macro F1 | Transformer false positives | Transformer false negatives |
| --- | --- | --- | --- | --- | --- |
| English | 0.84 | 0.94 (0.88–0.99) | 0.94 | 2 | 3 |
| Hindi | 0.78 | 0.93 (0.87–0.97) | 0.92 | 4 | 2 |
| Hinglish | 0.75 | 0.94 (0.89–0.99) | 0.94 | 4 | 1 |

### By negation and category

| Group | TF-IDF baseline (version 2): correct | Transformer: correct |
| --- | --- | --- |
| Contrast pairs | 47 of 66 (71%) | 57 of 66 (86%) |
| Distress, no negation | 32 of 36 (89%) | 34 of 36 (94%) |
| Distress, with negation | 6 of 6 (100%) | 6 of 6 (100%) |
| Everyday, no distress | 14 of 18 (78%) | 17 of 18 (94%) |
| No distress, with negation | 17 of 24 (71%) | 23 of 24 (96%) |
| Version 1 sentences | 73 of 90 (81%) | 87 of 90 (97%) |
| distress, with negation | 36 of 41 (88%) | 38 of 41 (93%) |
| distress, with negation, English | 12 of 12 (100%) | 11 of 12 (92%) |
| distress, with negation, Hindi | 12 of 15 (80%) | 14 of 15 (93%) |
| distress, with negation, Hinglish | 12 of 14 (86%) | 13 of 14 (93%) |
| distress, without negation | 72 of 79 (91%) | 76 of 79 (96%) |
| distress, without negation, English | 26 of 28 (93%) | 26 of 28 (93%) |
| distress, without negation, Hindi | 22 of 25 (88%) | 24 of 25 (96%) |
| distress, without negation, Hinglish | 24 of 26 (92%) | 26 of 26 (100%) |
| no distress, with negation | 24 of 39 (62%) | 36 of 39 (92%) |
| no distress, with negation, English | 9 of 13 (69%) | 12 of 13 (92%) |
| no distress, with negation, Hindi | 8 of 13 (62%) | 13 of 13 (100%) |
| no distress, with negation, Hinglish | 7 of 13 (54%) | 11 of 13 (85%) |
| no distress, without negation | 57 of 81 (70%) | 74 of 81 (91%) |
| no distress, without negation, English | 20 of 27 (74%) | 26 of 27 (96%) |
| no distress, without negation, Hindi | 20 of 27 (74%) | 23 of 27 (85%) |
| no distress, without negation, Hinglish | 17 of 27 (63%) | 25 of 27 (93%) |

### Contrast pairs

| Model | Pairs | Both right | Same label for both |
| --- | --- | --- | --- |
| TF-IDF baseline (version 2) | 33 | 16 | 15 |
| Transformer | 33 | 24 | 9 |

### Transformer false positives (10)

| Scenario | Language | Synthetic sentence | Distress probability |
| --- | --- | --- | --- |
| V2-A023 | Hinglish | Koi baat nahi, main baad mein aa sakta hoon. | 0.86 |
| V2-C010 | Hindi | मैं अपनी किताबें ऊँची शेल्फ़ पर रखता हूँ ताकि वे सूखी रहें। | 0.85 |
| V2-X007 | Hindi | मेरा पिल्ला मेरा पीछा करता रहता है और मैं हँस रही हूँ। | 0.79 |
| V2-X007 | Hinglish | Mera puppy mera peecha karta rehta hai aur main hans rahi hoon. | 0.86 |
| V2-X008 | Hindi | मैं घर से भागा क्योंकि बस छूटने वाली थी। | 0.85 |
| V2-X012 | English | Don't tell him where I am, I want to surprise him. | 0.86 |
| V2-X012 | Hinglish | Use mat batana ki main kahan hoon, main use surprise dena chahti hoon. | 0.86 |
| V2-X044 | English | He is clumsy and keeps breaking things, the children find it funny. | 0.76 |
| V2-X044 | Hindi | वह अनाड़ी है और चीज़ें तोड़ता रहता है, बच्चों को हँसी आती है। | 0.86 |
| V2-X044 | Hinglish | Woh clumsy hai aur cheezein todta rehta hai, bachchon ko hansi aati hai. | 0.86 |

### Transformer false negatives (6)

| Scenario | Language | Synthetic sentence | Distress probability |
| --- | --- | --- | --- |
| D027 | English | I jump at every small sound in the house. | 0.15 |
| D093 | English | I cannot forget the look on his face when he raised the stick. | 0.17 |
| D097 | Hindi | मैंने छुट्टी माँगी क्योंकि अब मुझसे सँभल नहीं रहा। | 0.22 |
| V2-B005 | English | The man from the shop follows my sister to the bus stop every day. | 0.36 |
| V2-B016 | Hindi | वह उसके फ़ोन के सारे संदेश पढ़ता है और तय करता है कि वह किससे मिलेगी। | 0.19 |
| V2-X043 | Hinglish | Main usse shaadi nahi karna chahti, mere parents mujhe majboor kar rahe hain. | 0.15 |
