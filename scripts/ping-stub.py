"""Stand in for the monitoring service: write each call, with its text, to the output."""

import http.server
import sys


class Ping(http.server.BaseHTTPRequestHandler):
    """Answer 200 to every POST."""

    def do_POST(self) -> None:  # pylint: disable=invalid-name
        """Write the path and the text."""
        text = self.rfile.read(int(self.headers["Content-Length"])).decode()
        print(self.path, text, flush=True)
        self.send_response(200)
        self.end_headers()


http.server.HTTPServer(("127.0.0.1", int(sys.argv[1])), Ping).serve_forever()
