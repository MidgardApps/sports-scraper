"""The mails about accounts: an invitation, a link for a new password, and the news of a change.

They look like the ones of the login server in deploy/login-mail/. No text of a mail is ever logged.
"""

import smtplib
import ssl
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid, parseaddr
from html import escape
from pathlib import Path
from string import Template
from typing import Literal
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from pydantic import BaseModel

from sports_api.roles import Role

type MailKind = Literal["invitation", "password", "changed", "factor"]

_APP = "Calendário de corridas"
_LISBON = ZoneInfo("Europe/Lisbon")
_SECONDS = 8
_MONTHS = (
    *("janeiro", "fevereiro", "março", "abril", "maio", "junho"),
    *("julho", "agosto", "setembro", "outubro", "novembro", "dezembro"),
)
_ROLES: dict[Role, str] = {"reader": "Leitor", "operator": "Operador", "admin": "Administrador"}
_LINE = '<p class="{0}" style="margin: 0 0 16px; font-size: {1}px; line-height: 1.5; color: {2}">'
_INK = _LINE.format("ink", 15, "#0f172a") + "{}</p>"
_SOFT = _LINE.format("soft", 13, "#475569") + "{}</p>"
_BODY = Template(Path(__file__).with_name("people_mail.html").read_text(encoding="utf-8"))


class Mail(BaseModel):
    """What the API asks for. The addresses in the mail come from the settings, never from here."""

    kind: MailKind
    username: str
    name: str
    email: str
    role: Role | None = None
    invited_by: str = ""
    token: str = ""
    expires_at: datetime | None = None


@dataclass(frozen=True)
class MailServer:
    """Where mails go. Without an address they go to a file, as those of the login server do."""

    address: str
    user: str
    password: str
    file: Path

    def send(self, message: EmailMessage) -> None:
        """Send a mail, and wait until the server has taken it.

        Args:
            message: The mail.
        """
        if not self.address:
            self.file.write_text(_readable(message), encoding="utf-8")
            return
        with self._connect() as link:
            if self.user:
                link.login(self.user, self.password)
            link.send_message(message)

    def _connect(self) -> smtplib.SMTP:
        """Open a connection. Only the local stack has a server without TLS."""
        parts = urlsplit(self.address)
        host = parts.hostname or ""
        if parts.scheme == "submissions":
            return smtplib.SMTP_SSL(host, parts.port or 465, timeout=_SECONDS, context=_tls())
        link = smtplib.SMTP(host, parts.port or 587, timeout=_SECONDS)
        if parts.scheme != "smtp+plain":
            link.starttls(context=_tls())
        return link


def _tls() -> ssl.SSLContext:
    """Check the certificate, and refuse a mail server without TLS 1.3."""
    context = ssl.create_default_context()
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    return context


@dataclass(frozen=True)
class _Text:
    """The words of one mail. A line of ``small`` stands below the button."""

    subject: str
    lines: tuple[str, ...]
    button: str
    link: str
    small: tuple[str, ...]


