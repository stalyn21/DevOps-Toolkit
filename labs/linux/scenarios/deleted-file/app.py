import http.server

# The log stays open while the process lives.
log = open("/mnt/logs/app.log", "ab", buffering=0)


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ok\n")

    def log_message(self, *args):
        try:
            log.write(b"request\n")
        except OSError:
            pass


http.server.HTTPServer(("127.0.0.1", 8091), Handler).serve_forever()
