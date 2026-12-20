"""Who is signed in and what they may do. Every check runs on the server."""

from collections.abc import Callable
from typing import Annotated

from fastapi import Cookie, Depends, HTTPException, status
from sqlalchemy import ColumnElement, or_, select, true
from sqlalchemy.orm import Session

from backend.app.database.connection import get_db
from backend.app.models import Case, User, UserSession
from backend.app.models.case import utc_now
from backend.app.security.passwords import hash_session_token


SESSION_COOKIE = "sahaara_session"
ADMINISTRATOR = "administrator"
OPERATOR = "operator"
REVIEWER = "reviewer"

Database = Annotated[Session, Depends(get_db)]


def get_current_session(
    db: Database,
    sahaara_session: Annotated[str | None, Cookie()] = None,
) -> UserSession:
    if sahaara_session:
        session = db.scalar(
            select(UserSession).where(
                UserSession.token_hash == hash_session_token(sahaara_session),
                UserSession.expires_at > utc_now(),
            )
        )
        if session is not None and session.user.is_active:
            # record_event() reads this, so no route can forget to name who acted.
            db.info["actor_id"] = session.user_id
            return session
    raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sign in to continue.")


CurrentSession = Annotated[UserSession, Depends(get_current_session)]


def get_current_user(session: CurrentSession) -> User:
    return session.user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_roles(*roles: str) -> Callable[[User], User]:
    def check(user: CurrentUser) -> User:
        if user.role not in roles:
            raise HTTPException(
                status.HTTP_403_FORBIDDEN, "Your role does not allow this action."
            )
        return user

    return check


AdministratorUser = Annotated[User, Depends(require_roles(ADMINISTRATOR))]
SubmittingUser = Annotated[User, Depends(require_roles(ADMINISTRATOR, OPERATOR))]
ReviewingUser = Annotated[User, Depends(require_roles(ADMINISTRATOR, REVIEWER))]


def visible_cases(user: User) -> ColumnElement[bool]:
    """Operators see bundled samples and their own cases; others see every case."""
    if user.role != OPERATOR:
        return true()
    return or_(Case.source == "bundled", Case.created_by_id == user.id)


def check_case_visible(case_id: str, db: Database, user: CurrentUser) -> None:
    """Answer 404 for hidden cases too, so their existence is not revealed."""
    found = db.scalar(
        select(Case.id).where(Case.case_id == case_id, visible_cases(user))
    )
    if found is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Case not found")
