# Security audit

**Dates:** 18 December 2026, and 20 December 2026 for accounts, roles and the experimental models. **Scope:** the backend, database, uploads, frontend, configuration, logging, dependencies and Git history. **Method:** code reading, plus requests sent to a running copy with fictional data. This was a self-review by the project's development tooling, not an independent penetration test.

Severity assumes the intended use: one person, one computer, fictional data. Most ratings would be higher on a shared machine or network.

## Findings

| # | Finding | Severity | Status |
|---|---|---|---|
| 1 | Saved text was stored unencrypted | High | Fixed |
| 2 | Database errors wrote submitted text into the log | High | Fixed |
| 3 | No login or roles | High if shared | Fixed |
| 4 | Requests without a declared size skipped the size limit | Medium | Fixed |
| 5 | Saved records could not be deleted | Medium | Fixed |
| 6 | Failed upgrades could leave the database half changed, with no backup | Medium | Fixed |
| 7 | Deleted rows could stay readable inside the database file | Medium | Fixed |
| 8 | The speech model was downloaded without fixing its version | Low | Fixed |
| 9 | Several transcriptions could run at once and exhaust memory | Low | Fixed |
| 10 | A transcript sent to the analysis page stayed in browser history | Low | Fixed |
| 11 | The built page had no Content Security Policy | Low | Fixed |
| 12 | The API documentation page loads its scripts from a public CDN | Low | Open |
| 13 | Large uploads are briefly written to a temporary file | Low | Open |
| 14 | The history can be changed by anyone who can open the database | Low | Open |
| 15 | The session cookie travels over plain HTTP | Low on one computer, high on a network | Open |
| 16 | An administrator can review a case they submitted | Low | Open |
| 17 | Wrong-password counts are lost when the backend restarts | Low | Open |

### Evidence and fixes

1. **Unencrypted text.** A sample case could be read directly in the database file. Text is now encrypted with AES-256-GCM. After a migration, none of the case texts appear in the file.
2. **Text in the log.** A forced database error returned a safe message to the browser but printed the case text in the server log. The log now records only the error type and code location.
3. **No login.** Anyone using the computer could read, change and delete records. There are now accounts with three roles, checked on the server for every request, and the history names the person. A request without a session gets 401, a role without permission gets 403, and a case that an operator may not see gets 404.
4. **Size limit.** A 30 MB request sent in chunks was read in full. Such requests now get error 411.
5. **Deletion.** Cases and transcripts can now be deleted; see [the policy](security-and-privacy.md#deletion-and-retention).
6. **Upgrades.** SQLite table changes were not part of the transaction. Upgrades now make a verified backup first and either finish or change nothing. A test stops one halfway to prove it.
7. **Leftover data.** SQLite normally only marks deleted space as free. `secure_delete` now overwrites it, and the file is rewritten after an upgrade.
8. **Model version.** Each model is tied to an exact published revision.
9. **Memory.** Recordings are now transcribed one at a time.
10. **Browser history.** The text is removed from history as soon as the page has read it.
11. **Content Security Policy.** The built page may contact only itself and the API. The development server is not covered, because live reload needs inline scripts.
12. **Documentation page.** `/docs` is FastAPI's standard page. The app itself does not use it.
13. **Temporary files.** The web framework keeps uploads over 1 MB in a temporary file and removes it after the request.
14. **History.** Encryption detects changed text, but not removed rows or changed dates and statuses.
15. **Plain HTTP.** Traffic stays inside this computer. Any use over a network needs HTTPS and `SAHAARA_COOKIE_SECURE=1`.
16. **Own review.** The administrator role combines all rights, so one person can try the whole app. Operators cannot review, and reviewers cannot submit.
17. **Password attempts.** The count is kept in memory. scrypt still makes each guess slow.

## Checked, no problem found

| Risk | Result |
|---|---|
| Passwords | Salted scrypt hashes, compared in constant time. An unknown username takes as long as a wrong password, and gets the same message. Never logged or returned |
| Sessions | Random 256-bit tokens, stored only as a hash. New token at each sign-in. Ended on sign-out, deactivation, expiry and a new password; a new role applies from the next request |
| Role checks | Tests call protected endpoints without a session and with each role |
| Model process | Receives no `SAHAARA_` settings, so no encryption key. Text is sent through a pipe, never through a command line. Errors do not repeat submitted text |
| SQL injection | Every query uses SQLAlchemy parameters. Injection text in search and case IDs returned no data. Table names in migrations are fixed constants |
| Cross-site scripting | React escapes all text; no `dangerouslySetInnerHTML`, `innerHTML` or `eval` |
| Path traversal | Sample recordings come from a fixed list; `../../README.md` was refused. Uploaded file names are never used as paths |
| Unsafe uploads | Content is checked, not only the name. Size and length are limited. The decoder cannot be steered to playlists or other files |
| Cross-site requests | `SameSite=Strict` cookie and exact allowed origins. Changes from other sites get error 403, including sign-in |
| Error messages | No submitted text, paths or stack traces |
| Secrets | None in the code, frontend bundle or Git history; no database or `.env` was ever committed |
| Browser storage | Only language and theme |
| Dependencies | On 20 December 2026, `npm audit` and `pip-audit` (both requirements files) reported no known vulnerabilities. In the optional `.venv-ml` environment, only the build tool `setuptools` 78.1.0 was reported (PYSEC-2025-49, PYSEC-2026-3447, GHSA-xmj3-9gf7-h52w). The app does not install packages while running, so this does not affect it |

## Repeating the checks

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s backend/tests
pip install pip-audit
pip-audit -r backend/requirements.txt
pip-audit -r backend/requirements-models.txt
cd frontend
npm audit
```

A clean result covers only vulnerabilities known that day.
