"""An admin invites a person, who signs in at the real login server (RACE-072).

scripts/check-proxy-trust.sh runs it in the container that has the address of the tunnel, and gives it
the session of an admin and what to do. The token of the mail comes from the container of the mails.
"""

import json
import sys
import time
from http import HTTPStatus
from urllib.parse import urlsplit

from login_browser import APP, LOGIN, PASSWORD, Browser, follow, sign_in

ADMIN_COOKIE, STEP = sys.argv[4:6]
WHO = "eva"
# How often to look, and how long. The app allows 20 sign-ins a minute for each address.
PAUSE = 4
PATIENCE = 60

admin = Browser()
admin.cookies[APP]["__Host-sports"] = ADMIN_COOKIE


def manage(method: str, path: str, body: dict | None = None) -> tuple[int, str]:
    """Call a route as the admin."""
    status, _, text = admin.ask(method, f"https://{APP}/api/v1/admin{path}", body)
    return status, text


def come_back(browser: Browser) -> str:
    """Open the login again with the login that the browser kept, without a password."""
    status, address, _ = browser.ask("GET", f"https://{APP}/api/v1/auth/login")
    assert status == HTTPStatus.FOUND, status
    return follow(browser, address)


def is_out(browser: Browser) -> bool:
    """Tell whether the app has ended the session."""
    return (
        browser.ask("GET", f"https://{APP}/api/v1/auth/me")[0] == HTTPStatus.UNAUTHORIZED
    )


def leads_to_app(address: str) -> bool:
    """Tell whether the login server let a browser in."""
    return urlsplit(address).netloc == APP and "code=" in address


def until(expected: bool, browser: Browser) -> None:
    """Wait until the login server lets a kept login in, or no longer does."""
    for waited in range(0, PATIENCE, PAUSE):
        address = come_back(browser)
        if leads_to_app(address) is expected:
            print(f"     the login server knows it after {waited} seconds")
            return
        time.sleep(PAUSE)
    sys.exit(f"after {PATIENCE} seconds the login server leads to {address.partition('?')[0]}")


def open_link(action: str, body: dict) -> tuple[int, str]:
    """Use the link of a mail, without a login."""
    status, _, text = Browser().ask("POST", f"https://{APP}/api/v1/account-links/{action}", body)
    return status, text


def invite() -> None:
    """Invite a reader. The admin sees no link."""
    person = {"username": WHO, "name": "Eva", "email": "eva@example.org", "role": "reader"}
    status, text = manage("POST", "/invitations", person)
    assert status == HTTPStatus.CREATED and json.loads(text)["state"] == "sent", (status, text)
    assert WHO not in [one["username"] for one in json.loads(manage("GET", "/people")[1])["items"]]
    print("ok   an invitation leaves, and there is no account yet")


def walk(token: str) -> None:
    """Accept the invitation, sign in, get another role, and lose the access."""
    status, text = open_link("accept", {"token": token, "password": "password1234"})
    assert (status, json.loads(text)["code"]) == (422, "easy_to_guess"), (status, text)
    status, text = open_link("accept", {"token": token, "password": PASSWORD})
    assert status == HTTPStatus.NO_CONTENT, (status, text)
    assert open_link("accept", {"token": token, "password": PASSWORD})[0] == HTTPStatus.NOT_FOUND
    time.sleep(2)
    browser, back = sign_in(WHO)
    assert leads_to_app(back), back
    assert browser.ask("GET", back)[0] == HTTPStatus.SEE_OTHER
    assert not is_out(browser)
    print("ok   the invited person signs in with the password that they chose")

    assert manage("PUT", f"/people/{WHO}/role", {"role": "operator"})[0] == HTTPStatus.OK
    assert is_out(browser)
    until(False, browser)
    print("ok   a new operator is out at once, and needs a second factor to come back")
    assert manage("PUT", f"/people/{WHO}/role", {"role": "reader"})[0] == HTTPStatus.OK
    until(True, browser)

    assert browser.ask("GET", come_back(browser))[0] == HTTPStatus.SEE_OTHER
    status, text = manage("POST", f"/people/{WHO}/password-link", {"is_locked": True})
    assert status == HTTPStatus.OK and json.loads(text)["is_sent"], (status, text)
    assert is_out(browser)
    until(False, browser)
    print("ok   a locked password ends the session of the app and the one of the login server")


def leave(token: str) -> None:
    """Open the locked account again with the link, and remove it."""
    assert open_link("accept", {"token": token, "password": PASSWORD})[0] == HTTPStatus.NO_CONTENT
    time.sleep(2)
    browser, back = sign_in(WHO)
    assert leads_to_app(back), back
    assert browser.ask("GET", back)[0] == HTTPStatus.SEE_OTHER
    print("ok   the link of the mail opens a locked account again")
    # Two changes in a row: the login server must not miss the second one.
    assert manage("PUT", f"/people/{WHO}/role", {"role": "reader"})[0] == HTTPStatus.OK
    assert manage("DELETE", f"/people/{WHO}")[0] == HTTPStatus.NO_CONTENT
    assert is_out(browser)
    until(False, browser)
    who = {"username": WHO, "password": PASSWORD, "keepMeLoggedIn": False}
    status = Browser().ask("POST", f"https://{LOGIN}/api/firstfactor", who)[0]
    assert status == HTTPStatus.UNAUTHORIZED, status
    print("ok   a removed person is out of the app and of the login server")


{"invite": invite, "walk": lambda: walk(sys.argv[6]), "leave": lambda: leave(sys.argv[6])}[STEP]()
