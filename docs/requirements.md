# Project Requirements

> These are the original goals, not a description of the finished app. Login and roles (FR-15) are not built, and the risk categories in FR-09 are deliberately left out. See [architecture.md](architecture.md) for what exists.

## 1. Purpose

Build a zero-cost, local-first academic prototype that helps trained helpline professionals organize fictional case information and review possible support pathways. It is not a clinical diagnostic tool and is not intended for deployment in a real helpline.

## 2. Users

- **Administrator:** manages prototype users and reviews system activity.
- **Operator:** enters fictional case text or audio and reviews transcription output.
- **Reviewer:** examines evidence, uncertainty, experimental review priority, and suggested support options; records a human review.

Role-based access is a planned application feature. These role names do not imply authority to make automated clinical, legal, or safety decisions.

## 3. Scope and constraints

- Process fictional or synthetic cases only. All synthetic examples and generated outputs must be clearly labelled synthetic.
- Use local, open-source components and free tools. No paid APIs, cloud inference, or cloud hosting.
- Keep inference local. Any selected model and dependency licenses must be checked before use.
- Develop the backend with Python 3.12, FastAPI, and SQLite initially; develop the frontend with React.
- The prototype may assist a professional's review, but a human remains responsible for decisions and actions.
- “Real-time” means analysis is initiated during the operator's workflow. No latency or throughput guarantee is made until measured on the target local environment.

## 4. Functional requirements

### Case input and processing

- **FR-01 Synthetic cases:** The system must accept and display fictional or synthetic case text, labelled as synthetic.
- **FR-02 Text input:** An operator must be able to submit case text for analysis.
- **FR-03 Audio input:** An operator must be able to submit a fictional or synthetic audio recording for local speech-to-text processing.
- **FR-04 Transcription review:** The system must display the transcription and allow the operator to correct it before or during assessment. Transcription uncertainty or failure must be visible; the system must not silently treat a failed transcription as valid text.
- **FR-05 Language support:** The prototype should support Hindi and English transcription first. Hinglish handling may be explored and must be described honestly.

### Indicators and assessment

- **FR-06 Explainable indicators:** The system must detect configured text indicators such as fear, distress, threat, isolation, helplessness, and an urgent request. It must show the evidence text for each detected indicator.
- **FR-07 Speech features:** For audio, the system may calculate duration, pauses, speech rate, and pitch using local processing. These features must be described as uncertain observations and must never be treated as proof of a condition.
- **FR-08 Experimental SVI:** The system may calculate an experimental Stress Vulnerability Index (SVI) from documented inputs. Its formula and assumptions must be inspectable.
- **FR-09 Review priority:** The system may show Low, Moderate, High, or Critical as experimental review-priority categories. These categories are not diagnoses, clinical risk determinations, or decisions about a person's safety.
- **FR-10 Explanation and uncertainty:** Each assessment must show supporting evidence, limitations, and uncertainty. Missing, invalid, or low-confidence input must not be presented as a confident result.
- **FR-11 Support suggestions:** The system may present counselling, legal aid, medical assistance, police intervention, witness protection, or emergency support as options for a trained professional to consider. It must not choose, contact, or initiate any service automatically.

### Human review and application features

- **FR-12 Human review:** An assessment must visibly require human review. A reviewer must be able to record a review outcome and correct or reject AI-generated indicators or suggestions.
- **FR-13 Case records:** The prototype should store fictional case inputs, transcription, indicators, assessment explanation, suggestions, and review status in a local SQLite database.
- **FR-14 Dashboard:** The dashboard should summarize prototype activity and assessment categories using synthetic data only. It must not imply clinical prevalence or real-world performance.
- **FR-15 Authentication and roles:** The application should support Administrator, Operator, and Reviewer accounts with role-appropriate access.
- **FR-16 Audit trail:** The application should record relevant user review actions and changes without storing real victim information.
- **FR-17 Error feedback:** Empty input, unsupported audio, transcription failure, and processing errors must be reported clearly so an operator can correct the input or seek human help.

## 5. Non-functional requirements

- **NFR-01 Local operation:** Case processing and storage must remain local for this prototype; no case data may be sent to a third-party API or cloud service.
- **NFR-02 Privacy:** Only synthetic data may be used. Credentials, passwords, API keys, `.env` files, and real recordings must not be committed to version control.
- **NFR-03 Safety:** The system must never diagnose trauma, depression, or suicidal ideation; decide whether a person is safe; make legal or medical decisions; contact police; or delay urgent help while waiting for AI.
- **NFR-04 Human oversight:** AI output is advisory only. A trained professional must review it, and urgent help must never wait for an AI result.
- **NFR-05 Explainability:** Indicator evidence and documented SVI assumptions must be available to reviewers.
- **NFR-06 Usability:** The interface must use neutral, non-stigmatizing language and display uncertainty, synthetic-data status, and human-review status.
- **NFR-07 Maintainability:** Backend, frontend, and AI-engine responsibilities must remain separated in the agreed project structure.
- **NFR-08 Honest evaluation:** Precision, recall, F1, confusion matrices, latency, and other performance results may be reported only after they have been measured and documented. No accuracy or safety claims may be invented.

## 6. Out of scope

- Clinical diagnosis, treatment, or clinical decision support.
- Automated decisions about safety, legal action, medical care, police contact, or witness protection.
- Automated contact with a helpline caller, police, emergency services, or any support provider.
- Training on or testing with real victim data or recordings.
- Paid APIs, cloud inference, and public deployment.
- Claims of clinical validation, production readiness, or guaranteed real-time performance.

## 7. Acceptance criteria

The academic prototype is acceptable for demonstration when:

1. Synthetic text and audio inputs are clearly labelled as synthetic.
2. Audio transcription is performed locally and can be reviewed or corrected by an operator.
3. Text indicators show their supporting evidence.
4. Any SVI and review-priority output is labelled experimental and is accompanied by uncertainty and an explanation.
5. Every assessment visibly requires human review.
6. Suggested support pathways remain options for a trained professional; the system takes no action on them.
7. Error cases such as empty text and failed transcription are surfaced clearly.
8. The documentation, interface, and code consistently state the ethical limitations in this requirements document and `ethical_guidelines.md`.
9. Reported evaluation metrics are based only on actual test results using clearly labelled synthetic data.
