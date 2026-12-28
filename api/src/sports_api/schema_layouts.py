"""A masked sample of a list of results, and which column holds what. No list ever comes here."""

import re
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, field_validator

MAX_COLUMNS = 24
# Letters only as A and a, digits only as 9: "Aaaa Aaaaa", "9:99:99".
_SHAPE = re.compile(r"(?:[Aa9]|[^\w]|_)*")
# A code such as M40 or DNF. A name has more letters, or a small one, or no digit.
_CODE = re.compile(r"[A-Z]{1,3}|[A-Z]{0,5}[-+]?\d{1,3}[-+]?[A-Z]{0,3}")
_LONG_NUMBER = re.compile(r"\d{4}")
# Sexes, age groups, and those who did not finish. A bib such as F12 and a club such as ACB21 look
# like a code and are not in this list. Skadi has the same list for its own lists.
_KNOWN_CODES = frozenset(
    {"M", "F", "H", "D", "SEN", "JUN", "JUV", "VET", "DNF", "DNS", "DSQ", "DQ"}
)
_AGE_GROUP = re.compile(
    r"(?:[MFHDUV]|VM|VF|SM|SF|MV|FV|VET[MF]?|SEN|MAST|SUB)(?:1[4-9]|2[0-3]|[2-9][05])"
)

type TwoPartTime = Literal["minutes_seconds", "hours_minutes"]


def _masked(value: str) -> str:
    """Refuse a value that somebody could read."""
    if _SHAPE.fullmatch(value) is None:
        raise ValueError("a shape has only A, a, 9, spaces, and punctuation")
    return value


def _code(value: str) -> str:
    """Refuse everything but a short code."""
    if _CODE.fullmatch(value) is None:
        raise ValueError("a code has at most 3 letters, or letters with a number")
    return value


def _title(value: str) -> str:
    """Refuse a title with a long number, such as a bib or a phone."""
    if _LONG_NUMBER.search(value) is not None:
        raise ValueError("a title has no number of 4 digits")
    return value


Shape = Annotated[str, Field(max_length=40), AfterValidator(_masked)]
Code = Annotated[str, Field(max_length=12), AfterValidator(_code)]
Title = Annotated[str, Field(max_length=40), AfterValidator(_title)]


class LayoutColumn(BaseModel):
    """One column. Its values are masked before they leave the program that read the list."""

    model_config = ConfigDict(extra="forbid")

    header: Title = ""
    # The name that the page gives a part of a cell, such as "escalao".
    hint: Title = ""
    shapes: Annotated[list[Shape], Field(max_length=6)] = []
    codes: Annotated[list[Code], Field(max_length=12)] = []

    @field_validator("codes")
    @classmethod
    def _of_the_list(cls, codes: list[str]) -> list[str]:
        """Drop a code that could name a runner or a club. Clients of 2.x may still send it."""
        return [code for code in codes if code in _KNOWN_CODES or _AGE_GROUP.fullmatch(code)]


class LayoutIn(BaseModel):
    """The columns of one list, from left to right."""

    model_config = ConfigDict(extra="forbid")

    platform: Annotated[str, Field(pattern=r"^[a-z0-9_.-]{1,60}$")]
    columns: Annotated[list[LayoutColumn], Field(min_length=2, max_length=MAX_COLUMNS)]


class ColumnRoles(BaseModel):
    """The number of the column that holds each thing. The first column is 0."""

    model_config = ConfigDict(extra="ignore")

    # One column with the whole name, or the given name and then the family name.
    name: Annotated[list[int], Field(min_length=1, max_length=2)]
    time: int
    chip_time: int | None = None
    # How to read a time with only two parts, such as 48:10.
    two_part_time: TwoPartTime | None = None
    bib: int | None = None
    rank: int | None = None
    gender_rank: int | None = None
    category_rank: int | None = None
    gender: int | None = None
    category: int | None = None
    team: int | None = None
    # Only when a column of its own says who did not finish.
    status: int | None = None

    def used(self) -> list[int]:
        """Return the columns that have a role.

        Returns:
            Their numbers. A column with two roles is there twice.
        """
        single = [
            self.time,
            self.chip_time,
            self.bib,
            self.rank,
            self.gender_rank,
            self.category_rank,
            self.gender,
            self.category,
            self.team,
            self.status,
        ]
        return [*self.name, *(number for number in single if number is not None)]


class LayoutOut(BaseModel):
    """How to read the list."""

    columns: ColumnRoles
    # True when a list with the same columns was read before, so no model was asked.
    known: bool
