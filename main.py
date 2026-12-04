# run with python3 main.py
# open http://localhost:8000 in your browser.

import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from lexer import tokenize

PORT = 8000
FOLDER = os.path.dirname(os.path.abspath(__file__))


def analyze(source):
    """Runs the lexer and returns plain data (no printing, no input())."""
    tokens, errors = tokenize(source)
    return {
        "tokens": [{"token": token, "lexeme": lexeme} for token, lexeme in tokens],
        "errors": [{"lexeme": lexeme, "reason": reason} for lexeme, reason in errors],
        "token_count": len(tokens),
        "error_count": len(errors),
    }


class Handler(BaseHTTPRequestHandler):
    def send_bytes(self, code, content_type, body):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    # serves the UI: index.html (and any .css/.js/image files next to it)
    def do_GET(self):
        name = "index.html" if self.path in ("/", "") else self.path.lstrip("/")
        path = os.path.join(FOLDER, os.path.basename(name))
        types = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
                 ".js": "text/javascript; charset=utf-8", ".png": "image/png",
                 ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".svg": "image/svg+xml",
                 ".gif": "image/gif", ".webp": "image/webp"}
        ext = os.path.splitext(path)[1].lower()
        if ext in types and os.path.isfile(path):
            with open(path, "rb") as f:
                self.send_bytes(200, types[ext], f.read())
        else:
            self.send_bytes(404, "text/plain", b"Not found")

    # the lexer endpoint
    def do_POST(self):
        if self.path != "/tokenize":
            self.send_bytes(404, "text/plain", b"Not found")
            return
        length = int(self.headers.get("Content-Length", 0))
        try:
            data = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            data = {}
        source = data.get("source", "")
        if source and not source.endswith("\n"):
            source += "\n"                  # same as the old terminal: code ends with a newline
        result = json.dumps(analyze(source)).encode("utf-8")
        self.send_bytes(200, "application/json", result)


if __name__ == "__main__":
    print("Keyhole lexer running at http://localhost:" + str(PORT) + "  (Ctrl+C to stop)")
    try:
        HTTPServer(("localhost", PORT), Handler).serve_forever()
    except KeyboardInterrupt:
        print()
    

     
