"""A small service that changes the people of the login server, and sends the mails about it.

Only the API reaches it. It holds what the API must not have, because the internet reaches the API:
the hashes of the passwords, and the password of the mail server. It answers with neither.
"""

import hashlib
import hmac
import smtplib
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, FastAPI, Request, params
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from sports_api.logging import configure_logging, get_logger, warn
from sports_api.people_factor import FactorResets, NoAnswer
from sports_api.people_file import NewPerson, PeopleFile, Person, Refusal, Refused
from sports_api.people_mail import Mail, MailServer, Writer
from sports_api.roles import Role

_STATUS: dict[Refusal, int] = {
    "person_exists": 409,
    "last_admin": 409,
    "no_person": 404,
    "easy_to_guess": 422,
    "unreadable": 500,
}


class PeopleSettings(BaseSettings):
    """The settings of this service. Compose passes a variable that is not set as an empty text."""

    model_config = SettingsConfigDict(extra="ignore", env_ignore_empty=True)

    users_file: Path = Path("/auth/users.json")
    # What this service shares with deploy/factor-reset.sh.
    resets_dir: Path = Path("/resets")
    public_url: str
    auth_host: str
    oidc_client_secret: Annotated[SecretStr, Field(min_length=1)]
    smtp_address: str = ""
    smtp_user: str = ""
    smtp_password: SecretStr = SecretStr("")
    mail_from: str = "Corridas <corridas@localhost>"
    # Without a mail server the last mail is here, and the operator passes the link on.
    mail_file: Path = Path("mail.txt")


class RoleIn(BaseModel):
    """The new role of a person."""

    role: Role


class PasswordIn(BaseModel):
    """The new password of a person."""

    password: str


class PeopleOut(BaseModel):
    """Everybody, by name."""

    items: list[Person]


def service_key(client_secret: SecretStr) -> str:
    """Derive the key of this service, so that no other secret has to be made and kept.

    Args:
        client_secret: What the API and the login server share.

    Returns:
        The key, from which nobody can compute the secret.
    """
    secret = client_secret.get_secret_value().encode()
    return hmac.new(secret, b"sports people service", hashlib.sha256).hexdigest()


_bearer = HTTPBearer(auto_error=False)
_Sent = Annotated[HTTPAuthorizationCredentials | None, params.Depends(_bearer)]


@dataclass(frozen=True)
class PeopleService:
    """The routes, and what they need."""

    people: PeopleFile
    resets: FactorResets
    server: MailServer
    writer: Writer
    key: str

    def check(
        self, sent: Annotated[HTTPAuthorizationCredentials | None, params.Depends(_bearer)]
    ) -> None:
        """Refuse a caller without the key.

        Args:
            sent: The key of the caller.

        Raises:
            _NoKey: It is missing or wrong.
        """
        given = sent.credentials if sent is not None else ""
        if not hmac.compare_digest(given.encode(), self.key.encode()):
            raise _NoKey

    def health(self) -> dict[str, str]:
        """Say that the list can be read.

        Returns:
            A fixed text.
        """
        self.people.everybody()
        return {"status": "ok"}

    def everybody(self) -> PeopleOut:
        """List the people.

        Returns:
            The people, by name.
        """
        return PeopleOut(items=self.people.everybody())

    def add(self, body: NewPerson) -> None:
        """Create an account.

        Args:
            body: The person.
        """
        self.people.add(body)

    def set_role(self, username: str, body: RoleIn) -> None:
        """Give a person another role.

        Args:
            username: The person.
            body: The role.
        """
        self.people.set_role(username, body.role)

    def set_password(self, username: str, body: PasswordIn) -> None:
        """Store the password that a person chose.

        Args:
            username: The person.
            body: The password.
        """
        self.people.set_password(username, body.password)

    def lock(self, username: str) -> None:
        """Make the password of a person worthless.

        Args:
            username: The person.
        """
        self.people.lock(username)

    def reset_factor(self, username: str) -> None:
        """Remove the second factor of a person who lost the phone.

        Args:
            username: The person.
        """
        self.people.require(username)
        self.resets.reset(username)

    def remove(self, username: str) -> None:
        """Delete an account, with its second factor, so nobody gets both with the same name.

        Args:
            username: The person.
        """
        self.people.remove(username)
        try:
            self.resets.reset(username)
        except NoAnswer:
            warn("factor_reset_failed")

    def mail(self, body: Mail) -> None:
        """Send a mail, and answer when the mail server has taken it.

        Args:
            body: What it says, and to whom.
        """
        self.server.send(self.writer.write(body))


class _NoKey(Exception):
    """The caller is not the API."""


def _say(code: str, status: int) -> JSONResponse:
    """Answer with a code that the API knows."""
    body: dict[str, str] = {"code": code}
    return JSONResponse(body, status_code=status)


def _no_key(_request: Request, _error: Exception) -> JSONResponse:
    """Answer a caller without the key."""
    return _say("unauthorized", 401)


def _refused(_request: Request, error: Exception) -> JSONResponse:
    """Say why the list did not change."""
    code: Refusal = error.code if isinstance(error, Refused) else "unreadable"
    if code == "unreadable":
        get_logger().error("people_unreadable")
    return _say(code, _STATUS[code])


def _no_answer(_request: Request, _error: Exception) -> JSONResponse:
    """Say that the second factor is still there, or may be."""
    warn("factor_reset_failed")
    return _say("factor_not_reset", 503)


def _mail_failed(_request: Request, error: Exception) -> JSONResponse:
    """Say that no mail left. The text of the error can hold an address, so its kind is enough."""
    warn("mail_failed", reason=type(error).__name__)
    return _say("mail_failed", 502)


def make_app(settings: PeopleSettings) -> FastAPI:
    """Build the service.

    Args:
        settings: Its settings.

    Returns:
        The app. It has no API document, because only the API of the same version calls it.
    """
    server = MailServer(
        settings.smtp_address,
        settings.smtp_user,
        settings.smtp_password.get_secret_value(),
        settings.mail_file,
    )
    service = PeopleService(
        PeopleFile(settings.users_file),
        FactorResets(settings.resets_dir),
        server,
        Writer(settings.public_url, settings.auth_host, settings.mail_from),
        service_key(settings.oidc_client_secret),
    )
    router = APIRouter(dependencies=[params.Depends(service.check)])
    router.get("/people")(service.everybody)
    router.post("/people", status_code=204)(service.add)
    router.put("/people/{username}/role", status_code=204)(service.set_role)
    router.put("/people/{username}/password", status_code=204)(service.set_password)
    router.post("/people/{username}/lock", status_code=204)(service.lock)
    router.post("/people/{username}/factor-reset", status_code=204)(service.reset_factor)
    router.delete("/people/{username}", status_code=204)(service.remove)
    router.post("/mails", status_code=204)(service.mail)
    app = FastAPI(openapi_url=None, redirect_slashes=False)
    app.get("/health")(service.health)
    app.include_router(router)
    app.add_exception_handler(Refused, _refused)
    app.add_exception_handler(_NoKey, _no_key)
    app.add_exception_handler(NoAnswer, _no_answer)
    app.add_exception_handler(smtplib.SMTPException, _mail_failed)
    app.add_exception_handler(OSError, _mail_failed)
    return app


def __getattr__(name: str) -> FastAPI:
    """Build the app on first access, so an import needs no settings.

    Args:
        name: Attribute requested by uvicorn.

    Returns:
        The app when `name` is `app`.

    Raises:
        AttributeError: Any name other than `app`.
    """
    if name == "app":
        configure_logging()
        return make_app(PeopleSettings())
    raise AttributeError(name)
