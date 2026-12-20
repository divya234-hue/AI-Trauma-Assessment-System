"""Password hashing, session tokens and login throttling."""

import hashlib
import hmac
import secrets
import threading
import time


_SCRYPT_N = 2**15
_SCRYPT_R = 8
_SCRYPT_P = 3
_SCRYPT_MAX_MEMORY = 128 * 1024 * 1024


def _scrypt(password: str, salt: bytes, n: int, r: int, p: int) -> bytes:
    return hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=n,
        r=r,
        p=p,
        maxmem=_SCRYPT_MAX_MEMORY,
        dklen=32,
    )


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = _scrypt(password, salt, _SCRYPT_N, _SCRYPT_R, _SCRYPT_P)
    return f"scrypt${_SCRYPT_N}${_SCRYPT_R}${_SCRYPT_P}${salt.hex()}${digest.hex()}"


# Checked when a username does not exist, so both cases take similar time.
_UNUSABLE_HASH = hash_password(secrets.token_urlsafe(16))


def verify_password(password: str, stored_hash: str | None) -> bool:
    _, n, r, p, salt, digest = (stored_hash or _UNUSABLE_HASH).split("$")
    candidate = _scrypt(password, bytes.fromhex(salt), int(n), int(r), int(p))
    matches = hmac.compare_digest(candidate, bytes.fromhex(digest))
    return matches and stored_hash is not None


def new_session_token() -> str:
    return secrets.token_urlsafe(32)


def hash_session_token(token: str) -> str:
    """A fast hash is enough because the token itself is long and random."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class LoginThrottle:
    """Slow down password guessing. Counts live in memory for one process."""

    def __init__(self, max_failures: int = 5, window_seconds: int = 300) -> None:
        self._max_failures = max_failures
        self._window = window_seconds
        self._failures: dict[str, list[float]] = {}
        self._lock = threading.Lock()

    def _recent(self, key: str, now: float) -> list[float]:
        return [t for t in self._failures.get(key, []) if now - t < self._window]

    def seconds_until_allowed(self, key: str) -> int:
        now = time.monotonic()
        with self._lock:
            recent = self._recent(key, now)
            if len(recent) < self._max_failures:
                return 0
            return max(1, round(self._window - (now - recent[0])))

    def record_failure(self, key: str) -> None:
        now = time.monotonic()
        with self._lock:
            # Forget expired entries so made-up usernames cannot fill memory.
            self._failures = {
                name: recent
                for name in self._failures
                if (recent := self._recent(name, now))
            }
            self._failures.setdefault(key, []).append(now)

    def clear(self, key: str | None = None) -> None:
        with self._lock:
            if key is None:
                self._failures.clear()
            else:
                self._failures.pop(key, None)


login_throttle = LoginThrottle()
