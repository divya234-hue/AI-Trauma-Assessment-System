"""Accounts and login sessions."""

import threading
from datetime import timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from backend.app.config import SESSION_HOURS
from backend.app.models import User, UserSession
from backend.app.models.case import utc_now
from backend.app.schemas.user import SetupRequest, UpdateUserRequest
from backend.app.security.passwords import (
    hash_password,
    hash_session_token,
    new_session_token,
    verify_password,
)
from backend.app.security.permissions import ADMINISTRATOR
from backend.app.services.audit_service import record_event


class AccountError(ValueError):
    """The change is not allowed. The message is safe to show to a person."""


# Account changes are rare, so one lock keeps the checks below race-free.
_account_lock = threading.Lock()


def is_setup_required(db: Session) -> bool:
    return db.scalar(select(func.count(User.id))) == 0


def create_first_administrator(db: Session, request: SetupRequest) -> User:
    with _account_lock:
        if not is_setup_required(db):
            raise AccountError("Setup is already complete. Sign in instead.")
        return _add_user(db, request, ADMINISTRATOR)


def create_user(db: Session, request: SetupRequest, role: str) -> User:
    with _account_lock:
        if db.scalar(select(User.id).where(User.username == request.username)):
            raise AccountError("That username is already taken.")
        return _add_user(db, request, role)


def _add_user(db: Session, request: SetupRequest, role: str) -> User:
    user = User(
        username=request.username,
        display_name=request.display_name,
        password_hash=hash_password(request.password),
        role=role,
    )
    db.add(user)
    db.flush()
    db.info.setdefault("actor_id", user.id)
    record_event(db, "user_created", f"{user.username} as {role}")
    db.commit()
    return user


def authenticate(db: Session, username: str, password: str) -> User | None:
    user = db.scalar(select(User).where(User.username == username.strip().lower()))
    matches = verify_password(password, user.password_hash if user else None)
    if user and not matches:
        # Only known accounts: a mistyped username is sometimes a password.
        record_event(db, "sign_in_failed", user.username)
        db.commit()
    return user if user and matches and user.is_active else None


def start_session(db: Session, user: User) -> str:
    now = utc_now()
    db.execute(delete(UserSession).where(UserSession.expires_at <= now))
    token = new_session_token()
    db.add(
        UserSession(
            token_hash=hash_session_token(token),
            user_id=user.id,
            expires_at=now + timedelta(hours=SESSION_HOURS),
        )
    )
    db.info["actor_id"] = user.id
    record_event(db, "signed_in")
    db.commit()
    return token


def end_session(db: Session, token: str) -> None:
    db.execute(
        delete(UserSession).where(UserSession.token_hash == hash_session_token(token))
    )
    db.commit()


def _end_user_sessions(db: Session, user: User, keep_id: int | None = None) -> None:
    db.execute(
        delete(UserSession).where(
            UserSession.user_id == user.id, UserSession.id != (keep_id or 0)
        )
    )


def change_own_password(
    db: Session, session: UserSession, current: str, new: str
) -> None:
    user = session.user
    if not verify_password(current, user.password_hash):
        raise AccountError("The current password is not correct.")
    user.password_hash = hash_password(new)
    _end_user_sessions(db, user, keep_id=session.id)
    record_event(db, "password_changed")
    db.commit()


def reset_password(db: Session, username: str, new: str) -> None:
    """For someone with access to this computer; see scripts/manage_database.py."""
    user = db.scalar(select(User).where(User.username == username.strip().lower()))
    if user is None:
        raise AccountError("There is no account with that username.")
    user.password_hash = hash_password(new)
    _end_user_sessions(db, user)
    record_event(db, "user_updated", f"{user.username}: password, on this computer")
    db.commit()


def update_user(
    db: Session, user_id: int, request: UpdateUserRequest, actor: User
) -> User | None:
    with _account_lock:
        user = db.get(User, user_id, populate_existing=True)
        if user is None:
            return None
        changes = request.model_dump(exclude_none=True)
        password = changes.pop("password", None)
        if password is not None and user.id == actor.id:
            raise AccountError("Change your own password in Settings.")

        stays_administrator = changes.get(
            "role", user.role
        ) == ADMINISTRATOR and changes.get("is_active", user.is_active)
        if (
            user.role == ADMINISTRATOR
            and user.is_active
            and not stays_administrator
            and not _other_active_administrator(db, user)
        ):
            raise AccountError("Keep at least one active administrator.")

        for name, value in changes.items():
            setattr(user, name, value)
        if password is not None:
            user.password_hash = hash_password(password)
        if password is not None or not user.is_active:
            _end_user_sessions(db, user)

        changed = [*changes, *(["password"] if password is not None else [])]
        record_event(db, "user_updated", f"{user.username}: {', '.join(changed)}")
        db.commit()
        return user


def _other_active_administrator(db: Session, user: User) -> int | None:
    return db.scalar(
        select(User.id).where(
            User.role == ADMINISTRATOR,
            User.is_active.is_(True),
            User.id != user.id,
        )
    )
