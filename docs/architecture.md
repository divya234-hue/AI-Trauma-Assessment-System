# Architecture

This describes the code as it is. For the original goals, including parts not built, see [requirements.md](requirements.md).

## Overview

```mermaid
flowchart TD
    User([User or reviewer]) <--> UI[React frontend]
    UI <-->|JSON over HTTP| API[FastAPI routes]

    API <--> Services
    subgraph Services[Application services]
        Cases[Case management<br/>and human review]
        Assess[Assessment<br/>original sample endpoints]
        Quest[Questionnaire]
        Trans[Transcription]
        Stats[Analytics]
        Del[Deletion]
    end

    Cases --> Explain
    Assess --> Indicators
    Quest --> Emotion
    Trans --> Speech
    Trans --> Sound

    subgraph Engine[AI engine]
        Explain[Explainability<br/>evidence and uncertainty]
        Indicators[Indicator detection]
        Language[Language detection]
        Emotion[Emotion-word lists]
        Speech[Speech to text<br/>local Whisper model]
        Sound[Audio measurements]
        Explain --> Indicators
        Explain --> Language
        Explain --> Emotion
    end

    Cases & Trans & Stats & Del <--> Crypto[Encryption layer]
    Crypto <--> DB[(SQLite<br/>encrypted text)]
```

- **The AI engine never touches the database.** It returns a result, and the service decides whether to store it.
- **The questionnaire and assessment services store nothing,** so they have no line to the database.

Everything runs on one computer. The app's only outside connection is the one-time speech model download. The optional `/docs` page also loads its scripts from a public CDN.

## Design choices

| Choice | Reason | Cost |
|---|---|---|
| Rules instead of a trained text model | Every match can be explained exactly, and no suitable labelled data was available | Misses meaning that is not in the phrase lists |
| Speech model on the local machine | Recordings never leave the computer | Large download; slow without a GPU |
| Encrypt single columns, not the whole file | Uses a standard library and still allows filtering and counting | Dates, IDs and statuses stay readable |
| Corrections stored beside AI output | The original result can always be compared with the human decision | More records per case |
| SQLite | No server to install | One computer, one user |

## Layers

| Layer | Location | Responsibility |
|---|---|---|
| Pages | `frontend/src/pages/` | One file per screen |
| API client | `frontend/src/api.js` | All requests, error messages and the `useApi` loading hook |
| Routes | `backend/app/api/routes/` | `assessment.py`: check-in and original sample endpoints. `workspace.py`: everything else |
| Services | `backend/app/services/` | Workflow rules, queries and calls to the AI engine |
| Security | `backend/app/security/encryption.py` | Keys, encryption and decryption |
| Startup | `backend/app/database/` | Connection, backups, migrations and sample cases |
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

| Stage | What the reviewer can do |
|---|---|
| `pending` | Read the case, run the analysis, add notes, start the review |
| `in_review` | Also confirm, reject or add indicators, choose support options and write a conclusion |
| `further_review` | Flagged for a second look; reopen it to continue |
| `reviewed` | Finished; can be reopened |

Conclusions and corrections can be edited only while a case is in review. Completing a review needs a written human conclusion. AI output never changes a status.

## Support resource workflow

```mermaid
flowchart LR
    Review[Reviewer reads<br/>text and evidence] --> Choose[Reviewer chooses<br/>support options]
    Choose --> Save[(Saved with<br/>the review)]
    Choose --> Page[Support Resources page]
    Checkin[Wellbeing check-in] --> Page
    Page --> Person([A person decides<br/>whether to call])
```

The analysis never selects or ranks a support option, and the app never contacts a service. The contacts are a fixed list in `frontend/src/supportResources.js`, so the page works even when the backend is down. [Support resource verification](support-resource-verification.md) records the official source for each one.

## What is stored

| Action | Stored |
|---|---|
| Wellbeing check-in | Nothing |
| Analyzing text | Nothing |
| Saving text as a case, or reviewing it | Case, analysis, review and history |
| Transcribing audio | The transcript, only if the user ticks Save. Never the audio |
