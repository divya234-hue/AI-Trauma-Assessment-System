# API documentation

Base URL: `http://127.0.0.1:8000`. Interactive documentation with full schemas is at `/docs` while the backend runs.

## Signing in

Log in with `POST /api/v1/auth/login`. The answer sets an `HttpOnly` cookie named `sahaara_session`, which the browser sends with every later request. Everything needs it except `/health`, `/auth/status`, `/auth/setup`, `/auth/login` and `/auth/logout`.

```powershell
$login = @{ username = "asha"; password = "fictional-pass-1" } | ConvertTo-Json
Invoke-RestMethod http://127.0.0.1:8000/api/v1/auth/login -Method Post -ContentType application/json -Body $login -SessionVariable session
Invoke-RestMethod http://127.0.0.1:8000/api/v1/cases -WebSession $session
```

The [role table](architecture.md#roles) shows who may do what.

## Endpoints

Paths below start with `/api/v1`, except `/health`.

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Process check |
| GET | `/auth/status` | Whether setup is needed, and who is signed in |
| POST | `/auth/setup` | Create the first administrator; only while there are no accounts |
| POST | `/auth/login`, `/auth/logout` | Start or end a session |
| GET | `/auth/me` | The signed-in account |
| POST | `/auth/password` | Change your own password; ends your other sessions |
| GET, POST | `/users` | List or create accounts (administrator) |
| PATCH | `/users/{user_id}` | Change name, role, password or active state (administrator) |
| GET | `/activity` | All recorded actions; `page`, `page_size` (administrator) |
| GET | `/models` | Saved evaluation results, and which experimental models can run |
| POST | `/models/predict` | Experimental prediction for each sentence; stores nothing |
| GET | `/system` | Database state, engine and model information, upload limits |
| GET | `/dashboard` | Counts, languages, indicators, recent cases and activity |
| GET | `/analytics` | Counts, daily trends, review activity and audio statistics; optional `date_from`, `date_to` |
| GET | `/cases` | List cases (parameters below) |
| POST | `/cases` | Save a fictional case; `run_analysis: true` also analyzes it |
| GET | `/cases/{case_id}` | Case, latest analysis, review and history |
| DELETE | `/cases/{case_id}` | Permanently delete a case and everything linked to it |
| POST | `/cases/{case_id}/assessments` | Run and store an analysis |
| PATCH | `/cases/{case_id}/review` | Change `status`, `conclusion` or `support_pathways`; see the [allowed stages](architecture.md#review-workflow) |
| POST | `/cases/{case_id}/review/notes` | Add a note |
| PUT | `/cases/{case_id}/review/corrections/{indicator}` | Confirm, reject or add an indicator |
| POST | `/analysis/text` | Analyze text without storing it |
| POST | `/transcriptions` | Transcribe an upload or bundled sample |
| GET | `/transcriptions` | Latest 50 saved transcripts that you may see |
| PATCH | `/transcriptions/{id}` | Save a corrected transcript |
| DELETE | `/transcriptions/{id}` | Permanently delete a saved transcript |
| GET | `/assessments/questionnaire` | Check-in questions; `language=en` or `hi` |
| POST | `/assessments/questionnaire/follow-ups` | Optional follow-up questions |
| POST | `/assessments/questionnaire/assess` | Check-in observations; stores nothing |
| GET | `/assessments/synthetic-cases` | Original list of bundled cases |
| GET | `/assessments/{case_id}` | Original indicator count for a bundled case |
| POST | `/assessments/transcriptions/synthetic` | Original bundled-sample transcription |

### `GET /cases` parameters

`search` (part of a case ID), `language`, `status`, `date_from`, `date_to`, `sort` (`case_id`, `created_at`, `language`, `status`), `order` (`asc`, `desc`), `page`, `page_size` (up to 100), `read_now_first` (`true` puts cases with the `read_now` flag first across all pages; the Human Review queue uses it). Dates are whole days in UTC.

Every case in a list, and a case's detail, has `read_now` and `self_harm_checked`. Both are worked out on each request from the latest encrypted analysis and are never stored. `read_now` is `true` when that analysis matched self-harm wording with any status and the review is not complete. `self_harm_checked` is `false` when the case has no analysis or its latest analysis is older than version 3.0.0.

## Examples

Check that the backend is running, from PowerShell:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

Analyze text:

```json
POST /api/v1/analysis/text
{
  "confirm_synthetic": true,
  "language": "auto",
  "text": "I am not afraid. Please help me."
}
```

Part of the response:

```json
{
  "evidence": [
    {"indicator": "fear", "phrase": "afraid", "start": 9, "end": 15, "status": "negated",
     "note": "A nearby negation probably reverses the meaning.", "sentence": "I am not afraid."},
    {"indicator": "urgent_request", "phrase": "please help", "start": 17, "end": 28, "status": "evidence",
     "note": "", "sentence": "Please help me."}
  ],
  "numeric_confidence": null,
  "human_review_required": true
}
```

`text[start:end]` is the matched text. Analyses saved before version 2.0.0 have no `start`, `end`, `status` or `note`.

Version 3.0.0 adds the indicators `physical_violence`, `confinement_control` and `self_harm_wording`. `self_harm_wording` is never part of `score`, so `maximum_possible_score` is 8; when it matches with any status, `summary` begins with "Self-harm wording was found." Analyses saved by earlier versions keep their own indicators and maximum. Version 3.1.0 adds the match status `unclear`, for a violence word with no person named.

`POST /models/predict` takes the same body. For every model it returns either `sentences` or a `reason` why the model cannot run:

```json
{
  "models": [
    {"id": "transformer", "title": "MuRIL", "reason": null, "sentences": [
      {"sentence": "…", "label": "uncertain", "probability": 0.71, "words": [{"word": "…", "effect": 0.32}], "explained": true}
    ]}
  ],
  "agreement": ["uncertain"],
  "sentences_not_checked": 0,
  "source": "trained_model",
  "experimental": true
}
```

Labels are `distress_wording`, `no_distress_wording`, `uncertain` and `not_recognized`. They describe the wording of one sentence, not a person. The values above only show the format.

Complete a review:

```json
PATCH /api/v1/cases/SYN-EN-001/review
{"status": "reviewed", "conclusion": "Discuss legal options.", "support_pathways": ["legal"]}
```

`POST /transcriptions` takes form data: `confirm_synthetic=true`, then either `file` or `sample_id`, and optionally `language` (`en`, `hi`, `hinglish`) and `save`. Files can be WAV, MP3, M4A, FLAC, OGG or WebM, up to 10 MB and 120 seconds. The result includes `quality` with a level and warnings, and marks doubtful passages with `uncertain`.

Deleting a case returns status 200 and what was removed:

```json
DELETE /api/v1/cases/SYN-EN-001
{"case_id": "SYN-EN-001", "removed": {"notes": 0, "corrections": 0, "reviews": 1, "analyses": 1, "history_entries": 1, "cases": 1}}
```

## Errors

Errors are JSON with a `detail` field: a sentence, or a list of `{type, loc, msg}` for invalid input. Submitted text is never repeated in an error.

| Code | Meaning |
|---|---|
| 400 | Request not addressed to `localhost` or `127.0.0.1` |
| 401 | Not signed in, session ended, or wrong username or password |
| 403 | Your role does not allow this, or the change was requested by a website that is not allowed |
| 404 | Not found, or not visible to you |
| 409 | Not allowed in the review's current status, username taken, or setup already done |
| 411 | Request without a declared size |
| 413 | Request or file too large |
| 422 | Invalid input or audio |
| 429 | Too many wrong passwords; `Retry-After` gives the seconds to wait |
| 500 | Unexpected error, or a stored record that cannot be decrypted |
| 503 | Speech model unavailable |
