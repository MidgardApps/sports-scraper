"""A browser behind the tunnel, for the checks of the login (scripts/check-proxy-trust.sh).

The checks run from standard input in the container that has the address of the tunnel, so the shell
script puts this file before each of them.
"""

import http.client
import json
import sys
from http import HTTPStatus
from urllib.parse import parse_qs, urlsplit

APP, LOGIN, PASSWORD = sys.argv[1:4]
# The address that Cloudflare adds. Everything before it in the header was written by the visitor.
VISITOR = "203.0.113.50"
INSIDE = {APP: ("web", 8080), LOGIN: ("authelia", 9091)}


class Browser:
    """Keeps cookies per host, and follows no redirect by itself."""

    def __init__(self, invented: str = "198.51.100.1") -> None:
        self.cookies: dict[str, dict[str, str]] = {APP: {}, LOGIN: {}}
        self.forwarded = f"{invented}, {VISITOR}"

    def ask(
        self, method: str, address: str, body: dict | None = None, referer: str = ""
    ) -> tuple[int, str, str]:
        """Send a request, and return the status, the place of a redirect, and the text."""
        parts = urlsplit(address)
        cookies = self.cookies[parts.netloc]
        headers = {
            "Host": parts.netloc,
            "X-Forwarded-Proto": "https",
            "X-Forwarded-For": self.forwarded,
            "Origin": f"https://{parts.netloc}",
            "Cookie": "; ".join(f"{name}={value}" for name, value in cookies.items()),
        }
        if body is not None:
            headers["Content-Type"] = "application/json"
        if referer:
            headers["Referer"] = referer
        path = f"{parts.path}?{parts.query}" if parts.query else parts.path
        connection = http.client.HTTPConnection(*INSIDE[parts.netloc], timeout=20)
        connection.request(method, path, json.dumps(body) if body is not None else None, headers)
        reply = connection.getresponse()
        text = reply.read().decode()
        for line in reply.headers.get_all("Set-Cookie") or []:
            pair, _, rest = line.partition(";")
            assert "secure" in rest.lower() and "httponly" in rest.lower(), line
            name, _, value = pair.partition("=")
            cookies[name] = value
        return reply.status, reply.headers.get("Location", ""), text


def follow(browser: Browser, address: str) -> str:
    """Go through the redirects of the login server, and return where it leads in the end."""
    for _ in range(5):
        _, address, _ = browser.ask("GET", address)
        if urlsplit(address).netloc != LOGIN or "/api/oidc/" not in address:
            break
    return address


def sign_in(name: str) -> tuple[Browser, str]:
    """Go through the login, and return the browser and the last redirect of the login server."""
    browser = Browser()
    status, address, _ = browser.ask("GET", f"https://{APP}/api/v1/auth/login?target=/prazos")
    assert status == HTTPStatus.FOUND and urlsplit(address).netloc == LOGIN, (status, address)
    # The tunnel speaks http to the web app, and the login still has to come back over HTTPS.
    assert parse_qs(urlsplit(address).query)["redirect_uri"][0].startswith(f"https://{APP}/"), (
        address
    )
    who = {"username": name, "password": PASSWORD, "keepMeLoggedIn": False}
    status, _, text = browser.ask("POST", f"https://{LOGIN}/api/firstfactor", who)
    assert status == HTTPStatus.OK, (status, text)
    return browser, follow(browser, address)
