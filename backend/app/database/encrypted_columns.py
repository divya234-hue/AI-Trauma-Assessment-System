"""Move whole tables between plaintext, the current key and older keys."""

import json

from sqlalchemy import Connection, text

from backend.app.security.encryption import (
    DecryptionError,
    Keyring,
    KeyConfigurationError,
    is_encrypted,
)


# (table, column, stored as JSON). The context of each value is "table.column".
ENCRYPTED_COLUMNS = (
    ("cases", "text", False),
    ("assessments", "result", True),
    ("reviews", "conclusion", False),
    ("reviews", "support_pathways", True),
    ("review_notes", "text", False),
    ("indicator_corrections", "reason", False),
    ("transcriptions", "machine_text", False),
    ("transcriptions", "corrected_text", False),
)

_CHECK_CONTEXT = "encryption_state.key_check"
_CHECK_TEXT = "sahaara"


def encrypt_columns(connection: Connection, keyring: Keyring) -> int:
    """Encrypt every value with the current key and return how many changed.

    Each new value is decrypted and compared before it is written. Any error
    propagates, so the caller's transaction leaves the old values in place.
    """
    changed = 0
    for table, column, is_json in ENCRYPTED_COLUMNS:
        context = f"{table}.{column}"
        rows = connection.execute(
            text(f"SELECT id, {column} FROM {table} WHERE {column} IS NOT NULL")
        ).all()
        for row_id, stored in rows:
            value = json.loads(stored) if is_json else stored
            if is_encrypted(value):
                plain = keyring.decrypt_text(value, context)
            else:
                plain = json.dumps(value) if is_json else value
            token = keyring.encrypt_text(plain, context)
            if keyring.decrypt_text(token, context) != plain:
                raise DecryptionError(f"Verification failed for {context}")
            connection.execute(
                text(f"UPDATE {table} SET {column} = :value WHERE id = :id"),
                {"value": json.dumps(token) if is_json else token, "id": row_id},
            )
            changed += 1
    return changed


def verify_columns(connection: Connection, keyring: Keyring) -> int:
    """Decrypt every stored value; raise DecryptionError on the first failure."""
    checked = 0
    for table, column, is_json in ENCRYPTED_COLUMNS:
        for stored in connection.scalars(
            text(f"SELECT {column} FROM {table} WHERE {column} IS NOT NULL")
        ):
            plain = keyring.decrypt_text(
                json.loads(stored) if is_json else stored, f"{table}.{column}"
            )
            if is_json:
                json.loads(plain)
            checked += 1
    return checked


def write_key_check(connection: Connection, keyring: Keyring) -> None:
    connection.execute(text("DELETE FROM encryption_state"))
    connection.execute(
        text("INSERT INTO encryption_state (id, key_check) VALUES (1, :token)"),
        {"token": keyring.encrypt_text(_CHECK_TEXT, _CHECK_CONTEXT)},
    )


def verify_key(connection: Connection, keyring: Keyring) -> None:
    """Refuse to continue when the keys do not belong to this database."""
    token = connection.scalar(text("SELECT key_check FROM encryption_state"))
    try:
        keyring.decrypt_text(token or "", _CHECK_CONTEXT)
    except DecryptionError as error:
        raise KeyConfigurationError(
            "The configured encryption key does not open this database. "
            "Nothing was changed. Restore the original key in your .env file."
        ) from error
