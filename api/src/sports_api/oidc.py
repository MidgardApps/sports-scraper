"""Sign people in at an OpenID Connect provider: code flow with PKCE, on the server only.

The provider comes from the settings, so another one needs no change here. The browser never sees a
token of the provider.
"""

import base64
import hashlib
import hmac
import secrets
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from urllib.parse import urlencode, urlsplit

import httpx
import jwt
from pydantic import BaseModel, Field, ValidationError

from sports_api.access import Identity
from sports_api.config import Settings
from sports_api.roles import Role

# Asymmetric only: with a shared-secret algorithm, the client secret could sign a token.
_ALGORITHMS = ["RS256", "PS256", "ES256", "EdDSA"]
_TIMEOUT = httpx.Timeout(10.0, connect=5.0)
_MAX_NAME = 120
_MAX_USERNAME = 100


class LoginFailed(Exception):
    """The provider did not confirm who this is."""


class NoAccess(Exception):
    """The provider knows the person, and no group gives access to the catalog."""


class Attempt(BaseModel):
    """What one browser has to bring back. It stays in a cookie that scripts cannot read."""

    state: str
    nonce: str
    verifier: str
    target: str


class _Provider(BaseModel):
    """The part of the discovery document that the login needs."""

    issuer: str
    authorization_endpoint: str
    token_endpoint: str
    userinfo_endpoint: str
    jwks_uri: str


class _Tokens(BaseModel):
    """The reply of the token endpoint."""

    access_token: str
    id_token: str


class _Claims(BaseModel):
    """The part of the ID token that is read after its signature was checked."""

    sub: str = Field(min_length=1, max_length=255)
    nonce: str
    # When the person gave the password. A login that goes on by itself keeps the old time.
    auth_time: int | None = None

    def signed_in_at(self) -> datetime | None:
        """Return the time of the password, when the provider says it."""
        return datetime.fromtimestamp(self.auth_time, UTC) if self.auth_time else None


class _UserInfo(BaseModel):
    """The reply of the user info endpoint."""

    sub: str
    name: str = ""
    preferred_username: str = ""
    groups: list[str] = Field(default_factory=list)


def connect() -> httpx.Client:
    """Open connections to the provider. The operator chose its address, so any host is allowed.

    Returns:
        A client that follows no redirect.
    """
    return httpx.Client(timeout=_TIMEOUT)


def _read[T: BaseModel](model: type[T], body: bytes) -> T:
    """Read a reply of the provider."""
    try:
        return model.model_validate_json(body)
    except ValidationError as exc:
        raise LoginFailed(f"unreadable {model.__name__.strip('_')}") from exc


