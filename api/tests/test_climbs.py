"""The climb of a distance, from the sentence of a regulamento."""

import pytest

from sports_api.climbs import climbs_in_text, fill_climbs
from sports_api.models import Event, RaceDistance

# The words of two real documents.
_CLEAR = (
    "a. Trail Longo: percurso circular com cerca de 27 Km e um acumulado positivo \n"
    "(D+) de 1300 metros (grau dificuldade 3), com partida no Largo; \n"
    "b. Trail Curto: percurso circular com cerca de 16 Km e um acumulado positivo \n"
    "(D+) de 700 metros (grau dificuldade 2). c. Caminhada com cerca de 10 Km."
)
_LIMITS = "Trail Sprint 20km Menos de \n1000m D+ XXS Mini-Trail 12km Até 800 D+ XXS"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (_CLEAR, [(27.0, 1300), (16.0, 700)]),
        (_LIMITS, []),
        ("Trail de 42,5 km com 2.150 m D+", [(42.5, 2150)]),
        ("30 km: desnível positivo de cerca de 1 400 metros", [(30.0, 1400)]),
        ("15 km / 600 D+", [(15.0, 600)]),
        ("Exemplo: 65km + 3.500D+ = 100KM-EFFORT", []),
        ("10 km de caminhada. " + "Texto. " * 20 + "D+ 500 m", []),
        ("Subida de 2 km com D+ 900 m", []),
        ("20 km com desnível positivo e negativo", []),
        ("Um texto sem comprimentos", []),
    ],
)
def test_only_a_clear_climb_counts(text: str, expected: list[tuple[float, int]]) -> None:
    """A limit, a formula, and a climb far from its length say nothing about a distance."""
    assert climbs_in_text(text) == expected


def _event(*rows: tuple[float | None, int | None]) -> Event:
    """Build a race with these lengths and climbs."""
    return Event(
        distances=[RaceDistance(distance_km=km, elevation_gain_m=gain) for km, gain in rows]
    )


def _gains(event: Event, text: str) -> list[int | None]:
    """Fill the climbs, and return them."""
    fill_climbs(event, text)
    return [row.elevation_gain_m for row in event.distances]


def test_a_climb_goes_to_its_own_distance() -> None:
    """The calendar says 15 km where the document says 16. What is known stays."""
    assert _gains(_event((27, None), (15, None), (10, None)), _CLEAR) == [1300, 700, None]
    assert _gains(_event((27, 1250), (None, None)), _CLEAR) == [1250, None]


def test_an_unclear_climb_is_left_out() -> None:
    """Two distances of one length, and two climbs for one distance."""
    assert _gains(_event((16, None), (16, None)), _CLEAR) == [None, None]
    assert _gains(_event((16, None)), "16 km, 700 m D+. Etapa: 16 km, 900 m D+.") == [None]
