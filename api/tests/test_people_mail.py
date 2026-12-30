"""The mails about accounts, and the servers that take them."""

from datetime import UTC, datetime

import pytest

from peoplekit import text_of
from sports_api.people_mail import Mail, Writer

_WRITER = Writer("https://races.example.org", "auth.example.org", "Corridas <corridas@example.org>")
_MOMENT = datetime(2027, 1, 12, 9, 5, tzinfo=UTC)


def _mail(kind: str, **more: str) -> Mail:
    """Write what the API would ask for."""
    base = {"kind": kind, "username": "rui", "name": "Rui", "email": "rui@example.org"}
    return Mail.model_validate(
        {**base, "token": "t0k3n", "expires_at": _MOMENT.isoformat(), **more}
    )


@pytest.mark.parametrize(
    ("mail", "words"),
    [
        (
            {"kind": "invitation", "role": "reader", "invited_by": "Ana"},
            (
                "Ana convidou-te para o calendário de corridas em races.example.org.",
                "https://races.example.org/convite#t0k3n",
                "12 de janeiro de 2027",
            ),
        ),
        ({"kind": "invitation"}, ("Tens um convite",)),
        (
            {"kind": "password"},
            (
                "https://races.example.org/palavra-passe#t0k3n",
                "12 de janeiro de 2027, às 09:05 (hora de Lisboa)",
            ),
        ),
        ({"kind": "changed"}, ("https://auth.example.org/reset-password/step1",)),
        ({"kind": "factor"}, ("segundo fator da conta rui", "https://auth.example.org/seguranca")),
    ],
)
def test_the_words_of_each_mail(mail: dict[str, str], words: tuple[str, ...]) -> None:
    """The address comes from the settings, and the token stays after the #."""
    written = text_of(_WRITER.write(_mail(**mail)))
    assert [one for one in words if one not in written] == []


def test_a_mail_says_only_what_its_person_needs() -> None:
    """A reader needs no second factor, and the news of a change opens nothing."""
    invitation = _WRITER.write(_mail("invitation", role="reader"))
    page = text_of(invitation, "html")
    assert 'href="https://races.example.org/convite#t0k3n"' in page
    assert "$" not in page
    assert "autenticação" not in text_of(invitation)
    assert "t0k3n" not in text_of(_WRITER.write(_mail("changed")))


@pytest.mark.parametrize("kind", ["invitation", "password"])
def test_a_link_without_a_time_ends_soon(kind: str) -> None:
    """The mail never names a day that nobody knows."""
    mail = _mail(kind).model_copy(update={"expires_at": None})
    assert "breve" in text_of(_WRITER.write(mail))


def test_a_name_cannot_write_html_or_another_line() -> None:
    """Both are stopped here too, not only where the admin types them."""
    page = text_of(_WRITER.write(_mail("invitation", name="<b>Rui</b>")), "html")
    assert "<b>" not in page and "&lt;b&gt;Rui" in page
    with pytest.raises(ValueError, match="line"):
        _WRITER.write(_mail("invitation", name="Rui\r\nBcc: all@example.org"))
