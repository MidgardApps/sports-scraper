"""Sessions of people, and tokens of programs and calendar apps."""

import hashlib
import secrets
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from sports_api.models_access import AccessToken, KnownPerson, LoginSession
from sports_api.roles import Role, stored_role

type TokenKind = Literal["program", "calendar"]

# A person who lost the access at the identity provider is out after this time at the latest.
SESSION_LIFETIME = timedelta(hours=24)
# What weakens the protection of somebody else needs a password from this time ago at most.
FRESH = timedelta(minutes=10)
MAX_CALENDAR_LINKS = 20


@dataclass(frozen=True)
class Identity:
    """Who calls. Only a person who signed in has a subject."""

    name: str
    role: Role
    subject: str = ""
    # The short name at the identity provider. Only a fresh sign-in has it.
    username: str = ""
    # When the person gave the password. Empty when the identity provider did not say it.
    signed_in_at: datetime | None = None

    @property
    def is_operator(self) -> bool:
        """Whether the caller may change the catalog. An admin may too."""
        return self.role != "reader"

    @property
    def is_admin(self) -> bool:
        """Whether the caller may choose the models and manage the access."""
        return self.role == "admin"

    def is_fresh(self, now: datetime) -> bool:
        """Tell whether the person gave the password a moment ago.

        Args:
            now: Time of the request.

        Returns:
            False also when nobody knows the time.
        """
        return self.signed_in_at is not None and now - self.signed_in_at <= FRESH


def hash_token(token: str) -> str:
    """Hash a token. It has 256 random bits, so it needs no salt and no slow hash.

    Args:
        token: The token.

    Returns:
        The digest that is stored.
    """
    return hashlib.sha256(token.encode()).hexdigest()


def open_login(session: Session, person: Identity, now: datetime) -> str:
    """Sign a person in, and forget the sessions that ended.

    Args:
        session: Database session.
        person: Who signed in at the identity provider.
        now: Time of the request.

    Returns:
        The token for the cookie. Only its hash is stored.
    """
    session.execute(delete(LoginSession).where(LoginSession.expires_at <= now))
    token = secrets.token_urlsafe(32)
    session.add(
        LoginSession(
            token_hash=hash_token(token),
            subject=person.subject,
            name=person.name,
            role=person.role,
            signed_in_at=person.signed_in_at,
            expires_at=now + SESSION_LIFETIME,
        )
    )
    if person.username:
        session.merge(
            KnownPerson(username=person.username, subject=person.subject, last_login_on=now.date())
        )
    session.commit()
    return token


def close_login(session: Session, token: str) -> None:
    """Sign out.

    Args:
        session: Database session.
        token: Value of the cookie.
    """
    session.execute(delete(LoginSession).where(LoginSession.token_hash == hash_token(token)))
    session.commit()


def close_all_logins(session: Session) -> int:
    """Sign everybody out. Tokens and calendar links stay.

    Args:
        session: Database session.

    Returns:
        How many logins ended.
    """
    ended = len(session.scalars(delete(LoginSession).returning(LoginSession.token_hash)).all())
    session.commit()
    return ended


def person_of(session: Session, token: str, now: datetime) -> Identity | None:
    """Find who a cookie belongs to.

    Args:
        session: Database session.
        token: Value of the cookie.
        now: Time of the request.

    Returns:
        The person, or None when the session ended.
    """
    row = session.get(LoginSession, hash_token(token))
    if row is None or row.expires_at <= now:
        return None
    return Identity(row.name, stored_role(row.role), row.subject, signed_in_at=row.signed_in_at)


def token_identity(session: Session, kind: TokenKind, token: str, now: datetime) -> Identity | None:
    """Find the program or the calendar link that a token belongs to, and note the day.

    Args:
        session: Database session.
        kind: A token of the other kind is refused.
        token: The token.
        now: Time of the request.

    Returns:
        The caller, or None when nobody has this token.
    """
    row = session.scalar(
        select(AccessToken).where(
            AccessToken.token_hash == hash_token(token), AccessToken.kind == kind
        )
    )
    if row is None:
        return None
    # A program is never an admin, so a stolen token cannot make more access.
    found = Identity(row.name, "operator" if row.role == "operator" else "reader")
    # The day is enough to find a token that nobody uses, and it costs one write per day.
    if row.last_used_on != now.date():
        row.last_used_on = now.date()
        session.commit()
    return found


def issue_token(
    session: Session,
    kind: TokenKind,
    name: str,
    owner: Identity | None,
    now: datetime,
    *,
    is_operator: bool = False,
) -> tuple[AccessToken, str]:
    """Create a token.

    Args:
        session: Database session.
        kind: What the token is for.
        name: How people recognise it.
        owner: Who asked for it. None for the command line.
        now: Time of the request.
        is_operator: Whether it may change the catalog.

    Returns:
        The stored row, and the token, which nobody can read again.
    """
    token = secrets.token_urlsafe(32)
    row = AccessToken(
        token_hash=hash_token(token),
        kind=kind,
        role="operator" if is_operator else "reader",
        name=name,
        owner=owner.subject if owner else "",
        owner_name=owner.name if owner else "",
        created_at=now,
    )
    session.add(row)
    session.commit()
    return row, token


def list_tokens(
    session: Session, kind: TokenKind | None = None, owner: str | None = None
) -> list[AccessToken]:
    """List tokens, newest first.

    Args:
        session: Database session.
        kind: Only this kind.
        owner: Only the ones of this person.

    Returns:
        The rows. None holds a token.
    """
    query = select(AccessToken).order_by(AccessToken.created_at.desc(), AccessToken.id)
    if kind is not None:
        query = query.where(AccessToken.kind == kind)
    if owner is not None:
        query = query.where(AccessToken.owner == owner)
    return list(session.scalars(query))


def revoke_token(session: Session, token_id: uuid.UUID, owner: str | None = None) -> bool:
    """Delete a token, so it stops working at once.

    Args:
        session: Database session.
        token_id: Id of the row.
        owner: Only when it belongs to this person, and only a calendar link.

    Returns:
        False when there is no such token.
    """
    query = delete(AccessToken).where(AccessToken.id == token_id)
    if owner is not None:
        query = query.where(AccessToken.owner == owner, AccessToken.kind == "calendar")
    gone = session.scalar(query.returning(AccessToken.id))
    session.commit()
    return gone is not None
