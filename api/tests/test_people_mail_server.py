"""The mail servers that take the mails about accounts."""

import smtplib
import ssl
from datetime import UTC, datetime
from pathlib import Path

import pytest
from callapi import call, code_of
from dev.mailbox import Mailbox

from peoplekit import service
from sports_api.people_mail import Mail, MailServer, Writer

_WRITER = Writer("https://races.example.org", "auth.example.org", "Corridas <corridas@example.org>")
_MOMENT = datetime(2027, 1, 12, 9, 5, tzinfo=UTC)


def _mail(kind: str, **more: str) -> Mail:
    """Write what the API would ask for."""
    base = {"kind": kind, "username": "rui", "name": "Rui", "email": "rui@example.org"}
    return Mail.model_validate(
        {**base, "token": "t0k3n", "expires_at": _MOMENT.isoformat(), **more}
    )


def test_a_real_mail_server_gets_the_mail(people_list: Path) -> None:
    """The one of the local stack. A refusal and a silent server give the same answer."""
    with Mailbox("127.0.0.1", 0) as mailbox:
        mailbox.start()
        port = mailbox.server_address[1]
        MailServer(f"smtp+plain://127.0.0.1:{port}", "", "", people_list).send(
            _WRITER.write(_mail("password"))
        )
        assert "/palavra-passe#t0k3n" in mailbox.text_for("rui@example.org")
        assert mailbox.text_for("ana@example.org") == ""
        with service(people_list) as client:
            server = MailServer(f"smtp+plain://127.0.0.1:{port}", "", "", people_list)
            assert server.address
            with pytest.raises(smtplib.SMTPRecipientsRefused):
                server.send(_WRITER.write(_mail("password", email="refused@example.org")))
            assert call(client, "GET", "/health").status_code == 200
        mailbox.shutdown()


def test_a_failed_mail_says_only_its_kind(
    people_list: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The text of the error holds the address, so it goes nowhere."""

    def refuse(_self: MailServer, _message: object) -> None:
        """Fail as smtplib does."""
        raise smtplib.SMTPRecipientsRefused({"rui@example.org": (550, b"no")})

    monkeypatch.setattr(MailServer, "send", refuse)
    with service(people_list) as client:
        body = _mail("changed").model_dump(mode="json")
        reply = call(client, "POST", "/mails", body=body)
    assert (reply.status_code, code_of(reply)) == (502, "mail_failed")
    assert "rui@example.org" not in capsys.readouterr().out


def test_without_a_mail_server_the_mail_is_in_a_file(people_list: Path) -> None:
    """The operator of the stack passes the link on."""
    with service(people_list) as client:
        body = _mail("password").model_dump(mode="json")
        assert call(client, "POST", "/mails", body=body).status_code == 204
    kept = people_list.with_name("mail.txt").read_text(encoding="utf-8")
    assert kept.startswith("To: Rui <rui@example.org>") and "#t0k3n" in kept


class _Link:
    """A connection that remembers what happened."""

    log: list[str] = []

    def __init__(self, host: str, port: int, **options: object) -> None:
        context = options.get("context")
        version = context.minimum_version.name if isinstance(context, ssl.SSLContext) else "none"
        self.log.append(f"{type(self).__name__} {host}:{port} {version}")

    def __enter__(self) -> "_Link":
        return self

    def __exit__(self, *_: object) -> None:
        self.log.append("quit")

    def starttls(self, context: ssl.SSLContext) -> None:
        """Check that the certificate counts."""
        self.log.append(f"starttls {context.check_hostname} {context.minimum_version.name}")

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
        "Plain mail.example.org:587 none",
        "starttls True TLSv1_3",
        "login corridas",
        "mail",
        "quit",
        "Secure mail.example.org:465 TLSv1_3",
        "login corridas",
        "mail",
        "quit",
    ]
