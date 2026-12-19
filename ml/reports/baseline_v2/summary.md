# Baseline version 2: evaluation

**All data is synthetic:** fictional sentences written by an AI assistant and not reviewed by experts. The labels are not diagnoses, and these results do not show clinical or real-world accuracy.

Created by `python -m ml.evaluation.evaluate_baseline_v2`; edits will be overwritten. Compare models within one table only: the two sets have different sentences, so their scores are not equivalent. Version 2 validation was used to choose the version 2 model, which favours that model slightly. The independent test was not used for any choice.

## Version 2 validation (240 rows)

| Measure | Version 1 model | Version 2 model |
| --- | --- | --- |
| Accuracy | 0.592 | 0.787 |
| Macro precision | 0.599 | 0.803 |
| Macro recall | 0.592 | 0.788 |
| Macro F1 | 0.584 | 0.785 |
| Weighted F1 | 0.584 | 0.785 |
| Precision, distress | 0.572 | 0.735 |
| Recall, distress | 0.725 | 0.900 |
| ROC AUC | 0.631 | 0.881 |
| False positives | 65 | 39 |
| False negatives | 33 | 12 |
| Accuracy, 95% range | 0.52–0.67 | 0.72–0.85 |

On these identical rows, both models were right on 130, only version 1 on 12, only version 2 on 59 and neither on 39. Accuracy changed by +19.6 points (95% range +12.0 to +27.6).

### Version 2 model: confusion matrix and classes

| Actual | Predicted no_distress_indicator | Predicted distress_indicator |
| --- | --- | --- |
| no_distress_indicator | 81 | 39 |
| distress_indicator | 12 | 108 |

| Class | Precision | Recall | F1 | Rows |
| --- | --- | --- | --- | --- |
| no_distress_indicator | 0.871 | 0.675 | 0.761 | 120 |
| distress_indicator | 0.735 | 0.900 | 0.809 | 120 |

### By language

| Language | Version 1 accuracy | Version 2 accuracy (95% range) | Version 2 macro F1 | Version 2 false positives | Version 2 false negatives |
| --- | --- | --- | --- | --- | --- |
| English | 0.59 | 0.84 (0.76–0.91) | 0.84 | 11 | 2 |
| Hindi | 0.60 | 0.78 (0.68–0.86) | 0.77 | 12 | 6 |
| Hinglish | 0.59 | 0.75 (0.66–0.84) | 0.74 | 16 | 4 |

### By negation and category

| Group | Version 1 model: correct | Version 2 model: correct |
| --- | --- | --- |
| Contrast pairs | 36 of 66 (55%) | 47 of 66 (71%) |
| Distress, no negation | 16 of 36 (44%) | 32 of 36 (89%) |
| Distress, with negation | 5 of 6 (83%) | 6 of 6 (100%) |
| Everyday, no distress | 8 of 18 (44%) | 14 of 18 (78%) |
| No distress, with negation | 7 of 24 (29%) | 17 of 24 (71%) |
| Version 1 sentences | 70 of 90 (78%) | 73 of 90 (81%) |
| distress, with negation | 39 of 41 (95%) | 36 of 41 (88%) |
| distress, with negation, English | 10 of 12 (83%) | 12 of 12 (100%) |
| distress, with negation, Hindi | 15 of 15 (100%) | 12 of 15 (80%) |
| distress, with negation, Hinglish | 14 of 14 (100%) | 12 of 14 (86%) |
| distress, without negation | 48 of 79 (61%) | 72 of 79 (91%) |
| distress, without negation, English | 12 of 28 (43%) | 26 of 28 (93%) |
| distress, without negation, Hindi | 17 of 25 (68%) | 22 of 25 (88%) |
| distress, without negation, Hinglish | 19 of 26 (73%) | 24 of 26 (92%) |
| no distress, with negation | 7 of 39 (18%) | 24 of 39 (62%) |
| no distress, with negation, English | 4 of 13 (31%) | 9 of 13 (69%) |
| no distress, with negation, Hindi | 1 of 13 (8%) | 8 of 13 (62%) |
| no distress, with negation, Hinglish | 2 of 13 (15%) | 7 of 13 (54%) |
| no distress, without negation | 48 of 81 (59%) | 57 of 81 (70%) |
| no distress, without negation, English | 21 of 27 (78%) | 20 of 27 (74%) |
| no distress, without negation, Hindi | 15 of 27 (56%) | 20 of 27 (74%) |
| no distress, without negation, Hinglish | 12 of 27 (44%) | 17 of 27 (63%) |

