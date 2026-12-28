"""Manage the tokens of programs from the command line, before anybody can sign in.

python -m sports_api.tokens add skadi
python -m sports_api.tokens add backup-check --operator
python -m sports_api.tokens list
python -m sports_api.tokens delete <id>
"""

import argparse
import sys
import uuid
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from sports_api.access import issue_token, list_tokens, revoke_token
from sports_api.config import load_settings
from sports_api.db import make_engine, make_session_factory


def run(session: Session, arguments: list[str]) -> str:
    """Run one command.

    Args:
        session: Database session.
        arguments: Words of the command line.

    Returns:
        What to print.

    Raises:
        SystemExit: The command is not valid, or there is no such token.
    """
    parser = argparse.ArgumentParser(prog="python -m sports_api.tokens")
    commands = parser.add_subparsers(dest="command", required=True)
    add = commands.add_parser("add", help="make a token and print it once")
    add.add_argument("name")
    add.add_argument("--operator", action="store_true", help="it may change the catalog")
    commands.add_parser("list", help="list tokens and calendar links")
    commands.add_parser("delete", help="stop a token").add_argument("id", type=uuid.UUID)
    chosen = parser.parse_args(arguments)
    if chosen.command == "add":
        made = datetime.now(UTC)
        return issue_token(
            session, "program", chosen.name[:80], None, made, is_operator=chosen.operator
        )[1]
    if chosen.command == "delete":
        if not revoke_token(session, chosen.id):
            raise SystemExit("no token has this id")
        return "deleted"
    return "\n".join(
        f"{row.id}  {row.kind}  {row.role}  {row.name}  last used: {row.last_used_on or 'never'}"
        for row in list_tokens(session)
    )


def main() -> None:
    """Run the command of the command line."""
    with make_session_factory(make_engine(load_settings()))() as session:
        sys.stdout.write(f"{run(session, sys.argv[1:])}\n")


if __name__ == "__main__":
    main()
