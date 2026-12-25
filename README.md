# Sahaara

**AI-Assisted Trauma Support and Case Review Platform**

[![CI](https://github.com/divya234-hue/AI-Trauma-Assessment-System/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/divya234-hue/AI-Trauma-Assessment-System/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)
![React 19](https://img.shields.io/badge/React-19-20232A?logo=react&logoColor=61DAFB)
![SQLite](https://img.shields.io/badge/SQLite-encrypted_text-003B57?logo=sqlite&logoColor=white)
![Whisper](https://img.shields.io/badge/Whisper-runs_locally-5B4BC4)
![Status](https://img.shields.io/badge/status-academic_research_prototype-orange)

Sahaara helps a human reviewer organize difficult case accounts written or spoken in English, Hindi and Hinglish. It points to phrases worth a second look, shows the exact sentence behind each one, and leaves every conclusion to a person. Everything runs on one computer, with no paid or cloud AI services.

> [!IMPORTANT]
> Sahaara is an academic research prototype for **fictional data only**. Its models are trained on synthetic sentences. It has not been clinically validated or officially deployed, and is not a clinical, diagnostic or emergency tool. It is inspired by India's National Helpline Against Atrocities (14566) but is **not affiliated with it or with any government body**. In immediate danger in India, call **112**.

![Overview page with case counts, recent cases and recent activity](docs/screenshots/overview.png)

**Contents:** [Why it exists](#why-it-exists) · [Features](#features) · [Screenshots](#screenshots) · [Technology](#technology) · [Architecture](#architecture) · [AI approach](#ai-approach) · [Privacy and security](#privacy-and-security) · [Getting started](#getting-started) · [Testing](#testing) · [Project structure](#project-structure) · [Limitations](#limitations) · [Documentation](#documentation) · [License](#license)

## Why it exists

**The problem.** Helpline staff read and hear long, emotional accounts in several languages, and must record them consistently. Automated tools can speed this up, but they miss context and are easy to trust too much. In this setting, a confident wrong answer can do harm.

**The idea.** Treat AI output as a suggestion that has to prove itself. Show the evidence, say what is uncertain, and keep the human conclusion separate and final.

**Objectives**

- Make every AI observation traceable to the words that caused it.
- Support English, Hindi and Hinglish, in text and speech.
- Require a written human conclusion before any case is completed, and record who wrote it.
- Keep data on the local machine and encrypt saved text.
- State limitations openly, in the app as well as in the documentation.

## Features

| Area | What it does |
|---|---|
| **Accounts and roles** | Local accounts for administrators, operators and reviewers. The server checks every action |
| **Overview** | Live counts, matched indicators, recent cases and activity, system health |
| **Case Explorer** | Search, filter, sort and page through fictional cases |
| **AI Analysis** | Marks listed phrases in English, Hindi or Hinglish text. Matches that are probably negated or everyday language are set aside, not hidden |
| **Experimental models** | Optional second opinion on each sentence from two trained models, with calibrated probability, “uncertain” label and influential words |
| **Human Review** | Review stages, agreeing or disagreeing with each indicator, conclusion, support options, notes and a history of who did what |
| **Audio Transcription** | Transcribes a fictional recording locally and warns about poor recordings and doubtful passages. The machine transcript stays next to your correction |
| **Wellbeing Check-in** | Optional questions in English and Hindi, with consent. Answers are not stored |
| **Analytics** | Charts of cases, indicators, review activity and audio processing, with date filters and table views |
| **Model Evaluation** | Saved test results of the experimental models: scores, languages, confusion matrices and calibration |
| **Support Resources** | Public Indian services, each linked to an official source |
| **Privacy and deletion** | Plain-language privacy notice, and confirmed permanent deletion of cases and transcripts |
| **Settings and Team** | Password, language, theme, system information; accounts and activity log for administrators |

## Screenshots

Taken from the running app with fictional data. Select one to enlarge it.

| AI Analysis: evidence and uncertainty | Human Review: corrections and conclusion |
|---|---|
| [![AI Analysis page](docs/screenshots/ai-analysis.png)](docs/screenshots/ai-analysis.png) | [![Case review page](docs/screenshots/case-review.png)](docs/screenshots/case-review.png) |
| **Audio Transcription: Hindi recording** | **Analytics** |
| [![Audio Transcription page](docs/screenshots/audio-transcription.png)](docs/screenshots/audio-transcription.png) | [![Analytics page](docs/screenshots/analytics.png)](docs/screenshots/analytics.png) |
| **Model Evaluation** | **Sign in** |
| [![Model Evaluation page](docs/screenshots/model-evaluation.png)](docs/screenshots/model-evaluation.png) | [![Sign-in page](docs/screenshots/sign-in.png)](docs/screenshots/sign-in.png) |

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
| **Text analysis** | Hand-written Python rules |
| **Experimental models** | scikit-learn (TF-IDF and Logistic Regression), PyTorch and Transformers (MuRIL); optional |
| **Security** | AES-256-GCM from the `cryptography` package, scrypt from Python for passwords |
| **Testing** | `unittest`, Vitest, Testing Library, Oxlint |

## Architecture

```mermaid
flowchart TD
    User([Operator, reviewer<br/>or administrator]) <--> UI[React frontend]
    UI <-->|JSON over HTTP,<br/>session cookie| API[FastAPI backend<br/>sign-in and role checks]
    API <--> Services[Application services]
    Services <--> AI[AI engine<br/>text rules and local speech model]
    Services <-.optional.-> Models[Experimental models<br/>TF-IDF and MuRIL]
    Services <--> Crypto[Encrypt on write,<br/>decrypt on read]
    Crypto <--> DB[(SQLite)]
```

The AI engine knows nothing about HTTP or the database, so it can be tested and replaced on its own. [Architecture](docs/architecture.md) shows every service, the review process, the support workflow and the reasons behind the main design choices.

### How a case moves through the app

1. An **operator** enters fictional text, or transcribes a fictional recording and corrects the transcript.
2. The **rules** return matched phrases, their sentences and the reasons for uncertainty.
3. The operator **saves** it as a case. The text is encrypted before it is stored.
4. A **reviewer** agrees or disagrees with each indicator, adds missed ones, writes notes and chooses support options to discuss.
5. The reviewer **concludes.** A review cannot be completed without a written human conclusion.

## AI approach

| Task | Method | Trained for this project? |
|---|---|---|
| Indicators: fear, distress, threat, isolation, helplessness, urgent request, physical violence, confinement and control, self-harm wording | Phrase matching with listed spelling variants, negation and context rules | No |
| Language identification | Script and common-word rules | No |
| Emotion-related words | Word lists that skip nearby negations | No |
| Speech to text | Whisper `large-v3-turbo`, used unchanged | No |
| Sound measurements: duration, pauses, pitch, speaking rate | Signal processing | Not applicable |
| Experimental sentence labels, on request only | TF-IDF and Logistic Regression; fine-tuned MuRIL | Yes, on synthetic sentences |

These outputs are never mixed: rule matches, model predictions and sound measurements are shown separately. Sound measurements do not reveal how a person feels.

### Explainability

The rules are transparent by design, so explanations are exact and not added afterwards. Every result shows:

- the matched words, marked in the original text;
- which matches were set aside and why, as in "I am **not** afraid" or "the **following** day";
- the reasons for uncertainty in words. There is no confidence percentage, because the rules do not produce a probability;
- the engine version, so a saved result can be traced to the rules that made it.

### What has been measured

**Transcription:** with the language selected, 3.4–7.3% of words were wrong across 120 computer-generated Hindi and Hinglish recordings. Real speech would be worse and has not been measured.

**Text rules:** they pass all 12 bundled examples and 42 of 42 spelling, negation and context cases, but both sets were written together with the rules. A separate set of 96 sentences (32 each in English, Hindi and Hinglish, half with no indicator) was frozen before the version 3.0.0 rules were written:

| Holdout, 96 sentences | Version 2.0.0 | Version 3.0.0 | Version 3.1.0 |
|---|---|---|---|
| Precision | 0.62 | 0.91 | 0.91 |
| Recall | 0.25 | 0.94 | 0.94 |
| Sentences exactly right | 49 | 88 | 88 |

Version 3.1.0 changes only how set-aside matches are labelled (a new *unclear* status), so its counted results are the same.

Weak spots on that set: *urgent request* (precision 0.50) and *helplessness* (0.50) still fire on everyday requests such as help with homework, and English is the weakest language (precision 0.83). **These numbers are optimistic.** The sentences are synthetic and were written by the same AI assistant that wrote the rules, so they share its style; no person has checked the labels. On the experimental-model training and validation sentences, the share of distress sentences with any indicator rose from 21% to 30% (164 of 555), so most distress wording is still not matched; 3% of non-distress sentences match (17 of 555). Details are in [AI methodology](docs/ai-methodology.md#holdout-set).

**Experimental models,** on 120 new synthetic sentences used once:

| Model | Accuracy (95% range) | Macro F1 | Accuracy when it did not say “uncertain” |
|---|---|---|---|
| TF-IDF + Logistic Regression | 0.792 (0.69–0.89) | 0.790 | 0.916, on 69% of sentences |
| MuRIL | 0.883 (0.81–0.95) | 0.883 | 0.904, on 96% of sentences |

Calibrating the probabilities did not clearly help on new sentences. All sentences were written by one AI assistant, so real text would be harder. [Calibration and model comparison](docs/ml-calibration.md) has the method and the full results.

### What the trained models are for

They are a research comparison. The app can show their answer for each sentence when someone asks, but stores nothing and never uses it for an indicator, a count, a review or a decision. Without the models, everything else works the same.

[AI methodology](docs/ai-methodology.md) has the speech results, test conditions and known weaknesses.

## Privacy and security

- Case text, analyses, conclusions, notes and transcripts are encrypted with AES-256-GCM.
- Everyone signs in. Passwords are stored only as salted scrypt hashes, and repeated wrong passwords are slowed down.
- Roles are checked on the server: operators see samples and their own cases, and cannot review.
- Audio, check-in answers, one-off analyses and model predictions are not saved.
- The server answers only requests addressed to this computer, and refuses changes requested by other websites.
- Logs and error messages leave out submitted text.
- Backups are encrypted and made automatically before every database upgrade.

The encryption key is on the same computer as the data, and the app uses plain HTTP on that computer. It is not ready for a network. [Security and privacy](docs/security-and-privacy.md) explains what is and is not protected.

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

**The first time,** the app asks you to create the administrator account. Use a test name and a password of at least 10 characters. Add operators and reviewers on the **Team** page. If the administrator password is lost, run `python scripts/manage_database.py reset-password <username>`.

The first transcription downloads the speech model (about 1.6 GB).

### Optional: the experimental models

```powershell
pip install -r backend/requirements-models.txt
```

The trained files are not in Git. [Calibration and model comparison](docs/ml-calibration.md#turning-the-models-on) explains how to create them. Until then, the app says that the models are not available.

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
| `SAHAARA_SESSION_HOURS` | Backend | `8`; then people sign in again |
| `SAHAARA_COOKIE_SECURE` | Backend | `0`; use `1` only with HTTPS |
| `SAHAARA_TEXT_MODELS` | Backend | `baseline_v2,transformer`; also one of them, or `off` |
| `SAHAARA_TRANSFORMER_PYTHON` | Backend | Python inside `.venv-ml` |
| `SAHAARA_SPEECH_MODEL` | Backend | `large-v3-turbo`; also `medium` or `small` (480 MB) |
| `SAHAARA_DATABASE_PATH` | Backend | `data/processed/assessment.sqlite3` |
| `SAHAARA_FRONTEND_ORIGINS` | Backend | Ports 5173 and 4173 on `localhost` and `127.0.0.1` |
| `SAHAARA_LOG_LEVEL` | Backend | `INFO` |
| `VITE_API_URL` | Frontend | Port 8000 on the host name of the page |

If you set `VITE_API_URL`, use the same host name as the page. A browser treats `localhost` and `127.0.0.1` as different sites and would not send the sign-in cookie.

## Testing

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s backend/tests
.\.venv\Scripts\python.exe scripts/evaluate_indicators.py
.\.venv\Scripts\python.exe -m unittest discover -s ml/tests
cd frontend
npm test
npm run lint
npm run build
```

[GitHub Actions](.github/workflows/ci.yml) runs the backend tests and the frontend tests, lint and build on every push and pull request to `main`. It does not run `ml/tests` or download any model.

Backend tests cover accounts, roles, the API, text rules, audio handling, models, encryption, migrations, backups and deletion. They use temporary databases and a test key, never your own. Frontend tests cover the main pages, error messages and confirmation steps.

The `ml/tests` command needs the extra packages listed in [ML baseline](docs/ml-baseline.md#set-up). It skips the transformer tests, which run in their own environment:

```powershell
$env:HF_HUB_OFFLINE = "1"
.\.venv-ml\Scripts\python.exe -m unittest discover -s ml/tests
```

Speech accuracy is measured separately with `scripts/evaluate_transcription.py`.

## Project structure

```text
AI-Trauma-Assessment-System/
├── ai_engine/            Analysis code, independent of the web app
│   ├── assessment/       Explained results, indicator count, check-in questions
│   ├── nlp/              Language, spelling, negation, indicator and emotion-word rules
│   └── speech/           Audio decoding, transcription, quality checks, sound measurements
├── backend/
│   ├── app/
│   │   ├── api/          Routes
│   │   ├── database/     Connection, startup, backups
│   │   ├── models/       Database tables
│   │   ├── schemas/      Request and response validation
│   │   ├── security/     Encryption, passwords, roles
│   │   └── services/     Application logic
│   ├── migrations/       Database schema changes
│   └── tests/
├── data/synthetic/       Fictional cases and recordings
├── docs/                 Detailed documentation and screenshots
├── frontend/src/
│   ├── components/       Shared interface parts and charts
│   ├── pages/            One file per screen
│   └── test/
├── ml/                   Experimental text models: data, training, evaluation, reports
└── scripts/              Keys and backups, sample data, evaluations
```

Your own database and backups go in `data/processed/`, and downloaded speech models in `ai_engine/models/`. Git ignores both.

## Limitations

- **Accounts suit one computer.** There is no HTTPS, two-factor sign-in or e-mail reset, and an administrator can review a case they entered themselves.
- **The rules are phrase matching.** They miss context, sarcasm, dialect and unlisted spelling. No match never means that someone is well.
- **Self-harm wording only calls a person.** When it matches, even if it looks negated, the result asks a person to read the text now and links the support contacts, and the case lists carry a **Read now** badge and come first in the Human Review queue until the review is complete. It is never counted or scored, and it is not a risk assessment. A case that was not analyzed, or was analyzed before version 3.0.0, is marked as not checked.
- **The trained models know only synthetic sentences** with one style of writing, and can be confidently wrong.
- **Transcription makes mistakes,** and has been measured only with computer-generated voices.
- **The Hindi text has not been checked by a fluent speaker.** Reviewer pages are in English only.
- **Encryption has limits.** Case IDs, dates and statuses are readable, and deleted records can remain in earlier backups.
- **Nothing has been clinically validated.**

## Possible next steps

- [External validation](docs/external-validation.md) with fictional sentences written and labelled by other people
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
| [Calibration and model comparison](docs/ml-calibration.md) | Uncertainty, final comparison, experiment tracking and use in the app |
| [ML dataset version 2](docs/ml-dataset-v2.md) | Synthetic sentences that reduce language shortcuts, and how they were split |
| [External validation](docs/external-validation.md) | Collecting and labelling fictional sentences from other people to test the transformer |
| [Security and privacy](docs/security-and-privacy.md) | Accounts, encryption, keys, backups, deletion |
| [Security audit](docs/security-audit.md) | Problems found, fixed and still open |
| [Ethical guidelines](docs/ethical_guidelines.md) | Principles and limits on use |
| [Support resource verification](docs/support-resource-verification.md) | Official source for each contact |
| [Hindi translation review](docs/translation-review.md) | Text awaiting a fluent reviewer |
| [Original requirements](docs/requirements.md) | Initial goals, including parts not built |
| [Contributing](CONTRIBUTING.md) | Setup checks, project rules and screenshots |

## License

Released under the [MIT License](LICENSE), © 2026 Divya Bharti. The license covers the code. It does not make the prototype fit for real cases; see the disclaimer below.

## Author and disclaimer

**Divya Bharti**, B.Tech in Artificial Intelligence & Data Science · [divya234-hue](https://github.com/divya234-hue)

Developed for academic purposes. Never enter a real person's information. Any real-world use would need professional oversight, clinical and technical validation, privacy safeguards and institutional approval.
