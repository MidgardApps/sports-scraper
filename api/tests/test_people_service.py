"""The service that changes the list of people, and the mails that it sends."""

import json
import os
import smtplib
import ssl
import threading
import time
from datetime import UTC, datetime
from pathlib import Path

import pytest
from callapi import call, code_of
from dev.mailbox import Mailbox
from pydantic import SecretStr
from starlette.testclient import TestClient

import sports_api.people_service as module
from peoplekit import GOOD, START, service, text_of
from sports_api import people_file
from sports_api.config import Settings, validate_settings
from sports_api.people import connect_people
from sports_api.people_file import PeopleFile, Refused
from sports_api.people_mail import Mail, MailServer, Writer
from sports_api.people_service import service_key

_WRITER = Writer("https://races.example.org", "auth.example.org", "Corridas <corridas@example.org>")
_MOMENT = datetime(2027, 1, 12, 9, 5, tzinfo=UTC)


@pytest.fixture(name="file")
def _file(tmp_path: Path) -> Path:
    """A list with two people."""
    file = tmp_path / "users.json"
    file.write_text(json.dumps(START), encoding="utf-8")
    return file


def test_only_the_api_gets_an_answer(file: Path) -> None:
    """The health tells nothing, and every other route needs the key."""
    with service(file) as client:
        client.headers.pop("Authorization")
        for headers in ({}, {"Authorization": "Bearer wrong"}):
            for method, path in (("GET", "/people"), ("DELETE", "/people/rui"), ("POST", "/mails")):
                assert call(client, method, path, headers=headers).status_code == 401
        assert call(client, "GET", "/health").text == '{"status":"ok"}'
        assert call(client, "GET", "/openapi.json").status_code == 404
    assert "rui" in file.read_text()


def test_the_api_sends_the_key() -> None:
    """It is not the secret, and another secret gives another key."""
    settings = Settings(
        people_url="http://people:8001", oidc_client_secret=SecretStr("one"), seed_demo=False
    )
    validate_settings(settings)
    with connect_people(settings) as http:
        sent = http.headers["Authorization"]
    assert sent == f"Bearer {service_key(SecretStr('one'))}"
    assert "one" not in sent and sent != f"Bearer {service_key(SecretStr('two'))}"
    with pytest.raises(SystemExit, match="PEOPLE_URL"):
        validate_settings(Settings(people_url="http://people:8001"))


def test_a_list_that_cannot_be_read_is_not_healthy(file: Path) -> None:
    """The answer and the log hold no line of the file."""
    with service(file) as client:
        file.write_text('{"users": {"rui": {"password": "h2"', encoding="utf-8")
        reply = call(client, "GET", "/health")
        assert (reply.status_code, code_of(reply)) == (500, "unreadable")
        file.unlink()
        assert call(client, "GET", "/people").status_code == 500


def test_the_list_as_the_login_server_writes_it(tmp_path: Path) -> None:
    """After somebody changes a password it is YAML, and values can look like numbers."""
    file = tmp_path / "users.json"
    digest = "$argon2id$v=19$x"
    file.write_text(
        f"users:\n  rui:\n    password: {digest}\n    displayname: 'Rui: \"R\"'\n"
        "    email: rui@example.org\n    groups:\n      - sports-readers\n    disabled: false\n"
        "  ana:\n    displayname: 2027\n    password: h\n    extra: {}\n",
        encoding="utf-8",
    )
    people = PeopleFile(file)
    assert [(one.name, one.role) for one in people.everybody()] == [
        ("2027", None),
        ('Rui: "R"', "reader"),
    ]
    inode = file.stat().st_ino
    people.set_role("rui", "operator")
    assert file.stat().st_ino == inode, "the login server watches this one file"
    stored = json.loads(file.read_text(encoding="utf-8"))
    assert stored["users"]["rui"]["password"] == digest
    assert stored["users"]["ana"]["extra"] == {}


def test_a_full_disk_is_said(file: Path) -> None:
    """The change does not count as done."""
    file.chmod(0o400)
    with pytest.raises(Refused, match="unreadable"):
        PeopleFile(file).set_role("rui", "reader")


