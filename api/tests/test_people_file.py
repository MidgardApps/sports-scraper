"""The list of people of the login server, and who else writes it."""

import errno
import os
import threading
import time
from pathlib import Path

import pytest

from peoplekit import GOOD, USERS
from sports_api import people_file
from sports_api.people_file import PeopleFile, Refused


def test_the_list_as_the_login_server_writes_it(people_list: Path) -> None:
    """After somebody changes a password it is YAML, and values can look like numbers."""
    digest = "$argon2id$v=19$x"
    people_list.write_text(
        f"users:\n  rui:\n    password: {digest}\n    displayname: 'Rui: \"R\"'\n"
        "    email: rui@example.org\n    groups:\n      - sports-readers\n    disabled: false\n"
        "  ana:\n    displayname: 2027\n    password: h\n    extra: {}\n",
        encoding="utf-8",
    )
    people = PeopleFile(people_list)
    assert [(one.name, one.role) for one in people.everybody()] == [
        ("2027", None),
        ('Rui: "R"', "reader"),
    ]
    inode = people_list.stat().st_ino
    people.set_role("rui", "operator")
    assert people_list.stat().st_ino == inode, "the login server watches this one file"
    stored = USERS.validate_json(people_list.read_bytes())["users"]
    assert (stored["rui"]["password"], stored["ana"]["extra"]) == (digest, {})


def test_a_full_disk_is_said(people_list: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The change does not count as done."""

    def full(_file: int) -> None:
        """Fail as a disk without space does. Permissions would not stop a test that runs as root."""
        raise OSError(errno.ENOSPC, "No space left on device")

    monkeypatch.setattr(os, "fsync", full)
    with pytest.raises(Refused, match="unreadable"):
        PeopleFile(people_list).set_role("rui", "reader")


def test_two_admins_cannot_remove_each_other(people_list: Path) -> None:
    """One change waits for the other, and then sees it."""
    people = PeopleFile(people_list)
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


def test_the_good_password_is_good(people_list: Path) -> None:
    """A person without a role gets one, and a password that everybody knows is refused."""
    people = PeopleFile(people_list)
    people.set_password("rui", GOOD)
    with pytest.raises(Refused, match="easy_to_guess"):
        people.set_password("rui", "123456789012")


def test_the_login_server_sees_the_second_of_two_quick_changes(
    people_list: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """It ignores changes for half a second after it has read the people_list, so it gets another look."""
    waits: list[float] = []

    def wait(seconds: float) -> None:
        """Note what is stored before the second look, and make its time visible."""
        waits.append(seconds)
        assert "sports-readers" in people_list.read_text(encoding="utf-8")
        os.utime(people_list, (0, 0))

    monkeypatch.setattr(people_file, "SETTLE_SECONDS", 0.7)
    monkeypatch.setattr(time, "sleep", wait)
    PeopleFile(people_list).set_role("rui", "reader")
    assert waits == [0.7]
    assert people_list.stat().st_mtime > 0
    assert [one.role for one in PeopleFile(people_list).everybody()] == ["admin", "reader"]


def test_a_list_that_vanished_is_no_success(
    people_list: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The change counts only when the login server can see it."""
    monkeypatch.setattr(time, "sleep", lambda _seconds: people_list.unlink())
    with pytest.raises(Refused, match="unreadable"):
        PeopleFile(people_list).lock("rui")
