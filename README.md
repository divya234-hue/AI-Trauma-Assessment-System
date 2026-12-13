
# AI Trauma Assessment System

An academic, local-first support prototype. It is not a clinical diagnostic
system, does not determine anyone's safety, and must not be used to make
decisions about real people. Use synthetic examples only.

## Phase 1 implementation

- Bilingual (English/Hindi) present-focused wellbeing questions.
- Optional follow-up prompts are selected only from the user's answers; they
  do not ask for details of traumatic events.
- Results show the self-reported response behind each observation. The
  response-completeness percentage is not model confidence or a clinical score.
- A transparent keyword heuristic surfaces possible English/Hindi emotional
  language cues. It is not a trained sentiment model and may miss context,
  dialect, spelling, and negation.
- Questionnaire consent is required. Answers and optional reflection text are
  processed for the request only and are not written to the database.
- Local Whisper transcription can be invoked for the two bundled synthetic
  English/Hindi audio examples. Arbitrary audio uploads are not accepted.
- Existing fixed synthetic-case assessment APIs remain available.

The React source directory currently contains no application files; this phase
adds working backend APIs, not a frontend interface.

## Run locally

From the project root on Windows, with dependencies installed from
`backend/requirements.txt`:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload
```

Open the local API explorer at `http://127.0.0.1:8000/docs`. The first
transcription request may require the local Whisper model to be available.
Speech transcription is local and can be inaccurate; review and correct it.

Run the backend tests from the project root:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s backend\tests -v
```

## Phase 1 API

All routes are under `/api/v1/assessments`:

| Method and path | Purpose |
|---|---|
| `GET /questionnaire?language=en` | Get English prompts; use `language=hi` for Hindi. |
| `POST /questionnaire/follow-ups` | Get optional questions based on submitted answers. |
| `POST /questionnaire/assess` | Return self-reported observations, lexical cues, limitations, and response completeness. Requires `"consent_to_process": true`. |
| `POST /transcriptions/synthetic` | Transcribe a bundled sample using `audio_id` set to `synthetic_whisper_smoke_test.wav` or `synthetic_hindi_whisper_smoke_test.wav`. |
| `GET /synthetic-cases` | List the existing synthetic case identifiers. |
| `GET /{case_id}` | Retrieve the existing experimental indicator count for a synthetic case. |

Example questionnaire request:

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

Questionnaire `responses` use values from 0 to 4. Reflection is optional and
limited to 500 characters. The API does not store questionnaire answers or
reflection text. For this academic prototype, submit only synthetic
demonstration content; do not enter real personal or trauma information.

## Limitations

- The questionnaire and keyword cues are unvalidated and do not diagnose
  trauma, PTSD, or any other condition.
- An empty result or a high response-completeness percentage is not evidence
  that someone is well or that an assessment is accurate.
- Human support should be sought directly when needed; never wait for an AI
  result in an urgent situation.
- The backend currently has no React UI, authentication, user dashboard,
  professional workflow, or production deployment configuration.