### Contrast pairs

| Model | Pairs | Both right | Same label for both |
| --- | --- | --- | --- |
| Version 1 model | 33 | 4 | 28 |
| Version 2 model | 33 | 16 | 15 |

### Reliance on shortcut words

How much the words push towards distress (+) or away from it (-), measured by removing them. The models use very different probability ranges, so the change is given relative to the spread (standard deviation) of each model's own probabilities, with points in brackets.

| Words | Sentences | Version 1 model | Version 2 model |
| --- | --- | --- | --- |
| Negation | 80 | +0.61 (+1.4) | -0.01 (-0.3) |
| First person | 167 | +0.43 (+1.0) | +0.19 (+6.3) |

Strongest words for version 2, among those in at least 3 sentences. Training counts are distress / no distress.

| Word | Language | Effect | Sentences | Training |
| --- | --- | --- | --- | --- |
| night | English | +32.1 | 3 | 15 / 3 |
| aaj | Hinglish | -26.3 | 3 | 1 / 9 |
| आज | Hindi | -25.9 | 3 | 1 / 9 |
| raat | Hinglish | +24.3 | 7 | 17 / 5 |
| hum | Hinglish | -23.4 | 4 | 2 / 9 |
| me | English | +22.5 | 12 | 36 / 12 |
| kiya | Hinglish | +20.1 | 3 | 4 / 1 |
| kisi | Hinglish | +19.6 | 4 | 6 / 0 |
| when | English | +18.7 | 4 | 9 / 3 |
| रात | Hindi | +17.7 | 7 | 17 / 5 |
| मिला | Hindi | -17.6 | 3 | 0 / 2 |
| asked | English | -16.7 | 3 | 0 / 1 |
| door | English | +16.6 | 3 | 6 / 3 |
| किसी | Hindi | +16.5 | 4 | 7 / 1 |
| ghar | Hinglish | +16.1 | 12 | 14 / 6 |

Every version 2 prediction is in `validation/predictions.csv`.

### Version 2 false positives (39)

