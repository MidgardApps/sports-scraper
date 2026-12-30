"""Who has an account: invitations, roles, and the links to a new password.

The login server keeps the accounts. This module keeps the links that go out by mail, and ends the
sessions of a person whose access changes.
"""

import secrets
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from sports_api.access import Identity, hash_token
from sports_api.logging import get_logger
from sports_api.models_access import AccessToken, AccountLink, KnownPerson, LoginSession
from sports_api.people import MailFailed, People
from sports_api.people_file import NewPerson, Person
from sports_api.people_mail import Mail, MailKind
from sports_api.present import ApiError
from sports_api.roles import Role, stored_role

type LinkState = Literal["sent", "failed", "expired", "accepted"]

INVITATION_LIFETIME = timedelta(days=14)
# For somebody who asked for help. Whoever reads the mail of the person can use the link.
PASSWORD_LIFETIME = timedelta(hours=1)


@dataclass(frozen=True)
class Invitation:
    """Whom to invite."""

    username: str
    name: str
    email: str
    role: Role


def state_of(link: AccountLink, now: datetime) -> LinkState:
    """Say what became of a link.

    Args:
        link: The link.
        now: Time of the request.

    Returns:
        The state.
    """
    if link.used_at is not None:
        return "accepted"
    if link.expires_at <= now:
        return "expired"
    return "sent" if link.sent_at is not None else "failed"


