"""A mail server for this machine only. It keeps the mails in memory and passes none on.

An address that starts with ``refused`` gets an error, so the browser tests see a mail that fails.
"""

import socketserver
import threading
from collections import deque
from email import message_from_bytes, policy
from email.message import EmailMessage

_KEPT = 200


class Mailbox(socketserver.ThreadingTCPServer):
    """The server, with the last mails."""

    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, host: str, port: int) -> None:
        super().__init__((host, port), _Talk)
        self.mails: deque[EmailMessage] = deque(maxlen=_KEPT)

    def start(self) -> None:
        """Serve in the background."""
        threading.Thread(target=self.serve_forever, daemon=True).start()

    def text_for(self, address: str) -> str:
        """Return the text of the newest mail for an address.

        Args:
            address: Whom the mail is for.

        Returns:
            The text part, or an empty text.
        """
        for mail in reversed(self.mails):
            body = mail.get_body(("plain",))
            if address in str(mail["To"]) and body is not None:
                return str(body.get_content())
        return ""


class _Talk(socketserver.StreamRequestHandler):
    """One connection. It knows the commands that ``smtplib`` sends without a login."""

    def handle(self) -> None:
        """Answer until the client leaves."""
        self._say("220 mailbox")
        while line := self.rfile.readline(2000):
            command = line.strip().upper()
            if command.startswith(b"RCPT TO:<REFUSED"):
                self._say("550 no such mailbox")
            elif command == b"DATA":
                self._say("354 go on")
                self._keep()
            elif command == b"QUIT":
                self._say("221 bye")
                return
            else:
                self._say("250 ok")

    def _keep(self) -> None:
        """Read a mail to its end, which is a line with one dot."""
        lines = []
        while (line := self.rfile.readline(2000)) not in (b".\r\n", b""):
            lines.append(line.removeprefix(b"."))
        if isinstance(self.server, Mailbox):
            self.server.mails.append(message_from_bytes(b"".join(lines), policy=policy.default))
        self._say("250 kept")

    def _say(self, text: str) -> None:
        """Send one line."""
        self.wfile.write(f"{text}\r\n".encode())
