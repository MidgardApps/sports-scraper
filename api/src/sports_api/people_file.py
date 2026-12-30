"""The people of the login server: read and change its list of accounts, and nothing else.

The login server watches this file and reads each change at once. It writes the file itself when a
person changes the password, as YAML and in place. So this module reads YAML too, and writes in
place.
"""

import json
import os
import secrets
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

import yaml
from cryptography.hazmat.primitives.kdf.argon2 import Argon2id
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from zxcvbn import zxcvbn

from sports_api.roles import Role

type Refusal = Literal["person_exists", "no_person", "last_admin", "easy_to_guess", "unreadable"]

GROUPS: dict[Role, str] = {
    "admin": "sports-admins",
    "operator": "sports-operators",
    "reader": "sports-readers",
}
MIN_PASSWORD = 12
MAX_PASSWORD = 128
# What the login page asks for (`password_policy` in deploy/authelia.yml).
_MIN_SCORE = 3
# The time that zxcvbn needs grows with the square of the length, so only the start is judged.
_JUDGED = 72


class Refused(Exception):
    """The list did not change, for a reason that the caller can tell."""

    def __init__(self, code: Refusal) -> None:
        super().__init__(code)
        self.code = code


class _Entry(BaseModel):
    """One account, as the login server stores it. Fields that this version does not know stay."""

    model_config = ConfigDict(extra="allow", coerce_numbers_to_str=True)

    disabled: bool = False
    displayname: str
    password: str
    email: str = ""
    groups: list[str] | None = None


class _People(BaseModel):
    """The whole file."""

    model_config = ConfigDict(extra="allow")

    users: dict[str, _Entry] = Field(default_factory=dict)


class Person(BaseModel):
    """What others may know about an account. The hash of the password never leaves this module."""

    username: str
    name: str
    email: str
    role: Role | None
    is_locked: bool


class NewPerson(BaseModel):
    """An account to create."""

    username: str
    name: str
    email: str
    role: Role
    password: str


def hash_password(password: str) -> str:
    """Hash a password as deploy/authelia.yml says.

    Args:
        password: The password.

    Returns:
        The hash in the PHC format.
    """
    made = Argon2id(
        salt=os.urandom(16), length=32, iterations=2, lanes=1, memory_cost=19456
    ).derive_phc_encoded(password.encode())
    return made if isinstance(made, str) else bytes(made).decode()


def check_password(password: str, words: list[str]) -> None:
    """Refuse a password that is easy to guess, as the login page does.

    Args:
        password: The password.
        words: Name and address of the person, which an attacker tries first.

    Raises:
        Refused: It is too short, too long, or easy to guess.
    """
    is_fit = MIN_PASSWORD <= len(password) <= MAX_PASSWORD and password.isprintable()
    if not is_fit or _score(password[:_JUDGED], words) < _MIN_SCORE:
        raise Refused("easy_to_guess")


def _score(password: str, words: list[str]) -> int:
    """Return how hard a password is to guess, from 0 to 4."""
    return int(zxcvbn(password, user_inputs=words)["score"])


def _role(entry: _Entry) -> Role | None:
    """Return the strongest role of the groups, as the API does at a sign-in."""
    return next((role for role, group in GROUPS.items() if group in (entry.groups or [])), None)


def _person(username: str, entry: _Entry) -> Person:
    """Describe an account without its password."""
    return Person(
        username=username,
        name=entry.displayname,
        email=entry.email,
        role=_role(entry),
        is_locked=entry.disabled,
    )


def _in_group(entry: _Entry, role: Role) -> list[str]:
    """Return the groups with one role, and keep the groups of anything else."""
    return [item for item in entry.groups or [] if item not in GROUPS.values()] + [GROUPS[role]]


# After it has read the file, the login server ignores and forgets every change for half a second.
# Without a second look, the second of two quick removals would leave an account that works.
SETTLE_SECONDS = 0.7


