"""An identity provider that exists only in memory."""

import base64
import hashlib
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from urllib.parse import parse_qs, urlsplit

import httpx
import jwt
from cryptography.hazmat.primitives.asymmetric import ec
from jwt.algorithms import ECAlgorithm

ISSUER = "https://auth.example.org"
CLIENT = "sports-scraper"
PROOF = "word-of-the-client"


@dataclass
class Provider:
    """It signs one person in, and tests change what it says."""

    groups: list[str] = field(default_factory=lambda: ["sports-readers"])
    claims: dict[str, str | int] = field(default_factory=dict)
    info: dict[str, str] = field(default_factory=dict)
    issuer: str = ISSUER
    works: bool = True
    signs_with: ec.EllipticCurvePrivateKey | None = None
    key: ec.EllipticCurvePrivateKey = field(
        default_factory=lambda: ec.generate_private_key(ec.SECP256R1())
    )
    asked: dict[str, str] = field(default_factory=dict)

    def client(self) -> httpx.Client:
        """Return a client that reaches this provider and nothing else."""
        return httpx.Client(transport=httpx.MockTransport(self._answer))

    def sign_in(self, address: str) -> dict[str, str]:
        """Act as the page of the provider, and return what the redirect brings back."""
        assert address.startswith(f"{ISSUER}/authorize?")
        self.asked = {name: values[0] for name, values in parse_qs(urlsplit(address).query).items()}
        return {"state": self.asked["state"], "code": "one-code"}

    def _answer(self, request: httpx.Request) -> httpx.Response:
        """Answer like the real endpoints."""
        if not self.works:
            raise httpx.ConnectError("down", request=request)
        documents: dict[str, Callable[[], httpx.Response]] = {
            "/.well-known/openid-configuration": self._discovery,
            "/jwks": self._keys,
            "/token": lambda: self._tokens(request),
            "/userinfo": lambda: self._userinfo(request),
        }
        return documents[request.url.path]()

    def _discovery(self) -> httpx.Response:
        """Return the addresses."""
        routes = {f"{name}_endpoint": f"{ISSUER}/{name}" for name in ("token", "userinfo")}
        routes |= {"authorization_endpoint": f"{ISSUER}/authorize", "jwks_uri": f"{ISSUER}/jwks"}
        return httpx.Response(200, json={"issuer": self.issuer, **routes})

    def _keys(self) -> httpx.Response:
        """Return the public key."""
        key = ECAlgorithm.to_jwk(self.key.public_key(), as_dict=True)
        return httpx.Response(200, json={"keys": [{**key, "kid": "1", "alg": "ES256"}]})

    def _tokens(self, request: httpx.Request) -> httpx.Response:
        """Check the client, the code, and the verifier, then sign the ID token."""
        basic = base64.b64encode(f"{CLIENT}:{PROOF}".encode()).decode()
        sent = {name: values[0] for name, values in parse_qs(request.content.decode()).items()}
        digest = hashlib.sha256(sent.get("code_verifier", "").encode()).digest()
        is_known = (
            request.headers["authorization"] == f"Basic {basic}"
            and sent["code"] == "one-code"
            and sent["redirect_uri"] == self.asked["redirect_uri"]
            and base64.urlsafe_b64encode(digest).rstrip(b"=").decode()
            == self.asked["code_challenge"]
        )
        if not is_known:
            return httpx.Response(400, json={"error": "invalid_grant"})
        now = int(datetime.now(UTC).timestamp())
        claims = {
            "iss": ISSUER,
            "aud": CLIENT,
            "sub": "person-1",
            "iat": now,
            "exp": now + 60,
            "nonce": self.asked["nonce"],
            **self.claims,
        }
        signed = jwt.encode(
            claims, self.signs_with or self.key, algorithm="ES256", headers={"kid": "1"}
        )
        return httpx.Response(200, json={"access_token": "opaque", "id_token": signed})

    def _userinfo(self, request: httpx.Request) -> httpx.Response:
        """Return the name and the groups."""
        assert request.headers["authorization"] == "Bearer opaque"
        found = {"sub": "person-1", "name": "Ana", "groups": self.groups, **self.info}
        return httpx.Response(200, json=found)
