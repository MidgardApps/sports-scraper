"""The list of people of a login server, and the mails that leave, for the tests."""

import json
import re
import smtplib
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from email.message import EmailMessage
from pathlib import Path

import httpx
import httpx2
import pytest
from callapi import call, code_of
from pydantic import SecretStr, TypeAdapter
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.testclient import TestClient

from accesskit import ORIGIN, cookies_of
from sports_api.app import create_app
from sports_api.config import Settings
from sports_api.models import AccountLink, KnownPerson
from sports_api.people_factor import FactorResets, NoAnswer
from sports_api.people_mail import MailServer
from sports_api.people_service import PeopleSettings, make_app, service_key
from sports_api.schema_people import InvitationOut, InvitationsOut, PeopleListOut, PersonOut

SECRET = SecretStr("shared-with-the-login")
USERS = TypeAdapter(dict[str, dict[str, dict[str, object]]])
# What the list holds as the password of Rui.
OLD = "h2"
GOOD = "cavalo bateria agrafo correto"
START = {
    "users": {
        "chefe": {
            "displayname": "Ana",
            "password": "h1",
            "email": "ana@example.org",
            "groups": ["sports-admins"],
        },
        "rui": {
            "displayname": "Rui",
            "password": OLD,
            "email": "rui@example.org",
            "groups": ["sports-operators", "other-app"],
            "extra": {"kept": True},
        },
    }
}


@dataclass
class Club:
    """An admin at the console, the list of people, and every mail."""

    admin: TestClient
    stranger: TestClient
    session: Session
    file: Path
    mails: list[EmailMessage] = field(default_factory=list)
    mail_works: bool = True
    service_works: bool = True
    # What the helper of the login server says, and for whom it was asked.
    helper_says: str = "done"
    resets: list[str] = field(default_factory=list)

    def users(self) -> dict[str, dict[str, object]]:
        """Read the file as the login server does."""
        return USERS.validate_json(self.file.read_bytes())["users"]

    def ask(self, method: str, path: str, **body: str | bool) -> httpx2.Response:
        """Call a route as the admin."""
        return call(self.admin, method, f"/api/v1/admin{path}", headers=ORIGIN, body=body or None)

    def refusal(self, method: str, path: str, **body: str | bool) -> tuple[int, str]:
        """Return why a call was refused."""
        reply = self.ask(method, path, **body)
        return reply.status_code, code_of(reply)

    def age(self, days: int) -> None:
        """Make every link older."""
        for row in self.session.scalars(select(AccountLink)):
            row.expires_at -= timedelta(days=days)
        self.session.commit()

    def open_link(self, action: str, **body: str) -> httpx2.Response:
        """Call a route of a link without a login."""
        return call(self.stranger, "POST", f"/api/v1/account-links/{action}", body=body)

    def invite(self, username: str = "vitor", role: str = "reader") -> InvitationOut:
        """Invite somebody."""
        reply = self.ask(
            "POST",
            "/invitations",
            username=username,
            name=f"Pessoa {username}",
            email=f"{username}@example.org",
            role=role,
        )
        assert reply.status_code == 201, reply.text
        return InvitationOut.model_validate_json(reply.content)

    def invitations(self) -> list[InvitationOut]:
        """List the invitations."""
        reply = self.ask("GET", "/invitations")
        return InvitationsOut.model_validate_json(reply.content).items

    def people(self) -> dict[str, PersonOut]:
        """List the people."""
        reply = self.ask("GET", "/people")
        return {one.username: one for one in PeopleListOut.model_validate_json(reply.content).items}

    def last_token(self) -> str:
        """Read the token of the newest mail."""
        found = re.search(r"https?://\S+/(?:convite|palavra-passe)#(\S+)", text_of(self.mails[-1]))
        assert found is not None
        return found.group(1)


def text_of(mail: EmailMessage, kind: str = "plain") -> str:
    """Return one part of a mail."""
    body = mail.get_body((kind,))
    assert body is not None
    return str(body.get_content())


def know(session: Session, username: str, subject: str) -> None:
    """Remember that a person has signed in."""
    session.add(
        KnownPerson(
            username=username,
            subject=subject,
            last_login_on=datetime(2026, 12, 1, tzinfo=UTC).date(),
        )
    )
    session.commit()


@contextmanager
def helper(folder: Path, word: str) -> Iterator[list[str]]:
    """Answer the questions in a folder as deploy/factor-reset.sh does, and note the names."""
    asked: list[str] = []
    is_over = threading.Event()

    def answer() -> None:
        """Look for questions until the test ends."""
        while not is_over.wait(0.01):
            for question in folder.glob("*.ask"):
                asked.append(question.stem)
                question.unlink()
                question.with_suffix(".done").write_text(word, encoding="utf-8")

    thread = threading.Thread(target=answer)
    thread.start()
    try:
        yield asked
    finally:
        is_over.set()
        thread.join()


@contextmanager
def service(file: Path) -> Iterator[TestClient]:
    """Run the service that changes the file."""
    settings = PeopleSettings(
        users_file=file,
        public_url="https://races.example.org",
        auth_host="auth.example.org",
        oidc_client_secret=SECRET,
        mail_from="Corridas <corridas@example.org>",
        mail_file=file.with_name("mail.txt"),
        resets_dir=file.parent,
    )
    with TestClient(make_app(settings), base_url="http://people:8001") as client:
        client.headers["Authorization"] = f"Bearer {service_key(SECRET)}"
        yield client


@contextmanager
def club_of(
    settings: Settings, session: Session, folder: Path, patch: pytest.MonkeyPatch
) -> Iterator[Club]:
    """Build the API and the service, and join them without a network."""
    file = folder / "users.json"
    file.write_text(json.dumps(START), encoding="utf-8")
    ready = settings.model_copy(
        update={"people_url": "http://people:8001", "oidc_client_secret": SECRET}
    )
    app = create_app(ready)
    club = Club(TestClient(app), TestClient(app), session, file)
    club.admin.cookies.update(cookies_of(session, "Ana", "admin"))
    know(session, "chefe", "Ana")

    def send(_server: MailServer, message: EmailMessage) -> None:
        """Keep a mail, or fail as a real server does."""
        if not club.mail_works:
            raise smtplib.SMTPRecipientsRefused({})
        club.mails.append(message)

    def reset(_resets: FactorResets, username: str) -> None:
        """Answer as the helper does."""
        club.resets.append(username)
        if club.helper_says != "done":
            raise NoAnswer

    patch.setattr(MailServer, "send", send)
    patch.setattr(FactorResets, "reset", reset)
    with service(file) as people:

        def answer(request: httpx.Request) -> httpx.Response:
            """Pass a request on to the service."""
            if not club.service_works:
                raise httpx.ConnectError("down", request=request)
            sent = people.request(
                request.method,
                request.url.raw_path.decode(),
                content=request.read(),
                headers=dict(request.headers),
            )
            return httpx.Response(sent.status_code, content=sent.content)

        def connect(_settings: Settings) -> httpx.Client:
            """Reach the service of the tests, with the key that the API would send."""
            return httpx.Client(
                base_url="http://people:8001",
                headers={"Authorization": f"Bearer {service_key(_settings.oidc_client_secret)}"},
                transport=httpx.MockTransport(answer),
            )

        patch.setattr("sports_api.routes_people.connect_people", connect)
        yield club
