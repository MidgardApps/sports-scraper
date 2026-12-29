"""What the limits count as one client, and what the log says about a refusal."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from structlog.testing import capture_logs

from sports_api.app import create_app
from sports_api.config import Settings
from sports_api.db import make_engine, make_session_factory
from sports_api.guard import REFUSED_PER_MINUTE, one_caller
from sports_api.ratelimit import reset_limits

_URL = "/api/v1/admin/jobs"
_WRONG = {"Authorization": "Bearer wrong"}


@pytest.mark.parametrize(
    ("address", "expected"),
    [
        ("1.2.3.4", "1.2.3.4"),
        # One connection has the whole /64, so its addresses count together.
        ("2001:db8:1:2::1", "2001:db8:1:2::/64"),
        ("2001:db8:1:2:ffff:ffff:ffff:ffff", "2001:db8:1:2::/64"),
        ("2001:db8:1:3::1", "2001:db8:1:3::/64"),
        # An IPv4 address in the form of an IPv6 one is still one address.
        ("::ffff:1.2.3.4", "1.2.3.4"),
        ("testclient", "testclient"),
    ],
)
def test_an_ipv6_network_is_one_client(address: str, expected: str) -> None:
    """The limits count what one internet connection has."""
    assert one_caller(address) == expected


def test_neighbours_share_the_limit_and_the_log_names_nobody(
    session: Session, settings: Settings
) -> None:
    """A new address of the same network starts no new count, and a refusal is logged once."""
    _ = session
    reset_limits()
    app = create_app(settings, make_session_factory(make_engine(settings)))
    with capture_logs() as lines:
        codes = [
            TestClient(app, client=(f"2001:db8:1:2::{number + 1:x}", 1))
            .get(_URL, headers=_WRONG)
            .status_code
            for number in range(REFUSED_PER_MINUTE + 3)
        ]
    assert codes == [401] * REFUSED_PER_MINUTE + [429] * 3
    assert lines == [
        *[{"event": "token_refused", "kind": "program", "log_level": "warning"}]
        * REFUSED_PER_MINUTE,
        {"event": "requests_blocked", "kind": "token_refused", "log_level": "warning"},
    ]
    other = TestClient(app, client=("2001:db8:1:3::1", 1)).get(_URL, headers=_WRONG)
    assert other.status_code == 401
    reset_limits()
