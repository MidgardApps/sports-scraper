"""Forget the links to an account a month after they ended, with the names and addresses in them."""

from datetime import datetime, timedelta

from sqlalchemy import delete, or_
from sqlalchemy.orm import Session

from sports_api.models_access import AccountLink

KEEP = timedelta(days=30)


def prune_links(session: Session, now: datetime) -> None:
    """Delete the links that were used, or that expired, more than ``KEEP`` ago.

    Args:
        session: Open database session.
        now: Current clock.
    """
    ended = now - KEEP
    session.execute(
        delete(AccountLink).where(or_(AccountLink.used_at < ended, AccountLink.expires_at < ended))
    )
    session.commit()
