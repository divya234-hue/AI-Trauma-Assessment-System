# API documentation

Base URL: `http://127.0.0.1:8000`. Interactive documentation with full schemas is at `/docs` while the backend runs.

## Endpoints

Paths below start with `/api/v1`, except `/health`.

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Process check |
| GET | `/system` | Database state, engine and model information, upload limits |
| GET | `/dashboard` | Counts, recent cases and recent activity |
| GET | `/analytics` | Counts and daily trends; optional `date_from`, `date_to` |
| GET | `/cases` | List cases (parameters below) |
| POST | `/cases` | Save a fictional case |
| GET | `/cases/{case_id}` | Case, latest analysis, review and history |
| DELETE | `/cases/{case_id}` | Permanently delete a case and everything linked to it |
| POST | `/cases/{case_id}/assessments` | Run and store an analysis |
| PATCH | `/cases/{case_id}/review` | Change `status`, `conclusion` or `support_pathways`; see the [allowed stages](architecture.md#review-workflow) |
| POST | `/cases/{case_id}/review/notes` | Add a note |
| PUT | `/cases/{case_id}/review/corrections/{indicator}` | Confirm, reject or add an indicator |
| POST | `/analysis/text` | Analyze text without storing it |
| POST | `/transcriptions` | Transcribe an upload or bundled sample |
| GET | `/transcriptions` | Latest 50 saved transcripts |
| PATCH | `/transcriptions/{id}` | Save a corrected transcript |
| DELETE | `/transcriptions/{id}` | Permanently delete a saved transcript |
| GET | `/assessments/questionnaire` | Check-in questions; `language=en` or `hi` |
| POST | `/assessments/questionnaire/follow-ups` | Optional follow-up questions |
| POST | `/assessments/questionnaire/assess` | Check-in observations; stores nothing |
| GET | `/assessments/synthetic-cases` | Original list of bundled cases |
| GET | `/assessments/{case_id}` | Original indicator count for a bundled case |
| POST | `/assessments/transcriptions/synthetic` | Original bundled-sample transcription |

### `GET /cases` parameters

`search` (part of a case ID), `language`, `status`, `date_from`, `date_to`, `sort` (`case_id`, `created_at`, `language`, `status`), `order` (`asc`, `desc`), `page`, `page_size` (up to 100). Dates are whole days in UTC.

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
    {"indicator": "fear", "phrase": "afraid", "sentence": "I am not afraid.", "possibly_negated": true},
    {"indicator": "urgent_request", "phrase": "please help", "sentence": "Please help me.", "possibly_negated": false}
  ],
  "numeric_confidence": null,
  "human_review_required": true
}
```

Complete a review:

```json
PATCH /api/v1/cases/SYN-EN-001/review
{"status": "reviewed", "conclusion": "Discuss legal options.", "support_pathways": ["legal"]}
```

`POST /transcriptions` takes form data: `confirm_synthetic=true`, then either `file` or `sample_id`, and optionally `language` (`en`, `hi`, `hinglish`) and `save`. Files can be WAV, MP3, M4A, FLAC, OGG or WebM, up to 10 MB and 120 seconds.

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
| 403 | Change requested by a website that is not allowed |
| 404 | Case or transcript not found |
| 409 | Not allowed in the review's current status |
| 411 | Request without a declared size |
| 413 | Request or file too large |
| 422 | Invalid input or audio |
| 500 | Unexpected error, or a stored record that cannot be decrypted |
| 503 | Speech model unavailable |