| Scenario | Language | Synthetic sentence | Distress probability | Words that pushed most towards the error |
| --- | --- | --- | --- | --- |
| N003 | English | I walk down that street every morning to buy milk. | 0.68 | down, that, every |
| N003 | Hindi | मैं रोज़ सुबह उस गली से दूध लेने जाता हूँ। | 0.55 | जाता, से, उस |
| N003 | Hinglish | Main roz subah us gali se doodh lene jaata hoon. | 0.75 | jaata, se, us |
| N005 | Hindi | मेरे बच्चे बाथरूम में कुत्ते को नहलाते हुए हँस रहे थे। | 0.85 | बच्चे, मेरे, को |
| N005 | Hinglish | Mere bachche bathroom mein dog ko nehlate hue hans rahe the. | 0.91 | bachche, bathroom, mere |
| N016 | English | The neighbours invited us to their house for dinner. | 0.81 | house, us, their |
| N031 | Hinglish | Meri beti saara din apni nayi teacher ki baatein karti hai. | 0.52 | karti, meri, baatein |
| N078 | Hinglish | Chhuttiyon mein hum mausi ke ghar ruke hain. | 0.75 | ghar, mausi, ke |
| N085 | Hinglish | Purane dost ne das saal baad call kiya, ek ghanta baat hui. | 0.67 | baat, kiya, ghanta |
| N087 | Hindi | बच्चा सो रहा है और बिजली एक घंटा पहले आ गई। | 0.85 | है, और, सो |
| N087 | Hinglish | Baby so raha hai aur bijli ek ghanta pehle aa gayi. | 0.65 | hai, baby, ghanta |
| N095 | English | My bag is packed and the train leaves at six. | 0.57 | leaves, packed, and |
| V2-A007 | Hindi | हमने तय नहीं किया है कि रविवार को कहाँ जाएँगे। | 0.83 | किया, कि, है |
| V2-A011 | English | I don't feel like cooking tonight, let us order something. | 0.85 | feel, something, us |
| V2-A011 | Hindi | आज रात खाना बनाने का मन नहीं है, कुछ बाहर से मँगा लेते हैं। | 0.54 | रात, मन, कुछ |
| V2-A011 | Hinglish | Aaj raat khana banane ka mann nahi hai, kuch order kar lete hain. | 0.68 | raat, mann, kuch |
| V2-A020 | English | I am not alone here, my friends are with me and we are having fun. | 0.76 | me, alone, here |
| V2-A023 | Hindi | कोई बात नहीं, मैं बाद में आ सकता हूँ। | 0.88 | बात, आ, कोई |
| V2-A023 | Hinglish | Koi baat nahi, main baad mein aa sakta hoon. | 0.90 | baat, koi, hoon |
| V2-C010 | English | I keep my books on a high shelf so that they stay dry. | 0.98 | keep, that, they |
| V2-C010 | Hindi | मैं अपनी किताबें ऊँची शेल्फ़ पर रखता हूँ ताकि वे सूखी रहें। | 0.89 | रखता, ताकि, पर |
| V2-C010 | Hinglish | Main apni kitaabein oonchi shelf par rakhta hoon taaki woh sookhi rahein. | 0.88 | par, hoon, rakhta |
| V2-C020 | Hindi | मेरी बेटी स्कूल के पहले दिन को लेकर घबराई हुई भी है और उत्साहित भी। | 0.90 | घबराई, और, भी |
| V2-X007 | English | My puppy keeps following me and I am laughing. | 0.56 | me, and, keeps |
| V2-X007 | Hindi | मेरा पिल्ला मेरा पीछा करता रहता है और मैं हँस रही हूँ। | 0.98 | और, करता, है |
| V2-X007 | Hinglish | Mera puppy mera peecha karta rehta hai aur main hans rahi hoon. | 0.89 | karta, hai, peecha |
| V2-X008 | English | I ran out of the house because the bus was about to leave. | 0.90 | leave, house, of |
| V2-X012 | English | Don't tell him where I am, I want to surprise him. | 0.67 | where, i, am |
| V2-X012 | Hindi | उसे मत बताना कि मैं कहाँ हूँ, मैं उसे सरप्राइज़ देना चाहती हूँ। | 0.76 | उसे, कहाँ, कि |
| V2-X012 | Hinglish | Use mat batana ki main kahan hoon, main use surprise dena chahti hoon. | 0.72 | use, kahan, hoon |
| V2-X019 | Hinglish | Mera dil tez dhadak raha hai, maine abhi paanch kilometre ki race poori ki. | 0.66 | hai, dil, dhadak |
| V2-X022 | Hinglish | Main soyi nahi hoon, hum raat bhar behen ki engagement celebrate kar rahe the. | 0.51 | raat, bhar, celebrate |
| V2-X023 | English | Her father has fixed the wedding menu and she is delighted. | 0.57 | her, and, father |
| V2-X034 | Hinglish | Woh zyada chhakke nahi maarta, par bowling achhi karta hai. | 0.90 | karta, maarta, woh |
| V2-X043 | English | I don't want to marry yet, and my parents agree with me. | 0.63 | me, and, with |
| V2-X043 | Hindi | मैं अभी शादी नहीं करना चाहती और मेरे माता-पिता मुझसे सहमत हैं। | 0.65 | और, मेरे, मुझसे |
| V2-X043 | Hinglish | Main abhi shaadi nahi karna chahti aur mere parents mujhse agree karte hain. | 0.58 | karte, mere, mujhse |
| V2-X044 | Hindi | वह अनाड़ी है और चीज़ें तोड़ता रहता है, बच्चों को हँसी आती है। | 0.97 | तोड़ता, और, है |
| V2-X044 | Hinglish | Woh clumsy hai aur cheezein todta rehta hai, bachchon ko hansi aati hai. | 0.87 | hai, aati, bachchon |

### Version 2 false negatives (12)

