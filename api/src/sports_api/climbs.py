"""The climb of each distance, read from a sentence that states the length and the climb.

A model sometimes leaves the climb out although the text says it. This rule takes only the clear
case: ``27 Km e um acumulado positivo (D+) de 1300 metros``.
"""

import re

from sports_api.models import Event, RaceDistance
from sports_api.textutil import normalize_name

_LENGTH = re.compile(r"(?<![\d.,])(\d{1,3}(?:[.,]\d{1,2})?)\s*(?:kms?|quilometros)\b")
_METRES = r"(\d{1,2}[. ]\d{3}|\d{2,4})"
_NAME = r"(?:d\s?\+|(?:desnivel|acumulado|altimetria)(?: acumulad[oa])? positiv[oa]|desnivel \+)"
_CLIMB = re.compile(
    rf"{_NAME}[\s(:]*(?:d\s?\+)?[\s):]*(?:acumulado )?(?:de )?(?:cerca de |aproximadamente )?"
    rf"{_METRES}\s*(?:m|metros)\b"
    rf"|(?<![\d.,]){_METRES}\s*(?:m|metros)?\s*(?:de )?{_NAME}"
)
# ``Menos de 1000 m`` is a limit, and ``65 km + 3500 D+`` explains a formula.
_VAGUE = re.compile(r"\b(?:ate|menos|mais|maximo|minimo|entre|inferior|superior)\b|\+\s*$")
# How far after its length a climb can stand.
_REACH = 90
# A regulamento rounds, so the length of the calendar can be another one.
_ROUNDED_KM = 1.0
# No race climbs more than this in each kilometre.
_STEEPEST = 200


def climbs_in_text(text: str) -> list[tuple[float, int]]:
    """Return each length with the climb that the same sentence gives it.

    Args:
        text: Visible text of a page or a document.

    Returns:
        Kilometres and metres.
    """
    folded = normalize_name(text)
    lengths = list(_LENGTH.finditer(folded))
    # Behind the next length, a climb belongs to another distance.
    ends = [match.start() for match in lengths[1:]]
    found: list[tuple[float, int]] = []
    for place, length in enumerate(lengths):
        end = min([length.end() + _REACH, *ends[place : place + 1]])
        km = float(length.group(1).replace(",", "."))
        metres = _climb_after(folded[length.end() : end])
        if metres and metres <= km * _STEEPEST:
            found.append((km, metres))
    return found


def fill_climbs(event: Event, text: str) -> None:
    """Fill the climb of the distances that have none.

    Args:
        event: Stored event with its distances.
        text: Visible text of its document.
    """
    said = climbs_in_text(text)
    for distance in event.distances:
        if distance.elevation_gain_m is None:
            values = {metres for km, metres in said if _alone(event, distance, km)}
            # Two values for one distance: the text is not clear.
            distance.elevation_gain_m = next(iter(values)) if len(values) == 1 else None


def _climb_after(text: str) -> int | None:
    """Read the first climb of a text, unless it is only a limit."""
    match = _CLIMB.search(text)
    if match is None or _VAGUE.search(text[: match.start()]):
        return None
    return int(re.sub(r"\D", "", match.group(1) or match.group(2)))


def _alone(event: Event, distance: RaceDistance, km: float) -> bool:
    """Tell whether a length of the text means this distance and no other."""
    near = [
        row
        for row in event.distances
        if row.distance_km is not None and abs(float(row.distance_km) - km) <= _ROUNDED_KM
    ]
    return near == [distance]
