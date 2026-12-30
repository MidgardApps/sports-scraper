"""Routes of the people: who has access, the invitations, and the links that they open."""

import uuid
from collections.abc import Iterator
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Request

from sports_api.access import Identity
from sports_api.accounts import Accounts, Invitation, state_of
from sports_api.guard import ADMINS, Person, SessionDep, limit_rate
from sports_api.models_access import AccountLink
from sports_api.people import People, connect_people
from sports_api.present import ApiError
from sports_api.roles import stored_role
from sports_api.runtime import current_settings, current_time
from sports_api.schema_people import (
    FactorResetOut,
    InvitationIn,
    InvitationOut,
    InvitationsOut,
    LinkAcceptIn,
    LinkIn,
    LinkOut,
    PasswordLinkIn,
    PasswordLinkOut,
    PeopleListOut,
    PersonOut,
    RoleChangeIn,
)
from sports_api.schemas import ErrorOut

_LINKS_PER_MINUTE = 10
_MAILS_PER_MINUTE = 20
_ERRORS = (401, 403, 404, 409, 422, 429, 503)

people_router = APIRouter(
    prefix="/api/v1/admin",
    dependencies=ADMINS,
    responses={status: {"model": ErrorOut} for status in _ERRORS},
)
links_router = APIRouter(
    prefix="/api/v1/account-links",
    responses={status: {"model": ErrorOut} for status in (404, 409, 422, 429, 503)},
)


def _accounts(session: SessionDep) -> Iterator[Accounts]:
    """Connect to the list of people for one request."""
    settings = current_settings()
    if not settings.people_url:
        raise ApiError(503, "people_elsewhere", "people are managed at the login provider")
    with connect_people(settings) as http:
        yield Accounts(session, People(http), current_time())


_Accounts = Annotated[Accounts, Depends(_accounts)]
_Username = Annotated[str, Path(max_length=100)]


@people_router.get("/people", response_model=PeopleListOut)
def people(accounts: _Accounts, someone: Person) -> PeopleListOut:
    """List who has access.

    Args:
        accounts: The accounts.
        someone: The admin.

    Returns:
        The people, by name.
    """
    return PeopleListOut(items=_everybody(accounts, someone))


@people_router.put("/people/{username}/role", response_model=PersonOut)
def set_role(
    username: _Username, body: RoleChangeIn, accounts: _Accounts, someone: Person
) -> PersonOut:
    """Give a person another role. The person has to sign in again.

    Args:
        username: The person.
        body: The new role.
        accounts: The accounts.
        someone: The admin.

    Returns:
        The person.

    Raises:
        ApiError: Somebody removed the person at the same moment (404).
    """
    accounts.set_role(username, body.role, someone)
    for one in _everybody(accounts, someone):
        if one.username == username:
            return one
    raise ApiError(404, "no_person", "person was not found")


@people_router.delete("/people/{username}", status_code=204)
def remove_person(username: _Username, accounts: _Accounts, someone: Person) -> None:
    """Take the access of a person away, with the sessions and the calendar links.

    Args:
        username: The person.
        accounts: The accounts.
        someone: The admin.
    """
    accounts.remove(username, someone)


@people_router.post("/people/{username}/password-link", response_model=PasswordLinkOut)
def send_password_link(
    username: _Username,
    body: PasswordLinkIn,
    request: Request,
    accounts: _Accounts,
    someone: Person,
) -> PasswordLinkOut:
    """Mail a person the way to a new password. Nobody else sees the link.

    Args:
        username: The person.
        body: Whether the old password ends at once.
        request: Incoming HTTP request.
        accounts: The accounts.
        someone: The admin.

    Returns:
        Whether the mail left, and how long the link works.
    """
    limit_rate(request, "account-mails", _MAILS_PER_MINUTE)
    if body.is_locked:
        accounts.lock(username, someone)
    link = accounts.send_password_link(username, someone)
    return PasswordLinkOut(is_sent=link.sent_at is not None, expires_at=link.expires_at.isoformat())