@dataclass(frozen=True)
class Accounts:
    """What an admin, or somebody with a link, can do with accounts."""

    session: Session
    people: People
    now: datetime

    def everybody(self) -> list[tuple[Person, KnownPerson | None]]:
        """List the people, with their last sign-in.

        Returns:
            The people, by name.
        """
        known = {row.username: row for row in self.session.scalars(select(KnownPerson))}
        return [(one, known.get(one.username)) for one in self.people.everybody()]

    def username_of(self, someone: Identity) -> str:
        """Find the short name of a person who is signed in.

        Args:
            someone: The person.

        Returns:
            The name, or an empty text.
        """
        found = select(KnownPerson.username).where(KnownPerson.subject == someone.subject)
        return self.session.scalar(found.limit(1)) or ""

    def invitations(self) -> list[AccountLink]:
        """List the invitations, newest first.

        Returns:
            The rows.
        """
        found = select(AccountLink).where(AccountLink.kind == "invitation")
        return list(
            self.session.scalars(found.order_by(AccountLink.created_at.desc(), AccountLink.id))
        )

    def invite(self, new: Invitation, admin: Identity) -> AccountLink:
        """Invite a person. There is no account until the person accepts.

        Args:
            new: Whom.
            admin: Who invites.

        Returns:
            The invitation, which says whether the mail left.

        Raises:
            ApiError: The person has an account or an open invitation (409).
        """
        self._refuse_known(new)
        for row in self.invitations():
            is_same = row.username == new.username or row.email.casefold() == new.email.casefold()
            if row.used_at is not None or not is_same:
                continue
            if row.expires_at > self.now:
                raise ApiError(409, "invitation_open", "this person has an open invitation")
            self.session.delete(row)
        self.session.flush()
        row = AccountLink(
            kind="invitation",
            username=new.username,
            name=new.name,
            email=new.email,
            role=new.role,
            created_by=admin.name,
            created_at=self.now,
        )
        self.session.add(row)
        return self._send(row)

    def send_again(self, link_id: uuid.UUID) -> AccountLink:
        """Send an invitation with a new link and a new time. The link of the first mail ends.

        Args:
            link_id: Id of the invitation.

        Returns:
            The invitation.
        """
        return self._send(self._open_invitation(link_id))

    def cancel(self, link_id: uuid.UUID) -> None:
        """Delete an invitation, so its link stops working at once.

        Args:
            link_id: Id of the invitation.
        """
        self.session.delete(self._open_invitation(link_id))
        self.session.commit()

    def set_role(self, username: str, role: Role, admin: Identity) -> None:
        """Give a person another role. It counts at once, because the sessions end.

        Args:
            username: The person.
            role: The new role.
            admin: Who asks.
        """
        self._require_other(username, admin)
        self.people.set_role(username, role)
        self._end_sessions(username)
        self.session.commit()

    def remove(self, username: str, admin: Identity) -> None:
        """Take the access of a person away, with the sessions and the calendar links.

        Args:
            username: The person.
            admin: Who asks.
        """
        self._require_other(username, admin)
        self.people.remove(username)
        subject = self._end_sessions(username)
        if subject:
            self.session.execute(
                delete(AccessToken).where(
                    AccessToken.owner == subject, AccessToken.kind == "calendar"
                )
            )
        self.session.execute(delete(KnownPerson).where(KnownPerson.username == username))
        self._drop_password_links(username)
        self.session.commit()

    def lock(self, username: str, admin: Identity) -> None:
        """Make the password of a person worthless, for an account in wrong hands.

        Args:
            username: The person.
            admin: Who asks.
        """
        self._require_other(username, admin)
        self.people.lock(username)
        self._end_sessions(username)
        self.session.commit()

    def reset_factor(self, username: str, admin: Identity) -> bool:
        """Remove the second factor of a person who lost the phone. The person has to sign in again.

        Args:
            username: The person.
            admin: Who asks.

        Returns:
            Whether the mail about it left.

        Raises:
            ApiError: The admin gave the password too long ago (403). A stolen session alone must
                not remove the protection of others.
        """
        self._require_other(username, admin)
        if not admin.is_fresh(self.now):
            raise ApiError(403, "login_too_old", "sign in again, then repeat this")
        person = self._person(username)
        self.people.reset_factor(username)
        self._end_sessions(username)
        self.session.commit()
        get_logger().info("factor_reset")
        return self._tell(person, "factor")

    def send_password_link(self, username: str, admin: Identity) -> AccountLink:
        """Send a person the way to a new password. The old one works until then.

        Args:
            username: The person.
            admin: Who asks.

        Returns:
            The link, which says whether the mail left.
        """
        person = self._person(username)
        # Somebody who has never been here may read the mail only days later.
        is_known = self.session.get(KnownPerson, username) is not None
        self._drop_password_links(username)
        self.session.flush()
        row = AccountLink(
            kind="password",
            username=username,
            created_by=admin.name,
            created_at=self.now,
        )
        self.session.add(row)
        return self._send(row, person, PASSWORD_LIFETIME if is_known else INVITATION_LIFETIME)

    def find(self, token: str) -> AccountLink:
        """Find what a link is for, and hold it until the end of the request.

        Args:
            token: The text after the # of the link.

        Returns:
            The link.

        Raises:
            ApiError: It was used, cancelled, or has expired (404).
        """
        row = self.session.scalar(
            select(AccountLink)
            .where(
                AccountLink.token_hash == hash_token(token),
                AccountLink.used_at.is_(None),
                AccountLink.expires_at > self.now,
            )
            .with_for_update()
        )
        if row is None:
            raise ApiError(404, "link_invalid", "this link does not work any more")
        return row

    def accept(self, token: str, password: str) -> None:
        """Create the account of an invitation, or store a new password. The link ends.

        Args:
            token: The text after the # of the link.
            password: What the person chose.
        """
        row = self.find(token)
        if row.kind == "invitation":
            self.people.add(
                NewPerson(
                    username=row.username,
                    name=row.name,
                    email=row.email,
                    role=stored_role(row.role),
                    password=password,
                )
            )
            row.used_at = self.now
            row.email = ""
            self.session.commit()
            return
        person = self._person(row.username)
        self.people.set_password(person.username, password)
        self._end_sessions(person.username)
        self.session.delete(row)
        self.session.commit()
        self._tell(person, "changed")

    def _refuse_known(self, new: Invitation) -> None:
        """Refuse a short name or an address that somebody has."""
        for one in self.people.everybody():
            if one.username == new.username:
                raise ApiError(409, "person_exists", "somebody already has this short name")
            if one.email.casefold() == new.email.casefold():
                raise ApiError(409, "address_in_use", "somebody already has this address")

    def _open_invitation(self, link_id: uuid.UUID) -> AccountLink:
        """Find an invitation that nobody accepted."""
        row = self.session.get(AccountLink, link_id, with_for_update=True)
        if row is None or row.kind != "invitation" or row.used_at is not None:
            raise ApiError(404, "not_found", "invitation was not found")
        return row

    def _send(
        self,
        row: AccountLink,
        person: Person | None = None,
        lifetime: timedelta = INVITATION_LIFETIME,
    ) -> AccountLink:
        """Give a link a new token, store it, and send it. The row says whether the mail left."""
        token = secrets.token_urlsafe(32)
        row.token_hash = hash_token(token)
        row.expires_at = self.now + lifetime
        row.sent_at = None
        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()
            raise ApiError(409, "same_moment", "another admin did this at the same moment") from exc
        is_invitation = person is None
        mail = Mail(
            kind="invitation" if is_invitation else "password",
            username=row.username,
            name=row.name if person is None else person.name,
            email=row.email if person is None else person.email,
            role=stored_role(row.role) if is_invitation else None,
            invited_by=row.created_by,
            token=token,
            expires_at=row.expires_at,
        )
        try:
            self.people.mail(mail)
        except MailFailed:
            return row
        row.sent_at = self.now
        self.session.commit()
        return row

    def _person(self, username: str) -> Person:
        """Find a person at the login server."""
        for one in self.people.everybody():
            if one.username == username:
                return one
        raise ApiError(404, "no_person", "person was not found")

    def _tell(self, one: Person, kind: MailKind) -> bool:
        """Tell a person about a change, and say whether the mail left. The change stays anyway."""
        try:
            self.people.mail(Mail(kind=kind, username=one.username, name=one.name, email=one.email))
        except MailFailed:
            get_logger().warning("change_not_told")
            return False
        return True

    def _require_other(self, username: str, admin: Identity) -> None:
        """Refuse a change of the own access, which would lock the admin out by mistake."""
        if username == self.username_of(admin):
            raise ApiError(409, "own_account", "another admin has to change your access")

    def _end_sessions(self, username: str) -> str:
        """Sign a person out everywhere, and return the subject."""
        known = self.session.get(KnownPerson, username)
        if known is None:
            return ""
        self.session.execute(delete(LoginSession).where(LoginSession.subject == known.subject))
        return known.subject

    def _drop_password_links(self, username: str) -> None:
        """End the links to a new password that are still open."""
        self.session.execute(
            delete(AccountLink).where(
                AccountLink.kind == "password", AccountLink.username == username
            )
        )
