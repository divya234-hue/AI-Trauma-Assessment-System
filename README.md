# AI Trauma Assessment System

An academic, local-first AI-assisted support prototype for exploring wellbeing responses, potential distress indicators, and human-reviewed support pathways.

> **Important:** This is an academic prototype, not a clinical diagnostic system. It does not determine anyone's safety, diagnose PTSD or any other condition, or make decisions about real people. Use synthetic examples only.

---

## Project Overview

The AI Trauma Assessment System explores how Artificial Intelligence, Natural Language Processing, and speech processing can assist in organizing wellbeing-related information for human review.

The system currently includes:

- A bilingual English/Hindi wellbeing questionnaire.
- Answer-based optional follow-up questions.
- Explainable keyword-based emotional language cues.
- Local audio transcription for bundled synthetic examples.
- Existing synthetic-case assessment APIs.
- A React dashboard prototype.
- A Human Review interface for organizing synthetic cases.

The project is designed as an academic prototype in the context of the National Helpline Against Atrocities (14566).

---

# Phase 1 — Backend Implementation

## 1. Bilingual Wellbeing Questionnaire

- Supports English and Hindi questions.
- Focuses on present wellbeing rather than asking for traumatic-event details.
- Includes optional follow-up prompts selected only from the user's submitted answers.
- Requires consent before questionnaire processing.
- Accepts response values from 0 to 4.
- Supports optional reflection text limited to 500 characters.

## 2. Explainable NLP Indicators

A transparent keyword-based heuristic identifies possible English/Hindi emotional language cues.

Important limitations:

- It is not a trained sentiment analysis model.
- It may miss context, dialect, spelling variations, and negation.
- Its output represents possible language cues, not a psychological diagnosis.

## 3. Response-Based Observations

- Results show the self-reported response behind each observation.
- Response-completeness percentage indicates how many questions were answered.
- Response completeness is not model confidence or a clinical score.
- Questionnaire answers and optional reflection text are processed for the request only and are not written to the database.

## 4. Local Audio Transcription

Local Whisper transcription can be invoked for two bundled synthetic audio examples:

- `synthetic_whisper_smoke_test.wav`
- `synthetic_hindi_whisper_smoke_test.wav`

Features:

- Local speech-to-text processing.
- English and Hindi synthetic audio examples.
- Arbitrary audio uploads are not accepted.

Speech transcription can be inaccurate. Transcripts should be reviewed and corrected.

## 5. Existing Synthetic-Case APIs

The original fixed synthetic-case assessment APIs remain available.

These APIs provide access to existing synthetic case identifiers and experimental indicator information.

---

# Phase 2 — Dashboard & Human Review Prototype

The project is being extended with a React-based dashboard to provide a visual interface for exploring synthetic cases and organizing human review.

## 1. Dashboard Overview

The dashboard provides a central interface containing:

- Assessment statistics.
- System information.
- Backend connection status.
- Recent synthetic cases.
- Quick navigation actions.

## 2. Case Explorer

A dedicated interface for exploring synthetic assessment cases.

Features:

- Displays available synthetic cases.
- Search functionality.
- Case information overview.
- Case selection for further review.

## 3. Human Review Module

A dedicated interface for human reviewers to examine synthetic cases and organize review information.

Features:

- Pending cases.
- In Review cases.
- Reviewed cases.
- Individual case details.
- Review status management.
- Reviewer notes.
- Support pathway selection.
- Review activity history.

### Review Statuses

| Status | Description |
|---|---|
| Pending | Case is waiting for review. |
| In Review | Case is currently being reviewed. |
| Reviewed | Review has been marked as completed. |

## 4. Support Pathway Selection

The Human Review interface provides options to organize possible support pathways:

- Counselling support.
- Legal assistance.
- Medical assistance.
- Police intervention.
- Witness protection.
- Emergency support.

These are organizational options in the prototype, not automated recommendations or decisions.

## 5. Local Review Data

The current Human Review prototype uses browser `localStorage` to retain:

- Review status.
- Reviewer notes.
- Selected support pathways.
- Review activity information.

**Implementation limitations:**

- Review data is not currently stored in the backend database.
- Browser localStorage is not secure or tamper-proof.
- Multi-user authentication is not implemented.
- Role-based reviewer access is not implemented.
- Persistent server-side audit logging is not implemented.

## 6. Dashboard Navigation

| Section | Purpose |
|---|---|
| Overview | Dashboard summary and system information |
| Case Explorer | Search and explore synthetic cases |
| AI Analysis | Planned analysis interface |
| Human Review | Review synthetic cases and record review information |
| Analytics | Planned analytics interface |
| Settings | Planned configuration interface |

---

# Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python, JavaScript |
| Backend Framework | FastAPI |
| Frontend Framework | React.js |
| Frontend Build Tool | Vite |
| Styling | CSS |
| API Communication | Axios |
| NLP | Keyword-based heuristic |
| Speech-to-Text | Faster-Whisper |
| Database | SQLite |
| Local Review Storage | Browser localStorage |
| API Documentation | FastAPI Swagger UI |
| Development Tools | VS Code, Git, GitHub |

---

# Project Structure

```text
AI-Trauma-Assessment-System/
│
├── ai_engine/
│   ├── nlp/
│   └── speech/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── routes/
│   │   ├── schemas/
│   │   ├── services/
│   │   └── main.py
│   │
│   ├── tests/
│   ├── requirements.txt
│   └── trauma_assessment.db
│
├── frontend/
│   └── app/
│       ├── src/
│       │   ├── components/
│       │   │   ├── Dashboard.jsx
│       │   │   └── Dashboard.css
│       │   ├── App.jsx
│       │   ├── App.css
│       │   ├── index.css
│       │   └── main.jsx
│       │
│       └── package.json
│
├── data/
├── scripts/
├── .gitignore
└── README.md
```