@people_router.post("/people/{username}/factor-reset", response_model=FactorResetOut)
def reset_factor(
    username: _Username, request: Request, accounts: _Accounts, someone: Person
) -> FactorResetOut:
    """Remove the second factor of a person who lost the phone.

    Args:
        username: The person.
        request: Incoming HTTP request.
        accounts: The accounts.
        someone: The admin.

    Returns:
        Whether the person was told by mail.
    """
    limit_rate(request, "account-mails", _MAILS_PER_MINUTE)
    return FactorResetOut(is_told=accounts.reset_factor(username, someone))


@people_router.get("/invitations", response_model=InvitationsOut)
def invitations(accounts: _Accounts) -> InvitationsOut:
    """List the invitations and what became of them. The ended ones stay for a month.

    Args:
        accounts: The accounts.

    Returns:
        The invitations, newest first.
    """
    return InvitationsOut(items=[_invitation(row, accounts) for row in accounts.invitations()])


@people_router.post("/invitations", status_code=201, response_model=InvitationOut)
def invite(
    body: InvitationIn, request: Request, accounts: _Accounts, someone: Person
) -> InvitationOut:
    """Invite a person by mail. The account exists only after the person chose a password.

    Args:
        body: Whom.
        request: Incoming HTTP request.
        accounts: The accounts.
        someone: The admin.

    Returns:
        The invitation. Its state says whether the mail left.
    """
    limit_rate(request, "account-mails", _MAILS_PER_MINUTE)
    new = Invitation(body.username, body.name, body.email, body.role)
    return _invitation(accounts.invite(new, someone), accounts)


@people_router.post("/invitations/{link_id}/send", response_model=InvitationOut)
def send_invitation(link_id: uuid.UUID, request: Request, accounts: _Accounts) -> InvitationOut:
    """Send an invitation again, with a new link and a new time.

    Args:
        link_id: Id of the invitation.
        request: Incoming HTTP request.
        accounts: The accounts.

    Returns:
        The invitation.
    """
    limit_rate(request, "account-mails", _MAILS_PER_MINUTE)
    return _invitation(accounts.send_again(link_id), accounts)


@people_router.delete("/invitations/{link_id}", status_code=204)
def cancel_invitation(link_id: uuid.UUID, accounts: _Accounts) -> None:
    """Cancel an invitation, so its link stops working at once.

    Args:
        link_id: Id of the invitation.
        accounts: The accounts.
    """
    accounts.cancel(link_id)


@links_router.post("/preview", response_model=LinkOut)
def preview(body: LinkIn, request: Request, accounts: _Accounts) -> LinkOut:
    """Say what a link of a mail is for. Whoever has the link needs no login.

    Args:
        body: The text of the link.
        request: Incoming HTTP request.
        accounts: The accounts.

    Returns:
        The kind, and whose account it is.
    """
    limit_rate(request, "account-link", _LINKS_PER_MINUTE)
    row = accounts.find(body.token)
    return LinkOut(
        kind=row.kind,
        username=row.username,
        name=row.name,
        needs_second_factor=stored_role(row.role) != "reader",
        expires_at=row.expires_at.isoformat(),
    )


@links_router.post("/accept", status_code=204)
def accept(body: LinkAcceptIn, request: Request, accounts: _Accounts) -> None:
    """Choose the password with a link of a mail. It works once.

    Args:
        body: The text of the link, and the password.
        request: Incoming HTTP request.
        accounts: The accounts.
    """
    limit_rate(request, "account-link", _LINKS_PER_MINUTE)
    accounts.accept(body.token, body.password)


def _everybody(accounts: Accounts, someone: Identity) -> list[PersonOut]:
    """Describe the people."""
    own = accounts.username_of(someone)
    return [
        PersonOut(
            **one.model_dump(),
            is_you=one.username == own,
            last_login_on=known.last_login_on.isoformat() if known else None,
        )
        for one, known in accounts.everybody()
    ]


def _invitation(row: AccountLink, accounts: Accounts) -> InvitationOut:
    """Describe an invitation without its link."""
    return InvitationOut(
        id=row.id,
        username=row.username,
        name=row.name,
        email=row.email,
        role=stored_role(row.role),
        state=state_of(row, accounts.now),
        invited_by=row.created_by,
        created_at=row.created_at.isoformat(),
        expires_at=row.expires_at.isoformat(),
        accepted_at=row.used_at.isoformat() if row.used_at else None,
    )