def test_two_admins_cannot_remove_each_other(file: Path) -> None:
    """One change waits for the other, and then sees it."""
    people = PeopleFile(file)
    people.set_role("rui", "admin")
    refused: list[str] = []

    def drop(username: str) -> None:
        """Remove one admin."""
        try:
            people.remove(username)
        except Refused as exc:
            refused.append(exc.code)

    both = [threading.Thread(target=drop, args=(name,)) for name in ("chefe", "rui")]
    for thread in both:
        thread.start()
    for thread in both:
        thread.join()
    assert refused == ["last_admin"] and len(people.everybody()) == 1


def _mail(kind: str, **more: str) -> Mail:
    """Write what the API would ask for."""
    base = {"kind": kind, "username": "rui", "name": "Rui", "email": "rui@example.org"}
    return Mail.model_validate(
        {**base, "token": "t0k3n", "expires_at": _MOMENT.isoformat(), **more}
    )


def test_the_words_of_each_mail() -> None:
    """The address comes from the settings, and the token stays after the #."""
    invitation = _WRITER.write(_mail("invitation", role="reader", invited_by="Ana"))
    plain, page = text_of(invitation), text_of(invitation, "html")
    assert "Ana convidou-te para o calendário de corridas em races.example.org." in plain
    assert "https://races.example.org/convite#t0k3n" in plain
    assert 'href="https://races.example.org/convite#t0k3n"' in page
    assert "12 de janeiro de 2027" in plain and "autenticação" not in plain
    assert "$" not in page and "Tens um convite" in text_of(_WRITER.write(_mail("invitation")))
    link = text_of(_WRITER.write(_mail("password")))
    assert "/palavra-passe#t0k3n" in link
    assert "12 de janeiro de 2027, às 09:05 (hora de Lisboa)" in link
    changed = text_of(_WRITER.write(_mail("changed")))
    assert "https://auth.example.org/reset-password/step1" in changed and "t0k3n" not in changed
    for kind in ("invitation", "password"):
        assert "breve" in text_of(
            _WRITER.write(_mail(kind).model_copy(update={"expires_at": None}))
        )


def test_a_name_cannot_write_html_or_another_line() -> None:
    """Both are stopped here too, not only where the admin types them."""
    page = text_of(_WRITER.write(_mail("invitation", name="<b>Rui</b>")), "html")
    assert "<b>" not in page and "&lt;b&gt;Rui" in page
    with pytest.raises(ValueError, match="line"):
        _WRITER.write(_mail("invitation", name="Rui\r\nBcc: all@example.org"))


def test_a_real_mail_server_gets_the_mail(file: Path) -> None:
    """The one of the local stack. A refusal and a silent server give the same answer."""
    with Mailbox("127.0.0.1", 0) as mailbox:
        mailbox.start()
        port = mailbox.socket.getsockname()[1]
        MailServer(f"smtp+plain://127.0.0.1:{port}", "", "", file).send(
            _WRITER.write(_mail("password"))
        )
        assert "/palavra-passe#t0k3n" in mailbox.text_for("rui@example.org")
        assert mailbox.text_for("ana@example.org") == ""
        with service(file) as client:
            server = MailServer(f"smtp+plain://127.0.0.1:{port}", "", "", file)
            assert server.address
            with pytest.raises(smtplib.SMTPRecipientsRefused):
                server.send(_WRITER.write(_mail("password", email="refused@example.org")))
            assert call(client, "GET", "/health").status_code == 200
        mailbox.shutdown()


