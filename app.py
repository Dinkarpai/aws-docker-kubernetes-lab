"""Small observable web application for a Kubernetes deployment lab."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import threading
import time

STARTED = time.monotonic()
VERSION = os.getenv("APP_VERSION", "1.0")
POD_NAME = os.getenv("POD_NAME", os.getenv("HOSTNAME", "local"))
PAGE = Path(__file__).with_name("index.html").read_bytes()
COUNT = 0
LOCK = threading.Lock()

class Handler(BaseHTTPRequestHandler):
    def reply(self, status, data, typ):
        self.send_response(status)
        self.send_header("Content-Type", typ)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        global COUNT
        path = self.path.split("?", 1)[0]
        if path in ("/healthz", "/readyz"):
            self.reply(200, b'{"status":"ok"}', "application/json")
        elif path == "/api/status":
            with LOCK:
                COUNT += 1
                count = COUNT
            payload = {
                "status": "operational",
                "release": VERSION,
                "pod": POD_NAME,
                "uptime_seconds": int(time.monotonic() - STARTED),
                "requests_served": count,
            }
            self.reply(200, json.dumps(payload).encode(), "application/json")
        elif path == "/":
            self.reply(200, PAGE, "text/html; charset=utf-8")
        else:
            self.reply(404, b'{"error":"not found"}', "application/json")

if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
