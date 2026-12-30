"""Calls the service that changes the people of the login server (``people_service.py``)."""

from dataclasses import dataclass
from urllib.parse import quote

import httpx
from pydantic import BaseModel, ValidationError

from sports_api.config import Settings
from sports_api.people_file import NewPerson, Person
from sports_api.people_mail import Mail
from sports_api.people_service import PasswordIn, PeopleOut, RoleIn, service_key
from sports_api.present import ApiError
from sports_api.roles import Role

# The mail server can take a few seconds to accept a mail.
_TIMEOUT = httpx.Timeout(20.0, connect=5.0)
_MESSAGES = {
    "person_exists": "somebody already has this short name",
    "no_person": "person was not found",
    "last_admin": "one admin has to stay",
    "factor_not_reset": "the second factor could not be removed",
    "easy_to_guess": "the password is too short or easy to guess",
}


class MailFailed(Exception):
    """The mail server did not take a mail."""


class _Code(BaseModel):
    """The reason of a refusal."""

    code: str


def connect_people(settings: Settings) -> httpx.Client:
    """Open connections to the service.

    Args:
        settings: Process settings.

    Returns:
        A client that sends the key of the service.
    """
    key = service_key(settings.oidc_client_secret)
    return httpx.Client(
        base_url=settings.people_url, timeout=_TIMEOUT, headers={"Authorization": f"Bearer {key}"}
    )


@dataclass(frozen=True)
class People:
    """The people of the login server."""

    http: httpx.Client

    def everybody(self) -> list[Person]:
        """List the people.

        Returns:
            The people, by name.

        Raises:
            ApiError: The service gave no list (503).
        """
        try:
            return PeopleOut.model_validate_json(self._send("GET", "/people")).items
        except ValidationError as exc:
            raise _unavailable() from exc

    def add(self, new: NewPerson) -> None:
        """Create an account.

        Args:
            new: The person, with the password.
        """
        self._send("POST", "/people", new)

    def set_role(self, username: str, role: Role) -> None:
        """Give a person another role.

        Args:
            username: The person.
            role: The new role.
        """
        self._send("PUT", f"{_path(username)}/role", RoleIn(role=role))

    def set_password(self, username: str, password: str) -> None:
        """Store the password that a person chose.

        Args:
            username: The person.
            password: The new password.
        """
        self._send("PUT", f"{_path(username)}/password", PasswordIn(password=password))

    def lock(self, username: str) -> None:
        """Make the password of a person worthless.

        Args:
            username: The person.
        """
        self._send("POST", f"{_path(username)}/lock")

    def reset_factor(self, username: str) -> None:
        """Remove the second factor of a person.

        Args:
            username: The person.
        """
        self._send("POST", f"{_path(username)}/factor-reset")

    def remove(self, username: str) -> None:
        """Delete an account.

        Args:
            username: The person.
        """
        self._send("DELETE", _path(username))

    def mail(self, mail: Mail) -> None:
        """Send a mail.

        Args:
            mail: What it says, and to whom.

        Raises:
            MailFailed: The mail server, or the service, did not take it.
        """
        try:
            self._send("POST", "/mails", mail)
        except ApiError as exc:
            raise MailFailed from exc

    def _send(self, method: str, path: str, body: BaseModel | None = None) -> bytes:
        """Call the service, and turn a refusal into an answer of this API."""
        content = body.model_dump_json() if body is not None else None
        try:
            reply = self.http.request(
                method, path, content=content, headers={"Content-Type": "application/json"}
            )
        except httpx.HTTPError as exc:
            raise _unavailable() from exc
        if reply.is_success:
            return reply.content
        try:
            code = _Code.model_validate_json(reply.content).code
        except ValidationError as exc:
            raise _unavailable() from exc
        if code not in _MESSAGES:
            raise _unavailable()
        raise ApiError(reply.status_code, code, _MESSAGES[code])


def _path(username: str) -> str:
    """Write the path of a person. A name can hold no slash that means something."""
    return f"/people/{quote(username, safe='')}"


def _unavailable() -> ApiError:
    """Build the answer for a service that does not work."""
    return ApiError(503, "people_unavailable", "the list of people does not answer")