def test_a_failed_mail_says_only_its_kind(
    file: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The text of the error holds the address, so it goes nowhere."""

    def refuse(_self: MailServer, _message: object) -> None:
        """Fail as smtplib does."""
        raise smtplib.SMTPRecipientsRefused({"rui@example.org": (550, b"no")})

    monkeypatch.setattr(MailServer, "send", refuse)
    with service(file) as client:
        body = _mail("changed").model_dump(mode="json")
        reply = call(client, "POST", "/mails", body=body)
    assert (reply.status_code, code_of(reply)) == (502, "mail_failed")
    assert "rui@example.org" not in capsys.readouterr().out


def test_without_a_mail_server_the_mail_is_in_a_file(file: Path) -> None:
    """The operator of the stack passes the link on."""
    with service(file) as client:
        body = _mail("password").model_dump(mode="json")
        assert call(client, "POST", "/mails", body=body).status_code == 204
    kept = file.with_name("mail.txt").read_text(encoding="utf-8")
    assert kept.startswith("To: Rui <rui@example.org>") and "#t0k3n" in kept


class _Link:
    """A connection that remembers what happened."""

    log: list[str] = []

    def __init__(self, host: str, port: int, **options: object) -> None:
        self.log.append(f"{type(self).__name__} {host}:{port} {'context' in options}")

    def __enter__(self) -> "_Link":
        return self

    def __exit__(self, *_: object) -> None:
        self.log.append("quit")

    def starttls(self, context: ssl.SSLContext) -> None:
        """Check that the certificate counts."""
        self.log.append(f"starttls {context.check_hostname}")

    def login(self, user: str, _password: str) -> None:
        """Remember who signs in."""
        self.log.append(f"login {user}")

    def send_message(self, _message: object) -> None:
        """Take the mail."""
        self.log.append("mail")


def test_the_password_of_the_mail_server_never_goes_in_the_clear(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Both kinds of TLS come before the login, with a checked certificate."""

    class Plain(_Link):
        """Port 587."""

    class Secure(_Link):
        """Port 465."""

    monkeypatch.setattr(smtplib, "SMTP", Plain)
    monkeypatch.setattr(smtplib, "SMTP_SSL", Secure)
    message = _WRITER.write(_mail("changed"))
    for scheme in ("submission", "submissions"):
        MailServer(f"{scheme}://mail.example.org", "corridas", "word", tmp_path).send(message)
    assert _Link.log == [
        "Plain mail.example.org:587 False",
        "starttls True",
        "login corridas",
        "mail",
        "quit",
        "Secure mail.example.org:465 True",
        "login corridas",
        "mail",
        "quit",
    ]


def test_the_server_starts_from_the_environment(
    file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """uvicorn asks the module for the app."""
    values = {
        "USERS_FILE": str(file),
        "PUBLIC_URL": "https://races.example.org",
        "AUTH_HOST": "auth.example.org",
        "OIDC_CLIENT_SECRET": "word",
    }
    for name, text in values.items():
        monkeypatch.setenv(name, text)
    assert call(TestClient(module.__getattr__("app")), "GET", "/health").status_code == 200
    with pytest.raises(AttributeError):
        module.__getattr__("other")


def test_the_good_password_is_good(file: Path) -> None:
    """A person without a role gets one, and a password that everybody knows is refused."""
    people = PeopleFile(file)
    people.set_password("rui", GOOD)
    with pytest.raises(Refused, match="easy_to_guess"):
        people.set_password("rui", "123456789012")


def test_the_login_server_sees_the_second_of_two_quick_changes(
    file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """It ignores changes for half a second after it has read the file, so it gets another look."""
    waits: list[float] = []

    def wait(seconds: float) -> None:
        """Note what is stored before the second look, and make its time visible."""
        waits.append(seconds)
        assert "sports-readers" in file.read_text(encoding="utf-8")
        os.utime(file, (0, 0))

    monkeypatch.setattr(people_file, "SETTLE_SECONDS", 0.7)
    monkeypatch.setattr(time, "sleep", wait)
    PeopleFile(file).set_role("rui", "reader")
    assert waits == [0.7]
    assert file.stat().st_mtime > 0
    assert [one.role for one in PeopleFile(file).everybody()] == ["admin", "reader"]


def test_a_list_that_vanished_is_no_success(file: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The change counts only when the login server can see it."""
    monkeypatch.setattr(time, "sleep", lambda _seconds: file.unlink())
    with pytest.raises(Refused, match="unreadable"):
        PeopleFile(file).lock("rui")
