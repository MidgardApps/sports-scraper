"""Typed HTTP bodies of the people, the invitations, and the links to an account."""

import uuid
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from sports_api.accounts import LinkState
from sports_api.people_file import MAX_PASSWORD, MIN_PASSWORD
from sports_api.roles import Role


def _printable(text: str) -> str:
    """Refuse a line break, which could add a line to the head of a mail."""
    if not text.isprintable():
        raise ValueError("only letters, digits, and signs are allowed")
    return text


_USERNAME = r"^[a-z0-9][a-z0-9._-]*$"
_ADDRESS = r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+$"
_TOKEN = Annotated[str, Field(min_length=1, max_length=100)]


class PersonOut(BaseModel):
    """Somebody with an account."""

    username: str
    name: str
    email: str
    role: Annotated[Role | None, Field(description="Empty for an account without access.")]
    is_locked: Annotated[bool, Field(description="The password was locked. A link opens it again.")]
    is_you: bool
    last_login_on: Annotated[str | None, Field(description="Empty before the first sign-in.")]


class PeopleListOut(BaseModel):
    """People, by name."""

    items: list[PersonOut]


class RoleChangeIn(BaseModel):
    """Another role for a person."""

    model_config = ConfigDict(extra="forbid")

    role: Role


class PasswordLinkIn(BaseModel):
    """Send a person the way to a new password."""

    model_config = ConfigDict(extra="forbid")

    is_locked: Annotated[
        bool, Field(description="Also end the old password and every session at once.")
    ] = False


class PasswordLinkOut(BaseModel):
    """The link that was sent. Nobody but the person sees it."""

    is_sent: Annotated[bool, Field(description="Whether the mail server took the mail.")]
    expires_at: str


class FactorResetOut(BaseModel):
    """The second factor is gone, and the person has to sign in again."""

    is_told: Annotated[bool, Field(description="Whether the mail server took the mail about it.")]


class InvitationIn(BaseModel):
    """Whom to invite."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    username: Annotated[str, Field(min_length=1, max_length=32, pattern=_USERNAME)]
    name: Annotated[str, Field(min_length=1, max_length=100), AfterValidator(_printable)]
    email: Annotated[str, Field(max_length=254, pattern=_ADDRESS)]
    role: Role


class InvitationOut(BaseModel):
    """An invitation, and what became of it."""

    id: uuid.UUID
    username: str
    name: str
    email: Annotated[str, Field(description="Empty once there is an account.")]
    role: Role
    state: LinkState
    invited_by: str
    created_at: str
    expires_at: str
    accepted_at: str | None = None


class InvitationsOut(BaseModel):
    """Invitations, newest first."""

    items: list[InvitationOut]


class LinkIn(BaseModel):
    """The link that somebody opened."""

    model_config = ConfigDict(extra="forbid")

    token: _TOKEN


class LinkOut(BaseModel):
    """What the link is for."""

    kind: Annotated[str, Field(description="`invitation` or `password`.")]
    username: str
    name: str
    needs_second_factor: bool
    expires_at: str


class LinkAcceptIn(BaseModel):
    """The password that the person chose."""

    model_config = ConfigDict(extra="forbid")

    token: _TOKEN
    password: Annotated[str, Field(min_length=MIN_PASSWORD, max_length=MAX_PASSWORD)]
