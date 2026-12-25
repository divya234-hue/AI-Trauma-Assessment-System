# Ethical guidelines

## Purpose and scope

This project is an academic prototype that explores how AI could assist trained helpline professionals. It is not a clinical product, an official service, or affiliated with any government body.

These are principles for anyone using or changing the project. The notes marked **In the app** say how the current version applies them.

The prototype may organize information and list support options for a human professional to consider. It must not replace professional judgment or established helpline procedures.

## No diagnosis or proof

- The system must never diagnose trauma, depression, suicidal ideation, or any other condition.
- Text indicators, sentiment, pitch, pauses, crying, speech rate, and other audio features are uncertain signals. They cannot prove a person's condition, experiences, truthfulness, or safety.
- Outputs must describe possible indicators and show the supporting evidence and uncertainty. They must not present model output as fact.

**In the app:** each indicator is shown with its sentence and the reasons for uncertainty. The rules show no confidence percentage, because they do not produce one. The optional experimental models do show a probability. It describes the wording of one sentence compared with synthetic examples, appears separately from the rules, and is never proof of trauma or abuse.

## No risk score

- The system must not assign a severity, risk, or priority level to a person.
- Any future score would need evaluation by qualified mental-health professionals before real-world use.

**In the app:** the only number is a count of how many of eight indicator types matched. Self-harm wording is a ninth type that is never counted. The original plan called this an experimental Stress Vulnerability Index (SVI), and the code still uses that name. The Low, Moderate, High, and Critical labels in that plan were deliberately not built.

## Human review and urgent help

- A trained human professional must review every assessment before any action is considered.
- The AI must never decide whether someone is safe, make legal or medical decisions, contact police, or take action on a person's behalf.
- Support options such as counselling, legal aid, medical assistance, police, witness protection, or emergency support are for a professional to choose.
- Urgent help must never wait for an AI result. Professionals must follow applicable helpline procedures and use their judgment.

**In the app:** when self-harm wording matches, even if a rule set it aside as negated, the result says first that a person must read the text now and links 112, Tele MANAS and the Support Resources page. It describes the words only: no score, count, risk level or method details are shown. The case gets a **Read now** badge and comes first in the Human Review queue until the review is completed. The flag is worked out from the encrypted result each time and is not stored. Operators submit cases and reviewers judge them, and a review cannot be completed without a written human conclusion. Reviewers can disagree with any indicator, and the original result stays visible beside their decision. The analysis does not suggest support options; the reviewer selects them.

## Data restrictions

- Use only fictional or synthetic cases and recordings created for this academic project.
- Clearly label synthetic data as synthetic wherever it is stored, processed, displayed, or described.
- Never enter, upload, store, or test with real victim data or real victim recordings.
- Do not use this prototype to make decisions about real people.

## Interface and communication

- Show that results are uncertain, experimental, and awaiting human review.
- Use neutral, non-stigmatizing language. Do not frighten, shame, or label a person based on a model output.
- Present the evidence behind each indicator so a reviewer can check, correct, or reject it.

## Security and accountability

- Keep credentials, passwords, API keys, and `.env` files out of source control.
- Limit access to project data and keep the prototype local.
- Record human review and changes without storing real victim information.
- Stop using the prototype if it is being applied outside its synthetic-data academic scope.

**In the app:** saved text is encrypted. Everyone signs in, and the history records who did what and when. See [Security and privacy](security-and-privacy.md).

## Limitations

This prototype has not been clinically validated and is not approved for deployment in a real helpline. Its outputs may be incomplete, incorrect, or biased. No accuracy or safety claim should be made without appropriate testing, qualified review, and evidence.
