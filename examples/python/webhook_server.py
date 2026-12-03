"""Receives Spaces event webhooks and checks each signature before acting.

    SPACES_WEBHOOK_SECRET=... python3 webhook_server.py

Header Spacesos-Signature: t=<unix seconds>,v1=<hex HMAC-SHA256 of "<t>.<raw body>" with the secret>
"""
import hashlib
import hmac
import json
import os
import time
from typing import Optional
from http.server import BaseHTTPRequestHandler, HTTPServer

SECRET = os.environ.get("SPACES_WEBHOOK_SECRET", "")
SEEN: set = set()  # event ids already handled; use a database in production


def verify(header: str, raw_body: bytes, secret: str, now: Optional[float] = None) -> bool:
    parts = dict(p.split("=", 1) for p in (header or "").split(",") if "=" in p)
    try:
        t = int(parts["t"])
        v1 = parts["v1"]
    except (KeyError, ValueError):
        return False
    if abs((now or time.time()) - t) > 300:  # older than 5 minutes: maybe a replay
        return False
    expected = hmac.new(secret.encode(), f"{t}.".encode() + raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, v1)


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("content-length", 0)))
        if not verify(self.headers.get("Spacesos-Signature", ""), raw, SECRET):
            self.send_response(401)
            self.end_headers()
            return
        self.send_response(200)
        self.end_headers()

        event = json.loads(raw)
        if event["id"] in SEEN:
            return
        SEEN.add(event["id"])
        if event["type"] == "message.received" and not event["data"]["message"].get("is_sender"):
            msg = event["data"]["message"]
            print(f"[{event.get('channel')}] {msg.get('sender', {}).get('name')}: {msg.get('text')}")


if __name__ == "__main__":
    if not SECRET:
        raise SystemExit("Set SPACES_WEBHOOK_SECRET.")
    HTTPServer(("", int(os.environ.get("PORT", 3000))), Handler).serve_forever()
