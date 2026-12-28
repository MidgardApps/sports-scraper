"""The link from the page of a race to its results. The results are never read here."""

import re
from urllib.parse import urlsplit

from selectolax import lexbor

from sports_api.adapters_types import HTMLParser
from sports_api.httpclient_guard import is_under
from sports_api.textutil import normalize_name
from sports_api.urls import absolute_url, safe_http_url

_WORDS = ("resultado", "classificac")
# Live pages, and the ranking of a circuit, are not the results of one race.
_OTHER = re.compile(r"\b(em diret[oa]|em direct[oa]|dinamicas|circuitos?|arquivo)\b")
_YEAR = re.compile(r"\b20\d\d\b")
# Share buttons and forms, which carry the words in their text.
_NOT_RESULTS = frozenset({"whatsapp.com", "facebook.com", "docs.google.com", "forms.gle"})
_OTHER_PAGES = ("inscri", "formulario", "regist", "circuito")


def results_link(root: HTMLParser | lexbor.LexborNode, page_url: str, year: int) -> str:
    """Find the results of one race among the links of its page.

    Args:
        root: Parsed page, or the part of it to read.
        page_url: Address of the page.
        year: Year of the race. A link to another year is left out.

    Returns:
        The address, or an empty string.
    """
    for node in root.css("a[href]"):
        url = safe_http_url(absolute_url(page_url, node.attributes.get("href") or ""))
        if url.partition("#")[0] in {"", page_url}:
            continue
        if _is_of_race(normalize_name(node.text(separator=" ")), url, year):
            return url
    return ""


def _is_of_race(label: str, url: str, year: int) -> bool:
    """Return whether a link names results, and those of this race."""
    if _OTHER.search(label) or _is_elsewhere(url) or not _is_of_year(label, year):
        return False
    folder, _, file_name = urlsplit(url).path.strip("/").rpartition("/")
    if _has(file_name, _WORDS):
        # ``/resultados`` without anything else is the list of the whole site.
        return bool(folder or urlsplit(url).query)
    return _has(label, _WORDS)


def _is_elsewhere(url: str) -> bool:
    """Return whether an address is a share button, a form, a sign-up page, or a ranking."""
    parts = urlsplit(url)
    return is_under(parts.hostname or "", _NOT_RESULTS) or _has(parts.path, _OTHER_PAGES)


def _has(text: str, words: tuple[str, ...]) -> bool:
    """Return whether a text has one of the words."""
    return any(word in text.lower() for word in words)


def _is_of_year(label: str, year: int) -> bool:
    """Return whether a label names no year, or the year of the race."""
    years = _YEAR.findall(label)
    return not years or str(year) in years
