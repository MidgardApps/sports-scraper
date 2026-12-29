"""The list of people of the local stack: the three people of ``idp.py``, in memory.

It runs the same service as production. Nobody signs in with the passwords of this list.
"""

import json
import os
import secrets
from pathlib import Path

import uvicorn

PEOPLE = {
    "admin": ("Administradora de teste", "sports-admins"),
    "operator": ("Operadora de teste", "sports-operators"),
    "reader": ("Leitora de teste", "sports-readers"),
}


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
    uvicorn.run(
        "sports_api.people_service:app",
        host=os.environ["PEOPLE_BIND"],
        port=8001,
        access_log=False,
    )


if __name__ == "__main__":
    main()