@dataclass(frozen=True)
class Login:
    """One login at the configured provider."""

    settings: Settings
    http: httpx.Client

    @property
    def redirect_uri(self) -> str:
        """The address that the provider sends the browser back to."""
        return f"{self.settings.public_origin()}/api/v1/auth/callback"

    def start(self, target: str, *, is_fresh: bool = False) -> tuple[str, Attempt]:
        """Prepare a login.

        Args:
            target: Path of the app to open afterwards.
            is_fresh: Whether the provider has to ask for the password again.

        Returns:
            The address of the provider, and what the browser has to bring back.
        """
        attempt = Attempt(
            state=secrets.token_urlsafe(32),
            nonce=secrets.token_urlsafe(32),
            verifier=secrets.token_urlsafe(64),
            target=target,
        )
        digest = hashlib.sha256(attempt.verifier.encode()).digest()
        query = {
            "response_type": "code",
            "client_id": self.settings.oidc_client_id,
            "redirect_uri": self.redirect_uri,
            "scope": "openid profile groups",
            "state": attempt.state,
            "nonce": attempt.nonce,
            "code_challenge": base64.urlsafe_b64encode(digest).rstrip(b"=").decode(),
            "code_challenge_method": "S256",
        }
        if is_fresh:
            query["prompt"] = "login"
        return f"{self._provider().authorization_endpoint}?{urlencode(query)}", attempt

    def finish(self, attempt: Attempt, state: str, code: str) -> Identity:
        """Exchange the code, and read who signed in and which groups they have.

        Args:
            attempt: What ``start`` gave to this browser.
            state: State of the redirect.
            code: Code of the redirect.

        Returns:
            The person.

        Raises:
            LoginFailed: The reply does not belong to this browser, or is not valid.
        """
        if not hmac.compare_digest(attempt.state.encode(), state.encode()):
            raise LoginFailed("state")
        provider = self._provider()
        tokens = _read(
            _Tokens,
            self._send(
                "POST",
                provider.token_endpoint,
                data={
                    "grant_type": "authorization_code",
                    "code": code,
                    "redirect_uri": self.redirect_uri,
                    "code_verifier": attempt.verifier,
                },
                auth=(
                    self.settings.oidc_client_id,
                    self.settings.oidc_client_secret.get_secret_value(),
                ),
            ),
        )
        claims = self._claims(provider, tokens.id_token)
        if not hmac.compare_digest(claims.nonce.encode(), attempt.nonce.encode()):
            raise LoginFailed("nonce")
        bearer = {"Authorization": f"Bearer {tokens.access_token}"}
        info = _read(_UserInfo, self._send("GET", provider.userinfo_endpoint, headers=bearer))
        if info.sub != claims.sub:
            raise LoginFailed("subject")
        return self._person(info, claims.signed_in_at())

    def _person(self, info: _UserInfo, signed_in_at: datetime | None) -> Identity:
        """Turn the groups into a role. Of several, the strongest counts."""
        roles: tuple[tuple[str, Role], ...] = (
            (self.settings.oidc_admin_group, "admin"),
            (self.settings.oidc_operator_group, "operator"),
            (self.settings.oidc_reader_group, "reader"),
        )
        role = next((role for group, role in roles if group in info.groups), None)
        if role is None:
            raise NoAccess
        name = info.name or info.preferred_username or info.sub
        return Identity(
            name[:_MAX_NAME],
            role,
            info.sub,
            info.preferred_username[:_MAX_USERNAME],
            signed_in_at,
        )

    def _provider(self) -> _Provider:
        """Read the discovery document. Its issuer has to be the configured one."""
        issuer = self.settings.oidc_issuer
        address = f"{issuer.rstrip('/')}/.well-known/openid-configuration"
        found = _read(_Provider, self._send("GET", address))
        if found.issuer != issuer:
            raise LoginFailed("issuer")
        return found

    def _route(self, address: str) -> tuple[str, dict[str, str]]:
        """Send a call over the internal address, and name the public one as a proxy does."""
        internal = self.settings.oidc_internal_url
        if not internal:
            return address, {}
        public = urlsplit(address)
        path = f"{public.path}?{public.query}" if public.query else public.path
        headers = {"X-Forwarded-Proto": public.scheme, "X-Forwarded-Host": public.netloc}
        return f"{internal.rstrip('/')}{path}", headers

    def _claims(self, provider: _Provider, id_token: str) -> _Claims:
        """Check the signature, the issuer, the audience, and the times of an ID token."""
        try:
            keys = jwt.PyJWKSet.from_json(self._send("GET", provider.jwks_uri).decode())
            wanted = jwt.get_unverified_header(id_token).get("kid")
            key = next(item for item in keys.keys if wanted in (None, item.key_id))
            payload = jwt.decode(
                id_token,
                key,
                algorithms=_ALGORITHMS,
                audience=self.settings.oidc_client_id,
                issuer=provider.issuer,
                leeway=30,
                options={"require": ["exp", "iat", "iss", "aud", "sub", "nonce"]},
            )
            return _Claims.model_validate(payload)
        except (jwt.PyJWTError, StopIteration, ValidationError) as exc:
            raise LoginFailed("id token") from exc

    def _send(
        self,
        method: str,
        address: str,
        *,
        data: Mapping[str, str] | None = None,
        headers: Mapping[str, str] | None = None,
        auth: tuple[str, str] | None = None,
    ) -> bytes:
        """Call the provider. A redirect or any other status than 200 is a failure."""
        address, outside = self._route(address)
        try:
            reply = self.http.request(
                method, address, data=data, headers={**outside, **(headers or {})}, auth=auth
            )
        except httpx.HTTPError as exc:
            raise LoginFailed(type(exc).__name__) from exc
        if reply.status_code != 200:
            raise LoginFailed(f"status {reply.status_code}")
        return reply.content
