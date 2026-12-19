# Sahaara

**AI-Assisted Trauma Support and Case Review Platform**

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)
![React 19](https://img.shields.io/badge/React-19-20232A?logo=react&logoColor=61DAFB)
![SQLite](https://img.shields.io/badge/SQLite-encrypted_text-003B57?logo=sqlite&logoColor=white)
![Whisper](https://img.shields.io/badge/Whisper-runs_locally-5B4BC4)
![Status](https://img.shields.io/badge/status-academic_prototype-orange)

Sahaara helps a human reviewer organize difficult case accounts written or spoken in English, Hindi and Hinglish. It points to phrases worth a second look, shows the exact sentence behind each one, and leaves every conclusion to a person. Everything runs on one computer, with no paid or cloud AI services.

> [!IMPORTANT]
> Sahaara is an academic prototype for **fictional data only**. It is not a clinical, diagnostic or emergency tool. It is inspired by India's National Helpline Against Atrocities (14566) but is **not affiliated with it or with any government body**. In immediate danger in India, call **112**.

![Overview page with case counts, recent cases and recent activity](docs/screenshots/overview.png)

**Contents:** [Why it exists](#why-it-exists) · [Features](#features) · [Screenshots](#screenshots) · [Technology](#technology) · [Architecture](#architecture) · [AI approach](#ai-approach) · [Privacy and security](#privacy-and-security) · [Getting started](#getting-started) · [Testing](#testing) · [Project structure](#project-structure) · [Limitations](#limitations) · [Documentation](#documentation)

## Why it exists

**The problem.** Helpline staff read and hear long, emotional accounts in several languages, and must record them consistently. Automated tools can speed this up, but they miss context and are easy to trust too much. In this setting, a confident wrong answer can do harm.

**The idea.** Treat AI output as a suggestion that has to prove itself. Show the evidence, say what is uncertain, and keep the human conclusion separate and final.

**Objectives**

- Make every AI observation traceable to the words that caused it.
- Support English, Hindi and Hinglish, in text and speech.
- Require a written human conclusion before any case is completed.
- Keep data on the local machine and encrypt saved text.
- State limitations openly, in the app as well as in the documentation.

## Features

| Area | What it does |
|---|---|
| **Overview** | Live counts, recent cases and activity, system health |
| **Case Explorer** | Search, filter, sort and page through fictional cases |
| **AI Analysis** | Finds listed phrases in English, Hindi or Hinglish text, with the source sentence, possible negation and reasons for uncertainty |
| **Human Review** | Review stages, indicator corrections, conclusion, support options, notes and history |
| **Audio Transcription** | Transcribes a fictional recording locally. The machine transcript stays next to your correction |
| **Wellbeing Check-in** | Optional questions in English and Hindi, with consent. Answers are not stored |
| **Analytics** | Charts of the app's own synthetic records, with date filters and table views |
| **Support Resources** | Public Indian services, each linked to an official source |
| **Privacy and deletion** | Plain-language privacy notice, and confirmed permanent deletion of cases and transcripts |
| **Settings** | Language, light or dark theme, model information |

## Screenshots

Taken from the running app with fictional data. Select one to enlarge it.

| AI Analysis: evidence and uncertainty | Human Review: corrections and conclusion |
|---|---|
| [![AI Analysis page](docs/screenshots/ai-analysis.png)](docs/screenshots/ai-analysis.png) | [![Case review page](docs/screenshots/case-review.png)](docs/screenshots/case-review.png) |
| **Audio Transcription: Hindi recording** | **Analytics** |
| [![Audio Transcription page](docs/screenshots/audio-transcription.png)](docs/screenshots/audio-transcription.png) | [![Analytics page](docs/screenshots/analytics.png)](docs/screenshots/analytics.png) |

<details>
<summary><strong>More: Case Explorer, Support Resources, Privacy notice</strong></summary>

![Case Explorer page](docs/screenshots/case-explorer.png)

![Support Resources page](docs/screenshots/support-resources.png)

![Privacy notice page](docs/screenshots/privacy-notice.png)

</details>

## Technology

| Layer | Tools |
|---|---|
| **Frontend** | React 19, Vite, React Router, Recharts, Axios, Lucide icons |
| **Backend** | Python 3.12, FastAPI, Pydantic, Uvicorn |
| **Data** | SQLite, SQLAlchemy, Alembic migrations |
| **Speech** | faster-whisper (`large-v3-turbo`), PyAV, librosa |
| **Text analysis** | Hand-written Python rules; the app uses no trained text model |
| **Security** | AES-256-GCM from the `cryptography` package |
| **Testing** | `unittest`, Vitest, Testing Library |

## Architecture

```mermaid
flowchart TD
    User([User or reviewer]) <--> UI[React frontend]
    UI <-->|JSON over HTTP| API[FastAPI backend]
    API <--> Services[Application services]
    Services <--> AI[AI engine<br/>text rules and local speech model]
    Services <--> Crypto[Encrypt on write,<br/>decrypt on read]
    Crypto <--> DB[(SQLite)]
```

The AI engine knows nothing about HTTP or the database, so it can be tested and replaced on its own. [Architecture](docs/architecture.md) shows every service, the review process, the support workflow and the reasons behind the main design choices.

### How a case moves through the app

1. **Enter** fictional text, or transcribe a fictional recording and correct the transcript.
2. **Analyze** it. The rules return matched phrases, their sentences and the reasons for uncertainty.
3. **Save** it as a case. The text is encrypted before it is stored.
4. **Review** it. A person confirms, rejects or adds indicators and chooses support options to discuss.
5. **Conclude.** The review cannot be completed without a written human conclusion.

## AI approach

| Task | Method | Trained for this project? |
|---|---|---|
| Indicators: fear, distress, threat, isolation, helplessness, urgent request | Phrase matching | No |
| Language identification | Script and common-word rules | No |
| Emotion-related words | Word lists that skip nearby negations | No |
| Speech to text | Whisper `large-v3-turbo`, used unchanged | No |
| Sound measurements: duration, pauses, pitch, speaking rate | Signal processing | Not applicable |

### Explainability

The rules are transparent by design, so explanations are exact and not added afterwards. Every result shows:

- the matched phrase and the sentence it came from;
- a warning when a negation is nearby, as in "I am **not** afraid";
- the reasons for uncertainty in words. There is no confidence percentage, because the rules do not produce a probability;
- the engine version, so a saved result can be traced to the rules that made it.

### What has been measured

**Transcription:** with the language selected, 3.4–7.3% of words were wrong across 120 computer-generated Hindi and Hinglish recordings. Real speech would be worse and has not been measured.

**Text rules:** accuracy on unseen text has not been measured. They are only checked against the 12 bundled examples they were written with.

### Separate experiment: a trained baseline

`ml/` holds a small text classifier (TF-IDF and Logistic Regression) trained on 600 synthetic sentences. **The app does not use it,** and it plays no part in any assessment. [ML baseline](docs/ml-baseline.md) explains how to train it, its results and its weaknesses.

[AI methodology](docs/ai-methodology.md) has the full results, test conditions and known weaknesses.

## Privacy and security

- Case text, analyses, conclusions, notes and transcripts are encrypted with AES-256-GCM.
- Audio, check-in answers and one-off analyses are not saved.
- The server answers only requests addressed to this computer, and refuses changes requested by other websites.
- Logs and error messages leave out submitted text.
- Backups are encrypted and made automatically before every database upgrade.

There is **no login**, and the encryption key is on the same computer as the data. [Security and privacy](docs/security-and-privacy.md) explains what this does and does not protect against.

## Getting started

You need **Python 3.12**, **Node.js 22.12 or later** and **Git**. The commands are for Windows PowerShell.

### 1. Set up the backend

```powershell
git clone https://github.com/divya234-hue/AI-Trauma-Assessment-System.git
cd AI-Trauma-Assessment-System
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
python scripts/manage_database.py generate-key
```

The last command writes an encryption key to `.env`, which Git ignores.

> [!WARNING]
> Keep a copy of the key somewhere safe. If it is lost, the saved data cannot be recovered by anyone.

Optional, for much faster transcription on an NVIDIA GPU (about 2 GB):

```powershell
pip install -r backend/requirements-gpu.txt
```

### 2. Set up the frontend

```powershell
cd frontend
npm install
```

### 3. Run the app

Use two terminals, both starting in the project folder.

```powershell
# Terminal 1: backend
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload
```

```powershell
# Terminal 2: frontend
cd frontend
npm run dev
```

Open <http://localhost:5173>. Interactive API documentation is at <http://127.0.0.1:8000/docs>.

The first transcription downloads the speech model (about 1.6 GB).

### Database

There is nothing to set up. When the backend starts, it creates or upgrades `data/processed/assessment.sqlite3` and adds the 12 bundled fictional cases. Existing records are kept.

```powershell
python scripts/manage_database.py status
python scripts/manage_database.py backup
```

Restoring backups and changing the key are covered in [Security and privacy](docs/security-and-privacy.md).

### Configuration

Only the encryption key is required. Backend settings can be environment variables or lines in `.env`; see [.env.example](.env.example).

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

## Testing

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s backend/tests
.\.venv\Scripts\python.exe scripts/evaluate_indicators.py
.\.venv\Scripts\python.exe -m unittest discover -s ml/tests
cd frontend
npm test
npm run build
```

Backend tests cover the API, text rules, audio handling, encryption, migrations, backups and deletion. They use temporary databases and a test key, never your own. Frontend tests cover the main pages, error messages and confirmation steps.

The `ml/tests` command needs the extra packages listed in [ML baseline](docs/ml-baseline.md#set-up).

Speech accuracy is measured separately with `scripts/evaluate_transcription.py`.

## Project structure

```text
AI-Trauma-Assessment-System/
├── ai_engine/            Analysis code, independent of the web app
│   ├── assessment/       Explained results, indicator count, check-in questions
│   ├── nlp/              Text cleanup, language, indicator and emotion-word rules
│   └── speech/           Audio decoding, transcription, sound measurements
├── backend/
│   ├── app/
│   │   ├── api/          Routes
│   │   ├── database/     Connection, startup, backups
│   │   ├── models/       Database tables
│   │   ├── schemas/      Request and response validation
│   │   ├── security/     Encryption
│   │   └── services/     Application logic
│   ├── migrations/       Database schema changes
│   └── tests/
├── data/synthetic/       Fictional cases and recordings
├── docs/                 Detailed documentation and screenshots
├── frontend/src/
│   ├── components/       Shared interface parts and charts
│   ├── pages/            One file per screen
│   └── test/
├── ml/                   Separate text classifier experiment, not used by the app
└── scripts/              Keys and backups, sample data, evaluations
```

Your own database and backups go in `data/processed/`, and downloaded speech models in `ai_engine/models/`. Git ignores both.

## Limitations

- **No login or roles.** Anyone using the computer can read and change the data, and history entries do not say who made them.
- **Text analysis is phrase matching.** It misses context, sarcasm, dialect and unusual spelling.
- **Transcription makes mistakes,** and has been measured only with computer-generated voices.
- **The Hindi text has not been checked by a fluent speaker.** Reviewer pages are in English only.
- **Encryption has limits.** Case IDs, dates and statuses are readable, and deleted records can remain in earlier backups.
- **Nothing has been clinically validated.**

## Possible next steps

- Reviewer accounts and role-based access
- Evaluation of the text rules on a separate, expert-labelled synthetic dataset
- Speech evaluation with consenting speakers reading fictional text
- Professional review of the Hindi text

## Ethics

The app never diagnoses, scores risk, decides whether someone is safe, or contacts anyone. A person makes every decision, and urgent help must never wait for an AI result. [Ethical guidelines](docs/ethical_guidelines.md) sets out the full principles.

## Documentation

| Document | Covers |
|---|---|
| [Architecture](docs/architecture.md) | Components, data flow, database and design choices |
| [API](docs/api-documentation.md) | Endpoints, examples and errors |
| [AI methodology](docs/ai-methodology.md) | Rules, speech pipeline, evaluation and weaknesses |
| [ML baseline](docs/ml-baseline.md) | Experimental text classifier: training, use, results and limits |
| [ML baseline version 2](docs/ml-baseline-v2.md) | Same classifier on dataset version 2, compared with the first |
| [Transformer experiment](docs/ml-transformer-experiment.md) | Multilingual transformer compared with the classifier |
| [ML dataset version 2](docs/ml-dataset-v2.md) | Synthetic sentences that reduce language shortcuts, and how they were split |
| [Security and privacy](docs/security-and-privacy.md) | Encryption, keys, backups, deletion |
| [Security audit](docs/security-audit.md) | Problems found, fixed and still open |
| [Ethical guidelines](docs/ethical_guidelines.md) | Principles and limits on use |
| [Support resource verification](docs/support-resource-verification.md) | Official source for each contact |
| [Hindi translation review](docs/translation-review.md) | Text awaiting a fluent reviewer |
| [Original requirements](docs/requirements.md) | Initial goals, including parts not built |
| [Contributing](CONTRIBUTING.md) | Setup checks, project rules and screenshots |

## Author and disclaimer

**Divya Bharti**, B.Tech in Artificial Intelligence & Data Science · [divya234-hue](https://github.com/divya234-hue)

Developed for academic purposes. Never enter a real person's information. Any real-world use would need professional oversight, clinical and technical validation, privacy safeguards and institutional approval.
