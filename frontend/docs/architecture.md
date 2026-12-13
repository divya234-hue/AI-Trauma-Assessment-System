# System Architecture

## 1. Architecture goals

- Keep the prototype local-first, modular, and free to run with open-source components.
- Separate the React interface, FastAPI application, AI-engine logic, and SQLite persistence.
- Use only fictional or synthetic case data.
- Make AI outputs explainable and uncertain; require a trained human professional to review every assessment.
- Keep this an academic support and triage prototype, not a clinical diagnostic tool or real-helpline deployment.

## 2. System context and data flow

```mermaid
flowchart LR
    Operator[Operator or Reviewer]
    UI[React interface]
    API[FastAPI application]
    Services[Backend services]
    NLP[Local text preprocessing and indicator detection]
    Speech[Local speech-to-text and audio features]
    Assess[Experimental SVI, explanation, and support suggestions]
    DB[(Local SQLite database)]
    Reviewer[Trained human review]

    Operator --> UI
    UI -->|Local API request| API
    API --> Services
    Services -->|Text input| NLP
    Services -->|Synthetic audio input| Speech
    NLP --> Assess
    Speech -->|Transcription and uncertain features| Assess
    Assess --> Services
    Services --> DB
    Services -->|Evidence, uncertainty, review status| API
    API --> UI
    UI --> Reviewer
    Reviewer -->|Review, correction, or rejection| UI
    UI -->|Human review update| API
    API --> Services
    Services --> DB
```

All processing is intended to remain on the local machine. The diagram does not represent an external API, cloud model, or automated contact with any service.

## 3. Processing flow

### Text assessment

1. The current backend exposes fixed fictional text examples through the synthetic-case routes; it does not accept arbitrary case text.
2. The FastAPI route calls the backend service and transparent indicator detector.
3. The existing experimental indicator count is returned with matched evidence and limitations. It assigns no risk category.

### Questionnaire

1. The API returns optional English or Hindi present-focused questions.
2. The caller must submit explicit processing consent and only synthetic demonstration answers.
3. Optional follow-up questions are selected from the person's numerical answers. The questionnaire does not ask for event details.
4. The API reports only specific self-reported observations, optional bilingual keyword cues, and the percentage of questions answered.
5. Questionnaire answers and reflection text are processed for the request only; they are not saved to SQLite. Response completeness is not model confidence.

### Audio assessment

1. The API accepts only the two bundled synthetic English/Hindi sample recordings; it does not accept arbitrary uploads.
2. The backend validates the selected sample and passes it to local speech processing.
3. Local speech-to-text produces a transcription for operator review and correction. Processing failures must be shown clearly.
4. Local audio-feature extraction may report duration, pauses, speech rate, and pitch as uncertain observations only.
5. The corrected text may proceed through the text-assessment flow. Assessment output still requires human review.

Audio features, sentiment, and transcription output cannot prove a person's condition, experiences, truthfulness, or safety. Urgent help must never wait for processing.

## 4. Text flowchart

```text
Fictional/synthetic text or audio
                 |
                 v
       React interface (operator)
                 |
                 v
        FastAPI request validation
           /                 \
          v                   v
  Text processing       Local audio processing
  and indicators        transcription/features
          \                   /
           v                 v
       Experimental assessment and explanation
       (evidence + uncertainty + review priority)
                 |
                 v
       Local SQLite persistence and API response
                 |
                 v
       Human review, correction, or rejection
                 |
                 v
       Human professional decides any next step
```

The AI does not diagnose, determine safety, make legal or medical decisions, contact police, or initiate a support pathway.

## Phase 1 API routes

All routes are under `/api/v1/assessments`:

| Method and path | Behavior |
|---|---|
| `GET /questionnaire?language=en` | Return localized core questions (`en` or `hi`). |
| `POST /questionnaire/follow-ups` | Return conditional, optional follow-up prompts. |
| `POST /questionnaire/assess` | Return self-reported observations, heuristic language cues, completeness, and limitations; requires explicit consent. |
| `POST /transcriptions/synthetic` | Transcribe one of the bundled synthetic audio samples locally. |
| `GET /synthetic-cases` and `GET /{case_id}` | Preserve the original fixed synthetic-case API. |

The frontend source directory is currently empty. These routes therefore
provide backend functionality but are not yet connected to a React UI.

## 5. Component and folder responsibilities

The following describes the locked project tree. It does not authorize adding or renaming folders.

### `backend/`

- `backend/requirements.txt`: Python dependencies required by the backend, added only when needed.
- `backend/.env.example`: names and examples for local configuration only; never put real credentials here.
- `backend/app/main.py`: creates the FastAPI application and registers route modules.
- `backend/app/config.py`: reads and validates application configuration.
- `backend/app/api/dependencies.py`: shared request dependencies, such as database access and current-user lookup.
- `backend/app/api/routes/auth.py`: authentication endpoints.
- `backend/app/api/routes/cases.py`: case creation and retrieval endpoints.
- `backend/app/api/routes/audio.py`: audio submission and transcription endpoints.
- `backend/app/api/routes/assessment.py`: text or audio assessment endpoints.
- `backend/app/api/routes/review.py`: human review endpoints.
- `backend/app/api/routes/dashboard.py`: dashboard and aggregate analytics endpoints.
- `backend/app/core/security.py`: password hashing and token-related security helpers.
- `backend/app/core/permissions.py`: role and permission checks.
- `backend/app/models/user.py`: user database model.
- `backend/app/models/case.py`: case database model.
- `backend/app/models/assessment.py`: assessment model and the related Transcription, Indicator, and Recommendation tables.
- `backend/app/models/review.py`: human Review and AuditLog tables.
- `backend/app/schemas/user.py`: user request and response schemas.
- `backend/app/schemas/case.py`: case request and response schemas.
- `backend/app/schemas/assessment.py`: assessment request and response schemas.
- `backend/app/services/case_service.py`: case-related application logic.
- `backend/app/services/audio_service.py`: audio validation and local speech-processing coordination.
- `backend/app/services/assessment_service.py`: coordination between backend routes and AI-engine assessment functions.
- `backend/app/database/connection.py`: local SQLite and SQLAlchemy connection setup.
- `backend/app/database/init_db.py`: database initialization.
- `backend/tests/`: all backend tests.

### `ai_engine/`

- `ai_engine/nlp/text_preprocessing.py`: text normalization and preprocessing.
- `ai_engine/nlp/indicator_detection.py`: transparent indicator detection with supporting evidence.
- `ai_engine/nlp/text_classifier.py`: optional later classifier; must be evaluated honestly against the transparent baseline.
- `ai_engine/speech/speech_to_text.py`: local speech-to-text integration and failure handling.
- `ai_engine/speech/audio_features.py`: local extraction of audio observations and their limitations.
- `ai_engine/assessment/svi_calculator.py`: experimental SVI calculation with documented inputs.
- `ai_engine/assessment/risk_classifier.py`: experimental review-priority categories; not a clinical risk or safety decision.
- `ai_engine/assessment/explanation.py`: evidence, uncertainty, and explanation generation.
- `ai_engine/recommendation/support_recommendation.py`: support options for a trained professional to consider; no automatic action.
- `ai_engine/models/`: local model files or model-related assets, if required. Only appropriately licensed assets may be used; do not store real recordings.

### `frontend/`

