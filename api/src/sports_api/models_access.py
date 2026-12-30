"""Who is signed in, links to an account, and tokens. Only hashes of secrets are stored."""

import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, Index, String, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from sports_api.models_base import Base


class LoginSession(Base):
    """One signed-in browser. The identity provider keeps the account itself."""

    __tablename__ = "login_sessions"
    __table_args__ = (Index("ix_login_sessions_expires_at", "expires_at"),)

    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    subject: Mapped[str] = mapped_column(String(255))
    name: Mapped[str] = mapped_column(String(120))
    role: Mapped[str] = mapped_column(String(20))
    # When the person gave the password. Empty when the identity provider did not say it.
    signed_in_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class AccessToken(Base):
    """A token that works until somebody deletes it: of a program, or of a calendar link."""

    __tablename__ = "access_tokens"
    __table_args__ = (Index("ix_access_tokens_kind_owner", "kind", "owner"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    kind: Mapped[str] = mapped_column(String(20))
    role: Mapped[str] = mapped_column(String(20))
    name: Mapped[str] = mapped_column(String(80))
    # The subject and the name of the person who made it. Both are empty for the command line.
    owner: Mapped[str] = mapped_column(String(255), default="")
    owner_name: Mapped[str] = mapped_column(String(120), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    last_used_on: Mapped[date | None] = mapped_column(Date, nullable=True)


class KnownPerson(Base):
    """The short name at the login server, and the subject of its tokens. A sign-in writes it.

    Removing a person needs it to find the sessions and the calendar links.
    """

    __tablename__ = "known_people"
    __table_args__ = (Index("ix_known_people_subject", "subject"),)

    username: Mapped[str] = mapped_column(String(100), primary_key=True)
    subject: Mapped[str] = mapped_column(String(255))
    last_login_on: Mapped[date] = mapped_column(Date)


class AccountLink(Base):
    """A link in a mail: an invitation, or the way to a new password. It works once.

    The address of an invited person is here only until there is an account.
    """

    __tablename__ = "account_links"
    __table_args__ = (
        # One open link of each kind for a person.
        Index(
            "ix_account_links_open",
            "kind",
            "username",
            unique=True,
            postgresql_where=text("used_at IS NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    kind: Mapped[str] = mapped_column(String(20))
    username: Mapped[str] = mapped_column(String(100))
    name: Mapped[str] = mapped_column(String(120), default="")
    email: Mapped[str] = mapped_column(String(254), default="")
    role: Mapped[str] = mapped_column(String(20), default="")
    created_by: Mapped[str] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    # When the mail server took the mail. Empty after a failure.
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
