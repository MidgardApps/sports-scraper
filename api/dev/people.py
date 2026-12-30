"""The list of people of the local stack: the three people of ``idp.py``, in memory.

It runs the same service as production. Nobody signs in with the passwords of this list.
Nobody has a second factor either, so a thread says done to every reset.
"""

import json
import os
import secrets
import threading
import time
from pathlib import Path

import uvicorn

PEOPLE = {
    "admin": ("Administradora de teste", "sports-admins"),
    "operator": ("Operadora de teste", "sports-operators"),
    "reader": ("Leitora de teste", "sports-readers"),
}


def answer_resets(folder: Path) -> None:
    """Say done to every question, until the container stops.

    Args:
        folder: Where the service leaves the questions.
    """
    while True:
        for question in folder.glob("*.ask"):
            question.unlink(missing_ok=True)
            ready = question.with_suffix(".new")
            ready.write_text("done", encoding="utf-8")
            ready.rename(question.with_suffix(".done"))
        time.sleep(0.2)


def main() -> None:
    """Write the list, and serve until the container stops."""
    users = {
        username: {
            "displayname": name,
            "password": secrets.token_urlsafe(),
            "email": f"{username}@example.org",
            "groups": [group],
        }
        for username, (name, group) in PEOPLE.items()
    }
    Path(os.environ["USERS_FILE"]).write_text(json.dumps({"users": users}), encoding="utf-8")
    folder = Path(os.environ["RESETS_DIR"])
    threading.Thread(target=answer_resets, args=(folder,), daemon=True).start()
    uvicorn.run(
        "sports_api.people_service:app",
        host=os.environ["PEOPLE_BIND"],
        port=8001,
        access_log=False,
    )


if __name__ == "__main__":
    main()
