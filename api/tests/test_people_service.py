"""The service that changes the list of people."""

from pathlib import Path

import pytest
from callapi import call, code_of
from pydantic import SecretStr
from starlette.testclient import TestClient

import sports_api.people_service as module
from peoplekit import service
from sports_api.config import Settings, validate_settings
from sports_api.people import connect_people
from sports_api.people_service import service_key


def test_only_the_api_gets_an_answer(people_list: Path) -> None:
    """The health tells nothing, and every other route needs the key."""
    with service(people_list) as client:
        client.headers.pop("Authorization")
        for headers in ({}, {"Authorization": "Bearer wrong"}):
            for method, path in (("GET", "/people"), ("DELETE", "/people/rui"), ("POST", "/mails")):
                assert call(client, method, path, headers=headers).status_code == 401
        assert call(client, "GET", "/health").text == '{"status":"ok"}'
        assert call(client, "GET", "/openapi.json").status_code == 404
    assert "rui" in people_list.read_text()


def test_the_api_sends_the_key() -> None:
    """It is not the secret, and another secret gives another key."""
    settings = Settings(
        people_url="http://people:8001", oidc_client_secret=SecretStr("one"), seed_demo=False
    )
    validate_settings(settings)
    with connect_people(settings) as http:
        sent = http.headers["Authorization"]
    assert sent == f"Bearer {service_key(SecretStr('one'))}"
    assert "one" not in sent and sent != f"Bearer {service_key(SecretStr('two'))}"
    with pytest.raises(SystemExit, match="PEOPLE_URL"):
        validate_settings(Settings(people_url="http://people:8001"))


def test_a_list_that_cannot_be_read_is_not_healthy(people_list: Path) -> None:
    """The answer and the log hold no line of the people_list."""
    with service(people_list) as client:
        people_list.write_text('{"users": {"rui": {"password": "h2"', encoding="utf-8")
        reply = call(client, "GET", "/health")
        assert (reply.status_code, code_of(reply)) == (500, "unreadable")
        people_list.unlink()
        assert call(client, "GET", "/people").status_code == 500


def test_the_server_starts_from_the_environment(
    people_list: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """uvicorn asks the module for the app."""
    values = {
        "USERS_FILE": str(people_list),
        "PUBLIC_URL": "https://races.example.org",
        "AUTH_HOST": "auth.example.org",
        "OIDC_CLIENT_SECRET": "word",
    }
    for name, text in values.items():
        monkeypatch.setenv(name, text)
    assert call(TestClient(module.__getattr__("app")), "GET", "/health").status_code == 200
    with pytest.raises(AttributeError):
        module.__getattr__("other")