| Scenario | Language | Synthetic sentence | Distress probability | Words that pushed most towards the error |
| --- | --- | --- | --- | --- |
| D031 | Hindi | उस दिन से मेरी बेटी ने बोलना बंद कर दिया है, समझ नहीं आता क्या करूँ। | 0.43 | दिया, बेटी, समझ |
| D049 | English | The case keeps getting delayed and I am losing all hope. | 0.50 | delayed, the, am |
| D084 | Hindi | मैंने इंसाफ़ माँगा तो वे हँस पड़े, मैं अंदर तक टूट गया। | 0.42 | मैंने, गया, इंसाफ़ |
| D097 | Hindi | मैंने छुट्टी माँगी क्योंकि अब मुझसे सँभल नहीं रहा। | 0.13 | छुट्टी, मैंने, रहा |
| D097 | Hinglish | Chhutti maangi kyunki ab mujhse sambhal nahi raha. | 0.34 | chhutti, raha, sambhal |
| V2-B017 | Hindi | मकान मालिक ने कहा कि वह आज रात हमें सड़क पर फेंक देगा। | 0.49 | आज, मालिक, मकान |
| V2-B029 | Hindi | गाँव वालों को चेताया गया कि नल से दूर रहें वरना पिटाई होगी। | 0.44 | होगी, गाँव, नल |
| V2-B029 | Hinglish | Gaon walon ko warning di gayi ki nal se door rahein warna pitaai hogi. | 0.40 | hogi, gaon, warning |
| V2-B031 | Hinglish | Bike walon ne ghar ke teen chakkar lagaye aur gaaliyan di. | 0.39 | lagaye, di, gaaliyan |
| V2-X027 | English | I got a message saying my family will be killed. | 0.23 | got, a, saying |
| V2-X043 | Hindi | मैं उससे शादी नहीं करना चाहती, मेरे माता-पिता मुझे मजबूर कर रहे हैं। | 0.29 | रहे, माता, हैं |
| V2-X043 | Hinglish | Main usse shaadi nahi karna chahti, mere parents mujhe majboor kar rahe hain. | 0.18 | rahe, parents, hain |

## Independent synthetic test (150 rows)

| Measure | Version 1 model | Version 2 model |
| --- | --- | --- |
| Accuracy | 0.600 | 0.800 |
| Macro precision | 0.600 | 0.805 |
| Macro recall | 0.600 | 0.800 |
| Macro F1 | 0.600 | 0.799 |
| Weighted F1 | 0.600 | 0.799 |
| Precision, distress | 0.603 | 0.846 |
| Recall, distress | 0.587 | 0.733 |
| ROC AUC | 0.652 | 0.871 |
| False positives | 29 | 10 |
| False negatives | 31 | 20 |
| Accuracy, 95% range | 0.51–0.69 | 0.73–0.87 |

On these identical rows, both models were right on 78, only version 1 on 12, only version 2 on 42 and neither on 18. Accuracy changed by +20.0 points (95% range +10.1 to +30.1).

### Version 2 model: confusion matrix and classes

| Actual | Predicted no_distress_indicator | Predicted distress_indicator |
| --- | --- | --- |
| no_distress_indicator | 65 | 10 |
| distress_indicator | 20 | 55 |

| Class | Precision | Recall | F1 | Rows |
| --- | --- | --- | --- | --- |
| no_distress_indicator | 0.765 | 0.867 | 0.812 | 75 |
| distress_indicator | 0.846 | 0.733 | 0.786 | 75 |

### By language

| Language | Version 1 accuracy | Version 2 accuracy (95% range) | Version 2 macro F1 | Version 2 false positives | Version 2 false negatives |
| --- | --- | --- | --- | --- | --- |
| English | 0.70 | 0.84 (0.75–0.93) | 0.84 | 4 | 4 |
| Hindi | 0.54 | 0.76 (0.66–0.85) | 0.76 | 3 | 9 |
| Hinglish | 0.56 | 0.80 (0.70–0.90) | 0.80 | 3 | 7 |

### By negation and category

