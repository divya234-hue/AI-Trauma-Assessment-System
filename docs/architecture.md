# Architecture

This describes the code as it is. For the original goals, including parts not built, see [requirements.md](requirements.md).

## Overview

```mermaid
flowchart LR
    UI[React app] -->|HTTP, JSON| API[FastAPI routes]
    API --> Services
    Services --> Rules[Text rules]
    Services --> Speech[Local speech model]
    Services --> DB[(SQLite)]
    Reviewer[Human reviewer] --> UI
```

Everything runs on one computer. The only outside connection is the one-time speech model download.

## Layers

| Layer | Location | Responsibility |
|---|---|---|
| Pages | `frontend/src/pages/` | One file per screen |
| API client | `frontend/src/api.js` | All requests, error messages and the `useApi` loading hook |
| Routes | `backend/app/api/routes/` | `assessment.py`: check-in and original sample endpoints. `workspace.py`: everything else |
| Services | `backend/app/services/` | Workflow rules, queries and calls to the AI engine |
| Schemas | `backend/app/schemas/` | Request and response validation |
| Models | `backend/app/models/case.py` | Database tables |
| AI engine | `ai_engine/` | Text rules and speech processing; knows nothing about HTTP or the database |

## Database

| Table | Contents |
|---|---|
| `cases` | Fictional text. A constraint allows only `data_label = 'synthetic'` |
| `assessments` | Each analysis run, with its engine version. Never updated |
| `reviews` | One per case: status, human conclusion, support options |
| `review_notes` | Reviewer notes |
| `indicator_corrections` | One reviewer decision per indicator |
| `transcriptions` | Transcripts the user chose to save, with the correction stored separately |
| `audit_events` | Actions and times, without case text or notes. Also keeps the ID of each deleted case |
| `encryption_state` | One encrypted value that shows whether the key fits |

Text columns are encrypted by `backend/app/security/encryption.py` when written and decrypted when read. See [security-and-privacy.md](security-and-privacy.md#encryption).

`backend/app/database/init_db.py` runs at startup. It makes a verified backup, applies Alembic migrations in one transaction, checks the encryption key, adds missing sample cases and applies the retention limit if one is set. A database from an earlier version keeps its rows. To add a migration after changing a model:

```powershell
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini revision --autogenerate -m "describe the change"
```

All times are stored and filtered in UTC; the interface shows local time.

## Review workflow

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> in_review
    in_review --> further_review
    in_review --> reviewed
    further_review --> in_review
    reviewed --> in_review
```

Conclusions and corrections can be edited only while a case is in review. Completing a review needs a written human conclusion. AI output never changes a status.

## What is stored

| Action | Stored |
|---|---|
| Wellbeing check-in | Nothing |
| Analyzing text | Nothing |
| Saving text as a case, or reviewing it | Case, analysis, review and history |
| Transcribing audio | The transcript, only if the user ticks Save. Never the audio |
