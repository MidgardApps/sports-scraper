"""Which column of a list of results holds what. The model never sees a list."""

import httpx
import pytest
from llmkit import FakeService, chat
from pydantic import BaseModel, ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from sports_api.config import Settings
from sports_api.layouts import fits, layout_of
from sports_api.llm_wire import Json
from sports_api.models_llm import ResultLayout
from sports_api.present import ApiError
from sports_api.schema_layouts import ColumnRoles, LayoutColumn, LayoutIn

TABLE = LayoutIn.model_validate(
    {
        "platform": "example.org",
        "columns": [
            {"header": "Pos", "shapes": ["9", "9", "99"]},
            {"header": "Atleta", "shapes": ["Aaaa Aaaaa", "Aaa Aaaaaaa"]},
            {"header": "Atleta", "hint": "escalao", "codes": ["M40", "F"], "shapes": ["", ""]},
            {"header": "T. Oficial", "shapes": ["9:99:99", "99:99", ""]},
        ],
    }
)
ROLES: dict[str, Json] = {
    "name": [1],
    "time": 3,
    "rank": 0,
    "category": 2,
    "two_part_time": "minutes_seconds",
}


class _Message(BaseModel):
    """What the model reads."""

    content: str


class _Question(BaseModel):
    """The part of a request that this test needs."""

    messages: list[_Message]


class _Line(LayoutColumn):
    """A line of the question: a masked column with its number, and nothing else."""

    column: int


def _settings(**values: object) -> Settings:
    """Return settings with a model for the results."""
    return Settings.model_validate(
        {
            "llm_results_base_url": "https://llm.example.test/v1",
            "llm_results_model": "gpt-test",
            "llm_results_api_key": "secret",
            "llm_results_daily_budget": 5,
            **values,
        }
    )


def test_a_list_with_known_columns_asks_no_model(session: Session) -> None:
    """The first list asks. The next one of the same kind reads the stored answer."""
    model = FakeService(chat(ROLES))
    first = layout_of(session, TABLE, _settings(), transport=model.transport)
    assert (first.known, first.columns.name, first.columns.time) == (False, [1], 3)
    later = TABLE.model_copy(deep=True)
    later.columns[1].shapes = ["Aaaaaa Aaa", "Aa Aaaaa Aaaa"]
    second = layout_of(session, later, _settings(), transport=model.transport)
    assert (second.known, second.columns) == (True, first.columns)
    assert len(model.requests) == 1
    assert session.scalar(select(func.count()).select_from(ResultLayout)) == 1


def test_other_columns_are_another_list(session: Session) -> None:
    """A title, the platform, or the kind of a column makes a list another one."""
    model = FakeService(chat(ROLES))
    other_title = TABLE.model_copy(deep=True)
    other_title.columns[3].header = "Tempo"
    other_kind = TABLE.model_copy(deep=True)
    other_kind.columns[2].shapes = ["9", "9"]
    for body in (TABLE, other_title, other_kind, TABLE.model_copy(update={"platform": "b.pt"})):
        assert not layout_of(session, body, _settings(), transport=model.transport).known
    assert len(model.requests) == 4


def test_the_model_gets_titles_shapes_and_codes_only(session: Session) -> None:
    """The question has one line for each column."""
    model = FakeService(chat(ROLES))
    layout_of(session, TABLE, _settings(), transport=model.transport)
    sent = _Question.model_validate_json(model.requests[0].content).messages[-1].content
    lines = [_Line.model_validate_json(line) for line in sent.splitlines()]
    assert [column.header for column in lines] == [
        "Pos",
        "Atleta",
        "Atleta",
        "T. Oficial",
    ]


@pytest.mark.parametrize(
    "column",
    [
        {"shapes": ["Rita Melo"]},
        {"shapes": ["Aaaa 1234"]},
        {"shapes": ["ÁAaa"]},
        {"codes": ["Rita"]},
        {"codes": ["RITA"]},
        {"codes": ["12345"]},
        {"header": "Dorsal 1234"},
        {"header": "Nome", "value": "x"},
    ],
)
def test_a_readable_value_is_refused(column: dict[str, object]) -> None:
    """A program that forgets to mask a value gets an error, and nothing goes to a model."""
    with pytest.raises(ValidationError):
        LayoutColumn.model_validate(column)


@pytest.mark.parametrize(
    "wrong",
    [
        {"time": 9},
        {"time": -1},
        {"rank": 1},
        {"rank": 3},
        {"time": 0},
        {"name": [0]},
        {"chip_time": 2},
        {"team": 1},
        {"name": [1, 1]},
    ],
)
def test_an_answer_has_to_fit_the_columns(wrong: dict[str, Json]) -> None:
    """A column must exist, have one role, and look like what it should hold."""
    assert fits(ColumnRoles.model_validate(ROLES), TABLE.columns)
    assert not fits(ColumnRoles.model_validate(ROLES | wrong), TABLE.columns)


def test_a_wrong_answer_is_not_stored(session: Session) -> None:
    """The next question asks again."""
    model = FakeService(chat(ROLES | {"time": 0}), chat(ROLES))
    with pytest.raises(ApiError) as caught:
        layout_of(session, TABLE, _settings(), transport=model.transport)
    assert (caught.value.status_code, caught.value.code) == (502, "llm_failed")
    assert not layout_of(session, TABLE, _settings(), transport=model.transport).known


@pytest.mark.parametrize(
    ("values", "status", "code"),
    [
        ({"llm_results_api_key": ""}, 409, "layouts_off"),
        ({"llm_results_daily_budget": 0}, 429, "llm_budget"),
        ({}, 502, "llm_failed"),
    ],
)
def test_no_answer_says_why(
    session: Session, values: dict[str, object], status: int, code: str
) -> None:
    """Without a model, without a budget, and after a failure of the provider."""
    model = FakeService(httpx.Response(500))
    with pytest.raises(ApiError) as caught:
        layout_of(session, TABLE, _settings(**values), transport=model.transport)
    assert (caught.value.status_code, caught.value.code) == (status, code)


def test_the_budget_starts_at_zero() -> None:
    """Nobody pays for a model before they set a limit."""
    assert Settings().llm_results_daily_budget == 0