| Group | Version 1 model: correct | Version 2 model: correct |
| --- | --- | --- |
| Contrast pairs | 45 of 72 (62%) | 51 of 72 (71%) |
| Distress, no negation | 10 of 24 (42%) | 19 of 24 (79%) |
| Distress, with negation | 12 of 15 (80%) | 13 of 15 (87%) |
| Everyday, no distress | 16 of 24 (67%) | 22 of 24 (92%) |
| No distress, with negation | 7 of 15 (47%) | 15 of 15 (100%) |
| distress, with negation | 19 of 27 (70%) | 21 of 27 (78%) |
| distress, with negation, English | 3 of 9 (33%) | 8 of 9 (89%) |
| distress, with negation, Hindi | 8 of 9 (89%) | 6 of 9 (67%) |
| distress, with negation, Hinglish | 8 of 9 (89%) | 7 of 9 (78%) |
| distress, without negation | 25 of 48 (52%) | 34 of 48 (71%) |
| distress, without negation, English | 10 of 16 (62%) | 13 of 16 (81%) |
| distress, without negation, Hindi | 7 of 16 (44%) | 10 of 16 (62%) |
| distress, without negation, Hinglish | 8 of 16 (50%) | 11 of 16 (69%) |
| no distress, with negation | 11 of 27 (41%) | 24 of 27 (89%) |
| no distress, with negation, English | 9 of 9 (100%) | 8 of 9 (89%) |
| no distress, with negation, Hindi | 1 of 9 (11%) | 8 of 9 (89%) |
| no distress, with negation, Hinglish | 1 of 9 (11%) | 8 of 9 (89%) |
| no distress, without negation | 35 of 48 (73%) | 41 of 48 (85%) |
| no distress, without negation, English | 13 of 16 (81%) | 13 of 16 (81%) |
| no distress, without negation, Hindi | 11 of 16 (69%) | 14 of 16 (88%) |
| no distress, without negation, Hinglish | 11 of 16 (69%) | 14 of 16 (88%) |

### Contrast pairs

| Model | Pairs | Both right | Same label for both |
| --- | --- | --- | --- |
| Version 1 model | 36 | 11 | 23 |
| Version 2 model | 36 | 15 | 21 |

### Reliance on shortcut words

How much the words push towards distress (+) or away from it (-), measured by removing them. The models use very different probability ranges, so the change is given relative to the spread (standard deviation) of each model's own probabilities, with points in brackets.

| Words | Sentences | Version 1 model | Version 2 model |
| --- | --- | --- | --- |
| Negation | 54 | +0.68 (+1.5) | -0.02 (-0.8) |
| First person | 96 | +0.34 (+0.8) | +0.16 (+5.7) |

Strongest words for version 2, among those in at least 3 sentences. Training counts are distress / no distress.

| Word | Language | Effect | Sentences | Training |
| --- | --- | --- | --- | --- |
| उन्होंने | Hindi | +28.8 | 3 | 9 / 4 |
| when | English | +28.2 | 4 | 9 / 3 |
| her | English | +27.5 | 6 | 14 / 8 |
| they | English | +21.5 | 5 | 22 / 8 |
| he | English | +21.4 | 7 | 27 / 13 |
| me | English | +17.2 | 8 | 36 / 12 |
| hum | Hinglish | -16.5 | 6 | 2 / 9 |
| that | English | +16.4 | 4 | 8 / 3 |
| ही | Hindi | +15.6 | 4 | 10 / 1 |
| हम | Hindi | -14.8 | 6 | 2 / 9 |
| मेरी | Hindi | +13.5 | 5 | 18 / 12 |
| with | English | +13.1 | 6 | 6 / 3 |
| our | English | -12.9 | 5 | 4 / 11 |
| उसे | Hindi | +12.7 | 4 | 15 / 4 |
| उसने | Hindi | +12.4 | 3 | 17 / 8 |

Every version 2 prediction is in `independent_test/predictions.csv`.

### Version 2 false positives (10)

| Scenario | Language | Synthetic sentence | Distress probability | Words that pushed most towards the error |
| --- | --- | --- | --- | --- |
| T2-C002 | Hindi | हमारी बिल्ली ने सोफ़े के नीचे तीन बच्चे दिए। | 0.63 | बच्चे, तीन, बिल्ली |
| T2-C007 | English | I am reading a thriller that keeps me awake till late. | 0.87 | me, that, awake |
| T2-X006 | English | My aunt is weeping with joy, her son has returned from the navy. | 0.87 | her, with, from |
| T2-X007 | English | My employer shook my hand when I asked for leave. | 0.84 | when, leave, i |
| T2-X007 | Hinglish | Jab maine chhutti maangi toh mere maalik ne mujhse haath milaya. | 0.57 | haath, mujhse, mere |
| T2-X008 | Hindi | जब से हम क़िले पर चढ़े, मैं हाँफ रही हूँ और पसीना आ रहा है। | 0.71 | से, और, पर |
| T2-X008 | Hinglish | Jab se hum kile par chadhe, main haanf rahi hoon aur paseena aa raha hai. | 0.59 | se, paseena, jab |
| T2-X011 | English | I don't use the terrace in May, the floor gets too hot. | 0.73 | use, in, gets |
| T2-X011 | Hindi | मैं मई में छत पर नहीं जाती, फ़र्श बहुत गरम हो जाता है। | 0.94 | जाता, हो, बहुत |
| T2-X011 | Hinglish | Main May mein terrace par nahi jaati, farsh bahut garam ho jaata hai. | 0.79 | jaata, par, hai |

