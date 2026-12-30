"""An identity provider for this machine only. It asks for a role and for no password.

The local stack and the browser tests sign in here, so they use the same code as a real provider.
It keeps everything in memory, and it sends a browser only back to a loopback address. It is also
the mail server of the local stack (``mailbox.py``), so a test can read a mail.
"""

import base64
import hashlib
import html
import os
import secrets
import time
from dataclasses import dataclass, field
from urllib.parse import parse_qsl, urlencode, urlsplit

import jwt
import uvicorn
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi import APIRouter, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse, Response

from dev.mailbox import Mailbox

ROLES = {
    "reader": ("Leitora de teste", ["sports-readers"]),
    "operator": ("Operadora de teste", ["sports-operators"]),
    "admin": ("Administradora de teste", ["sports-admins"]),
    "stranger": ("Pessoa sem acesso", []),
}
_SCHEME = "Bearer"
_LOOPBACK = {"127.0.0.1", "localhost"}
_NEEDED = ("client_id", "redirect_uri", "state", "nonce", "code_challenge")
_PAGE = """<!doctype html><html lang="pt"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width"><title>Entrar (desenvolvimento)</title></head>
<body><main><h1>Entrar (desenvolvimento)</h1><ul>{links}</ul></main></body></html>"""


def _encode(raw: bytes) -> str:
    """Encode bytes as base64url without padding."""
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _page(query: dict[str, str]) -> str:
    """Show one link for each role."""
    links = []
    for role, (name, _groups) in ROLES.items():
        address = html.escape(f"/authorize?{urlencode({**query, 'as': role})}")
        links.append(f'<li><a id="{role}" href="{address}">{name}</a></li>')
    return _PAGE.format(links="".join(links))


@dataclass
class DevProvider:
    """The state of the provider. A code works once."""

    public: str
    client_id: str
    client_secret: str
    key: ec.EllipticCurvePrivateKey = field(
        default_factory=lambda: ec.generate_private_key(ec.SECP256R1())
    )
    codes: dict[str, dict[str, str]] = field(default_factory=dict)
    people: dict[str, str] = field(default_factory=dict)

    def discovery(self) -> dict[str, str]:
        """Return the addresses.

        Returns:
            The discovery document.
        """
        return {
            "issuer": self.public,
            "authorization_endpoint": f"{self.public}/authorize",
            "token_endpoint": f"{self.public}/token",
            "userinfo_endpoint": f"{self.public}/userinfo",
            "jwks_uri": f"{self.public}/jwks",
        }

    def jwks(self) -> dict[str, list[dict[str, str]]]:
        """Return the public key.

        Returns:
            The key set.
        """
        numbers = self.key.public_key().public_numbers()
        x, y = (_encode(part.to_bytes(32)) for part in (numbers.x, numbers.y))
        return {"keys": [{"kty": "EC", "crv": "P-256", "x": x, "y": y, "kid": "1", "alg": "ES256"}]}

    def authorize(self, request: Request) -> Response:
        """Show the roles, or send the browser back with a code for the one that was chosen.

        Args:
            request: Incoming HTTP request.

        Returns:
            The page, or a redirect.

        Raises:
            HTTPException: A part is missing, or the way back leaves this machine (400).
        """
        query = dict(request.query_params)
        is_whole = all(query.get(name) for name in _NEEDED)
        if not is_whole or urlsplit(query["redirect_uri"]).hostname not in _LOOPBACK:
            raise HTTPException(400)
        if query.get("as") not in ROLES:
            return HTMLResponse(_page(query))
        code = secrets.token_urlsafe(16)
        self.codes[code] = query
        back = urlencode({"code": code, "state": query["state"]})
        return RedirectResponse(f"{query['redirect_uri']}?{back}", status_code=302)

    async def token(self, request: Request) -> dict[str, str]:
        """Exchange a code.

        Args:
            request: Incoming HTTP request.

        Returns:
            The tokens.

        Raises:
            HTTPException: The client, the code, or the verifier is wrong (400).
        """
        sent = dict(parse_qsl((await request.body()).decode()))
        asked = self.codes.pop(sent.get("code", ""), {})
        basic = base64.b64encode(f"{self.client_id}:{self.client_secret}".encode()).decode()
        digest = hashlib.sha256(sent.get("code_verifier", "").encode()).digest()
        given = (request.headers.get("Authorization"), sent.get("redirect_uri"), _encode(digest))
        if given != (f"Basic {basic}", asked.get("redirect_uri"), asked.get("code_challenge")):
            raise HTTPException(400)
        now = int(time.time())
        claims = {
            "iss": self.public,
            "aud": asked["client_id"],
            "sub": asked["as"],
            "nonce": asked["nonce"],
            "iat": now,
            "auth_time": now,
            "exp": now + 60,
        }
        access = secrets.token_urlsafe(16)
        self.people[access] = asked["as"]
        signed = jwt.encode(claims, self.key, algorithm="ES256", headers={"kid": "1"})
        return {"access_token": access, "token_type": _SCHEME, "id_token": signed}

    def userinfo(self, request: Request) -> dict[str, str | list[str]]:
        """Say who holds the token.

        Args:
            request: Incoming HTTP request.

        Returns:
            The name and the groups.

        Raises:
            HTTPException: The token is unknown (401).
        """
        token = request.headers.get("Authorization", "").removeprefix("Bearer ")
        role = self.people.get(token)
        if role is None:
            raise HTTPException(401)
        name, groups = ROLES[role]
        return {"sub": role, "name": name, "preferred_username": role, "groups": groups}


def make_app(provider: DevProvider, mailbox: Mailbox | None = None) -> FastAPI:
    """Put the provider on its routes.

    Args:
        provider: The provider.
        mailbox: The mails of the local stack.

    Returns:
        The app.
    """
    router = APIRouter()
    router.get("/.well-known/openid-configuration")(provider.discovery)
    router.get("/jwks")(provider.jwks)
    router.get("/authorize", response_model=None)(provider.authorize)
    router.post("/token")(provider.token)
    router.get("/userinfo")(provider.userinfo)
    if mailbox is not None:
        router.get("/mails/{address}", response_class=PlainTextResponse)(mailbox.text_for)
    app = FastAPI(openapi_url=None)
    app.include_router(router)
    return app


def main() -> None:
    """Serve until the container stops."""
    port = int(os.environ.get("IDP_PORT", "9100"))
    public = os.environ.get("IDP_PUBLIC_URL", f"http://127.0.0.1:{port}")
    provider = DevProvider(
        public,
        os.environ["OIDC_CLIENT_ID"],
        os.environ["OIDC_CLIENT_SECRET"],
    )
    host = os.environ.get("IDP_BIND", "127.0.0.1")
    mailbox = Mailbox(host, int(os.environ.get("SMTP_PORT", "2525")))
    mailbox.start()
    uvicorn.run(make_app(provider, mailbox), host=host, port=port, access_log=False)


if __name__ == "__main__":
    main()
