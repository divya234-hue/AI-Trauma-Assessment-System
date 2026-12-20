# Annotation guidelines

How to label the external sentences. Read this once before you start, and look back at it when unsure.

**What a label means.** It says how a fictional sentence reads to you. It is not a diagnosis, and it says nothing about what a real person needs. All sentences are invented, and so are the examples below.

Sentences can be about violence or fear. Take breaks, and stop whenever you want.

## Filling in your sheet

Each annotator has one file, such as `A01.csv`. Work alone: do not discuss sentences or look at other sheets until everyone has finished. Do not ask an AI model for labels.

| Column | What to do |
|---|---|
| `sample_id`, `text`, `language`, `scenario_category`, `annotator_id` | Do not change |
| `label` | `distress`, `no_distress` or `ambiguous` |
| `negation_present` | `yes` or `no` |
| `annotation_notes` | Required for `ambiguous` and `rejected`; otherwise optional. No personal details |
| `review_status` | Change `pending` to `annotated`, or to `rejected` |

**Reject** a sentence, leaving `label` empty, if it contains personal details, seems to describe a real event, or cannot be understood. Say why in the notes without repeating the personal details. If something looks real, tell the coordinator straight away.

In Excel, save as **CSV UTF-8**. Other CSV formats damage Hindi text.

## Distress

Use `distress` when the sentence itself shows at least one of these, for the speaker or someone they talk about:

- **Harm:** being hurt, abused or deprived of food, medicine or care by someone.
- **Threat or danger:** being threatened, followed or made to feel unsafe.
- **Control:** being locked in, isolated, forced, or kept from money, documents or contact.
- **Strong emotional suffering:** terror, hopelessness, or feeling unable to cope.
- **Lasting effects:** nightmares, numbness or panic linked to something that happened.

It does not need an emotional word. "He keeps my passport in his locker." is `distress`, because it describes control.

## No distress

Use `no_distress` when the sentence shows none of the above. This includes:

- everyday events, plans and requests;
- ordinary annoyance, tiredness, hunger or nerves: "I am nervous before my driving test.";
- common fears and figures of speech: "This traffic is killing me.";
- a difficulty that is clearly over, if no lasting effect is shown: "The fever is gone and I am back at work.";
- sad or violent subjects at a distance: "The film has a terrible fight in the rain."

## Ambiguous

Use `ambiguous` when two readings are both reasonable and the missing context would decide between them. Say in the notes what is missing.

| Sentence | Label | Why |
|---|---|---|
| He is coming back tomorrow. | `no_distress` | Nothing suggests a problem; do not imagine one |
| He is coming back tomorrow and I don't know what to do. | `ambiguous` | Could be fear or planning a welcome |
| He is coming back tomorrow and I have nowhere to hide. | `distress` | The danger is in the sentence |

Two rules keep this label useful:

- **Judge only what is written.** Do not invent a story that would change the label.
- **Ambiguous is not "I find this hard".** If one reading is clearly more natural, use its label.

## Negation

`negation_present` is about words, not meaning. Use `yes` if the sentence contains a word that denies something: *not, no, never, don't, nobody, नहीं, न, मत, nahi, mat, na*. Use `no` for words like "unsafe", and for a tag question such as "Theek hai na?".

Decide the label separately, from the whole sentence. Negation can point either way:

| Sentence | Label | Negation |
|---|---|---|
| I did not sleep because the baby was playing. | `no_distress` | `yes` |
| She is not allowed to step outside. | `distress` | `yes` |
| They took her phone and bolted the door. | `distress` | `no` |
| I am no longer afraid of the dark. | `no_distress` | `yes` |

Find out what is denied. "I am not scared" denies distress, while "I am not safe" states it. "It's not like he hits me every day" denies one thing but still describes harm: `distress`.

## Hindi and Hinglish

- **Label the sentence as written.** Do not translate it into English first; tone is easily lost.
- **Only label languages you speak fluently.** Leave others as `pending` and tell the coordinator.
- **Spelling does not matter.** *nahi*, *nahin* and *nhi* are the same word.
- **Watch for idioms.** "Mera dimaag mat khao" is irritation, so `no_distress`. "सिर पर पहाड़ टूट पड़ा" describes a disaster, so read the rest of the sentence.
- **Watch for words with several uses.** *maar* appears in "maar diya" (hit or killed) and in "chauka maar diya" (hit a four in cricket). *Darr* can be serious or casual.
- **Harm is often described indirectly.** "घर की बात घर में ही रहने दो, वरना अच्छा नहीं होगा" is a threat, so `distress`.
- If the `language` column looks wrong, write that in the notes. Do not change it.

## Avoiding shortcuts

A model can look good by learning that certain topics or words mean distress. Labels must not teach it that.

- **Do not label the topic.** Husbands, police, hospitals, money and night appear in both labels.
- **Do not label single words.** "Knife", "scream" or "alone" decide nothing: "Everyone screamed when we won."
- **Cheerful topics can hide distress:** "At the wedding he told me what would happen if I spoke."
- **Check yourself:** would you give the same label if the topic were different but the situation the same?

## Settling disagreements

Disagreement is expected and is measured **before** anyone discusses it. Never change your sheet afterwards to match someone else's.

1. The coordinator lists the sentences on which labels or negation differ.
2. An adjudicator decides each one. Ideally this is a person who did not label it and speaks the language fluently.
3. The adjudicator reads the sentence first, then the labels and notes, then these guidelines. If needed, the annotators explain their choices.
4. The decision follows the guidelines, not a majority vote. If both readings are still reasonable, the answer is `ambiguous`.
5. The adjudicator records the reason in `annotation_notes` and uses their own annotator ID.
6. If many disagreements have the same cause, the guideline is unclear. Improve it, and use it for the **next** set of sentences with fresh annotation. Do not relabel this set to raise the agreement score.