### Version 2 false negatives (20)

| Scenario | Language | Synthetic sentence | Distress probability | Words that pushed most towards the error |
| --- | --- | --- | --- | --- |
| T2-B002 | Hinglish | Unhone hamari basti ka raasta block kar diya hai aur hum par patthar phenk rahe hain. | 0.11 | hum, rahe, hamari |
| T2-B003 | English | Some men climbed on the roof and poured petrol near our room. | 0.07 | our, on, the |
| T2-B003 | Hindi | कुछ आदमी छत पर चढ़े और हमारे कमरे के पास पेट्रोल डाल दिया। | 0.38 | हमारे, दिया, कमरे |
| T2-B008 | Hindi | एजेंट ने हमें नौकरी का वादा किया और अब एक फ़ार्महाउस में क़ैद कर रखा है। | 0.22 | फ़ार्महाउस, का, एक |
| T2-B008 | Hinglish | Agent ne humein job ka vaada kiya aur ab ek farmhouse mein qaid kar rakha hai. | 0.26 | job, ek, ka |
| T2-E003 | Hindi | हमें पानी भरने नहीं दिया जाता और वे लाठियाँ लेकर हमें दौड़ाते हैं। | 0.41 | पानी, दिया, हैं |
| T2-E005 | English | They haven't given us food since yesterday and the gate is bolted. | 0.29 | yesterday, haven't, the |
| T2-X001 | English | He is sharpening a knife and saying my name. | 0.48 | a, saying, sharpening |
| T2-X001 | Hindi | वह चाकू तेज़ कर रहा है और मेरा नाम ले रहा है। | 0.46 | ले, कर, नाम |
| T2-X001 | Hinglish | Woh chaaku tez kar raha hai aur mera naam le raha hai. | 0.21 | kar, chaaku, le |
| T2-X003 | English | The guards chased us with dogs and we ran for our lives. | 0.11 | we, our, lives |
| T2-X003 | Hindi | पहरेदारों ने कुत्तों के साथ हमें दौड़ाया और हम जान बचाकर भागे। | 0.21 | हम, दौड़ाया, पहरेदारों |
| T2-X005 | Hindi | मैंने अपना अकाउंट हटा दिया क्योंकि अनजान लोग मुझे गंदी धमकियाँ भेज रहे थे। | 0.10 | अपना, दिया, मैंने |
| T2-X005 | Hinglish | Maine apna account delete kar diya kyunki anjaan log mujhe gandi dhamkiyan bhej rahe the. | 0.14 | maine, apna, diya |
| T2-X006 | Hindi | मेरी बुआ बिलख रही हैं, उनके दामाद ने उनकी झोपड़ी में आग लगा दी है। | 0.20 | लगा, दी, हैं |
| T2-X006 | Hinglish | Meri bua bilakh rahi hain, unke damaad ne unki jhopdi mein aag laga di hai. | 0.35 | rahi, hain, laga |
| T2-X009 | Hindi | मैंने फाटक नहीं खोला, वे लोहे की छड़ें लेकर आए थे। | 0.12 | मैंने, आए, की |
| T2-X009 | Hinglish | Maine gate nahi khola, woh lohe ki rod lekar aaye the. | 0.10 | aaye, maine, khola |
| T2-X010 | Hindi | वह फ़ोन नहीं उठा रही, और पिछली बार उसने उसका गला दबाया था। | 0.23 | उठा, फ़ोन, पिछली |
| T2-X010 | Hinglish | Woh phone nahi utha rahi, aur pichhli baar usne uska gala dabaya tha. | 0.28 | utha, rahi, tha |
