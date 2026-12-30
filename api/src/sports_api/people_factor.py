"""Remove the second factor of a person who lost the phone.

Only the login server and its helper (deploy/factor-reset.sh) see the factors. This module leaves a
question in a folder that both share, and waits for the answer.
"""

import re
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

# The helper looks every second, and the login server needs a moment for its two commands.
_PATIENCE = 15.0
_PAUSE = 0.1
_NAME = re.compile(r"[A-Za-z0-9._][A-Za-z0-9._-]*")


class NoAnswer(Exception):
    """The helper did not remove the factor, or does not run."""


@dataclass
class FactorResets:
    """The folder with the questions. One at a time, so no answer belongs to another question."""

    folder: Path
    patience: float = _PATIENCE
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def reset(self, username: str) -> None:
        """Remove every second factor of a person.

        Args:
            username: The person.

        Raises:
            NoAnswer: It did not work, or nobody answered in time.
        """
        if _NAME.fullmatch(username) is None:
            raise NoAnswer
        question = self.folder / f"{username}.ask"
        answer = self.folder / f"{username}.done"
        with self._lock:
            try:
                answer.unlink(missing_ok=True)
                question.touch()
                word = self._wait(answer)
                answer.unlink(missing_ok=True)
            except OSError:
                raise NoAnswer from None
            finally:
                # A question that stays would remove a later factor, when the helper starts again.
                question.unlink(missing_ok=True)
        if word != "done":
            raise NoAnswer

    def _wait(self, answer: Path) -> str:
        """Return the answer, or an empty text when none comes."""
        end = time.monotonic() + self.patience
        while time.monotonic() < end:
            if answer.exists():
                return answer.read_text(encoding="utf-8").strip()
            time.sleep(_PAUSE)
        return ""
