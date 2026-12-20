# Security and privacy

Sahaara is a prototype for one computer. It is **not** safe to put on a network or to use with real people's information. Problems found and fixed are listed in the [security audit](security-audit.md).

## Protections in place

| Risk | Protection |
|---|---|
| Using the app without permission | Accounts, roles checked on the server, sessions that expire |
| Guessing passwords | Salted scrypt hashes; 5 wrong attempts in 5 minutes pause sign-in for that username |
| Stealing a session | The cookie is `HttpOnly` and `SameSite=Strict`; the database holds only a hash of the token |
| Reading the database file | Saved text is encrypted |
| Real personal data | Users confirm that content is fictional. Saved text with an e-mail address or a number of 10 or more digits is rejected. Names and addresses are **not** detected |
| Other websites calling the API | Exact allowed origins; changes from any other origin are refused |
| Access by another host name | Only `localhost` and `127.0.0.1` are answered |
| Harmful uploads | 10 MB and 120 second limits, content checks, one transcription at a time |
| Experimental models | MuRIL runs in a separate process without the encryption key; predictions are not stored |
| Injection | Database parameters for every query; React escapes displayed text |
| Leaking details | Errors and logs never include submitted text |
| Outside tracking | No analytics, remote fonts or online AI services |

## Accounts

The first visit creates the administrator, who adds operators and reviewers on the Team page. The [role table](architecture.md#roles) lists what each may do.

- **Create the administrator right after installing.** Until then, anyone using this computer could do it.
- Passwords need at least 10 characters and 4 different ones. Use test names and test passwords only.
- A session ends after 8 hours (`SAHAARA_SESSION_HOURS`), on signing out, and when an administrator sets a new password or deactivates the account. Changing your own password ends your other sessions. A new role applies from the next request.
- The last active administrator cannot be removed.
- Forgotten administrator password: `python scripts/manage_database.py reset-password <username>`. Anyone with access to this Windows account can run this, just as they can read the key.
- Cases made before accounts existed have no submitter. Administrators and reviewers see them; operators do not.
- `SAHAARA_COOKIE_SECURE=1` limits the cookie to HTTPS. It is off because the app runs on plain HTTP on this computer.

## Encryption

Text is encrypted with AES-256-GCM from the Python `cryptography` package. Changed, damaged or swapped-between-columns values are refused instead of being shown.

| Encrypted | Not encrypted |
|---|---|
| Case text | Case IDs, language, source, dates |
| Analysis results, including matched phrases | Number of analyses and engine version |
| Conclusions, support options, notes | Review status |
| Reasons for corrections | Which indicator was corrected, and the decision |
| Machine and corrected transcripts | Transcript language and model |
| Whole backup files | Usernames, display names, roles and the history of actions |
| | Outcome, language, length and time of each transcription |

Case counts, filters and sorting need the right-hand column to be readable. If that is unacceptable, also turn on full-disk encryption such as BitLocker.

**What it protects against:** someone copying the database or a backup without the key. **What it does not:** someone who can use this Windows account, because the key is in `.env` on the same computer and the running app decrypts data.

### The key

- `SAHAARA_ENCRYPTION_KEY` is read from the environment or from `.env`, which Git ignores.
- Create it once: `python scripts/manage_database.py generate-key`
- **Keep a copy somewhere else**, such as a password manager. **If the key is lost, the data and its backups cannot be recovered by anyone.**
- With a missing, invalid or wrong key, the backend refuses to start and changes nothing.

### Changing the key

Stop the backend and run `python scripts/manage_database.py rotate-key`. It makes a backup, saves a new key, re-encrypts everything in one step and checks the result.

The old key moves to `SAHAARA_ENCRYPTION_PREVIOUS_KEYS`, because older backups still need it. If the old key was exposed, delete those backups, then remove it from `.env`. Rotation cannot protect copies someone already took.

## Backups and upgrades

The backend makes an encrypted backup in `data/processed/backups` before every database upgrade, and reads it back to check it.

```powershell
python scripts/manage_database.py status
python scripts/manage_database.py backup
python scripts/manage_database.py list-backups
python scripts/manage_database.py restore <file name> --yes
python scripts/manage_database.py prune-backups --keep 3
```

Stop the backend before restoring. The current database is backed up first, so a restore can be undone. Backups are on the same disk, so copy important ones elsewhere.

**To undo encryption:** check out the earlier version of the code, then restore the `before-migration` backup using this version's script. Starting the current version encrypts the database again.

## Deletion and retention

**Deleting a case** removes its text, analyses, review, conclusion, notes, corrections and history in one transaction: everything goes or nothing does. **Deleting a transcript** removes the machine text and your correction. No audio files exist to delete.

**This is not complete erasure.** What stays:

| What | Why | How to remove it |
|---|---|---|
| One history entry with the record's ID and time | Shows that a deletion happened, and stops IDs being reused and samples returning | Delete the database file |
| Earlier backups | So mistakes can be undone | `prune-backups` |
| A transcript saved separately from a case | They are separate records | Delete it on the audio page |
| Bundled sample text | It is part of the project's source code | Not needed; it is fictional |
| Possible traces on the disk | SSDs and Windows keep old copies outside the app's control | Full-disk encryption |

**Automatic deletion** is off. Set `SAHAARA_RETENTION_DAYS=30` in `.env` to delete cases and transcripts you added after 30 days without a change. Running an analysis, reviewing a case or correcting a transcript counts as a change. The deletion runs when the backend starts, keeps bundled samples and does not touch backups. To run it once: `python scripts/manage_database.py purge --days 30`.

## Data collected

- Check-in answers, one-off analyses and audio are not stored. Transcripts are stored only if the user ticks Save.
- Accounts need a username and a display name. Use test names. The app asks for no age, contact or location.
- Model predictions are not stored.
- Language and theme are kept in the browser.
- The app shows this in its Privacy notice, in English and Hindi.

## Known gaps

- **Accounts are basic.** There is no two-factor sign-in, e-mail reset or HTTPS, and the count of wrong passwords starts again when the backend restarts.
- **An administrator can review their own case.** Operators cannot review at all. For an independent review, let a reviewer account do it.
- **The history is a convenience, not proof.** Anyone who can open the database can change it.
- **Large uploads** may be held in a temporary file while they are processed.

These need solving, along with institutional and legal review, before any use beyond a classroom demonstration.
