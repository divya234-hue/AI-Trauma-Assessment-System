"""Keys, backups, restore, retention and passwords for the local Sahaara database.

Run from the project root, with the backend stopped for `restore` and
`rotate-key`:  python scripts/manage_database.py --help
"""

import argparse
import getpass
import os
import sys
from pathlib import Path

from dotenv import set_key

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from pydantic import TypeAdapter, ValidationError  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from backend.app.config import DATABASE_PATH, ENV_FILE  # noqa: E402
from backend.app.database import backup  # noqa: E402
from backend.app.database.connection import engine  # noqa: E402
from backend.app.database.encrypted_columns import (  # noqa: E402
    encrypt_columns,
    verify_columns,
    verify_key,
    write_key_check,
)
from backend.app.security.encryption import (  # noqa: E402
    KEY_VARIABLE,
    PREVIOUS_KEYS_VARIABLE,
    DecryptionError,
    KeyConfigurationError,
    generate_key,
    get_keyring,
)
from backend.app.schemas.user import NewPassword  # noqa: E402
from backend.app.services.auth_service import (  # noqa: E402
    AccountError,
    reset_password,
)
from backend.app.services.deletion_service import purge_expired  # noqa: E402


def _save_setting(name: str, value: str) -> None:
    ENV_FILE.touch(mode=0o600)
    set_key(ENV_FILE, name, value, quote_mode="never")
    os.environ[name] = value
    get_keyring.cache_clear()


def generate_key_command(_: argparse.Namespace) -> None:
    if os.environ.get(KEY_VARIABLE, "").strip():
        raise KeyConfigurationError(
            f"{KEY_VARIABLE} is already set. Replacing it would lock existing "
            "data; use rotate-key instead."
        )
    _save_setting(KEY_VARIABLE, generate_key())
    print(f"Saved a new key to {ENV_FILE} (key ID {get_keyring().current_id}).")
    print("Keep a separate copy of that file. A lost key cannot be recovered.")


def status_command(_: argparse.Namespace) -> None:
    keyring = get_keyring()
    print(f"Database: {DATABASE_PATH}")
    print(f"Current key ID: {keyring.current_id}")
    with engine.connect() as connection:
        verify_key(connection, keyring)
        print(f"Encrypted values that decrypt correctly: {verify_columns(connection, keyring)}")
    print(f"Backups: {len(backup.list_backups())} in {backup.BACKUP_DIR}")


def backup_command(_: argparse.Namespace) -> None:
    path = backup.create_backup(DATABASE_PATH, get_keyring(), "manual")
    print(f"Created and verified {path}")


def list_command(_: argparse.Namespace) -> None:
    for path in backup.list_backups():
        print(f"{path.name}  {path.stat().st_size:,} bytes")


def restore_command(arguments: argparse.Namespace) -> None:
    if not arguments.yes:
        raise backup.BackupError(
            "Restoring replaces every current record and brings back records "
            "deleted since the backup. Stop the backend, then add --yes."
        )
    engine.dispose()
    path = arguments.file
    if not path.exists():
        path = backup.BACKUP_DIR / path.name
    safety_copy = backup.restore_backup(path, DATABASE_PATH, get_keyring())
    print(f"Restored {path.name}")
    if safety_copy:
        print(f"The replaced database was saved as {safety_copy.name}")


def rotate_key_command(_: argparse.Namespace) -> None:
    old_keyring = get_keyring()
    with engine.connect() as connection:
        verify_key(connection, old_keyring)
    saved = backup.create_backup(DATABASE_PATH, old_keyring, "before-rotation")

    # Save both keys first. If anything below fails, the old key still works.
    old_keys = [
        os.environ[KEY_VARIABLE].strip(),
        os.environ.get(PREVIOUS_KEYS_VARIABLE, "").strip(),
    ]
    _save_setting(PREVIOUS_KEYS_VARIABLE, ",".join(filter(None, old_keys)))
    _save_setting(KEY_VARIABLE, generate_key())
    keyring = get_keyring()

    with engine.begin() as connection:
        connection.exec_driver_sql("BEGIN IMMEDIATE")
        changed = encrypt_columns(connection, keyring)
        write_key_check(connection, keyring)
    with engine.connect() as connection:
        verify_columns(connection, keyring)
    print(f"Re-encrypted {changed} values with key ID {keyring.current_id}.")
    print(f"Backup made with the old key: {saved.name}")
    print(
        f"The old key stays in {PREVIOUS_KEYS_VARIABLE} so old backups still "
        "open. Remove it once you no longer need them."
    )


def purge_command(arguments: argparse.Namespace) -> None:
    with Session(engine) as session:
        cases, transcripts = purge_expired(session, arguments.days)
    print(f"Deleted {cases} cases and {transcripts} transcripts.")


def prune_backups_command(arguments: argparse.Namespace) -> None:
    backups = backup.list_backups()
    for path in backups[: max(len(backups) - arguments.keep, 0)]:
        path.unlink()
        print(f"Deleted {path.name}")


def reset_password_command(arguments: argparse.Namespace) -> None:
    password = getpass.getpass("New password: ")
    if getpass.getpass("Repeat it: ") != password:
        raise AccountError("The two passwords differ. Nothing was changed.")
    try:
        TypeAdapter(NewPassword).validate_python(password)
    except ValidationError as error:
        # The full error would print the password.
        raise AccountError(error.errors()[0]["msg"]) from None
    with Session(engine) as session:
        reset_password(session, arguments.username, password)
    print("The password was changed and that account was signed out everywhere.")


def _count(minimum: int):
    def parse(value: str) -> int:
        number = int(value)
        if number < minimum:
            raise argparse.ArgumentTypeError(f"must be {minimum} or more")
        return number

    return parse


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(required=True, metavar="command")

    def add(name: str, handler, description: str) -> argparse.ArgumentParser:
        command = commands.add_parser(name, help=description, description=description)
        command.set_defaults(handler=handler)
        return command

    add("generate-key", generate_key_command, "Create .env with a new encryption key")
    add("status", status_command, "Check the key and decrypt every stored value")
    add("backup", backup_command, "Create a verified, encrypted backup")
    add("list-backups", list_command, "List backups, oldest first")
    restore = add("restore", restore_command, "Replace the database with a backup")
    restore.add_argument("file", type=Path)
    restore.add_argument("--yes", action="store_true", help="confirm the replacement")
    add("rotate-key", rotate_key_command, "Re-encrypt everything with a new key")
    purge = add("purge", purge_command, "Delete user records unchanged for N days")
    purge.add_argument("--days", type=_count(1), required=True)
    prune = add("prune-backups", prune_backups_command, "Delete all but the newest backups")
    prune.add_argument("--keep", type=_count(0), required=True)

    reset = add("reset-password", reset_password_command, "Set a forgotten password")
    reset.add_argument("username")

    arguments = parser.parse_args()
    try:
        arguments.handler(arguments)
    except (
        AccountError,
        backup.BackupError,
        DecryptionError,
        KeyConfigurationError,
    ) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