@dataclass
class PeopleFile:
    """The list of accounts. One change at a time, so two admins cannot undo each other."""

    path: Path
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def everybody(self) -> list[Person]:
        """List the people.

        Returns:
            The people, by name.
        """
        with self._lock:
            found = [_person(*item) for item in self._read().users.items()]
        return sorted(found, key=lambda one: (one.name.casefold(), one.username))

    def require(self, username: str) -> None:
        """Refuse a person who has no account.

        Args:
            username: The person.
        """
        with self._lock:
            _entry_of(self._read(), username)

    def add(self, new: NewPerson) -> None:
        """Create an account.

        Args:
            new: The person, with the password.
        """
        check_password(new.password, [new.username, new.name, new.email])
        entry = _Entry(
            disabled=False,
            displayname=new.name,
            password=hash_password(new.password),
            email=new.email,
            groups=[GROUPS[new.role]],
        )

        def change(people: _People) -> None:
            """Add the entry."""
            if new.username in people.users:
                raise Refused("person_exists")
            people.users[new.username] = entry

        self._change(change)

    def set_role(self, username: str, role: Role) -> None:
        """Give a person another role.

        Args:
            username: The person.
            role: The new role.
        """

        def change(people: _People) -> None:
            """Replace the group."""
            entry = _entry_of(people, username)
            entry.groups = _in_group(entry, role)

        self._change(change)

    def set_password(self, username: str, password: str) -> None:
        """Store the password that a person chose, and open a locked account.

        Args:
            username: The person.
            password: The new password.
        """

        def change(people: _People) -> None:
            """Replace the hash."""
            entry = _entry_of(people, username)
            check_password(password, [username, entry.displayname, entry.email])
            entry.password = hash_password(password)
            entry.disabled = False

        self._change(change)

    def lock(self, username: str) -> None:
        """Make the password worthless and end the login, until the person chooses a new one.

        Args:
            username: The person.
        """

        def change(people: _People) -> None:
            """Nobody knows the new password, and the login server drops a disabled person."""
            entry = _entry_of(people, username)
            entry.password = hash_password(secrets.token_urlsafe(48))
            entry.disabled = True

        self._change(change)

    def remove(self, username: str) -> None:
        """Delete an account.

        Args:
            username: The person.
        """

        def change(people: _People) -> None:
            """Drop the entry."""
            _entry_of(people, username)
            del people.users[username]

        self._change(change)

    def _change(self, change: Callable[[_People], None]) -> None:
        """Apply a change to the file as it is now. The last admin who can sign in always stays."""
        with self._lock:
            people = self._read()
            had_admin = _has_admin(people)
            change(people)
            if had_admin and not _has_admin(people):
                raise Refused("last_admin")
            self._write(people)
            time.sleep(SETTLE_SECONDS)
            self._write_again()

    def _read(self) -> _People:
        """Read the file. JSON is YAML too."""
        try:
            return _People.model_validate(yaml.safe_load(self.path.read_text(encoding="utf-8")))
        except (OSError, yaml.YAMLError, ValidationError):
            # The text of these errors can hold a line of the file, so it is dropped.
            raise Refused("unreadable") from None

    def _write(self, people: _People) -> None:
        """Write in place. A new file would be another one than the login server watches."""
        text = json.dumps(
            people.model_dump(mode="json", exclude_unset=True), indent=2, ensure_ascii=False
        )
        try:
            with self.path.open("r+", encoding="utf-8") as file:
                file.write(f"{text}\n")
                file.truncate()
                file.flush()
                os.fsync(file.fileno())
        except OSError:
            raise Refused("unreadable") from None

    def _write_again(self) -> None:
        """Write the first character once more, so the login server looks at the file again."""
        try:
            with self.path.open("r+b") as file:
                first = file.read(1)
                file.seek(0)
                file.write(first)
        except OSError:
            raise Refused("unreadable") from None


def _entry_of(people: _People, username: str) -> _Entry:
    """Find an account."""
    entry = people.users.get(username)
    if entry is None:
        raise Refused("no_person")
    return entry


def _has_admin(people: _People) -> bool:
    """Return whether an admin can sign in."""
    return any(_role(entry) == "admin" and not entry.disabled for entry in people.users.values())
