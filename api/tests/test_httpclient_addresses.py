"""Every checked address of a site gets a try, and a slow name server does not hold the caller."""

import socket
import threading
import time
from pathlib import Path

import httpx
import pytest

from sports_api.config import Settings
from sports_api.httpclient import (
    DownloadDeadlineError,
    SafeClient,
    UnsafeAddressError,
    _RawResponse,
    download_deadline,
    resolve_global,
)

_FOUND = ["2606:4700::1", "1.1.1.1", "8.8.8.8"]


def _client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, refused: set[str]) -> list[str]:
    """Record the addresses that a client tries for one page. Some refuse the connection."""
    tried: list[str] = []

    def exchange(
        self: SafeClient, url: str, headers: dict[str, str], pinned_ip: str, timeout: float
    ) -> _RawResponse:
        """Answer as the network would."""
        _ = (self, headers, timeout)
        if not url.endswith("/race"):
            return _RawResponse(404, httpx.Headers(), b"")
        tried.append(pinned_ip)
        if pinned_ip in refused:
            raise httpx.ConnectError("Network is unreachable")
        return _RawResponse(200, httpx.Headers(), b"ok")

    monkeypatch.setattr(SafeClient, "_exchange", exchange)
    settings = Settings(
        api_key="test-api-key-0123456789", http_delay_seconds=0.0, cache_dir=tmp_path
    )
    client = SafeClient(settings, resolver=lambda _host: _FOUND)
    try:
        assert client.fetch("https://example.test/race").body == b"ok"
    finally:
        client.close()
    return tried


def test_the_next_address_is_tried(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A container without IPv6 reaches a site that lists IPv6 first."""
    assert _client(tmp_path, monkeypatch, {_FOUND[0]}) == _FOUND[:2]


def test_a_site_without_any_open_address_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The error of the last address is the answer."""
    with pytest.raises(httpx.ConnectError):
        _client(tmp_path, monkeypatch, set(_FOUND))


def test_ipv4_comes_first_and_one_private_answer_refuses_all(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The order changes, and the check of every address stays."""
    answers = [(None, None, None, None, (address, 0)) for address in _FOUND]
    monkeypatch.setattr(socket, "getaddrinfo", lambda *_a, **_k: answers)
    assert resolve_global("example.test") == ["1.1.1.1", "8.8.8.8", "2606:4700::1"]
    answers.append((None, None, None, None, ("10.0.0.1", 0)))
    with pytest.raises(UnsafeAddressError):
        resolve_global("example.test")


def test_a_slow_name_server_ends_with_the_deadline(monkeypatch: pytest.MonkeyPatch) -> None:
    """The system call has no timeout, so the caller stops waiting for it."""
    answered = threading.Event()
    monkeypatch.setattr(socket, "getaddrinfo", lambda *_a, **_k: answered.wait(5) and [])
    began = time.monotonic()
    try:
        with download_deadline(0.05), pytest.raises(DownloadDeadlineError):
            resolve_global("example.test")
        monkeypatch.setattr("sports_api.httpclient._WAIT_SECONDS", 0.05)
        with pytest.raises(httpx.ConnectTimeout):
            resolve_global("example.test")
    finally:
        answered.set()
    assert time.monotonic() - began < 2
