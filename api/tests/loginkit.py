"""A browser that signs in at the provider of the tests."""

from datetime import datetime

import httpx2
from callapi import call
from pydantic import SecretStr
from starlette.testclient import TestClient

from providerkit import PROOF, Provider
from signkit import CLIENT, ISSUER
from sports_api.app import create_app
from sports_api.config import Settings
from sports_api.db import make_engine, make_session_factory

HOME = "https://races.example.org"
COOKIE = "__Host-sports"


def browser_of(settings: Settings, moment: datetime | None = None) -> TestClient:
    """Return a browser of a server with HTTPS and a login."""
    ready = settings.model_copy(
        update={
            "public_url": HOME,
            "oidc_issuer": ISSUER,
            "oidc_client_id": CLIENT,
            "oidc_client_secret": SecretStr(PROOF),
        }
    )
    factory = make_session_factory(make_engine(ready))
    app = create_app(ready, factory, clock=(lambda: moment) if moment else None)
    return TestClient(app, base_url=HOME, follow_redirects=False)


def log_in(
    browser: TestClient, provider: Provider, target: str = "/agenda", **more: str
) -> httpx2.Response:
    """Go to the provider and come back."""
    started = call(browser, "GET", "/api/v1/auth/login", params={"target": target, **more})
    assert started.status_code == 302
    back = provider.sign_in(started.headers["location"])
    return call(browser, "GET", "/api/v1/auth/callback", params=back)


def status_of(browser: TestClient, method: str, path: str, **headers: str) -> int:
    """Call a route and return the status."""
    return call(browser, method, f"/api/v1{path}", headers=headers).status_code
