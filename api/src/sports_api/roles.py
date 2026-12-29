"""The roles of people."""

from typing import Literal

# An operator corrects the catalog. An admin also chooses the models and who has access.
type Role = Literal["reader", "operator", "admin"]

_STORED: dict[str, Role] = {"operator": "operator", "admin": "admin"}


def stored_role(text: str) -> Role:
    """Read a role of the database.

    Args:
        text: The stored text.

    Returns:
        The role. One that this version does not know only reads.
    """
    return _STORED.get(text, "reader")
