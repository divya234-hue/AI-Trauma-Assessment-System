"""Account and sign-in contracts."""

from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

from backend.app.schemas.workspace import UtcDatetime


Role = Literal["administrator", "operator", "reviewer"]
Username = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_lower=True,
        min_length=3,
        max_length=32,
        pattern=r"^[A-Za-z0-9._-]+$",
    ),
]
DisplayName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)
]


def _require_variety(password: str) -> str:
    if len(set(password)) < 4:
        raise ValueError("Use at least four different characters")
    return password


NewPassword = Annotated[
    str, Field(min_length=10, max_length=128), AfterValidator(_require_variety)
]


class _Request(BaseModel):
    model_config = ConfigDict(extra="forbid")


class LoginRequest(_Request):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


class SetupRequest(_Request):
    username: Username
    display_name: DisplayName
    password: NewPassword


class CreateUserRequest(SetupRequest):
    role: Role


class UpdateUserRequest(_Request):
    display_name: DisplayName | None = None
    role: Role | None = None
    is_active: bool | None = None
    password: NewPassword | None = None


class ChangePasswordRequest(_Request):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: NewPassword


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    display_name: str
    role: Role
    is_active: bool
    created_at: UtcDatetime


class AuthStatusResponse(BaseModel):
    setup_required: bool
    # None when nobody is signed in.
    user: UserResponse | None
