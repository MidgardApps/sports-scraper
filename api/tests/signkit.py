"""The ID token that the provider of the tests signs."""

from collections.abc import Mapping
from datetime import UTC, datetime

import jwt
from cryptography.hazmat.primitives.asymmetric import ec

ISSUER = "https://auth.example.org"
CLIENT = "sports-scraper"


def id_token(key: ec.EllipticCurvePrivateKey, nonce: str, changed: Mapping[str, str | int]) -> str:
    """Sign the claims of one person, with the changes of a test."""
    now = int(datetime.now(UTC).timestamp())
    claims = {
        "iss": ISSUER,
        "aud": CLIENT,
        "sub": "person-1",
        "iat": now,
        "exp": now + 60,
        "nonce": nonce,
        **changed,
    }
    return jwt.encode(claims, key, algorithm="ES256", headers={"kid": "1"})
