"""Sign in at the real login server, as a browser behind the tunnel does (RACE-037-T2).

scripts/check-proxy-trust.sh runs it after login_browser.py in the container that has the address of
the tunnel. It uses the public host names in headers, and it sends each request to the container that
the tunnel would choose.
"""

import json
import socket
import sys
from concurrent.futures import ThreadPoolExecutor
from http import HTTPStatus
from urllib.parse import urlsplit

from login_browser import APP, LOGIN, PASSWORD, Browser, sign_in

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
