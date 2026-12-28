"""The pre-fills that wait at the same time are bounded."""

from pathlib import Path
from queue import Queue

import pytest
from analysiskit import Site
from sqlalchemy.orm import Session

from sports_api import submission_prefill
from sports_api.present import ApiError
from sports_api.submission_prefill import prefill_submission
from test_prefill import TODAY, URL, WRITTEN
from test_prefill_limits import SETTINGS


def test_a_crowd_does_not_take_every_thread(
    session: Session, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The other routes need the threads of the server. A refused request gives nothing back."""
    waiting: Queue[None] = Queue(maxsize=1)
    monkeypatch.setattr(submission_prefill, "_WAITING", waiting)
    page = Site(tmp_path, WRITTEN)
    assert prefill_submission(session, URL, SETTINGS, TODAY, client=page).name
    waiting.put(None)
    with pytest.raises(ApiError) as refused:
        prefill_submission(session, URL, SETTINGS, TODAY, client=page)
    assert (refused.value.status_code, refused.value.code) == (429, "rate_limited")
    waiting.get()
    assert prefill_submission(session, URL, SETTINGS, TODAY, client=page).name
