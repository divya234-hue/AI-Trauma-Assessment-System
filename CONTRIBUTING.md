# Contributing

Thank you for your interest in Sahaara. For anything larger than a small fix, please open an issue first.

## Before you start

Follow [Getting started](README.md#getting-started), then read the [ethical guidelines](docs/ethical_guidelines.md).

## Project rules

- **Use fictional data only,** in code, tests, issues and screenshots. Never use a real person's story or recording.
- **Never commit** `.env`, keys, databases or backups.
- **Do not add** diagnoses, risk levels or automatic decisions about a person.
- **Do not claim accuracy** that has not been measured. Describe how a number was obtained.
- **Every support contact needs an official source.** Record it in [support resource verification](docs/support-resource-verification.md).
- **Do not add** paid services or anything that sends case content off the computer.

## When you change

| What | Also do this |
|---|---|
| Keywords or analysis rules | Raise `ENGINE_VERSION` and run `scripts/evaluate_indicators.py` |
| A trained model | Use a new test set, then rebuild the [registry](docs/ml-calibration.md#tracking-experiments) |
| A database model | Add a migration; see [Architecture](docs/architecture.md#database) |
| Hindi text | Update the [translation review](docs/translation-review.md) |
| An endpoint | Update the [API documentation](docs/api-documentation.md) |

## Check your work

Run every command under [Testing](README.md#testing). Add a test for each bug you fix.

[Continuous integration](.github/workflows/ci.yml) runs on every push and pull request to `main`: the backend tests on Python 3.12, and the frontend tests, lint and build on Node 22. It needs no secrets and downloads no speech or ML models.

CI does **not** run `ml/tests`. They need the extra ML packages and, for the transformer, a separate environment and trained model files that are not in the repository. Run them yourself whenever you change anything under `ml/`.

## Updating the screenshots

Screenshots in `docs/screenshots/` must come from the running app and show fictional data only.

1. Stop the backend. Start it with a separate, empty database, so nothing of yours appears:

   ```powershell
   $env:SAHAARA_DATABASE_PATH = "data/processed/screenshots.sqlite3"
   .\.venv\Scripts\python.exe -m uvicorn backend.app.main:app
   ```

2. Start the frontend, create a fictional administrator, and open the app in a window 1280 pixels wide, in the light theme. In Chrome, press `F12`, then `Ctrl+Shift+M`, and set the width.
3. Analyze and review a few bundled cases so the pages are not empty.
4. In Chrome's developer tools, press `Ctrl+Shift+P` and choose **Capture screenshot**.
5. Check the image for personal details, then save it under the existing file name:

   | File | Page |
   |---|---|
   | `overview.png` | Overview |
   | `case-explorer.png` | Case Explorer |
   | `ai-analysis.png` | AI Analysis, with a result |
   | `case-review.png` | A case that is being reviewed |
   | `audio-transcription.png` | Audio Transcription, with a result |
   | `analytics.png` | Analytics |
   | `model-evaluation.png` | Model Evaluation |
   | `sign-in.png` | Sign in |
   | `support-resources.png` | Support Resources |
   | `privacy-notice.png` | Privacy notice, linked at the bottom of every page |

6. Close that terminal, so the next start uses your normal database again.