- `frontend/package.json`: frontend dependencies and scripts.
- `frontend/public/`: static public assets.
- `frontend/src/main.jsx`: frontend entry point.
- `frontend/src/App.jsx`: application routes and top-level layout.
- `frontend/src/components/`: reusable interface components.
- `frontend/src/pages/Login.jsx`: login page.
- `frontend/src/pages/Dashboard.jsx`: dashboard, analytics, and planned user-management interface.
- `frontend/src/pages/NewCase.jsx`: fictional case input page.
- `frontend/src/pages/CaseDetails.jsx`: case information and processing status.
- `frontend/src/pages/Assessment.jsx`: evidence, uncertainty, experimental review priority, and suggested support options.
- `frontend/src/pages/Review.jsx`: human review and correction interface.
- `frontend/src/services/api.js`: calls to the local backend API.
- `frontend/src/context/`: shared frontend state and context.
- `frontend/src/hooks/`: reusable frontend hooks.

Every assessment view must make uncertainty and human-review status visible and must use non-stigmatizing language.

### `data/`

- `data/synthetic/`: fictional examples, clearly labelled synthetic.
- `data/processed/`: derived artifacts made only from synthetic data.
- `data/README.md`: data provenance, synthetic-data disclaimer, and handling guidance.

Never place real victim data or recordings in either directory.

### `docs/`, `scripts/`, and root files

- `docs/ethical_guidelines.md`: safety, privacy, and human-oversight rules.
- `docs/requirements.md`: functional and non-functional requirements.
- `docs/architecture.md`: this architecture and data-flow description.
- `scripts/create_sample_data.py`: creates labelled fictional or synthetic sample data.
- `.gitignore`: excludes virtual environments, local databases, secrets, and other local-only files.
- `README.md`: setup, usage, limitations, and project overview.
- `LICENSE`: project license.

## 6. Database design

The first database is a local SQLite database accessed through SQLAlchemy. The following tables are planned; these relationships describe application data, not clinical facts.

| Table | Primary key | Foreign keys | Purpose |
|---|---|---|---|
| `users` | `id` | None | Local prototype accounts, role, and password hash. Never store plaintext passwords. |
| `cases` | `id` | `created_by_user_id` → `users.id` | Fictional or synthetic case record and its synthetic-data label. |
| `assessments` | `id` | `case_id` → `cases.id` | Experimental assessment output, explanation, uncertainty, and review-priority category. |
| `transcriptions` | `id` | `assessment_id` → `assessments.id` | Local transcription text, status, and operator corrections. |
| `indicators` | `id` | `assessment_id` → `assessments.id` | Detected indicator, supporting evidence, and related uncertainty. |
| `recommendations` | `id` | `assessment_id` → `assessments.id` | Suggested support options for human consideration, not automatically executed actions. |
| `reviews` | `id` | `assessment_id` → `assessments.id`; `reviewer_user_id` → `users.id` | Human review status, reviewer notes, and corrections or disposition. |
| `audit_logs` | `id` | `actor_user_id` → `users.id`; optional `case_id` → `cases.id` | Relevant user actions and changes for accountability. |

### Relationship summary

- One user may create many cases.
- One case may have multiple assessments.
- One assessment may have multiple transcriptions, indicators, and recommendations.
- One assessment may have multiple human review records over time.
- One user may perform many reviews and create many audit-log entries.
- A case may be referenced by multiple audit-log entries; an audit entry may omit `case_id` when it is not case-specific.

Foreign-key enforcement and deletion behavior must be configured deliberately when the database layer is implemented. No real-person records are in scope.

## 7. Local deployment boundary

For the academic prototype, the React development server, FastAPI application, model inference, and SQLite database run on the student's local machine. The application must not send case content to paid APIs, cloud inference services, or cloud hosting. This architecture is not a production deployment design for a government helpline.

## 8. Ethical and technical limitations

- SVI thresholds are experimental and not clinically validated.
- No score or category determines diagnosis, immediate safety, or required intervention.
- Speech features and text indicators are uncertain signals, not proof.
- Model and dependency licenses must be checked before use.
- Performance, latency, and evaluation results must be measured and reported honestly; this document makes no accuracy or real-time guarantee.
- Human review is mandatory, and urgent help must never wait for AI.
