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
| Audio Transcription | Upload a fictional recording or use a bundled sample; transcribed locally with Whisper; editable transcript; experimental sound measurements |
| Wellbeing Check-in | Optional questions in English and Hindi with consent, follow-ups and an answer review. Nothing is stored |
| Analytics | Charts of the app's own synthetic records with date filters and table views |
| Support Resources | Public Indian services, each linked to a government source |
| Settings | Language, light/dark theme, privacy and model information |

![Case review page](docs/screenshots/case-review.png)

![Analytics page](docs/screenshots/analytics.png)

## Technology

- **Backend:** Python 3.12, FastAPI, SQLAlchemy, Alembic, SQLite
- **AI engine:** keyword rules (no trained text model), faster-whisper `small`, librosa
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
scripts/           sample data and rule evaluation
```

## Installation

You need Python 3.12, Node.js 22.12 or later, and Git.

```powershell
git clone https://github.com/divya234-hue/AI-Trauma-Assessment-System.git
cd AI-Trauma-Assessment-System
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
cd frontend
npm install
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

On startup the backend creates or upgrades `data/processed/assessment.sqlite3` and adds any missing bundled cases. Existing records are kept. The first transcription downloads the speech model (about 460 MB).

## Configuration

Everything has a working default, and there are no secrets to set. Set these environment variables before starting a server if you need to:

| Variable | Used by | Default |
|---|---|---|
| `SAHAARA_DATABASE_PATH` | Backend | `data/processed/assessment.sqlite3` |
| `SAHAARA_FRONTEND_ORIGINS` | Backend | Ports 5173 and 4173 on `localhost` and `127.0.0.1` |
| `SAHAARA_LOG_LEVEL` | Backend | `INFO` |
| `VITE_API_URL` | Frontend | `http://127.0.0.1:8000` |

## Testing

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s backend/tests
.\.venv\Scripts\python.exe scripts/evaluate_indicators.py
cd frontend
npm test
npm run build
```

Backend tests use temporary databases and never touch your own.

## Documentation

- [Architecture](docs/architecture.md)
- [API](docs/api-documentation.md)
- [AI methodology](docs/ai-methodology.md)
- [Security and privacy](docs/security-and-privacy.md)
- [Ethical guidelines](docs/ethical_guidelines.md)
- [Original project requirements](docs/requirements.md)

## Limitations

- No login or roles. Anyone using the computer can read and change the data, and history entries do not say who made them.
- The database is not encrypted, and the app cannot delete records.
- Text analysis is keyword matching. It misses context, dialect and unusual spelling, and its accuracy on unseen text has not been measured.
- Hindi transcription with the `small` model makes frequent mistakes.
- Hindi covers the menu, check-in and support pages. Reviewer pages are in English, and the Hindi text has not been checked by a professional translator.

## Possible next steps

- Reviewer accounts and role-based access
- Record deletion, retention rules and encryption at rest
- Evaluation on a separate, expert-labelled synthetic dataset
- Professional review of the Hindi text

## Author

**Divya Bharti**, B.Tech — Artificial Intelligence & Data Science · [divya234-hue](https://github.com/divya234-hue)

Developed for academic purposes. Any real-world use would need professional oversight, validation, privacy safeguards and institutional approval.
