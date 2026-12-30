"""A person manages the second factor at the real login server (RACE-074, RACE-075).

scripts/check-proxy-trust.sh runs it in the container that has the address of the tunnel. It sends
the requests of web/src/security/login.ts, and it types the key in the place of the app of a phone.
The shell script reads the codes of the mails, because they are in a file of the host.
"""

import base64
import hmac
import json
import struct
import sys
import time
from http import HTTPStatus
from pathlib import Path
from urllib.parse import urlsplit

from login_browser import APP, LOGIN, PASSWORD, Browser, follow, sign_in

STEP, NAME, *MORE = sys.argv[4:]
APP_CODES = "/api/secondfactor/totp"
ELEVATION = "/api/user/session/elevation"
# The browser and the key stay here between two steps.
KEPT = Path(f"/tmp/factor-{NAME}.json")
# The periods of the codes that were sent.
USED: list[int] = []
PERIOD = 30
# Seconds that a code of the period before still has to live when it is sent.
MARGIN = 5


def call(browser: Browser, method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
    """Call the login server from its own page."""
    page = f"https://{LOGIN}/seguranca"
    status, _, text = browser.ask(method, f"https://{LOGIN}{path}", body, page)
    return status, json.loads(text).get("data") or {}


def free_step() -> int:
    """Return a period that no code of this person came from.

    The server takes one code of each period, also with a new key. It takes the period before and
    the one after too, for a phone whose clock is not exact.
    """
    while True:
        now, passed = divmod(time.time(), PERIOD)
        near = [int(now), int(now) + 1]
        if passed < PERIOD - MARGIN:
            near.insert(0, int(now) - 1)
        for step in near:
            if step not in USED:
                USED.append(step)
                return step
        time.sleep(1)


def code_of(key: str) -> str:
    """Calculate the code that an app shows (RFC 6238)."""
    secret = base64.b32decode(key + "=" * (-len(key) % 8))
    digest = hmac.new(secret, struct.pack(">Q", free_step()), "sha1").digest()
    start = digest[-1] & 15
    return f"{(struct.unpack('>I', digest[start : start + 4])[0] & 0x7FFFFFFF) % 10**6:06d}"


def keep(browser: Browser, key: str) -> None:
    """Remember the browser and the key for the next step."""
    stored = {"cookies": browser.cookies, "key": key, "used": USED}
    KEPT.write_text(json.dumps(stored), encoding="utf-8")


def kept() -> tuple[Browser, str]:
    """Return what `keep` remembered."""
    stored = json.loads(KEPT.read_text(encoding="utf-8"))
    browser = Browser()
    browser.cookies = stored["cookies"]
    USED.extend(stored["used"])
    return browser, stored["key"]


def enter() -> Browser:
    """Sign in on the login page, with the way back to the page of the second factor."""
    browser = Browser()
    page = f"https://{LOGIN}/seguranca"
    status, _, text = browser.ask("GET", page)
    assert status == HTTPStatus.OK and "/assets/" in text, (status, text[:200])
    assert call(browser, "GET", "/api/state")[1]["authentication_level"] == 0
    who = {"username": NAME, "password": PASSWORD, "keepMeLoggedIn": False, "targetURL": page}
    status, _, text = browser.ask(
        "POST", f"https://{LOGIN}/api/firstfactor", who, f"https://{LOGIN}/?rd={page}"
    )
    assert (status, json.loads(text)["data"]["redirect"]) == (HTTPStatus.OK, page), (status, text)
    assert call(browser, "POST", "/api/user/info", {})[0] == HTTPStatus.OK
    return browser


def start() -> None:
    """Sign in without a second factor, and ask for the code of the mail."""
    browser = enter()
    assert call(browser, "GET", APP_CODES)[0] == HTTPStatus.NOT_FOUND
    found = call(browser, "GET", ELEVATION)[1]
    assert not found["require_second_factor"] and not found["elevated"], found
    settings = {"algorithm": "SHA1", "length": 6, "period": PERIOD}
    assert call(browser, "PUT", f"{APP_CODES}/register", settings)[0] == HTTPStatus.FORBIDDEN
    assert call(browser, "POST", ELEVATION)[0] == HTTPStatus.OK
    keep(browser, "")
    print("ok   a change of the second factor needs a code of a mail")


def set_up() -> None:
    """Set up an app with the key as text, then move to a new phone."""
    browser, _ = kept()
    # The server takes three codes of a mail in ten minutes from one address, so one person tries.
    if NAME == "admin":
        assert call(browser, "PUT", ELEVATION, {"otc": "AAAAAAAA"})[0] == HTTPStatus.FORBIDDEN
    assert call(browser, "PUT", ELEVATION, {"otc": MORE[0]})[0] == HTTPStatus.OK
    settings = {"algorithm": "SHA1", "length": 6, "period": PERIOD}
    made = call(browser, "PUT", f"{APP_CODES}/register", settings)[1]
    old = made["base32_secret"]
    assert f"secret={old}" in made["otpauth_url"]
    status, _ = call(browser, "POST", f"{APP_CODES}/register", {"token": code_of(old)})
    assert status == HTTPStatus.OK, status
    print("ok   an app is set up with the key as text")

    assert call(browser, "GET", ELEVATION)[1]["require_second_factor"]
    for method, path, body in (
        ("DELETE", APP_CODES, None),
        ("PUT", f"{APP_CODES}/register", settings),
        ("PUT", "/api/secondfactor/webauthn/credential/register", {"description": "x"}),
    ):
        assert call(browser, method, path, body)[0] == HTTPStatus.FORBIDDEN, (method, path)
    print("ok   the mail alone changes nothing once there is a second factor")

    assert call(browser, "POST", APP_CODES, {"token": code_of(old)})[0] == HTTPStatus.OK
    new = call(browser, "PUT", f"{APP_CODES}/register", settings)[1]["base32_secret"]
    assert call(browser, "GET", APP_CODES)[0] == HTTPStatus.OK
    status, _ = call(browser, "POST", f"{APP_CODES}/register", {"token": code_of(new)})
    assert status == HTTPStatus.OK, status
    key_of_passkey = call(
        browser, "PUT", "/api/secondfactor/webauthn/credential/register", {"description": "x"}
    )
    assert key_of_passkey[1]["publicKey"]["rp"]["id"] == LOGIN, key_of_passkey
    keep(browser, new)
    print("ok   a new phone takes the place of the old one")


def reset() -> None:
    """Sign in to the app with password and code, and remove the factor of somebody else."""
    other = MORE[0]
    _, key = kept()
    browser, address = sign_in(NAME)
    assert urlsplit(address).netloc == LOGIN and "code=" not in address, address
    status, _ = call(browser, "POST", APP_CODES, {"token": code_of(key)})
    assert status == HTTPStatus.OK, status
    page = f"https://{APP}/api/v1/admin/people/{other}/factor-reset"

    def come_in(query: str) -> tuple[int, str]:
        """Start a login of the app with the open session, and return what the app answers."""
        started = browser.ask("GET", f"https://{APP}/api/v1/auth/login?target=/admin{query}")[1]
        return browser.ask("GET", follow(browser, started))[:2]

    assert come_in("") == (HTTPStatus.SEE_OTHER, "/admin")
    status, _, text = browser.ask("POST", page)
    assert (status, json.loads(text)) == (HTTPStatus.OK, {"is_told": True}), (status, text)
    print("ok   an admin who has just signed in removes the second factor of somebody else")

    started = browser.ask("GET", f"https://{APP}/api/v1/auth/login?target=/admin&is_fresh=true")[1]
    assert "prompt=login" in started, started
    place = follow(browser, started)
    assert urlsplit(place).netloc == LOGIN and "code=" not in place, place
    print("ok   a fresh login asks for the password although the session is open")


def gone() -> None:
    """Tell whether the factor of this person is away, and the password is enough again."""
    browser = enter()
    assert call(browser, "GET", APP_CODES)[0] == HTTPStatus.NOT_FOUND
    print("ok   the second factor is gone, and the person can set up a new one")


{"start": start, "set-up": set_up, "reset": reset, "gone": gone}[STEP]()