@dataclass(frozen=True)
class Writer:
    """Writes the mails of one app."""

    public_url: str
    auth_host: str
    sender: str

    def write(self, mail: Mail) -> EmailMessage:
        """Build a mail with a text and an HTML part.

        Args:
            mail: What it says, and to whom.

        Returns:
            The mail.
        """
        kinds: dict[MailKind, Callable[[Mail], _Text]] = {
            "invitation": self._invitation,
            "password": self._password,
            "changed": self._changed,
            "factor": self._factor,
        }
        text = kinds[mail.kind](mail)
        message = EmailMessage()
        message["Subject"] = text.subject
        message["From"] = self.sender
        message["To"] = formataddr((mail.name, mail.email))
        message["Date"] = formatdate()
        message["Message-ID"] = make_msgid(domain=parseaddr(self.sender)[1].rpartition("@")[2])
        message["Auto-Submitted"] = "auto-generated"
        message.set_content(self._plain(mail, text))
        message.add_alternative(self._html(mail, text), subtype="html")
        return message

    @property
    def _host(self) -> str:
        """The address of the app as people read it."""
        return urlsplit(self.public_url).netloc

    def _link(self, path: str, mail: Mail) -> str:
        """Put the token after the #, which a browser sends to no server."""
        return f"{self.public_url.rstrip('/')}{path}#{mail.token}"

    def _invitation(self, mail: Mail) -> _Text:
        """Write to somebody who has no account yet."""
        by = f"{mail.invited_by} convidou-te" if mail.invited_by else "Tens um convite"
        role = _ROLES[mail.role or "reader"]
        small = [
            f"O convite funciona uma vez e é válido até {_day(mail.expires_at)}. "
            "Não o partilhes com ninguém.",
        ]
        if mail.role in ("operator", "admin"):
            small.append(
                "Na primeira entrada vais precisar também de uma aplicação de autenticação no "
                "telemóvel, por exemplo Google Authenticator ou Aegis."
            )
        small.append("Não esperavas este convite? Podes ignorar esta mensagem.")
        return _Text(
            f"Convite para o {_APP}",
            (
                f"{by} para o calendário de corridas em {self._host}.",
                f"O teu nome para entrar é {mail.username} e a tua função é {role}. "
                "Só falta escolheres a palavra-passe:",
            ),
            "Aceitar o convite",
            self._link("/convite", mail),
            tuple(small),
        )

    def _password(self, mail: Mail) -> _Text:
        """Write to somebody who needs a new password."""
        return _Text(
            f"{_APP}: escolhe a tua palavra-passe",
            (
                f"Quem gere o calendário em {self._host} enviou-te esta ligação para escolheres "
                "uma palavra-passe.",
                f"O teu nome para entrar é {mail.username}.",
            ),
            "Escolher a palavra-passe",
            self._link("/palavra-passe", mail),
            (
                f"A ligação funciona uma vez e expira a {_moment(mail.expires_at)}. "
                "Não a partilhes com ninguém.",
                "Não pediste ajuda? Avisa quem gere o calendário.",
            ),
        )

    def _changed(self, mail: Mail) -> _Text:
        """Tell a person that the password is another one now."""
        return _Text(
            f"{_APP}: a tua palavra-passe mudou",
            (
                f"A palavra-passe da conta {mail.username} em {self._host} foi alterada. "
                "Se foste tu, não precisas de fazer nada.",
                "Não foste tu? Muda já a palavra-passe e avisa quem gere o calendário:",
            ),
            "Mudar a palavra-passe",
            f"https://{self.auth_host}/reset-password/step1",
            (),
        )

    def _factor(self, mail: Mail) -> _Text:
        """Tell a person that an admin removed the second factor."""
        return _Text(
            f"{_APP}: o teu segundo fator foi removido",
            (
                f"Quem gere o calendário em {self._host} removeu o segundo fator da conta "
                f"{mail.username}, porque perdeste o telemóvel ou a chave de acesso. "
                "Já podes ligar um novo:",
            ),
            "Ligar um segundo fator",
            f"https://{self.auth_host}/seguranca",
            (
                "Não pediste isto? Muda já a palavra-passe e avisa quem gere o calendário.",
                "Se és operador ou administrador, a próxima entrada também te pede um novo.",
            ),
        )

    def _plain(self, mail: Mail, text: _Text) -> str:
        """Write the part without HTML."""
        parts = [f"{_APP}\n{self._host}", f"Olá, {mail.name}!", *text.lines, text.link, *text.small]
        return "\n\n".join(parts) + "\n"

    def _html(self, mail: Mail, text: _Text) -> str:
        """Write the HTML part. Every word from outside is escaped."""
        return _BODY.substitute(
            title=escape(text.subject),
            address=escape(self.public_url),
            host=escape(self._host),
            hello=escape(f"Olá, {mail.name}!"),
            lines="".join(_INK.format(self._linked(line)) for line in text.lines),
            link=escape(text.link),
            button=escape(text.button),
            small="".join(_SOFT.format(escape(line)) for line in text.small),
        )

    def _linked(self, line: str) -> str:
        """Make a link of the address, because a mail program would paint its own one blue."""
        address = (
            f'<a class="link" href="{escape(self.public_url)}" '
            f'style="color: #065f46; font-weight: 600">{escape(self._host)}</a>'
        )
        return escape(line).replace(escape(self._host), address)


def _day(moment: datetime | None) -> str:
    """Write a day as people in Portugal read it."""
    if moment is None:
        return "breve"
    local = moment.astimezone(_LISBON)
    return f"{local.day} de {_MONTHS[local.month - 1]} de {local.year}"


def _moment(moment: datetime | None) -> str:
    """Write a day and a time."""
    if moment is None:
        return "breve"
    return f"{_day(moment)}, às {moment.astimezone(_LISBON):%H:%M} (hora de Lisboa)"


def _readable(message: EmailMessage) -> str:
    """Write a mail with its text part, for the operator of a stack without a mail server."""
    body = message.get_body(("plain",))
    text = body.get_content() if body is not None else ""
    return f"To: {message['To']}\nSubject: {message['Subject']}\n\n{text}"
