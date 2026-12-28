"""Find which column of a list of results holds the name, the time, and the rank.

A list names every runner, so it never comes here. The program that reads it sends the titles of the
columns and masked values. The answer is stored, and the next list with the same columns needs
no model.
"""

import hashlib
import json
import re

import httpx
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from sports_api.config import Settings
from sports_api.llm import ask_about
from sports_api.llm_profiles import ModelProfile, model_profile
from sports_api.llm_transport import LlmBudgetError, LlmError
from sports_api.models_llm import ResultLayout
from sports_api.present import ApiError
from sports_api.schema_layouts import ColumnRoles, LayoutColumn, LayoutIn, LayoutOut

# Part of the identity of an answer. Raise it when the prompt or the checks change.
_VERSION = 1
_TIME = re.compile(r"9{1,2}\s*[:hH'.]\s*99")
_NUMBER = re.compile(r"9+\D{0,2}$")
_WORD = re.compile(r"[Aa]{2}")

_PROMPT = (
    "You get the columns of a list of running race results. Each line is one column: its "
    "number, its title, the name that the page gives it, codes that appear in it, and the "
    "shapes of some values. In a shape, A is a capital letter, a is a small letter, and 9 is a "
    "digit. Say which column holds each thing. "
    "name is the column with the whole name of the runner, or the column of the given name and "
    "then the column of the family name. "
    "time is the official finish time. chip_time is the net time, only when the list has both. "
    "A pace, a speed, a gap to the winner, and a split are not a finish time. "
    "two_part_time says how to read a time with two parts. Leave it out when every time has "
    "three parts. "
    "rank is the overall place, gender_rank the place within the sex, and category_rank the "
    "place within the age group. gender, category, team, bib, and status are what their names say. "
    "Leave out what the list does not have, and never give one column two roles."
)


def layout_of(
    session: Session,
    body: LayoutIn,
    settings: Settings,
    *,
    transport: httpx.BaseTransport | None = None,
) -> LayoutOut:
    """Say what each column of a list holds.

    Args:
        session: Database session. It is committed.
        body: The masked columns.
        settings: The environment.
        transport: Optional httpx transport for offline tests of the model.

    Returns:
        The stored answer for these columns, or a new one of the model.

    Raises:
        ApiError: No model is configured (409), the budget is spent (429), or the model gave
            no answer that fits the columns (502).
    """
    digest = _digest(body)
    stored = session.get(ResultLayout, digest)
    if stored is not None:
        return LayoutOut(columns=ColumnRoles.model_validate(stored.roles), known=True)
    profile = model_profile(session, settings, "results")
    if not profile.ready:
        raise ApiError(409, "layouts_off", "no language model is configured for results")
    roles = _asked(session, body, profile, transport)
    row = pg_insert(ResultLayout).values(
        digest=digest,
        platform=body.platform,
        roles=roles.model_dump(exclude_none=True),
        model=profile.model,
    )
    session.execute(row.on_conflict_do_nothing())
    session.commit()
    return LayoutOut(columns=roles, known=False)


def _asked(
    session: Session,
    body: LayoutIn,
    profile: ModelProfile,
    transport: httpx.BaseTransport | None,
) -> ColumnRoles:
    """Ask the model, and refuse an answer that the shapes contradict."""
    try:
        roles = ask_about(session, _lines(body), _PROMPT, ColumnRoles, profile, transport=transport)
    except LlmBudgetError as exc:
        raise ApiError(429, "llm_budget", "the daily budget of the model is spent") from exc
    except LlmError as exc:
        raise ApiError(502, "llm_failed", "the model gave no usable answer") from exc
    if roles is None or not fits(roles, body.columns):
        raise ApiError(502, "llm_failed", "the answer of the model does not fit the columns")
    return roles


def fits(roles: ColumnRoles, columns: list[LayoutColumn]) -> bool:
    """Check an answer against what the columns show.

    Args:
        roles: What the model said.
        columns: The masked columns.

    Returns:
        False when a column does not exist, has two roles, or cannot hold what it should.
    """
    used = roles.used()
    if len(set(used)) != len(used) or not all(0 <= number < len(columns) for number in used):
        return False
    expected: list[tuple[re.Pattern[str], list[int | None]]] = [
        (_WORD, [*roles.name]),
        (_TIME, [roles.time, roles.chip_time]),
        (_NUMBER, [roles.rank, roles.gender_rank, roles.category_rank]),
    ]
    return all(
        _holds(columns[number], kind)
        for kind, numbers in expected
        for number in numbers
        if number is not None
    )


def _holds(column: LayoutColumn, kind: re.Pattern[str]) -> bool:
    """Return whether at least half of the values start like this."""
    filled = [shape for shape in column.shapes if shape.strip()]
    matching = sum(kind.match(item.strip()) is not None for item in filled)
    return bool(filled) and 2 * matching >= len(filled)


def _lines(body: LayoutIn) -> str:
    """Write the columns for the model, one on each line."""
    return "\n".join(
        json.dumps({"column": number, **column.model_dump()}, ensure_ascii=False)
        for number, column in enumerate(body.columns)
    )


def _kind(column: LayoutColumn) -> str:
    """Say roughly what a column holds, so lists without titles are told apart."""
    for name, kind in (("time", _TIME), ("number", _NUMBER), ("text", _WORD)):
        if _holds(column, kind):
            return name
    return "other"


def _digest(body: LayoutIn) -> str:
    """Identify a list by its platform, its titles, and the kind of each column."""
    columns = [
        [" ".join(item.header.casefold().split()), item.hint.casefold(), _kind(item)]
        for item in body.columns
    ]
    return hashlib.sha256(json.dumps([_VERSION, body.platform, columns]).encode()).hexdigest()
