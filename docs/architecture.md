# Architecture

This describes the code as it is. For the original goals, including parts not built, see [requirements.md](requirements.md).

## Overview

```mermaid
flowchart TD
    User([Operator, reviewer<br/>or administrator]) <--> UI[React frontend]
    UI <-->|JSON over HTTP,<br/>session cookie| Access[Origin, sign-in<br/>and role checks]
    Access <--> API[FastAPI routes]

    API <--> Services
    subgraph Services[Application services]
        Accounts[Accounts and<br/>activity log]
        Cases[Case management<br/>and human review]
        Assess[Assessment<br/>original sample endpoints]
        Quest[Questionnaire]
        Trans[Transcription]
        Stats[Analytics]
        Del[Deletion]
        Predict[Experimental<br/>models]
    end

    Cases --> Explain
    Assess --> Indicators
    Quest --> Emotion
    Trans --> Speech
    Trans --> Sound
    Trans --> Quality
    Predict --> Baseline
    Predict <-->|one JSON line<br/>per request| Muril

    subgraph Engine[AI engine]
        Explain[Explainability<br/>evidence and uncertainty]
        Indicators[Indicator detection<br/>spelling, negation, context]
        Language[Language detection]
        Emotion[Emotion-word lists]
        Speech[Speech to text<br/>local Whisper model]
        Sound[Audio measurements]
        Quality[Transcript quality checks]
        Explain --> Indicators
        Explain --> Language
        Explain --> Emotion
    end

    subgraph ML[ml/ : optional]
        Baseline[TF-IDF model<br/>in the backend process]
        Muril[MuRIL worker<br/>separate process and environment]
    end

    Accounts & Cases & Trans & Stats & Del <--> Crypto[Encryption layer]
    Crypto <--> DB[(SQLite<br/>encrypted text)]
```

- **The AI engine never touches the database.** It returns a result, and the service decides whether to store it.
- **The questionnaire, assessment and model services store nothing,** so they have no line to the database.
- **The trained models have no line to the AI engine.** Their answers cannot change an indicator, a count or a review.

Everything runs on one computer. The app's only outside connection is the one-time speech model download. The optional `/docs` page also loads its scripts from a public CDN.

## Design choices

| Choice | Reason | Cost |
|---|---|---|
| Rules instead of a trained text model | Every match can be explained exactly, and no suitable labelled data was available | Misses meaning that is not in the phrase lists |
| Speech model on the local machine | Recordings never leave the computer | Large download; slow without a GPU |
| Encrypt single columns, not the whole file | Uses a standard library and still allows filtering and counting | Dates, IDs and statuses stay readable |
| Corrections stored beside AI output | The original result can always be compared with the human decision | More records per case |
| SQLite | No server to install | One computer, few users |
| Sessions in the database, not signed tokens | Signing out or deactivating an account works at once | One small query per request |
| MuRIL in its own process | PyTorch and the speech model need conflicting NVIDIA libraries, and a crash cannot stop the app | First answer takes a few seconds |
| Plain files for experiment tracking | Reviewable in Git, nothing to run | No web interface beyond the Model Evaluation page |

## Layers

| Layer | Location | Responsibility |
|---|---|---|
| Pages | `frontend/src/pages/` | One file per screen |
| API client | `frontend/src/api.js` | All requests, error messages and the `useApi` loading hook |
| Sign-in state | `frontend/src/auth.jsx` | Who is signed in, and which pages a role may open |
| Routes | `backend/app/api/routes/` | `auth.py`: accounts and activity. `models.py`: experimental models. `assessment.py`: check-in and original sample endpoints. `workspace.py`: everything else |
| Services | `backend/app/services/` | Workflow rules, queries and calls to the AI engine |
| Security | `backend/app/security/` | Encryption, password hashing, sessions and role checks |
| Startup | `backend/app/database/` | Connection, backups, migrations and sample cases |
| Schemas | `backend/app/schemas/` | Request and response validation |
| Models | `backend/app/models/` | Database tables |
| AI engine | `ai_engine/` | Text rules and speech processing; knows nothing about HTTP or the database |
| Experiments | `ml/` | Data, training, calibration, evaluation and reports of the trained models |

## Database

| Table | Contents |
|---|---|
| `users` | Username, display name, role, password hash, active or not. Accounts are deactivated, never deleted, so the history keeps its names |
| `user_sessions` | Signed-in browsers: a hash of each session token and its expiry |
| `cases` | Fictional text and who submitted it. A constraint allows only `data_label = 'synthetic'` |
| `assessments` | Each analysis run, with its engine version. Never updated |
| `reviews` | One per case: status, reviewer, human conclusion, support options |
| `review_notes` | Reviewer notes with their author |
| `indicator_corrections` | One reviewer decision per indicator, with its author |
| `transcriptions` | Transcripts the user chose to save, with the correction stored separately |
| `audio_runs` | Outcome, language, length, processing time and quality level of each transcription, without its words. Used for analytics |
| `audit_events` | Who did what and when, without case text or notes. Also keeps the ID of each deleted case |
| `encryption_state` | One encrypted value that shows whether the key fits |

Text columns are encrypted by `backend/app/security/encryption.py` when written and decrypted when read. See [security-and-privacy.md](security-and-privacy.md#encryption).

`backend/app/database/init_db.py` runs at startup. It makes a verified backup, applies Alembic migrations in one transaction, checks the encryption key, adds missing sample cases and applies the retention limit if one is set. A database from an earlier version keeps its rows. To add a migration after changing a model:

```powershell
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini revision --autogenerate -m "describe the change"
```

All times are stored and filtered in UTC; the interface shows local time.

## Roles

| Action | Operator | Reviewer | Administrator |
|---|---|---|---|
| Read cases | Samples and own cases | All | All |
| Analyze text, ask the models, see model evaluation | Yes | Yes | Yes |
| Add cases, transcribe audio | Yes | No | Yes |
| Review, correct indicators, add notes, conclude | No | Yes | Yes |
| Delete a case | Own, until its review starts | No | Any |
| Manage accounts, read the full activity log | No | No | Yes |

The server checks every row; the interface only hides what a role cannot use. A hidden case answers “not found”, so its existence is not revealed. The support page and the privacy notice need no account.

## Review workflow

```mermaid
sequenceDiagram
    actor O as Operator
    participant S as Sahaara
    actor R as Reviewer
    O->>S: Fictional text or corrected transcript
    S-->>O: Evidence and uncertainty
    O->>S: Save as case
    R->>S: Start review
    S-->>R: Text, evidence, matches set aside
    R->>S: Agree or disagree with each indicator
    R->>S: Notes and written conclusion
    S-->>O: Outcome and reviewer's name
    Note over S: Every step is added to the history
```

The software never moves a case from one stage to the next. These are the stages a person can choose:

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
| Analyzing text, or asking the models | Nothing |
| Saving text as a case, or reviewing it | Case, analysis, review and history |
| Transcribing audio | The transcript, only if the user ticks Save. Outcome, language, length and time for the statistics. Never the audio |
| Signing in | A hash of the session token and, in the browser, an `HttpOnly` cookie |
