# run with python3 main.py
# open http://localhost:8000 in your browser.

import json
import os
import traceback
from http.server import BaseHTTPRequestHandler, HTTPServer
from lexer import tokenize
from keyhole_parser import parse, grammar_summary
from parse_tree import make_parse_tree

PORT = 8000
MAX_STEPS = 3000                    # parser steps sent to the page (the rest are counted, not sent)
FOLDER = os.path.dirname(os.path.abspath(__file__))


def analyze(source):
    """Runs the lexer, then the parser, and returns plain data (no printing, no input())."""
    tokens, errors = tokenize(source)
    return {
        "tokens": [{"token": token, "lexeme": lexeme, "line": line} for token, lexeme, line in tokens],
        "errors": [{"lexeme": lexeme, "reason": reason, "line": line} for lexeme, reason, line in errors],
        "token_count": len(tokens),
        "error_count": len(errors),
        "parser": run_parser(tokens, errors),
    }


def run_parser(tokens, errors):
    """The hand-off from the lexer to the parser. The parser only starts when the lexer found no errors."""
    info = {"grammar": grammar_summary(), "ran": False}
    if errors:
        return info
    result = parse(tokens, trace=True)
    info["ran"] = True
    info["ok"] = result.ok
    info["error"] = result.error            # None, or the message and line of the first syntax error
    info["step_count"] = len(result.steps)
    info["steps"] = [{"n": n, "stack": stack, "next": tok, "action": action}
                     for n, stack, tok, lexeme, action in result.steps[:MAX_STEPS]]
    try:                                    # the parse tree (only what was parsed, if there is a syntax error)
        info["tree"] = make_parse_tree(result.derivation, result.ok,
                                       None if result.ok else result.error["stopped_line"])
    except RecursionError:
        info["tree"] = None
    return info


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

    # the lexer + parser endpoint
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
        try:
            result = json.dumps(analyze(source)).encode("utf-8")
        except Exception:
            traceback.print_exc()           # shows the real bug in the terminal
            self.send_bytes(500, "application/json",
                            json.dumps({"error": "internal error, see the terminal"}).encode("utf-8"))
            return
        self.send_bytes(200, "application/json", result)


if __name__ == "__main__":
    print("Keyhole lexer + parser running at http://localhost:" + str(PORT) + "  (Ctrl+C to stop)")
    print("Parser ready: " + grammar_summary())
    try:
        HTTPServer(("localhost", PORT), Handler).serve_forever()
    except KeyboardInterrupt:
        print()