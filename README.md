# Sahaara – AI-Assisted Trauma Support and Case Review Platform

An academic, local-first prototype that shows how simple, explainable language rules can help a human reviewer organize case information. It is inspired by India's National Helpline Against Atrocities (14566) and is not connected to it.

> **Not a clinical or safety tool.** Sahaara does not diagnose anyone, assess risk, or decide whether a person is safe or may get help. Use fictional data only. In immediate danger in India, call **112**.

![Overview page](docs/screenshots/overview.png)

## The problem

Helpline staff read long, emotional accounts in several languages and must record them consistently. Automated tools can point at phrases worth a second look, but they miss context and are easy to over-trust. Sahaara explores one answer: show the exact evidence, state the uncertainty, and keep the human conclusion separate and final.

## Features

| Area | What it does |
|---|---|
| Overview | Live counts, recent cases and activity, system health |
| Case Explorer | Search, filter, sort and page through fictional cases |
| AI Analysis | English, Hindi and Hinglish text; matched phrases with their sentences, possible negation, uncertainty and limitations. Text can be saved as a case |
| Human Review | Status workflow, indicator corrections, conclusion, support options, notes and a stored history |
| Audio Transcription | Upload a fictional recording or use a bundled sample in English, Hindi or Hinglish; transcribed locally with Whisper; the machine transcript is kept beside your correction |
| Wellbeing Check-in | Optional questions in English and Hindi with consent, follow-ups and an answer review. Nothing is stored |
| Analytics | Charts of the app's own synthetic records with date filters and table views |
| Support Resources | Public Indian services, each linked to a government source |
| Deletion | Delete a case or transcript after a confirmation that lists what goes and what stays |
| Privacy notice | What is and is not stored, in English and Hindi |
| Settings | Language, light/dark theme and model information |

![Case review page](docs/screenshots/case-review.png)

![Analytics page](docs/screenshots/analytics.png)

## Technology

- **Backend:** Python 3.12, FastAPI, SQLAlchemy, Alembic, SQLite, AES-256-GCM encryption (`cryptography`)
- **AI engine:** keyword rules (no trained text model), faster-whisper `large-v3-turbo`, librosa
- **Frontend:** React, Vite, React Router, Recharts, Axios, Lucide icons

## Folder structure

```text
ai_engine/
  assessment/      analysis pipeline, indicator count, check-in questions
  nlp/             text cleanup, language, indicator and emotion-word rules
  speech/          audio decoding, transcription, sound measurements
backend/
  app/             FastAPI routes, services, schemas, models, database
  migrations/      Alembic schema migrations
  tests/
data/synthetic/    fictional cases and recordings
docs/              architecture, API, AI methodology, security, ethics
frontend/src/
  components/  pages/  test/
scripts/           keys and backups, sample data, evaluations
```

## Installation

You need Python 3.12, Node.js 22.12 or later, and Git.

```powershell
git clone https://github.com/divya234-hue/AI-Trauma-Assessment-System.git
cd AI-Trauma-Assessment-System
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
python scripts/manage_database.py generate-key
cd frontend
npm install
```

`generate-key` writes an encryption key to `.env`. **Keep a copy of it somewhere safe. If it is lost, the saved data cannot be recovered.**

Optional, for much faster transcription on an NVIDIA GPU (about 2 GB):

```powershell
pip install -r backend/requirements-gpu.txt
```

## Running

Use two terminals, both starting in the project root.

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload
```

```powershell
cd frontend
npm run dev
```

Open <http://localhost:5173>. API documentation is at <http://127.0.0.1:8000/docs>.

On startup the backend creates or upgrades `data/processed/assessment.sqlite3` and adds any missing bundled cases. It makes an encrypted backup before every upgrade and keeps existing records. The first transcription downloads the speech model (about 1.6 GB).

## Configuration

Only the encryption key is required. Backend settings can be environment variables or lines in `.env`; see `.env.example`.

| Variable | Used by | Default |
|---|---|---|
| `SAHAARA_ENCRYPTION_KEY` | Backend | None; created by `generate-key` |
| `SAHAARA_ENCRYPTION_PREVIOUS_KEYS` | Backend | Empty; filled in by `rotate-key` |
| `SAHAARA_RETENTION_DAYS` | Backend | `0` (keep records) |
| `SAHAARA_SPEECH_MODEL` | Backend | `large-v3-turbo`; also `medium` or `small` (480 MB) |
| `SAHAARA_DATABASE_PATH` | Backend | `data/processed/assessment.sqlite3` |
| `SAHAARA_FRONTEND_ORIGINS` | Backend | Ports 5173 and 4173 on `localhost` and `127.0.0.1` |
| `SAHAARA_LOG_LEVEL` | Backend | `INFO` |
| `VITE_API_URL` | Frontend | `http://127.0.0.1:8000` |

## Backups and keys

```powershell
python scripts/manage_database.py status
python scripts/manage_database.py backup
python scripts/manage_database.py restore <file name> --yes
python scripts/manage_database.py rotate-key
```

Stop the backend before `restore` and `rotate-key`. Details are in [Security and privacy](docs/security-and-privacy.md).

## Testing

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s backend/tests
.\.venv\Scripts\python.exe scripts/evaluate_indicators.py
cd frontend
npm test
npm run build
```

Backend tests use temporary databases and a test key, and never touch your own. Speech accuracy is measured separately with `scripts/evaluate_transcription.py`.

## Documentation

- [Architecture](docs/architecture.md)
- [API](docs/api-documentation.md)
- [AI methodology](docs/ai-methodology.md)
- [Security and privacy](docs/security-and-privacy.md)
- [Security audit](docs/security-audit.md)
- [Hindi translation review](docs/translation-review.md)
- [Support resource verification](docs/support-resource-verification.md)
- [Ethical guidelines](docs/ethical_guidelines.md)
- [Original project requirements](docs/requirements.md)

## Limitations

- No login or roles. Anyone using the computer can read and change the data, and history entries do not say who made them.
- Saved text is encrypted, but the key is on the same computer, and case IDs, dates and statuses are readable. Deleted records can remain in earlier backups.
- Text analysis is keyword matching. It misses context, dialect and unusual spelling, and its accuracy on unseen text has not been measured.
- Transcription makes mistakes. In a small test with computer-generated voices, 3–7% of Hindi and Hinglish words were wrong. Real speech will be worse, and was not measured.
- Hindi covers the menu, check-in, support and privacy pages. Reviewer pages are in English, and no fluent speaker has checked the Hindi text.

## Possible next steps

- Reviewer accounts and role-based access
- Speech evaluation with consenting speakers reading fictional text
- Evaluation on a separate, expert-labelled synthetic dataset
- Professional review of the Hindi text

## Author

**Divya Bharti**, B.Tech — Artificial Intelligence & Data Science · [divya234-hue](https://github.com/divya234-hue)

Developed for academic purposes. Any real-world use would need professional oversight, validation, privacy safeguards and institutional approval.
