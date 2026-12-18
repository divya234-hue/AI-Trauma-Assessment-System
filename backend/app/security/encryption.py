"""Authenticated encryption for stored text, using keys from the environment.

AES-256-GCM comes from the `cryptography` package. Every token names the key
that made it, so old keys can stay available while data is re-encrypted.
"""

import base64
import binascii
import hashlib
import json
import os
from functools import lru_cache
from typing import Any

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from sqlalchemy import JSON, String
from sqlalchemy.types import TypeDecorator


KEY_VARIABLE = "SAHAARA_ENCRYPTION_KEY"
PREVIOUS_KEYS_VARIABLE = "SAHAARA_ENCRYPTION_PREVIOUS_KEYS"
TOKEN_PREFIX = "enc:v1:"

_KEY_BYTES = 32
_NONCE_BYTES = 12
_KEY_ID_LENGTH = 8


class KeyConfigurationError(RuntimeError):
    """An encryption key is missing, malformed or wrong for this database."""


class DecryptionError(RuntimeError):
    """Stored data is not readable with the configured keys."""


def generate_key() -> str:
    return base64.urlsafe_b64encode(os.urandom(_KEY_BYTES)).decode()


def _decode_key(value: str, variable: str) -> bytes:
    # Never put the value in the message: it would end up in a log.
    try:
        key = base64.b64decode(value, altchars=b"-_", validate=True)
    except (binascii.Error, ValueError):
        key = b""
    if len(key) != _KEY_BYTES:
        raise KeyConfigurationError(
            f"{variable} is not a valid key. Create one with: "
            "python scripts/manage_database.py generate-key"
        )
    return key


class Keyring:
    """Encrypts with the current key; decrypts with any configured key."""

    def __init__(self, current: bytes, previous: list[bytes] | None = None):
        self.current_id = self._key_id(current)
        self._ciphers = {
            self._key_id(key): AESGCM(key) for key in [*(previous or []), current]
        }

    @staticmethod
    def _key_id(key: bytes) -> str:
        """A one-way label that tells keys apart without revealing them."""
        digest = hashlib.sha256(b"sahaara-key-id:" + key).hexdigest()
        return digest[:_KEY_ID_LENGTH]

    def encrypt_bytes(self, data: bytes, context: str) -> bytes:
        nonce = os.urandom(_NONCE_BYTES)
        cipher = self._ciphers[self.current_id]
        return (
            self.current_id.encode()
            + nonce
            + cipher.encrypt(nonce, data, context.encode())
        )

    def decrypt_bytes(self, data: bytes, context: str) -> bytes:
        key_id = data[:_KEY_ID_LENGTH].decode("ascii", "replace")
        cipher = self._ciphers.get(key_id)
        if cipher is None:
            raise DecryptionError("The data was encrypted with a different key")
        nonce_end = _KEY_ID_LENGTH + _NONCE_BYTES
        try:
            return cipher.decrypt(
                data[_KEY_ID_LENGTH:nonce_end], data[nonce_end:], context.encode()
            )
        except (InvalidTag, ValueError) as error:
            raise DecryptionError("The data is damaged or was altered") from error

    def encrypt_text(self, text: str, context: str) -> str:
        token = self.encrypt_bytes(text.encode(), context)
        return TOKEN_PREFIX + base64.urlsafe_b64encode(token).decode()

    def decrypt_text(self, token: str, context: str) -> str:
        if not is_encrypted(token):
            # Returning it would hide a failed migration or a direct edit.
            raise DecryptionError("Unencrypted data found in an encrypted column")
        try:
            data = base64.urlsafe_b64decode(token.removeprefix(TOKEN_PREFIX))
        except (binascii.Error, ValueError) as error:
            raise DecryptionError("The data is damaged or was altered") from error
        return self.decrypt_bytes(data, context).decode()


def is_encrypted(value: Any) -> bool:
    return isinstance(value, str) and value.startswith(TOKEN_PREFIX)


@lru_cache(maxsize=1)
def get_keyring() -> Keyring:
    current = os.environ.get(KEY_VARIABLE, "").strip()
    if not current:
        raise KeyConfigurationError(
            f"{KEY_VARIABLE} is not set, so stored data cannot be protected. "
            "Create a key with: python scripts/manage_database.py generate-key"
        )
    previous = os.environ.get(PREVIOUS_KEYS_VARIABLE, "").split(",")
    return Keyring(
        _decode_key(current, KEY_VARIABLE),
        [
            _decode_key(value.strip(), PREVIOUS_KEYS_VARIABLE)
            for value in previous
            if value.strip()
        ],
    )


class EncryptedText(TypeDecorator):
    """Text encrypted on write. `context` ties a value to its column."""

    impl = String
    cache_ok = True

    def __init__(self, context: str):
        super().__init__()
        self.context = context

    def process_bind_param(self, value: str | None, dialect: Any) -> str | None:
        if value is None:
            return None
        return get_keyring().encrypt_text(value, self.context)

    def process_result_value(self, value: str | None, dialect: Any) -> str | None:
        if value is None:
            return None
        return get_keyring().decrypt_text(value, self.context)


class EncryptedJSON(TypeDecorator):
    """A JSON value stored as one encrypted JSON string."""

    impl = JSON
    cache_ok = True

    def __init__(self, context: str):
        super().__init__()
        self.context = context

    def process_bind_param(self, value: Any, dialect: Any) -> str:
        return get_keyring().encrypt_text(json.dumps(value), self.context)

    def process_result_value(self, value: Any, dialect: Any) -> Any:
        return json.loads(get_keyring().decrypt_text(value, self.context))
