# Ethical Guidelines

## Purpose and scope

This project is an academic AI-assisted support and triage prototype for trained helpline professionals. It is not a clinical diagnostic tool, an official service, or a clinical product.

The prototype may organize information and suggest support options for a human professional to consider. It must not replace professional judgment or established helpline procedures.

## No diagnosis or proof

- The system must never diagnose trauma, depression, suicidal ideation, or any other condition.
- Text indicators, sentiment, pitch, pauses, crying, speech rate, and other audio features are uncertain signals. They cannot prove a person's condition, experiences, truthfulness, or safety.
- Outputs must describe possible indicators and show the supporting evidence and uncertainty. They must not present model output as fact.

## Experimental Stress Vulnerability Index

- The Stress Vulnerability Index (SVI) is an experimental academic score, not a clinical measure.
- Its thresholds and review categories are not clinically validated. Qualified mental-health professionals would need to evaluate any proposed use before real-world use.
- A Low, Moderate, High, or Critical label is only an experimental review-priority label. It is not a diagnosis and must not be presented as a judgment about a person.
- The system must show that a human review is required and must not imply certainty.

## Human review and urgent help

- A trained human professional must review every assessment before any action is considered.
- The AI must never decide whether someone is safe, make legal or medical decisions, contact police, or take action on a person's behalf.
- The AI may suggest support pathways—such as counselling, legal aid, medical assistance, police intervention, witness protection, or emergency support—for a trained professional to consider.
- Urgent help must never wait for an AI result. Professionals must follow applicable helpline procedures and use their judgment.

## Data restrictions

- Use only fictional or synthetic cases and recordings created for this academic project.
- Clearly label synthetic data as synthetic wherever it is stored, processed, displayed, or described.
- Never enter, upload, store, or test with real victim data or real victim recordings.
- Do not use this prototype to make decisions about real people.

## Interface and communication

- Show that results are uncertain, experimental, and awaiting human review.
- Use neutral, non-stigmatizing language. Do not frighten, shame, or label a person based on a model output.
- Present the evidence behind each indicator so a reviewer can check, correct, or reject it.
- Do not display a review-priority category as a diagnosis or a determination of immediate safety.

## Security and accountability

- Keep credentials, passwords, API keys, and `.env` files out of source control.
- Limit access to project data and keep the prototype local.
- Record human review and changes where audit logging is available, without storing real victim information.
- Stop using the prototype if it is being applied outside its synthetic-data academic scope.

## Limitations

This prototype has not been clinically validated and is not approved for deployment in a real helpline. Its outputs may be incomplete, incorrect, or biased. No accuracy or safety claim should be made without appropriate testing, qualified review, and evidence.
