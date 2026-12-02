"""Contract: server.py PORT. After SIGTERM:

- /ready answers 503 at once, so the load balancer stops sending traffic.
- It still accepts and serves requests for 1 second: the balancer takes time to know.
- Then it stops accepting, finishes the requests in progress, and exits with code 0,
  without waiting longer than needed.
- If some request does not finish, it exits anyway 5 seconds after SIGTERM.
- Repeating SIGTERM changes nothing.
"""
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlsplit(self.path)
        if url.path == "/work":
            time.sleep(float(parse_qs(url.query).get("seconds", ["0"])[0]))
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ok\n")

    def log_message(self, *args):
        pass


ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), Handler).serve_forever()
