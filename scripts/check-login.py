"""Sign in at the real login server, as a browser behind the tunnel does (RACE-037-T2).

scripts/check-proxy-trust.sh runs it in the container that has the address of the tunnel. It uses the
public host names in headers, and it sends each request to the container that the tunnel would choose.
"""

import http.client
import json
import socket
import sys
from concurrent.futures import ThreadPoolExecutor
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
    for _ in range(5):
        _, address, _ = browser.ask("GET", address)
        if urlsplit(address).netloc != LOGIN or "/api/oidc/" not in address:
            break
    return browser, address


browser, back = sign_in("reader")
assert urlsplit(back).netloc == APP, back
status, target, _ = browser.ask("GET", back)
assert (status, target) == (HTTPStatus.SEE_OTHER, "/prazos"), (status, target)
status, _, text = browser.ask("GET", f"https://{APP}/api/v1/auth/me")
assert status == HTTPStatus.OK and json.loads(text)["is_operator"] is False, text
status, _, _ = browser.ask("GET", f"https://{APP}/api/v1/events")
assert status == HTTPStatus.OK
status, _, _ = browser.ask("GET", f"https://{APP}/api/v1/admin/jobs")
assert status == HTTPStatus.FORBIDDEN
print("ok   a reader signs in with a password and changes nothing")

for strong in ("operator", "admin"):
    _, back = sign_in(strong)
    assert urlsplit(back).netloc == LOGIN and "code=" not in back, back
print("ok   an operator and an admin need a second factor")

_, back = sign_in("stranger")
assert "error=access_denied" in back and "code=" not in back, back
print("ok   a person without a group gets no access")


def first_factor(name: str) -> int:
    """Send only the password, which is the part that needs memory."""
    who = {"username": name, "password": PASSWORD, "keepMeLoggedIn": False}
    return Browser().ask("POST", f"https://{LOGIN}/api/firstfactor", who)[0]


wrong = {"username": "stranger", "password": "not the password", "keepMeLoggedIn": False}
for _ in range(3):
    status, _, _ = Browser().ask("POST", f"https://{LOGIN}/api/firstfactor", wrong)
    assert status == HTTPStatus.UNAUTHORIZED, status
print("ok   a wrong password is refused")

# A container that runs out of memory drops the connection, and `ask` raises.
with ThreadPoolExecutor(12) as people:
    answers = list(people.map(first_factor, ["reader"] * 72))
assert HTTPStatus.OK in answers and max(answers) < HTTPStatus.INTERNAL_SERVER_ERROR, answers
print("ok   many sign-ins at once do not stop the login server")

try:
    socket.getaddrinfo("login-server", 9091)
except socket.gaierror:
    print("ok   the tunnel reaches the login server only through the web container")
else:
    sys.exit("the tunnel can reach the login server without the web container")

status, _, text = Browser().ask("GET", f"https://{LOGIN}/")
assert status == HTTPStatus.OK, status
for part in (
    "/login-theme/theme.css",
    "/login-theme/manifest.json",
    "/icon.svg",
    "<p>Calendário de corridas</p>",
):
    assert part in text, part
assert f"<p>{LOGIN.partition('.')[2]}</p>" in text, text
for path in ("/login-theme/theme.css", "/login-theme/manifest.json", "/icon.svg", "/icon-192.png"):
    assert Browser().ask("HEAD", f"https://{LOGIN}{path}")[0] == HTTPStatus.OK, path
languages = json.loads(Browser().ask("GET", f"https://{LOGIN}/locales")[2])["data"]["languages"]
assert languages
for language in ("en", "pt", "pt-PT"):
    texts = json.loads(Browser().ask("GET", f"https://{LOGIN}/locales/{language}/portal.json")[2])
    assert texts["Login - {{authelia}}"].endswith(" - Calendário de corridas"), language
    assert not [text for text in texts.values() if "{{authelia}}" in text], language
print("ok   the login page has the name and the look of the app")

assert '<a href="/app">' in text, text
status, place, _ = Browser().ask("GET", f"https://{LOGIN}/app?target=//evil.example.org")
assert (status, place) == (HTTPStatus.FOUND, f"https://{APP}/api/v1/auth/login"), (status, place)
password = {"username": "reader", "password": PASSWORD, "keepMeLoggedIn": False}
back_to_app = {"status": "OK", "data": {"redirect": "/app"}}
for came_from, expected in (
    ("", back_to_app),
    ("/", back_to_app),
    ("/reset-password/step2", back_to_app),
    ("/?flow=openid_connect&flow_id=1", {"status": "OK"}),
    ("/settings/two-factor-authentication", {"status": "OK"}),
):
    place = f"https://{LOGIN}{came_from}" if came_from else ""
    status, _, text = Browser().ask("POST", f"https://{LOGIN}/api/firstfactor", password, place)
    assert (status, json.loads(text)) == (HTTPStatus.OK, expected), (came_from, status, text)
print("ok   a sign-in on the login page itself leads to the app")

# The login server allows 5 requests in 10 minutes for one address, and here each invents another.
forgotten = {"username": "reader"}
answers = [
    Browser(f"198.51.100.{number}").ask(
        "POST", f"https://{LOGIN}/api/reset-password/identity/start", forgotten
    )[0]
    for number in range(2, 10)
]
assert HTTPStatus.TOO_MANY_REQUESTS in answers, answers
print("ok   an invented address does not avoid the limits of the login server")

status, _, _ = Browser().ask("GET", f"https://{APP}/api/v1/events")
assert status == HTTPStatus.UNAUTHORIZED
print("ok   nobody reads the catalog without a login")

status, place, _ = Browser().ask("GET", f"https://{APP}/api/v1/events/")
assert (status, place) == (HTTPStatus.NOT_FOUND, ""), (status, place)
print("ok   no redirect leaves HTTPS")
