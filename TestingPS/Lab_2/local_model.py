"""Учебная модель правил приёма брони. Данные не сохраняются."""
import json
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer


def validate(data):
    if not isinstance(data, dict):
        return "object"
    for field in ("firstname", "lastname"):
        if not isinstance(data.get(field), str) or not data[field].strip():
            return field
    price = data.get("totalprice")
    if type(price) is not int or price < 0:
        return "totalprice"
    dates = data.get("bookingdates")
    if not isinstance(dates, dict):
        return "bookingdates"
    try:
        start = date.fromisoformat(dates["checkin"])
        end = date.fromisoformat(dates["checkout"])
    except (ValueError, KeyError, TypeError):
        return "date"
    if end <= start:
        return "checkout"
    return None


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, body):
        raw = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        if code == 405:
            self.send_header("Allow", "GET")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        self.reply(404, {"error": "missing"})

    def do_POST(self):
        if self.path == "/ping":
            return self.reply(405, {"error": "method"})
        if self.path != "/auth":
            return self.do_GET()
        credentials = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        valid = credentials == {"username": "demo", "password": "demo"}
        self.reply(200, {"token": "demo"} if valid else {"reason": "Bad credentials"})

    def do_PUT(self):
        if self.path != "/booking/1":
            return self.do_GET()
        if self.headers.get("Cookie") != "token=demo":
            return self.reply(403, {"error": "forbidden"})
        try:
            data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        except ValueError:
            return self.reply(400, {"error": "json"})
        error = validate(data)
        if error:
            return self.reply(400, {"error": error})
        self.reply(200, data)


if __name__ == "__main__":
    with HTTPServer(("127.0.0.1", 18761), Handler) as server:
        server.serve_forever()
