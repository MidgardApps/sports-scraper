"""Which link of a race page leads to its results, and when the crawl looks for it."""

import pytest

from sports_api.adapters_results import results_link
from sports_api.adapters_types import HTMLParser

PAGE = "https://race.test/evento/corrida"
LINK = "https://race.test/resultados?e=998"


def _found(*anchors: tuple[str, str]) -> str:
    """Return the results link among the given addresses and texts."""
    body = "".join(f'<a href="{href}">{text}</a>' for href, text in anchors)
    return results_link(HTMLParser(f"<html><body>{body}</body></html>"), PAGE, 2026)


@pytest.mark.parametrize(
    ("href", "text", "expected"),
    [
        ("/resultados?e=998", "RESULTADOS", LINK),
        (
            "/pt/event/corrida/timetable",
            "Resultados",
            "https://race.test/pt/event/corrida/timetable",
        ),
        ("https://timer.test/c/", "Ver Classificações & Resultados ↗", "https://timer.test/c/"),
        ("/docs/Resultados_2026.pdf", "", "https://race.test/docs/Resultados_2026.pdf"),
        ("/c/9", "Resultados 2026", "https://race.test/c/9"),
    ],
)
def test_the_results_of_the_race_are_found(href: str, text: str, expected: str) -> None:
    """By the text of the link, or by the name of the file."""
    first = ("javascript:void(0)", "Resultados")
    assert _found(first, ("/contactos", "Contactos"), (href, text)) == expected


@pytest.mark.parametrize(
    ("href", "text"),
    [
        ("/resultados", "Resultados"),
        ("/classificacoes", "Classificações Finais"),
        ("/live/page", "Resultados em direto"),
        ("/live/page", "Classificações Dinâmicas"),
        ("/home/circuitos/1/classificacao", "Classificações"),
        ("/c/8", "Resultados 2025"),
        ("#", "RESULTADOS"),
        ("/evento/corrida/inscricoes", "Resultados"),
        ("https://docs.google.com/forms/d/1", "Resultados"),
        ("https://api.whatsapp.com/send?text=Resultados", "Partilhar"),
        ("https://api.whatsapp.com/send?text=x", "Resultados"),
        ("javascript:void(0)", "Resultados"),
        ("/fotos/2026", "Fotografias"),
    ],
)
def test_other_links_are_not_results(href: str, text: str) -> None:
    """The list of the site, a live page, a ranking, another year, a form, or a share button."""
    assert _found((href, text)) == ""
