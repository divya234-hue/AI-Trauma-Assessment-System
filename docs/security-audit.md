# Security audit

**Date:** 18 December 2026. **Scope:** the backend, database, uploads, frontend, configuration, logging, dependencies and Git history. **Method:** code reading, plus requests sent to a running copy with fictional data. This was a self-review by the project's development tooling, not an independent penetration test.

Severity assumes the intended use: one person, one computer, fictional data. Most ratings would be higher on a shared machine or network.

## Findings

| # | Finding | Severity | Status |
|---|---|---|---|
| 1 | Saved text was stored unencrypted | High | Fixed |
| 2 | Database errors wrote submitted text into the log | High | Fixed |
| 3 | No login or roles | High if shared | **Open by decision** |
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

### Evidence and fixes

1. **Unencrypted text.** A sample case could be read directly in the database file. Text is now encrypted with AES-256-GCM. After a migration, none of the case texts appear in the file.
2. **Text in the log.** A forced database error returned a safe message to the browser but printed the case text in the server log. The log now records only the error type and code location.
3. **No login.** Anyone using the computer can read, change and delete records. The app says so instead of pretending. The server answers only `localhost` and `127.0.0.1`.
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

## Checked, no problem found

| Risk | Result |
|---|---|
| SQL injection | Every query uses SQLAlchemy parameters. Injection text in search and case IDs returned no data. Table names in migrations are fixed constants |
| Cross-site scripting | React escapes all text; no `dangerouslySetInnerHTML`, `innerHTML` or `eval` |
| Path traversal | Sample recordings come from a fixed list; `../../README.md` was refused. Uploaded file names are never used as paths |
| Unsafe uploads | Content is checked, not only the name. Size and length are limited. The decoder cannot be steered to playlists or other files |
| Cross-site requests | Exact allowed origins. Changes and deletions from other sites get error 403 |
| Error messages | No submitted text, paths or stack traces |
| Secrets | None in the code, frontend bundle or Git history; no database or `.env` was ever committed |
| Browser storage | Only language and theme |
| Dependencies | `npm audit` and `pip-audit` reported no known vulnerabilities on the audit date |

## Repeating the checks

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s backend/tests
pip install pip-audit
pip-audit -r backend/requirements.txt
cd frontend
npm audit
```

A clean result covers only vulnerabilities known that day.
