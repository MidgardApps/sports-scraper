"""What a program may send about a list, and which answer fits."""

import pytest
from pydantic import ValidationError

from sports_api.layouts import fits
from sports_api.llm_wire import Json
from sports_api.schema_layouts import ColumnRoles, LayoutColumn
from test_layouts import ROLES, TABLE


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


def test_only_codes_of_the_fixed_list_are_kept() -> None:
    """A bib, a club, and a number have the form of an age group, and none of them goes to a model."""
    sent = [
        "M40",
        "F35",
        "SUB23",
        "VET50",
        "SEN",
        "DNF",
        "F",
        "F12",
        "ACB21",
        "GDR40",
        "M41",
        "SCP",
        "123",
    ]
    column = LayoutColumn.model_validate({"codes": sent[:12]})
    assert column.codes == ["M40", "F35", "SUB23", "VET50", "SEN", "DNF", "F"]
    assert LayoutColumn.model_validate({"codes": sent[12:]}).codes == []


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
