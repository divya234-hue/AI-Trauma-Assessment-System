# Security and privacy

Sahaara is a single-user prototype for one computer. It is **not** safe to put on a network or to use with real people's information.

## Protections in place

| Risk | Protection |
|---|---|
| Real personal data | Users must confirm that content is fictional. Saved text containing an e-mail address or a number of 10 or more digits is rejected. This catches obvious mistakes only; names and addresses are not detected |
| Other websites calling the API | Exact allowed origins; changes from any other origin are refused |
| Access by another host name | Only `localhost` and `127.0.0.1` are answered |
| Harmful uploads | 10 MB and 120 second limits. File content must match a known audio format, which is then named explicitly so that playlist files cannot make the decoder open other files |
| Injection | SQLAlchemy parameters for every query; React escapes displayed text |
| Leaking details | Errors never include submitted text, file paths or stack traces |
| Case text in logs | Audit entries and application logs record actions, not text or notes |
| Outside tracking | No analytics, remote fonts or online AI services |

There are no passwords, keys or tokens in the project.

## Data handling

- Check-in answers, one-off text analyses and audio are not stored by the app. While an upload is being received, the web framework may hold a large file in a temporary file that it removes afterwards.
- Cases, reviews, notes and chosen transcripts are stored unencrypted in `data/processed/assessment.sqlite3`, which Git ignores.
- Language and theme are kept in the browser.

## Known gaps

- **No login or roles.** Reviews cannot be tied to a person, and the history is a convenience rather than proof.
- **No deletion or retention feature.** To remove everything, stop the backend and delete the database file yourself.
- **The history can be altered** by anyone who can open the database file.
- The overall request size check relies on the size the client declares. The audio limit is checked against the actual bytes.

These must be solved, along with institutional and legal review, before any use beyond a classroom demonstration.
