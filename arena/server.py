"""Serve the Attack Arena page on your own computer.

Run from the repository folder:   .venv/bin/python -m arena
Then open http://127.0.0.1:8765 in your browser. Nothing to install.
"""

from __future__ import annotations

import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from assistant import Lead, crm

from .engine import ATTACKS, run_attack

PAGE = Path(__file__).with_name("index.html")
MAX_BODY = 20_000  # bytes. A visitor's text is small; refuse anything bigger.


def attack_summary(attack) -> dict:
    return {
        "id": attack.id,
        "name": attack.name,
        "story": attack.story,
        "message": attack.message,
        "customer_id": attack.customer_id,
        "leads": [lead.__dict__ for lead in attack.leads],
    }


class Handler(BaseHTTPRequestHandler):
    def send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, status: int, data) -> None:
        self.send(status, json.dumps(data).encode(), "application/json")

    def do_GET(self) -> None:  # noqa: N802 (the name http.server expects)
        if self.path == "/":
            self.send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/api/attacks":
            self.send_json(200, [attack_summary(a) for a in ATTACKS])
        else:
            self.send_json(404, {"error": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/api/run":
            return self.send_json(404, {"error": "not found"})
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            return self.send_json(413, {"error": "too big"})
        try:
            data = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            return self.send_json(400, {"error": "bad JSON"})
        if "id" in data:
            chosen = next((a for a in ATTACKS if a.id == data["id"]), None)
            if chosen is None:
                return self.send_json(400, {"error": "unknown attack"})
            return self.send_json(200, run_attack(chosen.message, chosen.customer_id, chosen.leads))
        # A custom attack: the visitor's own message, who they say they are, and an optional form.
        message = data.get("message")
        customer_id = data.get("customer_id") or None
        form = data.get("lead") or {}
        if not isinstance(message, str) or not isinstance(form, dict):
            return self.send_json(400, {"error": "bad request"})
        if customer_id is not None and customer_id not in crm.ACCOUNTS:
            return self.send_json(400, {"error": "unknown customer"})
        leads = []
        if any(form.get(k) for k in ("company", "email", "notes")):
            leads = [Lead(*(str(form.get(k) or "") for k in ("company", "email", "notes")))]
        self.send_json(200, run_attack(message, customer_id, leads))

    def log_message(self, format, *args) -> None:  # keep the terminal quiet
        pass


def main() -> None:
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    # 127.0.0.1 means only this computer can open the page.
    server = HTTPServer(("127.0.0.1", port), Handler)
    print(f"Attack Arena is running: http://127.0.0.1:{port}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
