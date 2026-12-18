"""Encrypted, verified copies of the SQLite database file."""

import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from backend.app.config import BACKUP_DIR
from backend.app.security.encryption import DecryptionError, Keyring


BACKUP_SUFFIX = ".sahaara-backup"
_MAGIC = b"SAHAARA-BACKUP-1\n"
_CONTEXT = "database-backup"


class BackupError(RuntimeError):
    """A backup could not be created, read or restored."""


def _check_integrity(connection: sqlite3.Connection) -> None:
    result = connection.execute("PRAGMA integrity_check").fetchone()[0]
    broken_links = connection.execute("PRAGMA foreign_key_check").fetchall()
    if result != "ok" or broken_links:
        raise BackupError("The database failed its integrity check")


def _open_in_memory(data: bytes) -> sqlite3.Connection:
    connection = sqlite3.connect(":memory:")
    try:
        connection.deserialize(data)
        _check_integrity(connection)
    except sqlite3.Error as error:
        connection.close()
        raise BackupError("The backup does not contain a valid database") from error
    except BackupError:
        connection.close()
        raise
    return connection


def count_rows(connection: sqlite3.Connection) -> dict[str, int]:
    tables = connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name"
    ).fetchall()
    return {
        name: connection.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
        for (name,) in tables
    }


def create_backup(
    database: Path, keyring: Keyring, reason: str, directory: Path = BACKUP_DIR
) -> Path:
    """Write one encrypted copy, read it back and compare it with the source."""
    if not database.is_file():
        raise BackupError("There is no database file to back up")
    with (
        closing(sqlite3.connect(database)) as source,
        closing(sqlite3.connect(":memory:")) as snapshot,
    ):
        source.backup(snapshot)
        _check_integrity(snapshot)
        data = snapshot.serialize()

    directory.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    path = directory / f"{database.stem}-{stamp}-{reason}{BACKUP_SUFFIX}"
    partial = path.with_suffix(".partial")
    try:
        partial.write_bytes(_MAGIC + keyring.encrypt_bytes(data, _CONTEXT))
        if read_backup(partial, keyring) != data:
            raise BackupError("The backup does not match the database")
        partial.replace(path)
    finally:
        partial.unlink(missing_ok=True)
    return path


def read_backup(path: Path, keyring: Keyring) -> bytes:
    """Return the database bytes after decryption and an integrity check."""
    try:
        content = path.read_bytes()
    except OSError as error:
        raise BackupError("The backup file could not be read") from error
    if not content.startswith(_MAGIC):
        raise BackupError("This is not a Sahaara backup file")
    try:
        data = keyring.decrypt_bytes(content[len(_MAGIC) :], _CONTEXT)
    except DecryptionError as error:
        raise BackupError(f"The backup could not be opened: {error}") from error
    _open_in_memory(data).close()
    return data


def restore_backup(
    path: Path, database: Path, keyring: Keyring, directory: Path = BACKUP_DIR
) -> Path | None:
    """Replace the database content; the current content is backed up first."""
    data = read_backup(path, keyring)
    safety_copy = (
        create_backup(database, keyring, "before-restore", directory)
        if database.is_file()
        else None
    )
    with (
        closing(_open_in_memory(data)) as source,
        closing(sqlite3.connect(database)) as target,
    ):
        source.backup(target)
        _check_integrity(target)
        if count_rows(target) != count_rows(source):
            raise BackupError("The restored database does not match the backup")
    return safety_copy


def list_backups(directory: Path = BACKUP_DIR) -> list[Path]:
    """Oldest first; the timestamp in the name sorts correctly."""
    return sorted(directory.glob(f"*{BACKUP_SUFFIX}"))
