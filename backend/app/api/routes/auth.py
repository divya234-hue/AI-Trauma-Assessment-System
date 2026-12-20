"""First-run setup, sign-in, accounts and the activity log."""

from typing import Annotated

from fastapi import APIRouter, Cookie, HTTPException, Query, Request, Response, status
from sqlalchemy import select

from backend.app.config import COOKIE_SECURE, SESSION_HOURS
from backend.app.models import User
from backend.app.schemas.user import (
    AuthStatusResponse,
    ChangePasswordRequest,
    CreateUserRequest,
    LoginRequest,
    SetupRequest,
    UpdateUserRequest,
    UserResponse,
)
from backend.app.schemas.workspace import ActivityPage
from backend.app.security.passwords import login_throttle
from backend.app.security.permissions import (
    SESSION_COOKIE,
    AdministratorUser,
    CurrentSession,
    CurrentUser,
    Database,
    get_current_session,
)
from backend.app.services import audit_service, auth_service
from backend.app.services.auth_service import AccountError


router = APIRouter(tags=["accounts"])


def _set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=SESSION_HOURS * 3600,
        httponly=True,
        samesite="strict",
        secure=COOKIE_SECURE,
        path="/",
    )


def _check_throttle(key: str) -> None:
    if wait := login_throttle.seconds_until_allowed(key):
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "Too many failed attempts. Try again in a few minutes.",
            headers={"Retry-After": str(wait)},
        )


@router.get("/auth/status", response_model=AuthStatusResponse)
def get_auth_status(
    db: Database, sahaara_session: Annotated[str | None, Cookie()] = None
) -> AuthStatusResponse:
    """Tell the page what to show first. Being signed out is not an error here."""
    try:
        user = get_current_session(db, sahaara_session).user
    except HTTPException:
        user = None
    return AuthStatusResponse(
        setup_required=auth_service.is_setup_required(db), user=user
    )


@router.post("/auth/setup", response_model=UserResponse, status_code=201)
def set_up(request: SetupRequest, response: Response, db: Database) -> User:
    """Create the first administrator. Works only while there are no accounts."""
    try:
        user = auth_service.create_first_administrator(db, request)
    except AccountError as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error
    _set_session_cookie(response, auth_service.start_session(db, user))
    return user


@router.post("/auth/login", response_model=UserResponse)
def log_in(
    credentials: LoginRequest, request: Request, response: Response, db: Database
) -> User:
    address = request.client.host if request.client else "unknown"
    key = f"login|{address}|{credentials.username.strip().lower()}"
    _check_throttle(key)
    user = auth_service.authenticate(db, credentials.username, credentials.password)
    if user is None:
        login_throttle.record_failure(key)
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "The username or password is not correct."
        )
    login_throttle.clear(key)
    _set_session_cookie(response, auth_service.start_session(db, user))
    return user


@router.post("/auth/logout", status_code=204)
def log_out(
    response: Response,
    db: Database,
    sahaara_session: Annotated[str | None, Cookie()] = None,
) -> None:
    if sahaara_session:
        auth_service.end_session(db, sahaara_session)
    response.delete_cookie(
        SESSION_COOKIE,
        path="/",
        httponly=True,
        samesite="strict",
        secure=COOKIE_SECURE,
    )


@router.get("/auth/me", response_model=UserResponse)
def get_me(user: CurrentUser) -> User:
    return user


@router.post("/auth/password", status_code=204)
def change_password(
    request: ChangePasswordRequest, session: CurrentSession, db: Database
) -> None:
    # A stolen session must not allow unlimited guesses at the password.
    key = f"password|{session.user_id}"
    _check_throttle(key)
    try:
        auth_service.change_own_password(
            db, session, request.current_password, request.new_password
        )
    except AccountError as error:
        login_throttle.record_failure(key)
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(error)) from error
    login_throttle.clear(key)


@router.get("/users", response_model=list[UserResponse])
def list_users(_: AdministratorUser, db: Database) -> list[User]:
    return list(db.scalars(select(User).order_by(User.id)))


@router.post("/users", response_model=UserResponse, status_code=201)
def create_user(
    request: CreateUserRequest, _: AdministratorUser, db: Database
) -> User:
    try:
        return auth_service.create_user(db, request, request.role)
    except AccountError as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error


@router.patch("/users/{user_id}", response_model=UserResponse)
def update_user(
    user_id: int, request: UpdateUserRequest, actor: AdministratorUser, db: Database
) -> User:
    try:
        user = auth_service.update_user(db, user_id, request, actor)
    except AccountError as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Account not found")
    return user


@router.get("/activity", response_model=ActivityPage)
def list_activity(
    _: AdministratorUser,
    db: Database,
    page: Annotated[int, Query(ge=1, le=100_000)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 25,
) -> ActivityPage:
    return audit_service.list_events(db, page, page_size)
