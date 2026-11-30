import http.server
import sys

version, port = sys.argv[1:3] if len(sys.argv) == 3 else ("version 2", "8080")


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(f"{version}\n".encode())

    def log_message(self, *args):
        pass


http.server.HTTPServer(("127.0.0.1", int(port)), Handler).serve_forever()