*The project structure may evolve during development.*

---

# Installation and Setup

## Prerequisites

- Python 3.12
- Node.js and npm
- Git
- VS Code

## 1. Clone the Repository

```powershell
git clone https://github.com/divya234-hue/AI-Trauma-Assessment-System.git
```

Navigate into the project:

```powershell
cd AI-Trauma-Assessment-System
```

## 2. Backend Setup

Create a virtual environment:

```powershell
python -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
pip install -r backend/requirements.txt
```

Start the backend server:

```powershell
python -m uvicorn backend.app.main:app --reload
```

Backend URL:

```text
http://127.0.0.1:8000
```

API documentation:

```text
http://127.0.0.1:8000/docs
```

## 3. Frontend Setup

Open another terminal from the project root:

```powershell
cd frontend/app
```

Install frontend dependencies:

```powershell
npm install
```

Start the development server:

```powershell
npm run dev
```

Open the local URL displayed in the terminal.

---

# Phase 1 API Reference

All questionnaire and assessment routes are under:

```text
/api/v1/assessments
```

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/questionnaire?language=en` | Get English questionnaire prompts |
| GET | `/questionnaire?language=hi` | Get Hindi questionnaire prompts |
| POST | `/questionnaire/follow-ups` | Generate optional answer-based follow-up questions |
| POST | `/questionnaire/assess` | Process questionnaire responses and return observations |
| POST | `/transcriptions/synthetic` | Transcribe a bundled synthetic audio example |
| GET | `/synthetic-cases` | List existing synthetic case identifiers |
| GET | `/{case_id}` | Retrieve experimental indicator information for a synthetic case |

## Example Questionnaire Request

```json
{
  "consent_to_process": true,
  "language": "en",
  "responses": {
    "distress_today": 2,
    "daily_impact": 3,
    "support_access": 1,
    "coping_confidence": 2
  },
  "reflection": "Synthetic example: I feel worried today."
}
```

Questionnaire responses accept values from 0 to 4.

Reflection is optional and limited to 500 characters.

The API does not store questionnaire answers or reflection text.

Use only synthetic demonstration content.

---

# Testing

Run backend tests from the project root:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s backend\tests -v
```

---

# Responsible AI, Privacy & Safety

This project follows a human-centered and privacy-conscious approach.

- Uses fictional or synthetic examples for development and testing.
- Does not claim to diagnose trauma, PTSD, or any other condition.
- Does not determine anyone's safety.
- Does not replace trained professionals or emergency services.
- Presents automated outputs as possible indicators rather than facts.
- Requires human judgment for any support-related interpretation.
- Does not store questionnaire responses or reflection text in the database.
- Does not accept arbitrary audio uploads in the current transcription API.

**Never enter real survivors' personal information, sensitive details, or trauma narratives into this prototype.**

An empty result or a high response-completeness percentage does not establish that someone is well or that an assessment is accurate.

When urgent support is needed, seek appropriate human assistance directly. Never wait for an AI result.

---

# Current Development Status

| Module | Status |
|---|---|
| Bilingual English/Hindi Questionnaire | Implemented |
| Answer-Based Follow-up Questions | Implemented |
| Questionnaire Consent | Implemented |
| Keyword-Based NLP Indicators | Implemented |
| Self-Reported Observations | Implemented |
| Response Completeness | Implemented |
| Local Synthetic Audio Transcription | Implemented |
| Existing Synthetic-Case APIs | Available |
| React Dashboard | Prototype |
| Dashboard Overview | Prototype |
| Case Explorer | Prototype |
| Human Review Interface | Prototype |
| Review Status Management | Browser localStorage prototype |
| Reviewer Notes | Browser localStorage prototype |
| Support Pathway Selection | Browser localStorage prototype |
| Analytics | Planned |
| Authentication | Planned |
| Role-Based Access Control | Planned |
| Persistent Review Database | Planned |
| Secure Audit Logging | Planned |

---

# Future Scope

Potential future improvements include:

- Improved multilingual NLP support.
- More robust and explainable language-indicator analysis.
- Evaluation of NLP components using appropriate synthetic datasets.
- Improved speech-feature extraction.
- Secure reviewer authentication.
- Role-based access control.
- Persistent server-side review records.
- Secure audit logging.
- Improved dashboard analytics.
- Better accessibility and usability.
- Systematic evaluation of accuracy, limitations, and uncertainty.

Any future evaluation involving real human data would require appropriate consent, ethical safeguards, and privacy protections.

---

# Project Objective

The objective of this project is to explore how explainable AI, NLP, and speech processing can assist in organizing wellbeing-related information and support human review.

The system emphasizes:

- Responsible AI.
- Privacy-conscious processing.
- Explainability.
- Human oversight.
- Transparent limitations.
- Synthetic-data-based experimentation.

---

## Author

**Divya Bharti**

B.Tech — Artificial Intelligence & Data Science

GitHub: [divya234-hue](https://github.com/divya234-hue)

---

**Project Type:** Academic AI/ML Prototype

<<<<<<< HEAD
**Development Status:** In Progress
=======
**Development Status:** In Progress
>>>>>>> 387063f5f3205dfc0f736779a2ae7264e13a6b10
