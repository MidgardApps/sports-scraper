"""Typed HTTP bodies of the login, the tokens, and the calendar links."""

import uuid

from pydantic import BaseModel, ConfigDict, Field


class MeOut(BaseModel):
    """Who is signed in."""

    name: str
    is_operator: bool


class TokenIn(BaseModel):
    """A new token of a program."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=80)
    is_operator: bool = False


class CalendarLinkIn(BaseModel):
    """A new calendar link."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=80)


class TokenOut(BaseModel):
    """A token of a program or of a calendar link. Its text is never shown again."""

    id: uuid.UUID
    kind: str = Field(description="`program` or `calendar`. The list can grow.")
    name: str
    is_operator: bool
    owner_name: str = Field(description="Who made it. Empty for the command line.")
    created_at: str
    last_used_on: str | None = None


class TokensOut(BaseModel):
    """Tokens, newest first."""

    items: list[TokenOut]


class NewTokenOut(BaseModel):
    """A new token, with its text for the only time."""

    token: TokenOut
    secret: str
