"""Enter marked, made-up secrets in the local stack, and write them down for the search (APP-LOG-001).

scripts/leak-check.sh runs it. An admin invites a person, who chooses a password. The admin makes a
token, stores the key of a model, and subscribes to a calendar. None of these values may stay readable
in the database or in a log.
"""

import http.client
import json
import re
import secrets
import sys
from pathlib import Path
from urllib.parse import urljoin, urlsplit

APP, MARKERS = sys.argv[1], Path(sys.argv[2])
MARK = secrets.token_hex(6)
WHO = f"marked-{MARK}"
ADDRESS = f"{WHO}@example.org"
PASSWORD = f"cavalo bateria agrafo {MARK}"
MODEL_KEY = f"key-{secrets.token_hex(16)}"
cookies: dict[str, str] = {}


def ask(method: str, address: str, body: dict | None = None) -> tuple[str, str]:
    """Send a request with the cookies of the app, and return the place of a redirect and the text."""
    parts = urlsplit(address)
    connection = http.client.HTTPConnection(parts.netloc, timeout=30)
    headers = {"Origin": APP, "Content-Type": "application/json"}
    if address.startswith(APP):
        headers["Cookie"] = "; ".join(f"{name}={value}" for name, value in cookies.items())
    path = f"{parts.path}?{parts.query}" if parts.query else parts.path
    connection.request(method, path, json.dumps(body) if body is not None else None, headers)
    reply = connection.getresponse()
    text = reply.read().decode()
    if reply.status >= http.HTTPStatus.BAD_REQUEST:
        sys.exit(f"{method} {parts.path} answers {reply.status}")
    for line in reply.headers.get_all("Set-Cookie") or []:
        name, _, value = line.partition(";")[0].partition("=")
        cookies[name] = value
    return reply.headers.get("Location", ""), text


def manage(method: str, path: str, body: dict | None = None) -> dict:
    """Call a route of the API as the admin."""
    text = ask(method, f"{APP}/api/v1{path}", body)[1]
    return json.loads(text) if text else {}


# The provider of the local stack signs in whoever the address names (api/dev/idp.py).
provider = ask("GET", f"{APP}/api/v1/auth/login")[0]
ask("GET", ask("GET", f"{provider}&as=admin")[0])
person = {"username": WHO, "name": "Pessoa Marcada", "email": ADDRESS, "role": "reader"}
manage("POST", "/admin/invitations", person)
mail = ask("GET", urljoin(provider, f"/mails/{ADDRESS}"))[1]
found = re.search(r"/convite#(\S+)", mail)
if found is None:
    sys.exit("no invitation arrived")
link = found.group(1)
manage("POST", "/account-links/accept", {"token": link, "password": PASSWORD})
token = manage("POST", "/admin/tokens", {"name": f"Programa {MARK}"})["secret"]
calendar = manage("POST", "/calendar/links", {"name": f"Calendário {MARK}"})["secret"]
model = {"provider": "gemini", "model": "gemini-3.1-flash-lite", "api_key": MODEL_KEY}
manage("PUT", "/admin/models/prefill", {**model, "daily_budget": 1})
session = next(value for name, value in cookies.items() if name.endswith("sports"))
# A calendar app sends its key in the address, which a log could keep.
ask("GET", f"{APP}/api/v1/calendar/enrollments.ics?key={calendar}")

marked = {
    "address": ADDRESS,
    "password": PASSWORD,
    "invitation": link,
    "token": token,
    "calendar": calendar,
    "model_key": MODEL_KEY,
    "session": session,
}
MARKERS.write_text("".join(f"{name}={value}\n" for name, value in marked.items()), encoding="utf-8")
print(f"entered {len(marked)} marked values")
